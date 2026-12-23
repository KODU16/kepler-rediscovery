"""Ancient encounter sensitivity study. Never read converted JDNs or adjust periods."""
from explore import np, read, day, collect, solve, P, path, plane, cos, sin, az, wrap, sep
from explore import dest, json, save, evaluator, geometry
import re

raw = collect()
sun = evaluator([r for r in raw if r['body']=='Earth'],'Earth')
mars = [r for r in raw if r['body']=='Mars']
years = sorted({r['date'][:4] for r in mars})
saved = json.loads((dest/'models.json').read_text())
other = {}
# No Mars-dependent or cross-planet reductions in the companion orbit fits.
for row in read('data/historical_knowledge/pre1600_planet_periods.csv'):
    b = row['body']
    if b not in P:
        P[b] = float(row['derived_sidereal_period_days'])
earth = solve('Earth',raw,{},P)
for b in ('Venus','Jupiter','Saturn','Mercury'):
    other[b] = solve(b,[r for r in raw if r['field'] not in P],{'Earth':earth},P)

def jan(y):
    # Astronomical year numbering, proleptic Julian four-year cycle.
    return 365*(y-1582)+(y-1)//4-1581//4

def cycle(txt):
    pair = re.search('[甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥]，',txt)[0]
    return next(i for i in range(60) if '甲乙丙丁戊己庚辛壬癸'[i%10]+
                '子丑寅卯辰巳午未申酉戌亥'[i%12]==pair[:2])

events,log,seen = [],[],set()
for table in ('song','east'):
    for row in read('data/world/'+table+'.csv'):
        if 'Mars' not in (row['body'],row['other']):
            continue
        b = row['other'] if row['body']=='Mars' else row['body']
        y,m = int(float(row['year'])),int(row['month'])
        gz = cycle(row['text'])
        key = y,m,gz,b
        # Approximate seasonal bounds encompass month-start uncertainty and intercalation.
        lo = jan(y)+29*(abs(m)-1)
        hi = jan(y)+100+30*(abs(m)-1)
        # 1582 Oct 5 Julian = Jiaxu. Keep every compatible day, with no ephemeris selection.
        t = [i+.5 for i in range(lo,hi+1) if (i-day('1582-10-05')+10)%60==gz]
        used = key not in seen
        seen.add(key)
        if used:
            events.append(('E',b,row['kind'],t))
        log.append(dict(source=row['source'],text=row['text'],year=y,month=m,companion=b,
                        use=row['kind'] if used else 'duplicate',start=lo,end=hi,candidates=len(t)))
for row in read('data/world/babylon.csv'):
    if 'Mars' not in (row['body'],row['other']):
        continue
    label = row['tablet']+' '+row['line']
    b = row['other'] if row['body']=='Mars' else row['body']
    # Only entries with a legible year and a numbered night under the month header.
    entry = {'X102620 o 12':(49,5,24,'west_below'), 'X301342 o 3':(177,7,5,'below')} .get(label)
    y=m=lo=hi=''
    t=[]
    kind='unverified chronology'
    if entry:
        era,m,n,kind = entry
        y = era-311
        lo = jan(y)+59+29*(m-1)+n-1
        hi = jan(y)+120+30*(m-1)+n-1
        t = [i+.75 for i in range(lo,hi+1)]
        events.append(('B',b,kind,t))
    log.append(dict(source=label,text=row['phrase'],year=y,month=m,companion=b,
                    use=kind,start=lo,end=hi,candidates=len(t)))
save('ancient_sources',log)

