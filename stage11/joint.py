"""Historical angular observations, common Earth orbit, fixed historical periods."""
import os
for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[key]='1'
from pathlib import Path
import json,sys
import numpy as np
import pandas as pd
from scipy.optimize import least_squares
root=Path(__file__).resolve().parents[1]
sys.path.extend(str(root/k) for k in ['stage5','stage34','stage7'])
from reconstruct import basis,ray,unit
from compact import symbolic,geometry,reduce_terms
out=root/'results/stage11'
out.mkdir(parents=True,exist_ok=True)
data=root/'data'
period=pd.read_csv(data/'historical_knowledge/pre1600_planet_periods.csv').set_index('body').derived_sidereal_period_days
stars={'Regulus':(146+33/60+45/3600,13+57/60+40/3600),'Spica':(195+52/60+50/3600,-8-57.5/60),'Aldebaran':(63+13/60,15+38/60)}
c,s=np.cos(np.radians(23.5)),np.sin(np.radians(23.5))
rot=np.array([[1,0,0],[0,c,s],[0,-s,c]])
def load():
    d=pd.read_csv(data/'D4_v2/weighted_observations.csv')
    d=d[(d.available==1)&(d.quality_level!='E')].copy()
    cut=sorted(d.date_label.unique())[170]
    d['field']=d.quantity.map({'mars_ra':'ra','mars_dec':'dec','sun_lon':'lon'}).fillna(d.star_name)
    d['body']=np.where(d.field=='lon','Sun','Mars')
    d['observer']='D4'
    d['kind']=d.source_type
    d['date']=d.date_label
    d['day']=(d.time_min+d.time_max)/2
    a=pd.read_csv(root/'stage11/readings.csv')
    # The ten rows follow the two consecutive tables in XIII, translation p.367.
    records=[]
    for j,(day,ra,dec) in enumerate(zip([6,7,9,13,14,15,16,20,21,24],
            [115,111.5,104,86,81.5,76,71,53.5,49.5,38],[4.5,5.5,9.5,17.5,19.5,21.5,23,27.5,29,35.5])):
        for k,v in [('ra',180+ra/60),('dec',2+dec/60)]:
            records.append(dict(date=f'1598-03-{day:02}',field=k,body='Saturn',observer='T',
                volume=13,line=24460,kind='reduction',table_row=j+1,value=v))
    def decimal(x):
        return np.sign(float(x.split(':')[0]))*sum(abs(float(v))/60**j for j,v in enumerate(x.split(':')))
    a['value']=a.dms.map(decimal)
    a=pd.concat([a,pd.DataFrame(records)],ignore_index=True)
    for v,g in a.groupby('volume'):
        # Public edition uses cached page numbers instead of the full reference works.
        pages=pd.read_csv(root/'stage11/page_lookup.csv').drop_duplicates(['volume','line'])
        lookup=pages[pages.volume==v].set_index('line').translation_page
        a.loc[g.index,'translation_page']=g.line.map(lookup)
    a['day']=(pd.to_datetime(a.date)-pd.Timestamp('1582-01-01')).dt.days+.5
    a['weight']=1.
    a['observation_id']=['new_'+str(i) for i in a.index]
    a['use']=np.where(a.date.isin(d[d.date>=cut].date),'same_day_excluded',np.where(a.date<cut,'early','later'))
    # Never use any other body from the original held dates.
    return d[d.date<cut],d[d.date>=cut],a,cut

