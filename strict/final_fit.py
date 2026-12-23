"""Period trials and model selection. No law diagnostics are used in this file."""
from six import names, raw, events, Joint, np, P, dest, json, solve, evaluator, save
from explore import refine

# Event weight, allow period changes, extra circles on all five non-Earth orbits, Mars events only.
cases = {'fixed':(.1,False,False,False),'joint':(.1,True,False,False),
         'light':(.01,True,False,False),'equal':(1.,True,False,False),
         'wide':(.1,True,True,False),'subset':(.1,True,False,True)}

def split(fold):
    test = [r for r in raw if r['field']!='width' and (int(r['date'][:4])-1582)%3==fold]
    return [r for r in raw if r not in test],test

def initial(train):
    # Rebuild from the training rows only, even for the solar reference and companion seeds.
    only = [r for r in train if r['field'] not in P]
    earth = solve('Earth',only,{},P)
    trial = {b:solve(b,only,{'Earth':earth},P) for b in names[1:]}
    sun,planet = [evaluator([r for r in train if r['body']==b],b) for b in names[:2]]
    init = refine(np.array(earth[:6]+trial['Mars']+[0.]*4),sun,planet,True,True)
    return {'Earth':np.r_[init[:6],np.zeros(6),P['Earth']], 'Mars':np.r_[init[6:],P['Mars']],
            **{b:np.r_[trial[b],np.zeros(4),P[b]] for b in names[2:]}}

class Model(Joint):
    def __init__(self,rows,seed,case,predict=False):
        self.q = {b:v.copy() for b,v in seed.items()}
        self.weight,self.free,self.wide,subset = cases[case]
        self.direct = {b:[r for r in rows if r['body']==b and r['field'] not in P and r['field']!='Sun'] for b in names}
        self.single = {b:evaluator(g,b) for b,g in self.direct.items()}
        self.edges = [(r['body'],'Earth' if r['field']=='Sun' else r['field'],'measured',
                      [r['day']],r['value'],r['source'],r['date']) for r in rows if r['field'] in P or r['field']=='Sun']
        self.npair = len(self.edges)
        if not predict:
            self.edges += [e for e in events if not subset or 'Mars' in e[:2]]
        self.links = {b:self.build([e for e in self.edges if b=='Earth' or b in e[:2]]) for b in names}

    def angles(self,q,b):
        # Append candidate Earth and planet periods to the original 18 coordinates.
        a,p = q['Earth'],q[b]
        n = max(a.shape[1],p.shape[1])
        A,B = [np.broadcast_to(v,(13,n,1)) for v in (a,p)]
        return self.single[b](np.concatenate([A[:6],B[:12],A[12:],B[12:]]))

    def score(self,q,b):
        return self.links[b](q).sum(axis=1)+sum(self.angles(q,c).sum(axis=1)
                       for c in (names if b=='Earth' else [b]))

    def run(self):
        # One base period step corresponds approximately to one degree over 150000 days.
        steps = {}
        for b in names:
            s = np.array([self.q[b][0]*.01,.4,.004,.004,.004,.004,.3,3,.001,.001,.001,.001])
            if b in names[:2]:
                s *= .25
            ix = list(range(1,6) if b=='Earth' else range(12 if b=='Mars' or self.wide else 8))
            if self.free:
                ix.append(12)
            m = np.eye(13)[ix]*np.r_[s,P[b]**2/(360*150000)]
            steps[b] = np.vstack([np.zeros(13),m,-m,3*m,-3*m]).T[:,:,None]
        start = self.total()
        for level in range(8):
            for rep in range(12):
                changed = False
                for b in names:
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
                        changed = True
                if not changed:
                    break
        assert self.total()<=start+1e-5

    def metrics(self):
        q = {k:p[:,None,None] for k,p in self.q.items()}
        errs = {b:list(self.angles(q,b)[0]) for b in names}
        pairs = self.links['Earth'](q)[0]
        for e,v in zip(self.edges,pairs[:self.npair]):
            errs[e[0]].append(v)
        old = pairs[self.npair:]/self.weight/60
        return errs,old

if __name__=='__main__':
    models,results,body = {},[],[]
    for fold in [0,1,2,-1]:
        train,test = split(fold)
        seed = initial(train)
        for label in cases:
            m = Model(train,seed,label)
            m.run()
            models[f'{label}_{fold}'] = {b:q.tolist() for b,q in m.q.items()}
            direct,old = m.metrics()
            held = Model(test,m.q,label,True).metrics()[0] if test else {b:[] for b in names}
            assert sum(map(len,held.values()))==len(test) and sum(map(len,direct.values()))==len(train)
            for b in names:
                body.append(dict(case=label,fold=fold,body=b,period=m.q[b][12],direct_n=len(direct[b]),
                                 direct_mae=np.mean(direct[b]),held_n=len(held[b]),held_sum=sum(held[b])))
            results.append(dict(case=label,fold=fold,n=len(train),direct_mae=np.mean(sum(direct.values(),[])),
                                events=len(old),satisfied=int(sum(old==0)),mean_excess_deg=old.mean(),
                                held_n=len(test),held_sum=sum(sum(held.values(),[]))))
            print(label,fold,results[-1]['held_sum']/max(1,len(test)),flush=True)
            save('final_folds',results)
            save('final_periods',body)
            (dest/'final_candidates.json').write_text(json.dumps(models,indent=2))
    # Select on pooled errors in six-body direct measurements, before running any law search.
    from records import read
    results = read('strict/exploration/final_folds.csv')
    models = json.loads((dest/'final_candidates.json').read_text())
    for r in results:
        for key in ('fold','held_n','events','satisfied'):
            r[key] = int(r[key])
        for key in ('held_sum','direct_mae','mean_excess_deg'):
            r[key] = float(r[key])
    ranking=[]
    for case in cases:
        g = [r for r in results if r['case']==case]
        n = sum(r['held_n'] for r in g)
        assert n==615
        ranking.append(dict(case=case,pooled=sum(r['held_sum'] for r in g)/n,
                            **{k:g[-1][k] for k in ('direct_mae','events','satisfied','mean_excess_deg')}))
    ranking.sort(key=lambda r:r['pooled'])
    save('final_selection',ranking)
    win = next(r['case'] for r in ranking if cases[r['case']][1])
    (dest/'final_model.json').write_text(json.dumps(dict(case=win,config=cases[win],epoch='1582-01-01 Julian',
        fields='scale phase u v h k inclination node reverse_x reverse_y triple_x triple_y period_days'.split(),
        paths=models[win+'_-1'],ranking=ranking),indent=2))
    print(win,flush=True)
