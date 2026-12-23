"""Six coupled historical orbits. Run from the repository with python strict/six.py."""
import re
from collections import Counter
from explore import (np, json, dest, save, read, collect, day, P, solve, evaluator,
                     geometry, plane, sin, cos, az, sep, wrap)

names = ('Earth','Mars','Mercury','Venus','Jupiter','Saturn')
for row in read('data/historical_knowledge/pre1600_planet_periods.csv'):
    P[row['body']] = float(row['derived_sidereal_period_days'])
raw = [r for r in collect() if r['body']!='Mercury']
for r in read('strict/exploration/reviewed_input.csv'):
    raw.append(dict(r,day=float(r['day']),value=float(r['value'])))
mars_years = sorted({r['date'][:4] for r in raw if r['body']=='Mars'})
saved = json.loads((dest/'models.json').read_text())
earth = solve('Earth',raw,{},P)
# Fit starting positions without any interplanetary observations or held-out Mars data.
seeds = {b:solve(b,[r for r in raw if r['field'] not in P],{'Earth':earth},P) for b in names[2:]}

def encounters():
    # Preserve the earlier seasonal windows, deduplicating both orders of each pair.
    seen = set()
    for table in ['song','east']:
        for r in read('data/world/'+table+'.csv'):
            if not r['year'] or not r['month']:
                continue
            y,m = int(float(r['year'])),int(r['month'])
            a,b = sorted([r['body'],r['other']])
            pair = re.search('[甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥]，',r['text'])[0]
            gz = next(i for i in range(60) if '甲乙丙丁戊己庚辛壬癸'[i%10]+'子丑寅卯辰巳午未申酉戌亥'[i%12]==pair[:2])
            key = (y,m,gz,a,b)
            if key in seen:
                continue
            seen.add(key)
            lo = day(f'{y}-01-01')+29*(abs(m)-1)
            hi = day(f'{y}-01-01')+100+30*(abs(m)-1)
            t = [i+.5 for i in range(lo,hi+1) if (i-day('1582-10-05')+10)%60==gz]
            yield a,b,r['kind'],t,0.,r['source'],r['text']
    for a,b,k,y,m,n,label in [('Mars','Venus','west_below',-262,5,24,'X102620 o 12'),
                              ('Mars','Saturn','below',-134,7,5,'X301342 o 3')]:
        jan = 365*(y-1582)+(y-1)//4-1581//4
        t = [i+.75 for i in range(jan+59+29*(m-1)+n-1,jan+120+30*(m-1)+n)]
        yield a,b,k,t,0.,label,''
events = list(encounters())

def position(q,b,t):
    # Work in the same orbital planes as explore.py. Only Mars uses the extra circles.
    # A thirteenth parameter optionally lets direct and ancient observations adjust the period.
    x,y = plane(q[:12],360*t/(q[12] if len(q)==13 else P[b]))
    i,n = q[6:8]
    c = y*cos(n)-x*sin(n)
    return np.array([x+c*(1-cos(i))*sin(n),y-c*(1-cos(i))*cos(n),c*sin(i)])

def direction(xyz):
    x,y,z = xyz
    return az(x,y),az(np.hypot(x,y),z)