def fit(train,test,h,label):
    # Normalize each date/quantity for repeated pointings. All residuals are degrees.
    d=pd.concat([train,test],ignore_index=True)
    n=len(train)
    t=d.day.to_numpy()
    y=d.value.to_numpy()
    fields=d.field.to_numpy()
    bodies=d.body.to_numpy()
    names=['Earth','Mars']+sorted(set(train.body)-{'Mars','Sun'})
    B={k:basis(t,period[k],h if k=='Mars' else 2 if k=='Earth' else 1) for k in names}
    use=np.arange(len(d))<n
    solar=(bodies=='Sun')&use
    old=d.observer.to_numpy()=='M'
    # Rotate historical ecliptic longitudes into the comparison frame.
    if old.any():
        y=y.copy()
        y[old & (fields=='lon')]+=-t[old & (fields=='lon')]/365.25/66
    sun=np.radians(y[solar])
    earth=np.linalg.lstsq(B['Earth'][solar],-np.c_[np.cos(sun),np.sin(sun)],rcond=None)[0]
    pos=B['Earth']@earth@rot[:2]
    initial=[earth.ravel()]
    shapes=[earth.shape]
    # Fit a free harmonic path to RA sight lines for initialization only.
    for k in names[1:]:
        ii=(bodies==k)&(fields=='ra')&use
        r=np.radians(y[ii])
        N=np.c_[-np.sin(r),np.cos(r),np.zeros(len(r))]@rot.T
        b=B[k][ii,1:3] if B[k].shape[1]==3 else basis(t[ii],period[k],1)[:,1:]
        A=(b[:,:,None]*N[:,None,:2]).reshape(-1,4)
        rhs=np.sum(pos[ii]*(N@rot),axis=1)
        z=np.linalg.lstsq(np.vstack([A,.03*np.eye(4)]),np.r_[rhs,np.zeros(4)],rcond=None)[0].reshape(2,2)
        # A prograde circular seed leaves both Cartesian components free in the fit.
        u=(z[0,0]+z[1,1])/2
        v=(z[0,1]-z[1,0])/2
        arr=np.zeros((B[k].shape[1],3))
        arr[1,:2]=[u,v]
        arr[(len(arr)+1)//2,:2]=[-v,u]
        initial.append(arr.ravel())
        shapes.append(arr.shape)
    split=np.cumsum(list(map(len,initial)))[:-1]
    groups=[(k,f,np.array(ix)) for (k,f),ix in d.groupby(['body','field']).groups.items()]
    norm=d.groupby(['date','body','field']).value.transform('size').to_numpy()
    w=np.sqrt(d.weight.to_numpy()/norm)/np.where(fields=='lon',.03,.15)
    refs={k:ray(np.array([v]))[0] for k,v in stars.items()}
    def unpack(p):
        return [z.reshape(sh) for z,sh in zip(np.split(p,split),shapes)]
    def residual(p,details=False):
        coeff=unpack(p[:-2] if old.any() else p)
        xyz={k:B[k]@a@rot[:a.shape[1]] for k,a in zip(names,coeff)}
        if old.any():
            # A common epoch phase drift per orbit, measured in days.
            for k,a,shift in zip(names[:2],coeff[:2],p[-2:]):
                xyz[k][old]=basis(t[old]+shift,period[k],(len(a)-1)//2)@a@rot[:a.shape[1]]
        E=xyz.pop('Earth')
        rays={k:unit(v-E) for k,v in xyz.items()}
        rays['Sun']=unit(-E)
        err=np.empty(len(y))
        for k,f,i in groups:
            m=rays[k][i]
            if f=='lon' or f=='ra':
                if f=='lon':m=m@rot.T
                pred=np.degrees(np.arctan2(m[:,1],m[:,0]))
            elif f=='lat':
                pred=np.degrees(np.arcsin(np.clip((m@rot.T)[:,2],-1,1)))
            elif f in ('dec','absdec','alt'):
                pred=np.degrees(np.arcsin(np.clip(m[:,2],-1,1)))
                if f=='absdec':pred=abs(pred)
                if f=='alt':pred+=36+22/60
            else:
                target=refs[f] if f in refs else rays[f][i]
                pred=np.degrees(np.arccos(np.clip(np.sum(m*target,axis=1),-1,1)))
            err[i]=(pred-y[i]+180)%360-180
        if details:return err
        # Fix the arbitrary distance scale and regularize higher-frequency terms.
        penalties=[(np.linalg.norm(E[solar],axis=1).mean()-1)*1000]
        if old.any():penalties.extend(p[-2:]/5)
        for a in coeff:
            order=(len(a)-1)//2
            penalties.extend((a*np.r_[1,np.arange(1,order+1)**2,np.arange(1,order+1)**2][:,None]).ravel())
        return np.r_[err[:n]*w[:n],penalties]
    x=np.concatenate(initial)
    if old.any():x=np.r_[x,0.,0.]
    for scale in [30,1]:
        opt=least_squares(residual,x,loss='soft_l1',f_scale=scale,max_nfev=450,
                          x_scale='jac',ftol=1e-6)
        x=opt.x
    tag=f'{label}_{h}'
    r=residual(x,True)
    d['error_deg']=r
    d['held']=~use
    d[['observation_id','date','body','field','observer','held','error_deg']].to_csv(out/f'{tag}.csv',index=False)
    coeff=unpack(x[:-2] if old.any() else x)
    e=np.zeros((2*h+1,3))
    e[[0,1,2,h+1,h+2]]=coeff[0]@rot[:2]
    model=dict(epoch=0,h=h,periods=[period.Earth,period.Mars],earth=e.tolist(),mars=(coeff[1]@rot).tolist())
    symbolic(model,dict(degree=3,batch=512,penalty=1e-6),np.sort(t[use & ~old]))
    # Check the recovered path at uniform daily steps, avoiding long-gap chord bias.
    xy=basis(np.arange(688),period.Mars,h)@model['mars']@model['axes']
    area=np.linalg.det(np.stack([xy[:-1],xy[1:]],axis=1))
    geo=geometry(reduce_terms(model['shape']),xy)
    terms=reduce_terms(model['area'])
    row=dict(group=label,h=h,train=len(train),test=len(test),success=opt.success,
        focus=geo.get('focus_au'),ecc=geo.get('e'),area_cv=np.std(area)/abs(area.mean()),
        area_terms=set(terms)=={(0,3),(1,2),(4,)})
    row.update(nfev=opt.nfev,train_days=train.date.nunique(),fabricius=int((train.observer=='F').sum()))
    if old.any():row.update(earth_shift=x[-2],mars_shift=x[-1])
    (out/f'{tag}.json').write_text(json.dumps(dict(mars=model,coefficients={k:a.tolist() for k,a in zip(names,coeff)},epoch_shift=x[-2:].tolist() if old.any() else [])))
    if not len(test):return row
    for f in ['ra','dec','stars']:
        m=~use & (np.isin(fields,list(stars)) if f=='stars' else fields==f)
        row[f]=np.sqrt(np.mean(r[m]**2))
        row[f+'_median']=np.median(abs(r[m]))
    row['night_rms']=np.sqrt(d[~use].groupby('date').error_deg.apply(lambda a:np.mean(a**2)).mean())
    return row

def task(job):
    # Keep all Fabricius observations in both the main comparison and the final fit.
    label,h=job
    train,test,a,cut=load()
    if label=='full':
        return fit(pd.concat([train,test,a]),test.iloc[:0],h,label)
    a=a[a.use!='same_day_excluded']
    extra={'base':a.iloc[:0],'early':a[a.date<cut],'tycho':a[a.observer=='T'],'joint':a}[label]
    assert not set(test.date)&set(extra.date)
    return fit(pd.concat([train,extra]),test,h,label)

if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    load()[2].to_csv(out/'supplement.csv',index=False,encoding='utf-8-sig')
    jobs=[(k,h) for h in (2,3,4) for k in ('joint','full','base','early','tycho')]
    with ProcessPoolExecutor(5) as pool:
        rows=list(pool.map(task,jobs))
    pd.DataFrame(rows).to_csv(out/'summary.csv',index=False)
    print([(r['group'],r['h'],r['success']) for r in rows])
