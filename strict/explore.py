"""Separate pre-1600 trials. Run with python strict/explore.py."""
import csv
import json
import numpy as np
from run import sin, cos, az, arc, sep, stars, wrap, solve, path
from records import collect, read, day, sex, root

dest = root/'strict/exploration'
dest.mkdir(exist_ok=True)
P = {'Earth':365.25}
for r in read('data/historical_knowledge/pre1600_planet_periods.csv'):
    if r['body'] in ('Mars','Mercury'):
        P[r['body']] = float(r['derived_sidereal_period_days'])

def save(name, data):
    with (dest/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(data[0]))
        w.writeheader()
        w.writerows(data)

def extra():
    for r in read('strict/mercury_extra.csv'):
        fields = ('ra','dec') if r['frame']=='eq' else ('lon','lat')
        for k,f in zip(('first','second'),fields):
            yield dict(body='Mercury',date=r['date'],day=day(r['date'])+sex(r['hour'])/24,
                       field=f,value=sex(r[k]),source=r['source'])

# Extra circles turn backwards once and forwards three times. Both start at zero.
def plane(p,f):
    a,l,u,v,h,k,i,n,r,s,g,j = p
    return (a*(cos(f+l)+u+h*cos(2*f)-k*sin(2*f)+r*cos(f)+s*sin(f)+g*cos(3*f)-j*sin(3*f)),
            a*(sin(f+l)+v+h*sin(2*f)+k*cos(2*f)-r*sin(f)+s*cos(f)+g*sin(3*f)+j*cos(3*f)))

def evaluator(rows,b):
    t = np.array([r['day'] for r in rows])
    y = np.array([r['value'] for r in rows])
    field = np.array([r['field'] for r in rows])
    masks = {k:field==k for k in sorted(set(field))}
    fixed_phase = 360*t/P[b]
    def errors(q):
        # Each column is one complete trial, scored only against historical angles.
        a,l,u,v,h,k = q[:6]
        # The final joint trials append both periods. Older trials retain historical values.
        F = 360*t/(q[18] if len(q)==20 else P['Earth'])
        f = 360*t/q[19] if len(q)==20 else fixed_phase
        X = cos(F+l)+u+h*cos(2*F)-k*sin(2*F)
        Y = sin(F+l)+v+h*sin(2*F)+k*cos(2*F)
        if b=='Earth':
            x,y1,z = -X,-Y,0
        else:
            A,B = plane(q[6:18],f)
            i,n = q[12:14]
            across = B*cos(n)-A*sin(n)
            x = A+across*(1-cos(i))*sin(n)-X
            y1 = B-across*(1-cos(i))*cos(n)-Y
            z = across*sin(i)
        R = np.sqrt(x*x+y1*y1+z*z)
        ra = az(x,y1*cos(23.5)-z*sin(23.5))
        dec = arc((z*cos(23.5)+y1*sin(23.5))/R)
        val = dict(ra=ra,dec=dec,alt=dec+36+22/60,absdec=abs(dec),lon=az(x,y1),lat=arc(z/R))
        val['sun'] = val['lon']
        pred = np.empty_like(x)
        for k,m in masks.items():
            if k=='width':
                pred[:,m] = (R[:,m]*y[m]).mean(axis=1,keepdims=True)/R[:,m]
            elif k in stars:
                pred[:,m] = sep(ra[:,m],dec[:,m],*stars[k])
            else:
                pred[:,m] = val[k][:,m]
        err = wrap(pred-y)
        if 'width' in masks:
            err[:,masks['width']] *= 180/(3.14159265*1660)
        return abs(err)*60
    return errors

