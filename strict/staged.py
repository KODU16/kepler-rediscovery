"""Estimate mean motion before refitting shapes. Keep both phases independent of the laws."""
from final_fit import Model, raw, initial, cases, names, P, np, json, dest, save
from explore import geometry, plane, az, wrap
from math import gcd

seed = initial(raw)
cases['historical'] = (.1,False,False,False)
cases['direct'] = (0.,False,False,False)
models,report = {},[]
# Change only periods first, holding preliminary paths fixed. Then lock all six periods.
for case in ['direct','historical']:
    m = Model(raw,seed,case)
    for level in range(10):
        for repeat in range(12):
            moved = False
            for b in names:
                q = {k:p[:,None,None] for k,p in m.q.items()}
                idx = np.array([0,1,-1,3,-3,9,-9])
                q[b] = np.repeat(q[b],len(idx),axis=1)
                q[b][12,:,0] += idx*P[b]**2/(360*150000*2**level)
                cost = m.score(q,b)
                j = int(np.argmin(cost))
                if cost[j]<cost[0]-1e-9:
                    moved = True
                    m.q[b] = q[b][:,j,0]
            if not moved:
                break
    periods = {b:p[12] for b,p in m.q.items()}
    m.run()
    assert all(p[12]==periods[b] for b,p in m.q.items())
    models[case] = {k:v.tolist() for k,v in m.q.items()}
    # Evaluate exactly the same 393 events after fitting either arm.
    direct,ev = Model(raw,m.q,'historical').metrics()
    print(case,periods,flush=True)
    scales = {}
    for b,p in m.q.items():
        x,y = plane(p[:12],np.arange(720)*.5)
        X,Y = x[::2],y[::2]
        scales[b] = np.hypot(X[:,None]-X,Y[:,None]-Y).max()/2
    ranking = []
    for a in range(1,6):
        for n in range(1,6):
            if gcd(a,n)!=1:
                continue
            values=[]
            for b in names:
                target=(scales[b]/scales['Earth'])**a
                lo,hi=0.,max(1.,target)
                for _ in range(48):
                    mid=(lo+hi)/2
                    if mid**n<target:lo=mid
                    else:hi=mid
                values.append(periods[b]/hi)
            ranking.append((max(values)/min(values),a,n))
    ratio,a,n=min(ranking)
    p=m.q['Mars']
    x,y=plane(p[:12],np.arange(720)*.5)
    geom=geometry(np.r_[np.zeros(6),p[:12]])
    areas=((x*np.roll(y,-1)-y*np.roll(x,-1))/2).reshape(60,12).sum(1)
    report.append(dict(case=case,**periods,**geom,area_pct=100*np.ptp(areas)/areas.mean(),
                       events=sum(ev==0),excess=ev.mean(),mae=np.mean(sum(direct.values(),[])),
                       m=a,n=n,ratio=ratio))
save('staged_results',report)
(dest/'staged_models.json').write_text(json.dumps(models,indent=2))
