"""Stage 5 numerical kernels with compact output for Monte Carlo trials."""
from reconstruct import predict,unit,ray
from evaluate import geometry,reduce_terms
"""Sparse implicit regression. The only inputs are anonymous arrays and budgets."""
from itertools import combinations, combinations_with_replacement, islice
import time
import numpy as np

def library(n, degree):
    return [p for d in range(degree+1) for p in combinations_with_replacement(range(n),d)]

def design(x, terms):
    return np.column_stack([np.prod(x[:,p],axis=1) for p in terms])

def fit(x, cfg, rng, destination):
    # Compare homogeneous relations after unit-norm scaling. Penalize vanishing terms.
    start=time.perf_counter()
    terms=library(x.shape[1],cfg['degree'])
    rng.shuffle(terms)
    matrix=design(x,terms)
    norms=np.linalg.norm(matrix,axis=0)
    if np.any(norms==0):
        raise ValueError("zero feature")
    R=np.linalg.qr(matrix/norms,mode='r')
    trace=[]
    front=[]
    count=0
    best=float('inf')
    # Require all raw variables and at least two observations per free coefficient.
    for k in range(2,min(cfg['max_terms'],len(x)//2+1)+1):
        candidates=(p for p in combinations(range(len(terms)),k)
                    if len(set().union(*(terms[j] for j in p)))==x.shape[1])
        best_size=float('inf')
        while batch:=list(islice(candidates,cfg['batch'])):
            idx=np.asarray(batch)
            A=R.T[idx].transpose(0,2,1)
            _,s,v=np.linalg.svd(A,full_matrices=False)
            c=v[:,-1,:]
            loss=s[:,-1]/np.maximum(np.min(abs(c),axis=1),1e-15)
            cost=np.array([sum(max(1,2*len(terms[j])-1) for j in p)+k-1 for p in batch])
            score=loss+cfg['penalty']*cost
            # Only retain winning coefficients, avoiding millions of small files.
            j=int(np.argmin(score))
            if score[j]<best_size:
                best_size=float(score[j])
                raw=c[j]/norms[idx[j]]
                rec=dict(terms=[terms[i] for i in batch[j]],coef=(raw/raw[np.argmax(abs(raw))]).tolist(),
                         loss=float(loss[j]),cost=int(cost[j]),score=best_size,at=count+j+1,
                         seconds=time.perf_counter()-start)
                trace.append(rec)
                if best_size<best:
                    best=best_size
                    winner=rec
            count+=len(batch)
        if best_size<float('inf'):
            front.append(rec)
    return dict(library=terms,count=count,winner=winner,by_size=front,trace=trace,
                elapsed=time.perf_counter()-start)


def symbolic(model,cfg,dates):
    # Plane through the Sun. Use mean displacement to orient the in-plane axes.
    t=np.arange(dates[0],dates[-1]+.5)
    _,xyz=predict(model,t)
    normal=np.linalg.svd(xyz,full_matrices=False)[2][-1]
    mean=xyz.mean(0)
    # Average over a full fitted cycle to avoid endpoint weighting.
    mean=np.array(model['mars'][0])
    axis=mean-normal*(mean@normal)
    axis/=np.linalg.norm(axis)
    B=np.column_stack((axis,np.cross(normal,axis)))
    xy=xyz@B
    if np.mean(np.linalg.det(np.stack((xy[:-1],xy[1:]),axis=1)))<0:
        B[:,1]*=-1
        xy=xyz@B
    model['axes']=B.tolist()
    raw=np.vstack([np.c_[xy[:-h],xy[h:],np.full(len(xy)-h,h)] for h in (1,2,3)])
    for key,X,k in [('shape',xy,4),('area',raw,3)]:
        rng=np.random.default_rng(1601)
        res=fit(X[rng.choice(len(X),512,replace=False)],dict(cfg,max_terms=k),rng,None)
        model[key]=res['winner']


def rms(x):
    return float(np.sqrt(np.mean(x*x)))

def angle(x,y):
    u,v=unit(x),unit(y)
    return np.rad2deg(2*np.arcsin(np.minimum(1,np.linalg.norm(u-v,axis=1)/2)))*60

def score(model,a,b,E,M,cfg):
    e,m=predict(model,b[:,0])
    ix=np.searchsorted(E[:,0],b[:,0])
    tr=np.searchsorted(E[:,0],a[:,0])
    assert np.array_equal(E[ix,0],b[:,0]) and np.array_equal(E[tr,0],a[:,0])
    # Absolute scale is unobservable. Calibrate for scoring using training dates alone.
    scale=np.linalg.norm(E[tr,1:],axis=1).mean()
    trueE,trueM=E[ix,1:],M[ix,1:]
    am=angle(m-e,trueM-trueE)
    sun=angle(-e,-trueE)
    noisy=angle(m-e,ray(b[:,1:3]))
    er=np.linalg.norm(e*scale-trueE,axis=1)
    mr=np.linalg.norm(m*scale-trueM,axis=1)
    row=dict(n_train=len(a),n_test=len(b),earth_days=model['periods'][0],
        mars_days=model['periods'][1],scale_au=scale,earth_rmse_au=rms(er),mars_rmse_au=rms(mr),
        mars_arcmin=rms(am),sun_arcmin=rms(sun),observed_mars_arcmin=rms(noisy),
        angle_ok=rms(am)<cfg['angle_tol'])
    gap=np.flatnonzero(np.diff(b[:,0])>cfg['gap_days'])
    if len(gap):
        k=gap[0]+1
        row.update(early=rms(am[:k]),late=rms(am[k:]))
    # Evaluate recovered relations on independent daily ephemerides within the test span.
    days=M[ix[0]:ix[-1]+1,1:]/scale
    xy=days@np.array(model['axes'])
    d=reduce_terms(model['shape'])
    geo=geometry(d,xy)
    if geo:
        row.update(a_ratio=geo['a'],ecc=geo['e'],focus=geo['focus_au'],radial=geo['radial_rmse_au'])
    row['shape_ok']=bool(geo and max(row['focus'],row['radial'])<cfg['focus_tol'])
    row['area_ok']=False
    d=reduce_terms(model['area'])
    if set(d)=={(0,3),(1,2),(4,)}:
        ratio=-d[1,2]/d[0,3]
        h=-d[4,]/d[0,3]
        x,y=xy.T
        u,v=x[:-1]*y[1:],y[:-1]*x[1:]
        row.update(h=h,coef_gap=abs(ratio-1),area_rel=rms((u-v)/h-1),
                   fitted_rel=rms((u-ratio*v)/h-1))
        row['area_ok']=max(row['coef_gap'],row['area_rel'],row['fitted_rel'])<cfg['area_tol']
    return row
