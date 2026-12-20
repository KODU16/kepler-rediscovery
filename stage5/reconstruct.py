"""Infer two periodic 3-D paths from geocentric directions only."""
import numpy as np
from scipy.optimize import minimize

def unit(v):
    return v/np.linalg.norm(v,axis=1)[:,None]

def ray(a):
    r,d=np.deg2rad(a).T
    return np.c_[np.cos(d)*np.cos(r),np.cos(d)*np.sin(r),np.sin(d)]

def basis(t,p,h):
    a=(2*np.pi/p)*np.outer(t,np.arange(1,h+1))
    return np.column_stack((np.ones(len(t)),np.cos(a),np.sin(a)))

def tangent(u):
    # Two orthogonal normals to each line of sight.
    a=unit(np.cross(u,[0,0,1]))
    return np.stack([a,np.cross(u,a)],axis=1)

def project(B,N):
    return (B[:,None,:,None]*N[:,:,None,:]).reshape(2*len(B),-1)

def initial(t,e,m,known):
    # Search uniformly in frequency. The two directions are fitted independently
    # at first, using unit Earth distances solely for initialization.
    grid=1/np.linspace(1/1200,1/180,420)
    def solar(p):
        B=basis(t,p,1)[:,1:]
        return np.mean((B@np.linalg.lstsq(B,e,rcond=None)[0]-e)**2)
    pe=min(grid,key=solar)
    if known:
        return pe,known
    N=tangent(m)
    b=np.einsum('nij,nj->ni',N,e).ravel()
    def mars(p):
        A=project(basis(t,p,1)[:,1:],N)
        v=A@np.linalg.lstsq(A,b,rcond=None)[0]-b
        return v@v
    # Exclude the trivial solution in which the two positions coincide.
    pm=min((p for p in grid if abs(p/pe-1)>.05),key=mars)
    return pe,pm

def reconstruct(obs,h,known=None):
    epoch=obs[0,0]
    t=obs[:,0]-epoch
    e,m=-ray(obs[:,3:5]),ray(obs[:,1:3])
    pe,pm=initial(t,e,m,known)
    S,N=tangent(e),tangent(m)
    n=3*(2*h+1)
    def solve(p,full=False):
        E=basis(t,p[0],h)
        M=basis(t,known or p[-1],h)
        U,V,W=project(E,S),project(E,N),project(M,N)
        # Fix mean projected Earth radius to one. Solve a constrained linear
        # least-squares problem at each trial frequency pair.
        g=np.r_[(E.T@e).ravel()/len(t),np.zeros(n)]
        cross=-V.T@W
        G=np.block([[U.T@U+V.T@V,cross],[cross.T,W.T@W]])
        c=np.linalg.solve(G+np.outer(g,g),g)
        c/=g@c
        a,b=c[:n].reshape(-1,3),c[n:].reshape(-1,3)
        earth,mars=E@a,M@b
        gap=mars-earth
        de=np.sum(earth*e,axis=1)
        dm=np.sum(gap*m,axis=1)
        residual=np.c_[earth-de[:,None]*e,gap-dm[:,None]*m]
        if full:
            if min(de.min(),dm.min())<=0:
                raise ValueError("Solution behind observer")
            return a,b
        return np.mean(residual**2)+np.mean(np.minimum(dm,0)**2+np.minimum(de,0)**2)
    guess=np.array([pe] if known else [pe,pm])
    result=minimize(solve,guess,method='Nelder-Mead',
        options=dict(initial_simplex=np.vstack((guess,guess+np.diag(.002*guess))),
                     xatol=1e-7,fatol=1e-14,maxiter=300))
    if not result.success:
        raise RuntimeError(result.message)
    a,b=solve(result.x,True)
    return dict(epoch=epoch,h=h,initial=[pe,pm],periods=[result.x[0],known or result.x[-1]],
                earth=a.tolist(),mars=b.tolist(),loss=result.fun)

def predict(model,jd):
    t=jd-model['epoch']
    return tuple(basis(t,p,model['h'])@model[name] for p,name in zip(model['periods'],('earth','mars')))
