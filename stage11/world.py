"""Single joint fit with interval reports, contemporary directions and historical rates."""
from joint import np,pd,root,data,load,period,rot,unit,ray,stars,symbolic,geometry,reduce_terms,basis,least_squares,json
from functools import lru_cache
from scipy.special import logsumexp
from datetime import date

out=root/'results/world'
out.mkdir(exist_ok=True)
def read(name):
    return pd.read_csv(data/'world'/f'{name}.csv')

def angular(u,v):
    return np.degrees(np.arccos(np.clip((u*v).sum(axis=-1),-1,1)))

def wrap(x):
    return (x+180)%360-180

def lon(u):
    return np.degrees(np.arctan2(u[...,1],u[...,0]))

def lat(u):
    return np.degrees(np.arcsin(np.clip(u[...,2],-1,1)))

def jan(y):
    return 365*(y-1)+(y-1)//4+1721424-2298884

# Keep 16th-century coordinate sources distinct from the older event data.
tr,te,supp,_=load()
d=pd.concat([tr,te,supp],ignore_index=True)
n=len(d)
t=d.day.to_numpy()
y=d.value.to_numpy()
groups=[(k,f,np.array(i)) for (k,f),i in d.groupby(['body','field']).groups.items()]
norm=d.groupby(['date','body','field']).value.transform('size').to_numpy()
w=np.sqrt(d.weight.to_numpy()/norm)/np.where(d.field=='lon',.03,.15)
solar=d.body.to_numpy()=='Sun'
refs={k:ray(np.array([v]))[0] for k,v in stars.items()}
# Historical ecliptic coordinates only, Ulugh Beg nos. 466,526,528.
ref_old=ray(np.array([[142+13/60,.15],[217+52/60,.75],[221+58/60,8+45/60]]))
ev=pd.concat([read('song').query('status=="active"'),read('east').query('status=="active"'),read('hakemite')],ignore_index=True)
op=read('oppositions')
ma=pd.read_csv(root/'stage11/maragha.csv')
mt=ma.jdn.to_numpy()-2298884+(ma.date=='1266-12-19').astype(float).to_numpy()+(ma.date=='1270-10-15').to_numpy()*2.5/24
mv=ma.dms.map(lambda v:float(v.split(':')[0])+float(v.split(':')[1])/60).to_numpy().copy()
ml=ma.field.to_numpy()=='lon'
# Approximate rotation into a common frame using a historical precession rate.
mv[ml]-=mt[ml]/365.25/66
ba=read('babylon')
# Conservative Babylonian year window, no modern ephemeris-based day recovery.
bt=np.array([jan(int(a))+np.arange(45,465,3) for a in ba.year])
vertical=ba.direction.isin(['above','below']).to_numpy()[:,None]
shift=ba.shift_deg.to_numpy()[:,None]
extra=np.array([-25567.75,5811.25,5811.25,5822.25,5822.25])
# Equinox and solstice roots will be evaluated in the same approximate epoch.
times=np.concatenate([t,ev.jdn.to_numpy()-2298884+.5,op.day.to_numpy(),mt,extra,bt.ravel()])
eidx,oidx,midx,xidx,bidx=np.split(np.arange(n,len(times)),np.cumsum([len(ev),len(op),len(ma),len(extra)]))
seed=json.loads((root/'results/stage11/maragha_full_2.json').read_text())['coefficients']
names=[k for k in seed if k in period.index]
ini=[np.asarray(seed[k]) for k in names]
# A poorly constrained Mercury seed is replaced by the linear prograde annual projection.
mer=names.index('Mercury')
ii=(d.body=='Mercury')&(d.field=='ra')
E=basis(t[ii],period.Earth,2)@ini[0]@rot[:2]
a=np.radians(y[ii])
g=np.c_[-np.sin(a),np.cos(a),np.zeros(len(a))]@rot.T
co,si=basis(t[ii],period.Mercury,1)[:,1:].T
p,q=np.linalg.lstsq(np.c_[co*g[:,0]+si*g[:,1],co*g[:,1]-si*g[:,0]],np.sum(E*(g@rot),axis=1),rcond=None)[0]
ini[mer]=np.array([[0.,0.,0.],[p,q,0.],[-q,p,0.]])
split=np.cumsum([a.size for a in ini])[:-1]
pri=period[names].to_numpy()
india=read('indian_periods').set_index('body').days[names].to_numpy()
sd=np.maximum(abs(pri-india),pri*.00003)
def indices(bodies):
    return np.array([names.index(k) if k!='Regulus' else len(names) for k in bodies])
