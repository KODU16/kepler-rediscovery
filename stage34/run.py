"""CPU runner. Each completed task is an atomic checkpoint."""
import os
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import argparse,hashlib,json,sys,platform,traceback
import numpy as np
from search import fit

base=Path(__file__).resolve().parent
data=base.parent/'data/synthetic'
cfg=json.loads((base/'config.json').read_text())
root=base.parent/'results/stage34'
def read(name):
    return np.loadtxt(data/f'D0_{name}.csv',delimiter=',',skiprows=1)

def split(task,seed,fold):
    rng=np.random.default_rng(seed)
    if task in ('scale','permuted'):
        X=read('scales')
        if task=='permuted':
            rng.shuffle(X[:,1])
        return np.delete(X,fold,axis=0),X[[fold]]
    t,x,y=read('Mars').T
    xy=np.column_stack((x,y))
    if task=='distorted':
        xy[:,1]+=0.12*np.sin(4*np.arctan2(y,x))
    cut=cfg['cut']
    if task in ('shape','distorted'):
        return xy[rng.choice(cut,cfg['sample'],replace=False)],xy[cut:]
    # Never allow a pair to span the train/holdout boundary.
    if task=='shuffled':
        rng.shuffle(xy[:cut])
        rng.shuffle(xy[cut:])
    def pairs(lo,hi):
        blocks=[]
        for h in cfg['steps']:
            a,b=xy[lo:hi-h],xy[lo+h:hi]
            dt=t[lo+h:hi]-t[lo:hi-h]
            if task=='rate':
                ang=np.unwrap(np.arctan2(y,x))
                r=np.hypot(x,y)
                blocks.append(np.c_[(r[lo:hi-h]+r[lo+h:hi])/2,
                                     (ang[lo+h:hi]-ang[lo:hi-h])/dt])
            else:
                blocks.append(np.c_[a,b-a if task=='delta' else b,dt])
        return np.vstack(blocks)
    train=pairs(0,cut)
    return train[rng.choice(len(train),cfg['sample'],replace=False)],pairs(cut,len(t))

def jobs():
    for task in cfg['tasks']:
        for seed in cfg['seeds']:
            for fold in range(6 if task in ('scale','permuted') else 1):
                yield task,seed,fold

def folder(job):
    return root/'runs'/'_'.join(map(str,job))

def run(job):
    dest=folder(job)
    dest.mkdir(exist_ok=True,parents=True)
    done=dest/'fit.json'
    if done.exists():
        return
    try:
        task,seed,fold=job
        x,_=split(*job)
        # Cap the larger five-variable dictionary at three terms.
        settings=dict(cfg,max_terms=3 if x.shape[1]==5 else cfg['max_terms'])
        result=fit(x,settings,np.random.default_rng(seed+fold),dest)
        tmp=done.with_suffix('.tmp')
        tmp.write_text(json.dumps(result),encoding='utf8')
        tmp.replace(done)
        (dest/'failure.txt').unlink(missing_ok=True)
        print(job,result['count'],flush=True)
    except Exception:
        (dest/'failure.txt').write_text(traceback.format_exc(),encoding='utf8')
        raise

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--workers',type=int,default=1)
    args=p.parse_args()
    root.mkdir(exist_ok=True,parents=True)
    inputs=[base/f for f in ('run.py','search.py','config.json')]+[data/f'D0_{n}.csv' for n in ('Mars','scales')]
    stamp={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in inputs}
    lock=root/'inputs.json'
    if lock.exists() and json.loads(lock.read_text())!=stamp:
        sys.exit("Inputs changed. Archive results/stage34 before restarting.")
    lock.write_text(json.dumps(stamp,indent=2))
    (root/'host.json').write_text(json.dumps(dict(platform=platform.platform(),python=sys.version,
        numpy=np.__version__,workers=args.workers,cpu=os.cpu_count())))
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        list(pool.map(run,jobs()))
