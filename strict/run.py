"""Trial of rotating circles with plain angular discrepancies. No dynamics or fitted imports."""
from records import read,collect,day,write,sex,out
import numpy as np
import json
# Trigonometric calls emulate unrestricted-precision tables. Lengths are relative.
def sin(x):return np.sin(np.radians(x))
def cos(x):return np.cos(np.radians(x))
def wrap(x):return (x+180)%360-180
def az(x,y):return np.degrees(np.arctan2(y,x))
def arc(x):return np.degrees(np.arcsin(np.clip(x,-1,1)))
def sep(a,b,c,d):
    # Half-chord of the difference between two spherical directions.
    return 2*arc(np.sqrt(sin((b-d)/2)**2+cos(b)*cos(d)*sin((a-c)/2)**2))
stars=dict(Regulus=(146+33/60+45/3600,13+57/60+40/3600),Spica=(195+52/60+50/3600,-8-57.5/60),
           Hamal=(26+8/60+50/3600,21.525),Aldebaran=(63+13/60,15+38/60),
           Pegasus_wing_1=(341+9.5/60,13+4/60),GemFoot=(93+33/60+20/3600,16+40.5/60))
def path(p,t,P,plane=False):
    # One eccentric deferent and a smaller prograde circle turning twice per revolution.
    a,phase,u,v,h,k,i,node=p
    f=360*t/P
    x=a*(cos(f+phase)+u+h*cos(2*f)-k*sin(2*f))
    y=a*(sin(f+phase)+v+h*sin(2*f)+k*cos(2*f))
    if plane:return x,y
    along=x*cos(node)+y*sin(node)
    across=y*cos(node)-x*sin(node)
    return along*cos(node)-across*cos(i)*sin(node),along*sin(node)+across*cos(i)*cos(node),across*sin(i)
def sky(p,t,P,earth):
    x,y,z=path(p,t,P)
    if earth is None:x,y,z=-x,-y,-z
    else:x,y,z=x-earth[0],y-earth[1],z-earth[2]
    r=np.sqrt(x*x+y*y+z*z)
    return dict(ra=az(x,y*cos(23.5)-z*sin(23.5))%360,dec=arc((z*cos(23.5)+y*sin(23.5))/r),
                lon=az(x,y)%360,lat=arc(z/r),radius=r)
def solve(b,records,params,periods):
    # Arithmetic mean of absolute discrepancies, without distributional assumptions.
    rows=[r for r in records if r['body']==b and (r['field'] not in periods or r['field'] in params)]
    t=np.array([r['day'] for r in rows])
    y=np.array([r['value'] for r in rows])
    f=np.array([r['field'] for r in rows])
    E=None if b=='Earth' else path(params['Earth'],t,periods['Earth'])
    ref={k:stars[k] for k in stars if k in f}
    for name,p in params.items():
        if name in f or (name=='Earth' and 'Sun' in f):
            s=sky(p,t,periods[name],None if name=='Earth' else E)
            ref['Sun' if name=='Earth' else name]=(s['ra'],s['dec'])
    masks={k:f==k for k in sorted(set(f))}
    def errors(p):
        s=sky(p,t,periods[b],E)
        pred=np.empty(len(t))
        for k,m in masks.items():
            if k in ('dec','ra','lon','lat'):pred[m]=s[k][m]
            elif k=='absdec':pred[m]=abs(s['dec'][m])
            elif k=='alt':pred[m]=s['dec'][m]+36+22/60
            elif k=='sun':pred[m]=s['lon'][m]
            elif k=='width':
                # Calibrate by common instrument scale; express width error as angle.
                R=s['radius'][m]
                pred[m]=(sum(y[m]*R)/len(R))/R
            else:pred[m]=sep(s['ra'],s['dec'],*ref[k])[m]
        e=wrap(pred-y)
        if 'width' in masks:e[masks['width']]*=180/(3.14159265*1660)
        return e
    def score(p):return float(abs(errors(p)).sum())
    # No solar-distance table or previous solution initializes the radius.
    sizes=[1] if b=='Earth' else [1/5,2/5,3/5,4/5] if b in ('Mercury','Venus') else [1.25,1.5,2,3,4,6,8,10,12]
    grid=([a,l,0,0,0,0,0,0] for a in sizes for l in range(0,360,5))
    p=min(grid,key=score)
    # Compare nearby trial constructions, repeatedly halving the division.
    for j in range(11):
        for repeat in range(8):
            changed=False
            for q in ([1,2,3,4,5] if b=='Earth' else [1,0,2,3,6,7,4,5]):
                step=[p[0]/8,4,.05,.05,.025,.025,2,45][q]/2**j
                candidates=[p]
                for sign in [-2,-1,1,2]:
                    v=p.copy();v[q]+=sign*step
                    if v[0]<=0 or abs(v[6])>15 or max(abs(z) for z in v[2:6])>.45:continue
                    if b!='Earth' and ((b in ('Mercury','Venus'))!=(v[0]<1)):continue
                    candidates.append(v)
                best=min(candidates,key=score)
                changed|=best!=p
                p=best
            if not changed:break
    for r,e in zip(rows,errors(p)):r['error_arcmin']=float(e)*60
    return p