ea,eb,oa,ba1,ba2=map(indices,[ev.body,ev.other,op.body,ba.body,ba.other])
is_lon=ev.kind.to_numpy()=='longitude'
fixed=ray(np.c_[np.full(len(times),142+13/60+(1582-1437)/66),np.full(len(times),.15)])
# Optional higher harmonics and paired sight lines for the targeted experiment.
pair_loss=None
solar_size_loss=None
@lru_cache(maxsize=40)
def design(j,P):
    return basis(times,P,(len(ini[j])-1)//2)

def unpack(x):
    return [z.reshape(a.shape) for z,a in zip(np.split(x[:-6],split),ini)],pri+x[-6:]*sd

def residual(x,report=False):
    coeff,per=unpack(x)
    pos=[design(j,P)@A for j,(A,P) in enumerate(zip(coeff,per))]
    earth=np.c_[pos[0],np.zeros(len(times))]
    rays=np.array([unit(-earth)]+[unit(z-earth) for z in pos[1:]]+[fixed])
    direct={k:R[:n]@rot for k,R in zip(names,rays)}
    direct['Sun']=direct['Earth']
    err=np.empty(n)
    for k,f,i in groups:
        m=direct[k][i]
        if f=='lon':pred=lon(m@rot.T)
        elif f=='lat':pred=lat(m@rot.T)
        elif f=='ra':pred=lon(m)
        elif f=='dec':pred=lat(m)
        elif f=='absdec':pred=abs(lat(m))
        elif f=='alt':pred=lat(m)+36+22/60
        else:pred=angular(m,refs[f] if f in refs else direct[f][i])
        err[i]=wrap(pred-y[i])
    # A conjunction constrains longitude, a close approach constrains sky separation.
    u,v=rays[ea,eidx],rays[eb,eidx]
    sep=np.where(is_lon,abs(wrap(lon(u)-lon(v))),angular(u,v))
    excess=np.maximum(sep-np.where(is_lon,2.,1.),0.)
    # Oppositions to mean Sun use the Earth's fundamental phase.
    A=coeff[0]
    phi=np.degrees(np.arctan2(A[1,1]-A[3,0],A[1,0]+A[3,1]))
    opp=wrap(lon(rays[oa,oidx])-phi-360*times[oidx]/per[0])
    m=rays[1,midx]
    old=wrap(np.where(ml,lon(m),lat(m))-mv)
    star=ray(np.c_[lon(ref_old)+(1582-1437)/66,lat(ref_old)])
    extra_err=angular(rays[[1,mer,mer,mer,mer],xidx],star[[1,2,1,2,1]])-np.array([.25,13+50/60,16+58/60,25.25,28+32/60])
    # Marginalize the unknown day, using signed components and a loose transverse tolerance.
    b=bidx.reshape(bt.shape)
    u,v=rays[ba1[:,None],b],rays[ba2[:,None],b]
    dl=wrap(lon(u)-lon(v))
    db=lat(u)-lat(v)
    sq=((np.where(vertical,db,dl)-shift)/1.5)**2+(np.where(vertical,dl,db)/5)**2
    bab=np.sqrt(np.maximum(0,2*(np.log(bt.shape[1])-logsumexp(-sq/2,axis=1))))
    # Al-Battani spring-to-summer arc. Approximate roots by fixed-point iteration.
    target=np.array([0.,90.])
    z=np.array([-249026.,-248933.])
    for _ in range(5):
        z+=wrap(target-lon(-basis(z,per[0],2)@A)-z/365.25/66)*per[0]/360
    season=z[1]-z[0]-93-14/24
    if report:return err,sep,opp,old,extra_err,bab,season
    penalties=[(np.linalg.norm(earth[:n][solar],axis=1).mean()-1)*1000]
    for arr in coeff:
        h=(len(arr)-1)//2
        penalties.extend((arr*np.r_[1,np.arange(1,h+1)**2,np.arange(1,h+1)**2][:,None]).ravel())
    paired=[] if pair_loss is None else pair_loss(earth,pos[1])
    if solar_size_loss is not None:
        paired=np.r_[paired,solar_size_loss(A,per[0])]
    return np.r_[err*w,paired,excess/4,opp/6,old/.5,extra_err/.75,bab*.25,season/2,penalties,x[-6:],(per-india)/sd]

if __name__=='__main__':
    x=np.r_[np.concatenate([a.ravel() for a in ini]),np.zeros(6)]
    assert np.isfinite(residual(x)).all()
    # One global least-squares call, no refitting by source.
    fit=least_squares(residual,x,loss='soft_l1',x_scale='jac',max_nfev=250,ftol=1e-6)
    coeff,per=unpack(fit.x)
    err,sep,opp,old,extra_err,bab,season=residual(fit.x,True)
    def export(df,field,v,file):
        df=df.copy()
        df[field]=v
        df.to_csv(out/(file+'.csv'),index=False,encoding='utf-8-sig')
    export(d[['date','observer','body','field','value','observation_id']],'error_deg',err,'modern_era')
    export(ev,'predicted_separation_deg',sep,'events')
    export(op,'opposition_error_deg',opp,'oppositions')
    export(ma,'error_deg',old,'maragha')
    export(ba,'window_loss_root',bab,'babylon')
    export(pd.DataFrame(dict(day=extra,body=['Mars']+['Mercury']*4,star=['LibS','LibN','LibS','LibN','LibS'])),'error_deg',extra_err,'libra')
    export(pd.DataFrame(dict(body=names,copernicus=pri,surya=india,scale=sd)),'fit_days',per,'periods')
    model=dict(epoch=0,h=2,periods=per[:2].tolist(),earth=(coeff[0]@rot[:2]).tolist(),mars=(coeff[1]@rot).tolist())
    symbolic(model,dict(degree=3,batch=512,penalty=1e-6),np.sort(t))
    xy=basis(np.arange(688),per[1],2)@model['mars']@model['axes']
    area=np.linalg.det(np.stack([xy[:-1],xy[1:]],axis=1))
    terms=reduce_terms(model['area'])
    geo=geometry(reduce_terms(model['shape']),xy)
    stats=dict(success=fit.success,nfev=fit.nfev,cost=fit.cost,stop=fit.message,season_delta_days=season,
        shape=str(reduce_terms(model['shape'])),area=str(terms),area_cv=np.std(area)/abs(area.mean()),
        focus_scaled=geo.get('focus_au'),ecc=geo.get('e'),mars_days=per[1],dates16=d.date.nunique(),
        contemporary=n,events=len(ev),oppositions=len(op),maragha=len(ma),babylon=len(ba),libra=len(extra))
    (out/'fit.json').write_text(json.dumps(dict(stats=stats,coeff={k:z.tolist() for k,z in zip(names,coeff)},mars=model),indent=2))
    print(stats)
