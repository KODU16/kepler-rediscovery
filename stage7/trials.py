"""Paired simulation study. Each seed is an atomic restart point."""
import os
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'
from pathlib import Path
from datetime import date
import csv,json,sys,time,hashlib,argparse
from concurrent.futures import ProcessPoolExecutor
base=Path(__file__).resolve().parent
root=base.parent
sys.path.extend([str(root/'stage5'),str(root/'stage34')])
import numpy as np
from reconstruct import reconstruct
from compact import symbolic,score
cfg=json.loads((base/'config.json').read_text())
out=root/'results/stage7'
out.mkdir(parents=True,exist_ok=True)
def read(name):
    with (root/name).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))
def hist(name):
    return read('data/D4_v2/'+name+'.csv')
def write(name,rows):
    with (out/(name+'.csv')).open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
        w.writeheader()
        w.writerows(rows)
def init():
    global paths,errors,sky,truth
    def load(name):
        return np.loadtxt(root/'data/synthetic'/(name+'.csv'),delimiter=',',skiprows=1)
    sky=np.c_[load('D2_Mars'),load('D2_Sun')[:,1:]]
    truth=None
    records=hist('mars_records')
    def indices(ds):
        return np.array(sorted({(date.fromisoformat(d)-date(1576,1,1)).days+10 for d in ds}))
    paths={'main':indices(r['date_label'] for r in records),
           'old225':indices(r['original_date'] for r in records),
           'short106':indices(r['date_label'] for r in records if r['diagnostic']=='1'),
           'weather':indices(r['date_label'] for r in hist('weather') if r['daily_page'])}
    errors=np.array([float(r['after']) for r in read('results/stage6/comparison_dates.csv')])
def trial(method,sigma,seed):
    global truth
    start=time.perf_counter()
    ids=paths.get(method,paths['main'])
    # Index draws by absolute day, so overlapping dates receive the same perturbation.
    rng=np.random.default_rng(seed)
    z=rng.standard_normal((len(sky),4))[ids]
    cut=round(.8*len(ids))
    train=ids[:cut]
    test=ids[cut:]
    if method=='block':
        # Remove entire 14-day training blocks; test dates never change.
        train=train[rng.random(len(sky)//14+1)[train//14]>.25]
    a=sky[train].copy()
    b=sky[test].copy()
    err=sigma*z[np.searchsorted(ids,train)]
    if method=='shared':
        err[:,2:]=.8*err[:,:2]+.6*err[:,2:]
    if method=='bias':
        err[:,1]+=1.57
    if method=='empirical':
        err[:,1]=rng.choice(errors,size=len(train))
    err[:,::2]/=np.cos(np.radians(a[:,2::2]))
    a[:,1:]+=err/60
    obs=dict(method=method,sigma=sigma,seed=seed,n_train=len(a),n_test=len(b))
    try:
        model=reconstruct(a,2 if method=='low2' else 4,687.0 if method=='known' else None)
        symbolic(model,dict(cfg,degree=2) if method=='degree2' else cfg,a[:,0])
        # No ephemeris vectors enter reconstruct or symbolic.
        if truth is None:
            truth=[np.loadtxt(root/'data/synthetic'/f'D1_{k}.csv',delimiter=',',skiprows=1) for k in ('Earth','Mars')]
        metrics=score(model,a,b,*truth,cfg)
        metrics.pop('observed_mars_arcmin')
        obs.update(metrics)
        obs['joint']=bool(all(obs[k] for k in ['angle_ok','area_ok','shape_ok']))
        obs['model']=model
    except (ValueError,RuntimeError,np.linalg.LinAlgError,FloatingPointError) as e:
        obs.update(joint=False,angle_ok=False,area_ok=False,shape_ok=False,failure=str(e))
    obs['seconds']=time.perf_counter()-start
    return obs

def group(seed):
    dst=out/'runs'/f'{seed}.json'
    if dst.exists():
        return
    tasks=[('main',s) for s in cfg['sigmas'] if s or seed==cfg['start']]
    tasks.extend((m,s) for m in cfg['controls'] for s in cfg['control_sigmas'])
    tasks.append(('empirical',2))
    rows=[trial(m,s,seed) for m,s in tasks]
    tmp=dst.with_suffix('.tmp')
    tmp.write_text(json.dumps(rows,default=lambda x:x.item(),allow_nan=False))
    tmp.replace(dst)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--workers',type=int,default=2)
    p.add_argument('--limit',type=int,default=cfg['seeds'])
    args=p.parse_args()
    (out/'runs').mkdir(exist_ok=True)
    files=[base/'config.json',base/'trials.py',base/'compact.py',root/'stage5/reconstruct.py',
           root/'stage34/evaluate.py',root/'results/stage6/comparison_dates.csv',
           root/'data/D4_v2/mars_records.csv',root/'data/D4_v2/weather.csv']+[
           root/'data/synthetic'/(n+'.csv') for n in ('D1_Earth','D1_Mars','D2_Mars','D2_Sun')]
    lock=out/'frozen.json'
    hashes={str(f.relative_to(root).as_posix()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
    if lock.exists() and json.loads(lock.read_text())!=hashes:
        raise RuntimeError('Archive prior results before changing inputs')
    lock.write_text(json.dumps(hashes,indent=2))
    start=time.perf_counter()
    seeds=range(cfg['start'],cfg['start']+min(cfg['seeds'],args.limit))
    pending=[s for s in seeds if not (out/'runs'/f'{s}.json').exists()]
    with ProcessPoolExecutor(args.workers,initializer=init) as pool:
        for n,_ in enumerate(pool.map(group,pending),1):
            if n%5==0 or n==len(pending):
                print(n,len(pending),round(time.perf_counter()-start,2),flush=True)
