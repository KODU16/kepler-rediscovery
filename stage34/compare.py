"""Temporal extrapolation with learned geometry and historical model analogues."""
from run import read,cfg,root,jobs
from evaluate import assess,write,rms
import numpy as np
from scipy.optimize import least_squares

t,x,y=read('Mars').T
z=x+1j*y
cut=cfg['cut']
train=t[:cut]
w,phase=np.polyfit(train,np.unwrap(np.angle(z[:cut])),1)
radius=np.mean(abs(z[:cut]))
predictions={}

def circle(p,time):
    return p[2]*np.exp(1j*(time*p[0]+p[1]))

def offset(p,time):
    return circle(p,time)+p[3]+1j*p[4]

def equant(p,time):
    # Uniform angle about a point inside an offset circle.
    u=np.exp(1j*(time*p[0]+p[1]))
    q=p[5]+1j*p[6]
    b=(q*u.conj()).real
    return p[3]+1j*p[4]+q+u*(np.sqrt(p[2]**2-abs(q)**2+b*b)-b)

def epicycle(p,time):
    return offset(p,time)+(p[5]+1j*p[6])*np.exp(2j*time*p[0])

for fun,n in [(circle,3),(offset,5),(equant,7),(epicycle,7)]:
    def error(p):
        return (fun(p,train)-z[:cut]).view(float)
    p0=[w,phase,radius]+[0.]*(n-3)
    bounds=([-np.inf,-np.inf,0.6*radius]+[-0.35*radius]*(n-3),
            [np.inf,np.inf,1.4*radius]+[0.35*radius]*(n-3))
    res=least_squares(error,p0,bounds=bounds)
    if not res.success:
        raise RuntimeError(res.message)
    predictions[fun.__name__]=fun(res.x,t[cut:])

# Integrate swept area numerically along the fitted, axis-aligned orbit.
for seed in cfg['seeds']:
    geom=assess(('shape',seed,0))
    pair=assess(('pair',seed,0))
    if not geom['passed'] or not pair['passed']:
        continue
    a,e=geom['a'],geom['e']
    b=a*np.sqrt(1-e**2)
    origin=z[cut-1]
    start=np.arctan2(origin.imag/b,(origin.real+a*e)/a)
    grid=np.linspace(start,start+2*np.pi,100001)
    path=a*(np.cos(grid)-e)+1j*b*np.sin(grid)
    twice=np.r_[0,np.cumsum((path[:-1].conj()*path[1:]).imag)]
    swept=(t[cut:]-train[-1])*pair['h']
    predictions[f'learned_{seed}']=np.interp(swept%twice[-1],twice,path)

rows=[]
for name,pred in predictions.items():
    err=abs(pred-z[cut:])
    rows.append(dict(model=name,rmse_au=rms(err),max_au=max(err)))
    print(name,rms(err))
write('baselines.csv',rows)
np.savetxt(root/'predictions.csv',np.column_stack([t[cut:],x[cut:],y[cut:]]+
    [v for p in predictions.values() for v in (p.real,p.imag)]),delimiter=',',
    header='day,x,y,'+','.join(f'{k}_x,{k}_y' for k in predictions),comments='')
