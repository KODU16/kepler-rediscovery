"""Post-search evaluation only. No scores are returned to search."""
from run import cfg,root,folder,jobs,split,read
from search import design
import numpy as np
import csv,json
from collections import Counter

def rms(v):
    return float(np.sqrt(np.mean(v*v)))

def reduce_terms(rec):
    # Cancel common monomials only on the nonzero data domain.
    powers=list(map(Counter,rec['terms']))
    shared=powers[0].copy()
    for p in powers:
        shared &= p
    return {tuple(sorted((p-shared).elements())):v for p,v in zip(powers,rec['coef'])}

def geometry(d,xy):
    if set(d)-{(),(0,),(1,),(0,0),(1,1),(0,1)}:
        return {}
    a,b,c,f,g,h=[d.get(k,0) for k in [(0,0),(0,1),(1,1),(0,),(1,),()]]
    Q=np.array([[a,b/2],[b/2,c]])
    if np.linalg.det(Q)<=0:
        return {}
    center=np.linalg.solve(Q,[-f/2,-g/2])
    eig,V=np.linalg.eigh(Q/(center@Q@center-h))
    if min(eig)<=0:
        return {}
    major,minor=1/np.sqrt(eig)
    focal=np.sqrt(major**2-minor**2)
    distance=min(np.linalg.norm(center+s*focal*V[:,0]) for s in [-1,1])
    radius=np.linalg.norm(xy,axis=1)
    unit=xy/radius[:,None]
    A=np.sum((unit@Q)*unit,axis=1)
    B=unit@[f,g]
    if h==0 or np.any(A*h>=0):
        return {}
    pred=(-B+np.sign(A)*np.sqrt(B**2-4*A*h))/(2*A)
    return dict(a=float(major),e=float(focal/major),focus_au=float(distance),
                radial_rmse_au=rms(pred-radius))

def assess(job):
    task,seed,fold=job
    model=json.loads((folder(job)/'fit.json').read_text())
    rec=model['winner']
    train,x=split(*job)
    d=reduce_terms(rec)
    M=design(x,list(d))*list(d.values())
    err=rms(M.sum(axis=1))/max(np.linalg.norm(M)/np.sqrt(len(x)),1e-30)
    out=dict(task=task,seed=seed,fold=fold,count=model['count'],seconds=model['elapsed'],
             cost=rec['cost'],winner_at=rec['at'],holdout=len(x),relative_residual=err,
             formula=' '.join(f'{v:+.12g}*'+('*'.join(f"u{i}" for i in k) or "1") for k,v in d.items()))
    ok=False
    tol=cfg['threshold']
    if task in ('scale','permuted'):
        if set(d)=={(0,0,0),(1,1)}:
            k=-d[0,0,0]/d[1,1]
            if k>0:
                pred=np.sqrt(k*x[0,0]**3)
                out.update(k=k,period_pred=pred,period_true=x[0,1],period_rel=abs(pred/x[0,1]-1))
                ok=out['period_rel']<tol
    elif task in ('shape','distorted'):
        out.update(geometry(d,x))
        ok=out.get('focus_au',1)<tol and out.get('radial_rmse_au',1)<tol
    elif task=='rate':
        if set(d)=={(),(0,0,1)}:
            h=-d[()]/d[0,0,1]
            out.update(h=h,relative_rmse=rms(x[:,0]**2*x[:,1]/h-1))
            ok=out['relative_rmse']<tol
    elif set(d)=={(0,3),(1,2),(4,)}:
        h=-d[4,]/d[0,3]
        ratio=-d[1,2]/d[0,3]
        physical=(x[:,0]*x[:,3]-x[:,1]*x[:,2])/x[:,4]
        out.update(h=h,coef_gap=abs(ratio-1),relative_rmse=rms(physical/h-1),
                   fitted_rmse=rms((x[:,0]*x[:,3]-ratio*x[:,1]*x[:,2])/x[:,4]/h-1))
        for step in cfg['steps']:
            values=physical[x[:,4]==step]
            out[f'cv_{step}']=np.std(values)/abs(np.mean(values))
        ok=max(out['coef_gap'],out['relative_rmse'],out['fitted_rmse'])<tol
    out['passed']=bool(ok and err<tol)
    return out

def write(name,rows):
    with (root/name).open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
        w.writeheader()
        w.writerows(rows)

if __name__=='__main__':
    rows=[assess(j) for j in jobs()]
    write('summary.csv',rows)
    for task in cfg['tasks']:
        group=[r for r in rows if r['task']==task]
        print(task,sum(r['passed'] for r in group),len(group),max(r['relative_residual'] for r in group))
    print(sum(r['count'] for r in rows),sum(r['seconds'] for r in rows))
