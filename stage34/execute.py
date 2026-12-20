"""Run or resume the CPU experiment and collect all completed outputs."""
from pathlib import Path
import argparse,subprocess,sys,zipfile,json,hashlib,os
base=Path(__file__).resolve().parent
root=base.parent/'results/stage34'
p=argparse.ArgumentParser()
p.add_argument('--workers',type=int,default=1)
p.add_argument('--benchmark',action='store_true')
args=p.parse_args()
if args.benchmark:
    subprocess.run([sys.executable,base.parent/'src/benchmark.py'],check=True)
for script in ['run','evaluate','compare']:
    extra=['--workers',str(args.workers)] if script=='run' else []
    subprocess.run([sys.executable,base/(script+'.py'),*extra],check=True)

# Verify that each checkpoint has all its candidate batches before packaging.
from run import jobs,folder
import numpy as np
for job in jobs():
    d=folder(job)
    meta=json.loads((d/'fit.json').read_text())
    n=0
    for file in sorted(d.glob('*.npz')):
        if int(file.stem)!=n:
            raise ValueError(file)
        with np.load(file) as a:
            n+=len(a['loss'])
    if n!=meta['count']:
        raise ValueError(job)
paths=[f for f in root.rglob('*') if f.is_file()]+list(base.glob('*.py'))+[base/'config.json',base/'requirements.txt']
bench=base.parent/'results/logs/benchmark.json'
if args.benchmark:
    paths.append(bench)
out=base.parent/'kepler-results-v1.zip'
with zipfile.ZipFile(out.with_suffix('.tmp'),'w',zipfile.ZIP_DEFLATED) as z:
    hashes={}
    for f in paths:
        name=f.relative_to(base.parent).as_posix()
        hashes[name]=hashlib.sha256(f.read_bytes()).hexdigest()
        z.write(f,name)
    z.writestr('manifest.json',json.dumps(hashes,indent=2))
os.replace(out.with_suffix('.tmp'),out)
print(out)