class Joint:
    def __init__(self,fold,mode):
        # Withhold Mars directions AND any pair separation involving Mars in the same years.
        def omit(r):
            return ('Mars' in (r['body'],r['field']) and r['date'][:4] in mars_years
                    and mars_years.index(r['date'][:4])%3==fold)
        train = [r for r in raw if not omit(r)]
        self.test = [r for r in raw if r['body']=='Mars' and omit(r)]
        self.single = {b:evaluator([r for r in train if r['body']==b and r['field'] not in P],b) for b in names}
        self.edges = [(r['body'],'Earth' if r['field']=='Sun' else r['field'],'measured',
                       [r['day']],r['value'],r['source'],r['date']) for r in train if r['field'] in P or r['field']=='Sun']
        # The Sun is handled as a geocentric direction, not as another orbit.
        self.single['Venus'] = evaluator([r for r in train if r['body']=='Venus' and r['field'] not in P and r['field']!='Sun'],'Venus')
        self.edges += [e for e in events if mode!='local' and (mode not in ('mars','fixed197') or 'Mars' in e[:2])]
        self.weight = .1 if mode=='weak' else 1.
        self.links = {}
        for b in names:
            subset = [e for e in self.edges if b=='Earth' or b in e[:2]]
            self.links[b] = self.build(subset)
        init = saved[f'Mars_{fold}_joint_free']
        self.q = {'Earth':np.array(init[:6]+[0.]*6),'Mars':np.array(init[6:]),
                  **{b:np.array(p+[0.]*4) for b,p in seeds.items()}}
        self.moves = Counter()

    def build(self,edges):
        # Flatten candidate nights, then reduce once per event instead of counting each night.
        if not edges:
            return lambda q:np.zeros((1,0))
        starts = np.cumsum([0]+[len(e[3]) for e in edges[:-1]])
        t = np.array([v for e in edges for v in e[3]])
        kinds = np.array([e[2] for e in edges for _ in e[3]])
        target = np.array([e[4] for e in edges for _ in e[3]])
        masks = [(kinds==k) for k in ('measured','longitude','west_below','below')]
        sides = []
        for j in (0,1):
            a = np.array([e[j] for e in edges for _ in e[3]])
            sides.append([(b,a==b) for b in names if b in a])
        def errors(q):
            earth_xyz = position(q['Earth'],'Earth',t)
            dirs = []
            for side in sides:
                count = max([earth_xyz.shape[1]]+[q[b].shape[1] for b,m in side])
                xyz = np.zeros((3,count,len(t)))
                for b,m in side:
                    if b!='Earth':
                        xyz[:,:,m] = position(q[b],b,t[m])
                dirs.append(direction(xyz-earth_xyz))
            (l,d),(L,D) = dirs
            dl,db = wrap(l-L),d-D
            dist = sep(l,d,L,D)
            measured,longitude,west,below = masks
            val = np.maximum(0,np.where(longitude,abs(dl),dist)-1)
            val += west*(np.maximum(-dl,0)+np.maximum(-db,0))
            val = np.where(below,np.maximum(db,0),val)
            val = np.where(measured,abs(dist-target),val*self.weight)
            return np.minimum.reduceat(val,starts,axis=1)*60
        return errors

    def score(self,q,b):
        # Terms independent of the changed orbit cancel exactly in each block comparison.
        total = self.links[b](q).sum(axis=1)
        for c in (names if b=='Earth' else [b]):
            if c=='Earth':
                params = q[c][:6]
            else:
                size = max(q['Earth'].shape[1],q[c].shape[1])
                params = np.concatenate([np.broadcast_to(q['Earth'][:6],(6,size,1)),np.broadcast_to(q[c],(12,size,1))])
            total = total+self.single[c](params).sum(axis=1)
        return total

    def run(self,fixed=False,limit=12):
        # Alternate all six bodies. Accept only moves reducing the same total discrepancy.
        active = names[:2] if fixed else names
        steps = {}
        for b in active:
            s = np.array([self.q[b][0]*.01,.4,.004,.004,.004,.004,.3,3,.001,.001,.001,.001])
            if b in names[:2]:
                s *= .25
            ix = range(1,6) if b=='Earth' else range(12 if b=='Mars' else 8)
            moves = np.eye(12)[list(ix)]*s
            steps[b] = np.vstack([np.zeros(12),moves,-moves,3*moves,-3*moves]).T[:,:,None]
        before = self.total()
        for level in range(8):
            for rep in range(limit):
                changed = False
                for b in active:
                    q = {k:p[:,None,None] for k,p in self.q.items()}
                    q[b] = q[b]+steps[b]/2**level
                    loss = self.score(q,b)
                    a = q[b][0,:,0]
                    if b!='Earth':
                        bad = (a<=0) | ((a<1)!=(b in ('Mercury','Venus'))) | (abs(q[b][6,:,0])>15)
                        loss[bad] = np.inf
                    best = int(np.argmin(loss))
                    if loss[best]<loss[0]-1e-9:
                        self.q[b] = q[b][:,best,0]
                        self.moves[b]+=1
                        changed = True
                if not changed:
                    break
        after = self.total()
        assert after<=before+1e-6
        return before,after

    def total(self):
        return float(self.score({b:p[:,None,None] for b,p in self.q.items()},'Earth')[0])

if __name__=='__main__':
    summary,detail,links,models = [],[],[],{}
    for fold in [-1,0,1,2]:
        for mode in ['fixed','local','mars','full','weak','fixed197']:
            j = Joint(fold,mode)
            initial = {b:p.copy() for b,p in j.q.items()}
            before,after = j.run(mode.startswith('fixed'))
            key = f'{mode}_{fold}'
            models[key] = {k:v.tolist() for k,v in j.q.items()}
            q = {b:p[:,None,None] for b,p in j.q.items()}
            errors = j.links['Earth'](q)[0]
            historic = np.array([e[2]!='measured' for e in j.edges])
            check = errors.sum()
            for b in names:
                x = np.r_[j.q['Earth'][:6],j.q[b]]
                obs = j.single[b](x[:,None,None])[0]
                check += obs.sum()
                geom = geometry(x) if fold==-1 or b=='Mars' else {}
                detail.append(dict(mode=mode,fold=fold,body=b,moves=j.moves[b],n=len(obs),mae=obs.mean(),
                                   phase_shift=j.q[b][1]-initial[b][1],scale=j.q[b][0],**geom))
                if b=='Mars':
                    focus = detail[-1]
                    held = evaluator(j.test,b)(x[:,None,None]).mean() if j.test else ''
            assert abs(check-after)<1e-5
            err = errors[historic]/(60*j.weight)
            if fold==-1:
                for e,v in zip(j.edges,errors):
                    a,b,kind,t,target,src,txt = e
                    links.append(dict(mode=mode,body=a,other='Sun' if b=='Earth' else b,kind=kind,
                                      source=src,record=txt,dates=len(t),excess_deg=v/60/(1 if kind=='measured' else j.weight)))
            row = dict(mode=mode,fold=fold,start=before,end=after,events=len(err),satisfied=int(sum(err==0)),
                       excess_deg=err.mean() if len(err) else '',pair_n=sum(~historic),pair_mae=errors[~historic].mean(),
                       sun_mae=detail[-6]['mae'],mars_mae=focus['mae'],focus_pct=focus['focus_pct'],
                       angle=focus['angle_deg'],held_n=len(j.test),held_mae=held)
            summary.append(row)
            print(mode,fold,round(row['focus_pct'],3),row['satisfied'],held,flush=True)
            save('six_trials',summary)
            save('six_bodies',detail)
            save('six_events',links)
            (dest/'six_models.json').write_text(json.dumps(models,indent=2))
    pooled = []
    for r in (item for item in summary if item['fold']==-1):
        g = [v for v in summary if v['mode']==r['mode'] and v['fold']>=0]
        pooled.append(dict(r,pooled=sum(v['held_mae']*v['held_n'] for v in g)/sum(v['held_n'] for v in g),
                           low=min(v['focus_pct'] for v in g),high=max(v['focus_pct'] for v in g)))
    save('six_summary',pooled)