def discover(params,periods):
    # Compare circle and string constructions. Both foci are free. The Sun is scored later.
    x,y=path(params['Mars'],np.arange(720)*periods['Mars']/720,periods['Mars'],True)
    def string(p):
        u,v,h,k=p
        return np.sqrt((x-u-h)**2+(y-v-k)**2)+np.sqrt((x-u+h)**2+(y-v+k)**2)
    def spread(p):
        s=string(p);return max(s)-min(s)
    def try_points(p,indices):
        for j in range(14):
            for q in indices:
                options=[]
                for i in range(-3,4):
                    z=p.copy();z[q]+=i*.1/2**j;options.append(z)
                p=min(options,key=spread)
        return p
    circle=try_points([0.,0.,0.,0.],range(2))
    ellipse=min([try_points(circle[:2]+[.1*cos(i),.1*sin(i)],range(4)) for i in range(0,180,30)],key=spread)
    u,v,h,k=ellipse
    focus=min(np.sqrt((u+h)**2+(v+k)**2),np.sqrt((u-h)**2+(v-k)**2))
    # Search integer powers of radius against the central angle of equal-time chords.
    radius=np.sqrt(x*x+y*y)
    turns=wrap(np.roll(az(x,y),-1)-az(x,y))
    trials=[]
    for j in range(5):
        z=((radius+np.roll(radius,-1))/2)**j*turns
        trials.append(dict(power=j,relative_range=float((max(z)-min(z))/(sum(z)/len(z)))))
    write('turns',trials)
    # Triangle area from two sides and included angle, no calculus.
    tri=radius*np.roll(radius,-1)*sin(turns)/2
    sectors=[float(sum(tri[i:i+12])) for i in range(0,720,12)]
    write('sectors',[dict(sector=j+1,area=s) for j,s in enumerate(sectors)])
    # Rank integer proportions by their largest ratio to the smallest, no logarithms.
    sizes={}
    for b,p in params.items():
        xx,yy=path(p,np.arange(360)*periods[b]/360,periods[b],True)
        sizes[b]=float(max(max(np.sqrt((xx-u)**2+(yy-v)**2)) for u,v in zip(xx,yy))/2)
    write('scales',[dict(body=b,period=periods[b],scale=a/sizes['Earth']) for b,a in sizes.items()])
    relation=[]
    for m in range(1,6):
        for n in range(1,6):
            if any(m%j==n%j==0 for j in range(2,6)):continue
            # Convert each T^n/a^m to a comparable time ratio by trial extraction of nth root.
            values=[]
            for b in sizes:
                low,high=0.,1.
                a=sizes[b]/sizes['Earth']
                while high**n<a**m:high*=2
                for _ in range(32):
                    mid=(low+high)/2
                    if mid**n<a**m:low=mid
                    else:high=mid
                values.append(periods[b]/high)
            relation.append(dict(m=m,n=n,ratio=max(values)/min(values)))
    write('proportions',sorted(relation,key=lambda z:z['ratio']))
    return dict(circle_range=spread(circle),ellipse_range=spread(ellipse),center=[u,v],half_focal_segment=[h,k],
                focus_distance=focus,semimajor=sum(string(ellipse))/1440,sector_max_over_min=max(sectors)/min(sectors),
                best_turn=min(trials,key=lambda z:z['relative_range']),best_scale=min(relation,key=lambda z:z['ratio']))

if __name__=='__main__':
    rows=collect()
    # Fixed source priority. Use the historical mean motions, no orbital formula.
    periods={'Earth':365.25}
    # Sixagesimal fractions of one DAY in the transcription, not modern clock minutes.
    offsets={'Mercury':1+25/60,'Venus':-2-26/60-43/3600,'Mars':2+23/60+45/3600,
             'Jupiter':-5-54/60-13/3600,'Saturn':1+7/60+18/3600}
    for row in read('data/historical_knowledge/pre1600_planet_periods.csv'):
        b=row['body']
        if b=='Earth':continue
        year=periods['Earth']
        S=(year*int(row['elapsed_solar_years'])+offsets[b])/int(row['commutation_cycles'])
        periods[b]=round(year*S/(S+year if row['inner_planet']=='true' else S-year),4)
    params={}
    for b in ['Earth','Mars','Saturn','Venus','Jupiter','Mercury']:
        params[b]=solve(b,rows,params,periods)
        print(b,params[b],flush=True)
    assert all('error_arcmin' in r for r in rows)
    write('observations',[dict(r,error_arcmin=r.get('error_arcmin','')) for r in rows])
    result=discover(params,periods)
    print(result)
    (out/'model.json').write_text(json.dumps(dict(periods=periods,paths=params,results=result),indent=2))
