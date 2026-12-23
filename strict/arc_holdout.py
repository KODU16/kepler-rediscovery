"""Withhold every Mars night used by the intersections, including interpolation endpoints."""
from explore import cos, sin, np, collect, solve, refine, evaluator, geometry, P, read, save, plane, dest, json

raw = collect()
sun = [r for r in raw if r['body']=='Earth']
mars = [r for r in raw if r['body']=='Mars']
earth = solve('Earth',sun,{},P)
# Use one solar-only Earth for every reference ray, even for the joint fits.
rays = [r for r in read('strict/exploration/crossings.csv') if r['body']=='Mars' and r['mode']=='original']
times = {float(r[k]) for r in rays for k in ('t','lower','upper')}
dates = {r['date'] for r in mars if r['day'] in times}
train = [r for r in mars if r['date'] not in dates]
test = [r for r in mars if r['date'] in dates]
seed = solve('Mars',train,{'Earth':earth},P)
start = np.array(earth[:6]+seed+[0.]*4)
solar,planet,held = evaluator(sun,'Earth'),evaluator(train,'Mars'),evaluator(test,'Mars')
output,models = [],{}
for mode in ['original','base','free','joint_base','joint_free']:
    q = start if mode=='original' else refine(start,solar,planet,'free' in mode,'joint' in mode)
    models[mode] = q.tolist()
    t = np.array([float(r['t']) for r in rays])
    X,Y = plane(q[6:],360*t/P['Mars'])
    i,n = q[12:14]
    radius = np.sqrt(X*X+Y*Y-((Y*cos(n)-X*sin(n))*sin(i))**2)
    delta = radius-np.array([float(r['projected_radius']) for r in rays])
    output.append(dict(mode=mode,omitted=' '.join(sorted(dates)),held_n=len(test),
        held_mae=held(q[:,None,None]).mean(),radius_mae=abs(delta).mean(),**geometry(q)))
save('arc_holdout',output)
(dest/'arc_models.json').write_text(json.dumps(models,indent=2))

# Uniform time phase is counted from the Julian reference day, without a true longitude model.
coverage = []
for b,g in [('Mars',mars),('Mercury',read('strict/exploration/reviewed_input.csv'))]:
    dates = sorted({r['date'] for r in g})
    phase = sorted(360*(min(float(r['day']) for r in g if r['date']==d)%P[b])/P[b] for d in dates)
    counts = [sum(k*30<=p<(k+1)*30 for p in phase) for k in range(12)]
    coverage.append(dict(body=b,days=len(dates),bins=' '.join(map(str,counts)),
        max_gap_deg=max(y-x for x,y in zip(phase,phase[1:]+[360+phase[0]]))))
save('coverage',coverage)
