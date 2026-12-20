"""Run blinded fits. Inputs here are restricted to D2/D3 angles."""
import os
for key in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:
    os.environ[key]='1'
import sys,json,hashlib,argparse
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from reconstruct import reconstruct,predict

base=Path(__file__).resolve().parent
sys.path.insert(0,str(base.parent/'stage34'))
from search import fit
cfg=json.loads((base/'config.json').read_text())
out=base.parent/'results/stage5'
data=base.parent/'data/synthetic'
def read(name):
    return np.loadtxt(data/(name+'.csv'),delimiter=',',skiprows=1)

def jobs():
    yield from ['A','B','matched','single']
    for s in cfg['sigmas']:
        for seed in cfg['seeds'] if s else [1601]:
            yield f'D_{s}_{seed}'

def sample(job):
    if job.startswith('D_'):
        _,s,seed=job.split('_')
        if seed=='1601':
            a=read(f'D3_{s}arcmin')
        else:
            a=read('D3_0arcmin')
            # Paired noise across levels, independent across repetitions.
            err=np.random.default_rng(int(seed)).normal(size=a[:,1:].shape)*float(s)/60
            err[:,::2]/=np.cos(np.radians(a[:,2::2]))
            a[:,1:]+=err
        return a[:cfg['sparse_cut']],a[cfg['sparse_cut']:]
    m,s=read('D2_Mars'),read('D2_Sun')
    assert np.array_equal(m[:,0],s[:,0])
    d=np.c_[m,s[:,1:]]
    if job in ('matched','single'):
        a,b=sample('D_0_1601')
        return d[(d[:,0]>=a[0,0])&(d[:,0]<=a[-1,0])],b
    return d[:cfg['cut']],d[cfg['cut']:]

def symbolic(model,folder,job,dates):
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
        d=folder/key
        d.mkdir(exist_ok=True)
        rng=np.random.default_rng(1601)
        res=fit(X[rng.choice(len(X),512,replace=False)],dict(cfg,max_terms=k),rng,d)
        (d/'fit.json').write_text(json.dumps(res))
        model[key]=res['winner']

def run(job):
    folder=out/job
    folder.mkdir(exist_ok=True,parents=True)
    path=folder/'model.json'
    if path.exists():
        return
    a,_=sample(job)
    model=reconstruct(a,1 if job=='single' else cfg['harmonics'],cfg['known'] if job=='A' else None)
    symbolic(model,folder,job,a[:,0])
    temp=path.with_suffix('.tmp')
    temp.write_text(json.dumps(model))
    temp.replace(path)
    print(job,model['periods'],flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--workers',type=int,default=1)
    args=p.parse_args()
    out.mkdir(exist_ok=True,parents=True)
    files=[base/'config.json',base/'fit.py',base/'reconstruct.py',base.parent/'stage34/search.py',
           data/'D2_Mars.csv',data/'D2_Sun.csv',*data.glob('D3_*.csv')]
    stamp={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
    lock=out/'inputs.json'
    if lock.exists() and json.loads(lock.read_text())!=stamp:
        raise ValueError('Archive the previous results/stage5 first')
    lock.write_text(json.dumps(stamp,indent=2))
    with ProcessPoolExecutor(args.workers) as pool:
        list(pool.map(run,jobs()))
