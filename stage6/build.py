"""Rebuild both layers locally and export historical data without evaluation files."""
from pathlib import Path
import hashlib,subprocess,sys,zipfile,json,os
base=Path(__file__).resolve().parent
root=base.parent
env=dict(os.environ,PYTHONIOENCODING='utf-8')
for module in ('extract','transcribe','supplement','curate','check_sky','validate'):
    subprocess.run([sys.executable,base/(module+'.py')],env=env,check=True,stdout=subprocess.DEVNULL)
dest=root/'data/historical_clean'
# Limit the export to sources and curated observations. No simulated coordinates.
names=['D4_curated','D4_records','D4_changes','D4_dec_candidates','D4_coverage',
       'D4_sun_index','D4_mars_reduced','D4_sun_samples','D4_star_distances','sources']
with zipfile.ZipFile(root/'D4-history-v1.zip','w',zipfile.ZIP_DEFLATED) as z:
    hashes={}
    for name in names:
        path=dest/(name+'.csv')
        hashes[path.name]=hashlib.sha256(path.read_bytes()).hexdigest()
        z.write(path,path.name)
    z.write(base/'README.md','README.md')
    z.writestr('manifest.json',json.dumps(hashes,indent=2))
print('Exported',len(names),'tables')
