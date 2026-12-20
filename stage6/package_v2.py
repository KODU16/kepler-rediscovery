"""Rebuild the historical archive alone. Diagnostics stay outside the archive."""
import hashlib,zipfile,json,subprocess,sys
from pathlib import Path
base=Path(__file__).resolve().parent
root=base.parent
for name in ('originals','v2'):
    subprocess.run([sys.executable,base/(name+'.py')],check=True)
dest=root/'data/D4_v2'
archive=root/'D4-history-v2.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
    hashes={}
    for path in [*sorted(dest.glob('*.csv')),dest/'README.md']:
        hashes[path.name]=hashlib.sha256(path.read_bytes()).hexdigest()
        z.write(path,path.name)
    z.writestr('manifest.json',json.dumps(hashes,indent=2))
with zipfile.ZipFile(archive) as z:
    if z.testzip() or any(hashlib.sha256(z.read(f)).hexdigest()!=h for f,h in hashes.items()):
        raise ValueError('Archive verification failed')
    print('Verified files',len(hashes))
