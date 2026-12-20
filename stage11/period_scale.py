"""Post hoc scale search on frozen six-planet coefficients, without refitting paths."""
from pathlib import Path
import sys,json,csv
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.extend(str(root/k) for k in ['stage5','stage7','stage34'])
from reconstruct import basis
from compact import fit,reduce_terms
out=root/'results/stage15'
# The geometry note in the saved model is UTF-8.
model=json.loads((out/'fit.json').read_text(encoding='utf-8'))
names=sorted(model['periods'],key=model['periods'].get)
P=np.array([model['periods'][n] for n in names])
def diameter(n):
    # Approximate half the longest chord without assuming a focus or eccentricity.
    c=np.array(model['coeff'][n])
    points=basis(np.arange(2048)/2048,1,(len(c)-1)//2)@c
    from scipy.spatial.distance import pdist
    return pdist(points).max()/2
a=np.array(list(map(diameter,names)))
a/=a[names.index('Earth')]
cfg=json.loads((root/'stage34/config.json').read_text())
results=[]
for j in range(-1,len(names)):
    use=np.arange(len(names))!=j
    # Compare a free power law, small integer powers and the existing implicit search.
    b,k=np.polyfit(np.log(a[use]),np.log(P[use]),1)
    powers={(m,n):np.std(np.log(P[use])-m/n*np.log(a[use])) for m in range(1,6)
            for n in range(1,6) if np.gcd(m,n)==1}
    m,n=min(powers,key=powers.get)
    pred=np.exp(np.mean(np.log(P[use])-m/n*np.log(a[use])))*a**(m/n)
    win=fit(np.c_[a[use],P[use]],cfg,np.random.default_rng(1601),None)
    terms=reduce_terms(win['winner'])
    results.append(dict(omitted=names[j] if j>=0 else 'none',exponent=b,ratio=f'{m}/{n}',
        candidates=win['count'],winner=str(terms),a=a[j] if j>=0 else '',days=P[j] if j>=0 else '',
        pred=pred[j] if j>=0 else '',error_pct=100*(pred[j]/P[j]-1) if j>=0 else ''))
with (out/'third.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=results[0])
    w.writeheader()
    w.writerows(results)
