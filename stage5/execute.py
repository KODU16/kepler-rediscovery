"""CPU entry point with separate reconstruction and scoring subprocesses."""
from pathlib import Path
import subprocess,sys,zipfile
base=Path(__file__).resolve().parent
if __name__=='__main__':
    for script in ['fit','control','score']:
        subprocess.run([sys.executable,base/(script+'.py'),*(sys.argv[1:] if script=='fit' else [])],check=True)
    result=base.parent/'results/stage5'
    with zipfile.ZipFile(base.parent/'kepler-results-stage5.zip','w',zipfile.ZIP_DEFLATED) as z:
        for f in result.rglob('*'):
            if f.is_file() and f.suffix in ['.csv','.npz','.json']:
                z.write(f,f.relative_to(base.parent))
