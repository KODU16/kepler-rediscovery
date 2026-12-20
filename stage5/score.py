"""D1 is opened only here, after the reconstructions have been frozen."""
from fit import cfg,out,jobs,sample,read,predict,np,json
from reconstruct import unit,ray
from evaluate import geometry,reduce_terms
import csv

def rms(x):
    return float(np.sqrt(np.mean(x*x)))

def angle(x,y):
    u,v=unit(x),unit(y)
    return np.rad2deg(2*np.arcsin(np.minimum(1,np.linalg.norm(u-v,axis=1)/2)))*60

def write(name,rows):
    with (out/name).open('w',newline='',encoding='utf8') as f:
        writer=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
        writer.writeheader()
        writer.writerows(rows)

def score(job):
    model=json.loads((out/job/'model.json').read_text())
    a,b=sample(job)
    e,m=predict(model,b[:,0])
    ix=np.searchsorted(E[:,0],b[:,0])
    tr=np.searchsorted(E[:,0],a[:,0])
    assert np.array_equal(E[ix,0],b[:,0]) and np.array_equal(E[tr,0],a[:,0])
    # Absolute scale is unobservable. Calibrate for scoring using training dates alone.
    scale=np.linalg.norm(E[tr,1:],axis=1).mean()
    trueE,trueM=E[ix,1:],M[ix,1:]
    am=angle(m-e,trueM-trueE)
    sun=angle(-e,-trueE)
    noisy=angle(m-e,ray(b[:,1:3]))
    er=np.linalg.norm(e*scale-trueE,axis=1)
    mr=np.linalg.norm(m*scale-trueM,axis=1)
    row=dict(job=job,n_train=len(a),n_test=len(b),earth_days=model['periods'][0],
        mars_days=model['periods'][1],scale_au=scale,earth_rmse_au=rms(er),mars_rmse_au=rms(mr),
        mars_arcmin=rms(am),sun_arcmin=rms(sun),observed_mars_arcmin=rms(noisy),
        angle_ok=rms(am)<cfg['angle_tol'])
    gap=np.flatnonzero(np.diff(b[:,0])>cfg['gap_days'])
    if len(gap):
        k=gap[0]+1
        row.update(early=rms(am[:k]),late=rms(am[k:]))
    np.savetxt(out/job/'holdout.csv',np.c_[b[:,0],e,m,am,sun,mr,er,noisy],delimiter=',',
        header='jd,ex,ey,ez,mx,my,mz,mars_arcmin,sun_arcmin,mars_au,earth_au,observed_mars_arcmin',comments='')
    # Evaluate recovered relations on independent daily ephemerides within the test span.
    days=M[ix[0]:ix[-1]+1,1:]/scale
    xy=days@np.array(model['axes'])
    d=reduce_terms(model['shape'])
    geo=geometry(d,xy)
    if geo:
        row.update(a_ratio=geo['a'],ecc=geo['e'],focus=geo['focus_au'],radial=geo['radial_rmse_au'])
    row['shape_ok']=bool(geo and max(row['focus'],row['radial'])<cfg['focus_tol'])
    row['area_ok']=False
    d=reduce_terms(model['area'])
    if set(d)=={(0,3),(1,2),(4,)}:
        ratio=-d[1,2]/d[0,3]
        h=-d[4,]/d[0,3]
        x,y=xy.T
        u,v=x[:-1]*y[1:],y[:-1]*x[1:]
        row.update(h=h,coef_gap=abs(ratio-1),area_rel=rms((u-v)/h-1),
                   fitted_rel=rms((u-ratio*v)/h-1))
        row['area_ok']=max(row['coef_gap'],row['area_rel'],row['fitted_rel'])<cfg['area_tol']
    return row

if __name__=='__main__':
    E,M=read('D1_Earth'),read('D1_Mars')
    assert np.array_equal(E[:,0],M[:,0])
    rows=[score(j) for j in jobs()]
    write('summary.csv',rows)
    groups=[]
    for label in ['A','B','matched','single']+[f'D_{s}' for s in cfg['sigmas']]:
        r=[v for v in rows if v['job']==label or v['job'].startswith(label+'_')]
        agg=dict(group=label,n=len(r))
        for key in ['mars_days','mars_arcmin','observed_mars_arcmin','sun_arcmin','early','late','earth_rmse_au','mars_rmse_au']:
            if key in r[0]:
                agg[key]=np.median([a[key] for a in r])
        for key in ['angle_ok','shape_ok','area_ok']:
            agg[key]=sum(int(a[key]) for a in r)
        agg['joint']=sum(int(a['angle_ok'] and a['shape_ok'] and a['area_ok']) for a in r)
        groups.append(agg)
    write('groups.csv',groups)
