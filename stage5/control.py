"""Hold the reconstructed path fixed and modulate traversal speed."""
from fit import np,json,out,sample,reconstruct,symbolic,predict
from reconstruct import unit
from evaluate import reduce_terms

def angles(v):
    u=unit(v)
    return np.rad2deg(np.c_[np.arctan2(u[:,1],u[:,0]),np.arcsin(u[:,2])])

def exercise(jitter):
    model=json.loads((out/'B/model.json').read_text())
    t=sample('D_0_1601')[0][:,0]
    def motion(d):
        # Same curve, changed time parametrization, no D1 information.
        p=model['periods'][1]
        return predict(model,d+jitter*p/(2*np.pi)*np.sin(2*np.pi*(d-model['epoch'])/p))[1]
    e,_=predict(model,t)
    obs=np.c_[t,angles(motion(t)-e),angles(-e)]
    new=reconstruct(obs,4)
    f=out/f'control_{jitter}'
    f.mkdir(exist_ok=True)
    symbolic(new,f,'control',t)
    (f/'model.json').write_text(json.dumps(new))
    terms=reduce_terms(new['area'])
    d=np.arange(t[-1]+1,t[-1]+688)
    truth=motion(d)
    xy=truth@np.array(new['axes'])
    det=np.linalg.det(np.stack((xy[:-1],xy[1:]),axis=1))
    return dict(modulation=jitter,mars_days=new['periods'][1],true_cv=np.std(det)/abs(np.mean(det)),
        determinant_form=set(terms)=={(0,3),(1,2),(4,)},formula=str(terms),training_loss=new['area']['loss'])

if __name__=='__main__':
    rows=[exercise(j) for j in (0,0.15)]
    print(rows)
    (out/'control.json').write_text(json.dumps(rows,indent=2))