def refine(q,solar,planet,extended,joint):
    # Compare shifts on each axis and paired shifts, halving the step each round.
    axes = list(range(6,18 if extended else 14))
    if joint:
        axes += list(range(1,6))
    steps = np.array([0,.4,.005,.005,.005,.005,.01,.6,.01,.01,.01,.01,.4,4,.005,.005,.005,.005])
    moves = [np.zeros(18)]
    for i in axes:
        for j in [None]+[k for k in axes if k<i]:
            for sign in (-1,1):
                v = np.zeros(18)
                v[i] = sign*steps[i]
                if j is None:
                    moves.append(v)
                else:
                    for s in (-1,1):
                        w = v.copy()
                        w[j] = s*steps[j]
                        moves.append(w)
    moves = np.array(moves).T[:,:,None]
    for level in range(10):
        for repeat in range(24):
            tests = q[:,None,None]+moves/2**level
            score = planet(tests).sum(axis=1)
            if joint:
                score += solar(tests).sum(axis=1)
            best = int(np.argmin(score))
            if best==0:
                break
            q = tests[:,best,0]
    return q

def geometry(q):
    # Same free string search as strict/run.py. The Sun enters only after selection.
    x,y = plane(q[6:],np.arange(720)/2)
    def string(p):
        u,v,h,k = p
        return np.hypot(x-u-h,y-v-k)+np.hypot(x-u+h,y-v+k)
    def spread(p):
        return np.ptp(string(p))
    def trial(p,indices):
        for j in range(14):
            for i in indices:
                p = min((p+np.eye(4)[i]*s*.1/2**j for s in range(-3,4)),key=spread)
        return p
    circle = trial(np.zeros(4),range(2))
    ell = min((trial(circle+[0,0,.1*cos(i),.1*sin(i)],range(4)) for i in range(0,180,30)),key=spread)
    u,v,h,k = ell
    a = string(ell).mean()/2
    c = np.hypot(h,k)
    d = min(np.hypot(u+h,v+k),np.hypot(u-h,v-k))
    angle = abs((az(u,v)-az(h,k)+90)%180-90)
    return dict(a=a,center_x=u,center_y=v,h=h,k=k,angle_deg=angle,focus_pct=100*d/a,
                flatten_pct=100*(1-np.sqrt(1-(c/a)**2)),circle_range=spread(circle),ellipse_range=spread(ell))

if __name__=='__main__':
    raw = collect()
    sun = [r for r in raw if r['body']=='Earth']
    earth = solve('Earth',sun,{},P)
    solar = evaluator(sun,'Earth')
    results,models = [],{}
    for label,b in [('Mars','Mars'),('all','Mercury'),('Tycho','Mercury'),('old','Mercury')]:
        rows = [r for r in raw if r['body']==b]
        if label in ('Tycho','all'):
            rows += [r for r in extra() if label=='all' or r['date']>='1582']
        years = sorted(set(r['date'][:4] for r in rows))
        for fold in ([-1] if label=='old' else [-1,0,1,2]):
            # All fields of a given planetary year stay together. Solar inputs are shared.
            test = [r for r in rows if years.index(r['date'][:4])%3==fold]
            train = [r for r in rows if r not in test]
            seed = solve(b,train,{'Earth':earth},P)
            start = np.array(earth[:6]+seed+[0.]*4)
            planet = evaluator(train,b)
            held = evaluator(test,b) if test else None
            for mode in ['original','base','free','joint_base','joint_free']:
                q = start if mode=='original' else refine(start,solar,planet,'free' in mode,'joint' in mode)
                models[f'{label}_{fold}_{mode}'] = q.tolist()
                x = q[:,None,None]
                result = dict(sample=label,fold=fold,mode=mode,days=len(set(r['date'] for r in train)),
                              n=len(train),held_n=len(test),held_years=' '.join(sorted(set(r['date'][:4] for r in test))),
                              train_mae=planet(x).mean(),solar_mae=solar(x).mean(),
                              held_mae=held(x).mean() if test else '',**geometry(q))
                results.append(result)
                print(label,fold,mode,*(round(float(result[k] or 0),3) for k in
                      ('train_mae','solar_mae','held_mae','angle_deg','focus_pct')),flush=True)
            save('trials',results)
            (dest/'models.json').write_text(json.dumps(models,indent=2))
