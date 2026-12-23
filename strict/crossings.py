"""Cross-period ray checks and external comparisons after the trials."""
from explore import np, collect, P, dest, json, az, cos, sin, wrap, path, plane, save, read, sex, day, extra, evaluator
from run import sep

models = json.loads((dest/'models.json').read_text())
raw = collect()

def rays(b):
    # Only simultaneous coordinate pairs. Rotate the equatorial directions to ecliptic.
    pairs = {}
    source = raw if b=='Mars' else read('strict/exploration/reviewed_input.csv')
    for r in source:
        if r['body']==b:
            pairs.setdefault(float(r['day']),{})[r['field']] = float(r['value'])
    result = []
    for t,p in sorted(pairs.items()):
        if 'ra' in p and 'dec' in p:
            a,d = p['ra'],p['dec']
            x,y,z = cos(a)*cos(d),sin(a)*cos(d),sin(d)
            result.append((t,az(x,y*cos(23.5)+z*sin(23.5))))
        elif 'lon' in p and 'lat' in p:
            result.append((t,p['lon']))
    return result

def crossings(b,q):
    # Interpolate a second direction only inside a short bracket in the same campaign.
    obs = rays(b)
    for t,a in obs:
        for lo,hi in zip(obs,obs[1:]):
            s1,a1 = lo
            s2,a2 = hi
            k = round((s1-t)/P[b])
            s = t+k*P[b]
            if k<1 or not s1<=s<s2 or s2-s1>7:
                continue
            c = a1+wrap(a2-a1)*(s-s1)/(s2-s1)
            x,y,_ = path(q[:6]+[0,0],np.array([t,s]),P['Earth'])
            dx,dy = x[1]-x[0],y[1]-y[0]
            if abs(sin(c-a))<sin(15):
                continue
            L = (dx*sin(c)-dy*cos(c))/sin(c-a)
            M = (dx*sin(a)-dy*cos(a))/sin(c-a)
            if min(L,M)<=0:
                continue
            X,Y = x[0]+L*cos(a),y[0]+L*sin(a)
            # Compare projected radii, without treating intersections as extra observations.
            A,B = plane(q[6:],360*t/P[b])
            i,n = q[12:14]
            R = np.sqrt(A*A+B*B-((B*cos(n)-A*sin(n))*sin(i))**2)
            yield dict(body=b,t=t,cycles=k,lower=s1,upper=s2,angle=abs((c-a+90)%180-90),
                       projected_radius=np.hypot(X,Y),model_radius=R,delta=np.hypot(X,Y)-R)

def external(q):
    # Use the dates and historical angular convention of strict/check.py.
    for r in read('stage11/maragha.csv'):
        d = r['date']
        t = day(d)+{'1266-12-19':1,'1270-10-15':2.5/24}.get(d,0)
        A,B = plane(q[6:],360*t/P['Mars'])
        i,n = q[12:14]
        C = B*cos(n)-A*sin(n)
        X,Y,_ = path(q[:6]+[0,0],t,P['Earth'])
        x,y,z = A+C*(1-cos(i))*sin(n)-X,B-C*(1-cos(i))*cos(n)-Y,C*sin(i)
        prediction = az(x,y)+t/365.25/66 if r['field']=='lon' else az(np.hypot(x,y),z)
        yield dict(date=d,field=r['field'],error_arcmin=60*wrap(prediction-sex(r['dms'])))

checks,points,summary,mercury = [],[],[],[]
runs = read('strict/exploration/trials.csv')
for mode in ['original','base','free','joint_base','joint_free']:
    for label,b in [('Mars','Mars'),('all','Mercury'),('Tycho','Mercury')]:
        q = models[f'{label}_-1_{mode}']
        if b=='Mars':
            checks.extend(dict(mode=mode,**r) for r in external(q))
        if label=='Mars':
            points.extend(dict(mode=mode,**r) for r in crossings(b,q))
        folds = [r for r in runs if r['sample']==label and r['mode']==mode and r['fold']!='-1']
        n = sum(int(r['held_n']) for r in folds)
        pooled = sum(int(r['held_n'])*float(r['held_mae']) for r in folds)/n
        summary.append(dict(sample=label,mode=mode,n=n,held_mae=pooled,
                            **{key+'_'+fn.__name__:fn(float(r[key]) for r in folds)
                               for key in ['angle_deg','focus_pct'] for fn in [min,max]}))
        if b=='Mercury':
            for r in extra():
                if r['date']<'1582':
                    err = evaluator([r],b)(np.array(q)[:,None,None])[0,0]
                    mercury.append(dict(sample=label,mode=mode,date=r['date'],field=r['field'],abs_arcmin=err))
# Use the audited Mercury sample for all Mercury intersections.
reviewed = json.loads((dest/'review_models.json').read_text())
for extended in (False,True):
    q = reviewed[f'combined_-1_{extended}']
    mode = 'review_joint_free' if extended else 'review_joint_base'
    points.extend(dict(mode=mode,**r) for r in crossings('Mercury',q))
save('checks_maragha',checks)
save('crossings',points)
save('held',summary)
save('nuremberg',mercury)
