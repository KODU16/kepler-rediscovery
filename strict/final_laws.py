"""Read frozen historical trajectories. Diagnostics never update the chosen model."""
import json
import numpy as np
from explore import dest, read, save, plane, geometry, wrap, az
from math import gcd

winner = json.loads((dest/'final_model.json').read_text())
models = json.loads((dest/'final_candidates.json').read_text())
best = winner['case']
assert models[best+'_-1']==winner['paths']
order = ['Mercury','Venus','Earth','Mars','Jupiter','Saturn']
historical = {r['body']:float(r['derived_sidereal_period_days']) for r in read('data/historical_knowledge/pre1600_planet_periods.csv')}
folds = read('strict/exploration/final_periods.csv')
body,turns,areas,relations,ratios,sensitivity = [],[],[],[],[],[]

def root_n(x,n):
    # Trial extraction of the positive nth root by halving.
    lo,hi = 0.,max(1.,x)
    for _ in range(48):
        mid = (lo+hi)/2
        if mid**n<x:
            lo = mid
        else:
            hi = mid
    return hi

def spread(x):
    return 100*np.ptp(x)/np.mean(x)

def diagnose(label,fold,paths):
    scales,periods = {},{}
    for b in order:
        p = np.array(paths[b])
        periods[b] = p[12]
        x,y = plane(p[:12],np.arange(720)*.5)
        # Half the greatest chord from the same 360 regular samples as the original study.
        X,Y = x[::2],y[::2]
        scales[b] = np.hypot(X[:,None]-X,Y[:,None]-Y).max()/2
        if fold!=-1 and b!='Mars':
            continue
        geom = geometry(np.r_[np.zeros(6),p[:12]])
        # Repeat the free-focus search with the trial grid scaled to the main circle.
        unit = p[:12].copy()
        unit[0] = 1.
        scaled = geometry(np.r_[np.zeros(6),unit])
        sensitivity.append(dict(case=label,fold=fold,body=b,original_pct=geom['focus_pct'],
            scaled_pct=scaled['focus_pct'],scaled_angle=scaled['angle_deg'],
            original_range=geom['ellipse_range'],scaled_range=scaled['ellipse_range']*p[0]))
        radius = np.hypot(x,y)
        phi = az(x,y)
        angle = wrap(np.roll(phi,-1)-phi)
        r = (radius+np.roll(radius,-1))/2
        powers = [spread(r**k*angle) for k in range(5)]
        turns.extend(dict(case=label,fold=fold,body=b,power=k,relative_range_pct=v) for k,v in enumerate(powers))
        # Signed area of each triangle, added in equal time blocks.
        tri = (x*np.roll(y,-1)-y*np.roll(x,-1))/2
        sector = tri.reshape(60,12).sum(axis=1)
        areas.extend(dict(case=label,fold=fold,body=b,sector=i+1,area=v) for i,v in enumerate(sector))
        f = [r for r in folds if r['case']==label and r['body']==b and r['fold']!='-1']
        body.append(dict(case=label,fold=fold,body=b,period=p[12],initial=historical[b],delta=p[12]-historical[b],
                         period_low=min(float(r['period']) for r in f),period_high=max(float(r['period']) for r in f),
                         cv_mae=sum(float(r['held_sum']) for r in f)/sum(int(r['held_n']) for r in f),
                         chord_scale=scales[b],**geom,ellipse_gain_pct=100*(1-geom['ellipse_range']/geom['circle_range']),
                         best_power=int(np.argmin(powers)),angle_pct=powers[0],r2_pct=powers[2],
                         area_range_pct=spread(sector),area_max_min=sector.max()/sector.min(),
                         max_area_deviation_pct=100*max(abs(sector/sector.mean()-1))))
    # Normalize by Earth. The Sun is not a prescribed focus and no exponent is imposed.
    earth_scale = scales['Earth']
    scales = {b:value/earth_scale for b,value in scales.items()}
    trials = []
    for m in range(1,6):
        for n in range(1,6):
            if gcd(m,n)!=1:
                continue
            values = {b:periods[b]/root_n(scales[b]**m,n) for b in order}
            trials.append((m,n,values))
    for omit in ['none']+order:
        ranking = []
        for m,n,v in trials:
            z = [w for b,w in v.items() if b!=omit]
            ranking.append((max(z)/min(z),m,n))
        for rank,(score,m,n) in enumerate(sorted(ranking),1):
            relations.append(dict(case=label,fold=fold,omitted=omit,rank=rank,m=m,n=n,ratio=score))
    # Diagnostic after candidate enumeration. Express the selected and conventional ratios separately.
    for b in order:
        norm = periods[b]/periods['Earth']
        ratios.append(dict(case=label,fold=fold,body=b,scale=scales[b],period_ratio=norm,
                           square_cube=norm**2/scales[b]**3,
                           T_over_a32=norm/root_n(scales[b]**3,2)))

for key,paths in models.items():
    label,fold = key.rsplit('_',1)
    diagnose(label,int(fold),paths)
save('laws_bodies',body)
save('laws_turns',turns)
save('laws_sectors',areas)
save('laws_relations',relations)
save('laws_scales',ratios)
save('laws_grid',sensitivity)
summary=[]
for row in winner['ranking']:
    label=row['case']
    g=[r for r in body if r['case']==label and r['fold']==-1]
    mars=next(r for r in g if r['body']=='Mars')
    sol=[r for r in relations if r['case']==label and r['fold']==-1 and r['rank']==1]
    third=sol[0]
    summary.append(dict(case=label,selected=label==best,held=row['pooled'],focus=mars['focus_pct'],
                        axis=mars['angle_deg'],gain=mars['ellipse_gain_pct'],power=mars['best_power'],
                        area=mars['area_range_pct'],square_count=sum(r['best_power']==2 for r in g),
                        m=third['m'],n=third['n'],ratio=third['ratio'],
                        leave_out_32=sum(r['m']==3 and r['n']==2 for r in sol[1:])))
save('laws_summary',summary)
print(best,next(r for r in summary if r['selected']))