def ancient(group,tol):
    subset = [e for e in events if e[0] in group]
    if group in ('near','longitude'):
        subset = [e for e in events if e[1] and e[2]==group and e[0]=='E']
    if group=='shift':
        # Negative control only. Rebuild the same seasonal bounds with opposite cycle residue.
        subset = []
        for e,r in zip([v for v in events if v[0]=='E'],[a for a in log if a['use'] in ('near','longitude')]):
            t = [i+.5 for i in range(r['start'],r['end']+1) if (i+.5-e[3][0])%60==30]
            subset.append((*e[:3],t))
    starts = np.cumsum([0]+[len(e[3]) for e in subset[:-1]])
    t = np.array([v for e in subset for v in e[3]])
    kind = np.array([e[2] for e in subset for v in e[3]])
    U,V,W = np.hstack([np.array(path(other[b],np.array(tt),P[b])) for _,b,_,tt in subset])
    F,f = 360*t/P['Earth'],360*t/P['Mars']
    def residual(q):
        a,l,u,v,h,k = q[:6]
        X = cos(F+l)+u+h*cos(2*F)-k*sin(2*F)
        Y = sin(F+l)+v+h*sin(2*F)+k*cos(2*F)
        A,B = plane(q[6:],f)
        i,n = q[12:14]
        across = B*cos(n)-A*sin(n)
        x = A+across*(1-cos(i))*sin(n)-X
        y = B-across*(1-cos(i))*cos(n)-Y
        z = across*sin(i)
        lon,lat = az(x,y),az(np.hypot(x,y),z)
        L,D = az(U-X,V-Y),az(np.hypot(U-X,V-Y),W)
        dl,db = wrap(lon-L),lat-D
        # Test existence inside the window. Never export the minimizing day as a date.
        r = np.maximum(0,sep(lon,lat,L,D)-tol)
        r = np.where(kind=='longitude',np.maximum(0,abs(dl)-tol),r)
        # Keep Babylonian directions qualitatively, without a modern cubit conversion.
        r = np.where(kind=='west_below',r+np.maximum(-dl,0)+np.maximum(-db,0),r)
        r = np.where(kind=='below',np.maximum(db,0),r)
        return np.minimum.reduceat(r,starts,axis=1)*60
    return residual

# Refit locally from each saved strict solution, using identical trial steps in every arm.
def fit(q,base,extra,w):
    axes = np.arange(1,18)
    step = np.array([0,.04,.0005,.0005,.0005,.0005,.001,.06,.001,.001,.001,.001,.04,.4,.0005,.0005,.0005,.0005])
    move = np.eye(18)[axes]*step
    directions = np.vstack([np.zeros(18),move,-move]).T[:,:,None]
    for j in range(7):
        for rep in range(15):
            candidates = q[:,None,None]+directions/2**j
            score = base(candidates).sum(axis=1)+sun(candidates).sum(axis=1)
            if extra:
                score += w*extra(candidates).sum(axis=1)
            pick = int(np.argmin(score))
            if not pick:
                break
            q = candidates[:,pick,0]
    return q

closures = {(g,t):ancient(g,t) for g in ['E','B','EB','near','longitude','shift'] for t in [1,2]}
results,models = [],{}
for fold in [-1,0,1,2]:
    test = [r for r in mars if years.index(r['date'][:4])%3==fold]
    train = evaluator([r for r in mars if r not in test],'Mars')
    held = evaluator(test,'Mars') if test else None
    seed = np.array(saved[f'Mars_{fold}_joint_free'])
    for group,tol,w in [('none',1,0),('B',1,1),('E',1,1),('EB',1,1),('EB',1,.1),('EB',2,1),
                        ('near',1,1),('longitude',1,1),('shift',1,1)]:
        q = fit(seed,train,closures.get((group,tol)),w)
        x = q[:,None,None]
        e = closures['E',tol](x)
        b = closures['B',tol](x)
        models[f'{fold}_{group}_{tol}_{w}'] = q.tolist()
        results.append(dict(fold=fold,group=group,tolerance=tol,weight=w,held_n=len(test),
            held_mae=held(x).mean() if test else '',train_mae=train(x).mean(),sun_mae=sun(x).mean(),
            east_n=e.size,east_satisfied=(e==0).sum(),east_mean_excess=e.mean()/60,
            babylon1=b[0,0]/60,babylon2=b[0,1]/60,**geometry(q)))
        print(fold,group,tol,w,results[-1]['focus_pct'],flush=True)
    save('ancient_trials',results)
    (dest/'ancient_models.json').write_text(json.dumps(dict(companions=other,models=models),indent=2))

# Pool by number of withheld measurements rather than by number of years.
summary = []
for r in results:
    if r['fold']!=-1:
        continue
    folds = [v for v in results if v['fold']>=0 and all(v[k]==r[k] for k in ('group','weight','tolerance'))]
    summary.append(dict(**{k:r[k] for k in ('group','weight','tolerance','focus_pct','angle_deg','train_mae','sun_mae','east_satisfied')},
        pooled=sum(v['held_mae']*v['held_n'] for v in folds)/sum(v['held_n'] for v in folds),
        fold_low=min(v['focus_pct'] for v in folds),fold_high=max(v['focus_pct'] for v in folds)))
save('ancient_summary',summary)
