"""One joint reconstruction with historical rays and a separate formula search."""
import world as w
from world import np,pd,json,root,rot,basis,ray,unit,angular
from compact import fit,geometry,reduce_terms
from datetime import date
src=root/'results/targeted'
out=root/'results/stage14'
out.mkdir(exist_ok=True)
base=json.loads((w.out/'fit.json').read_text())
def day(d):
    return (date.fromisoformat(d)-date(1582,1,1)).days
def sex(s):
    return (-1 if s.startswith('-') else 1)*sum(abs(float(v))/60**i for i,v in enumerate(s.split(':')))
def csv(x):
    return pd.read_csv(src/(x+'.csv'))
def save(df,name):
    df.to_csv(out/(name+'.csv'),index=False,encoding='utf-8-sig')

def prepare():
    d=w.d.copy()
    a=csv('mars_arcs')
    sol=csv('solar')
    e=pd.read_csv(w.data/'D4_v2/mars_ecliptic.csv').iloc[:11]
    eq=pd.read_csv(w.data/'D4_v2/mars_equatorial.csv').set_index('date_label')
    # Meridian convention: evening hours count from noon. Use source clocks before midnight.
    obs=[]
    def add(dt,hr,field,value,ref,body='Mars',weight=1):
        obs.append(dict(date=dt,day=day(dt)+hr/24,field=field,value=value,body=body,
            weight=weight,observer='arc',observation_id='arc_'+str(len(obs)),ref=ref))
    for r in sol.itertuples():
        for s in (r.abs_dec_dms_1,r.abs_dec_dms_2):
            add(r.date_label,12,'absdec',sex(s),'XII.'+str(r.print_page),'Sun')
    for r in e.itertuples():
        for f,v in [('lon',r.longitude_deg),('lat',r.latitude_deg)]:
            add(r.source_label,12+sex(r.source_clock),f,v,'XII.291')
    for r in a.itertuples():
        if r.remark=='input_to_second_reduction' or (r.group=='D23' and r.quantity=='ra'):continue
        f=r.target if r.quantity=='separation' else r.quantity
        hr=sex(r.clock_as_printed)+(0 if r.group=='B28' else 12)
        add(r.date_label,hr,f,sex(r.dms),'XII.'+str(r.print_page),weight=.25 if r.group=='B28' else 1)
    # Additional paired pointings from the same printed sections, northern declinations.
    for dt,hr,sep,dec,pg in [
        ('1593-12-07',20.525,None,1+8/60,296),('1593-12-08',18.497,None,1+22.25/60,296),
        ('1595-10-25',20+1/60,20+16/60,17+30.5/60,448),
        ('1595-11-07',20+25.25/60,15+59.333333/60,16+51.5/60,455),
        ('1595-11-21',21+38.83333/60,None,16+20/60,456),
        ('1595-12-04',20+24.16667/60,None,16+21.5/60,456),
        ('1595-12-05',20+4.25/60,None,16+23/60,456),
        ('1595-10-27',24+20/60,None,17+24/60,453),
        ('1595-10-28',23+5/60,None,17+20.5/60,453),
        ('1595-10-30',20+20/60,None,17+16/60,453)]:
        if sep:add(dt,hr,'Hamal',sep,'XII.'+str(pg))
        add(dt,hr,'dec',dec,'XII.'+str(pg))
    # Treat same-night reductions as a single evidence group, not extra pointings.
    replaced=set(a.date_label)|set(e.source_label)|{'1595-10-25','1595-11-07'}
    replaced.update(str(date.fromordinal(date.fromisoformat(r.source_label).toordinal()+1))
                    for r in e.itertuples() if sex(r.source_clock)>=12)
    mars=(d.body=='Mars')&(d.observer=='D4')
    for dt,r in eq.iterrows():
        if dt in replaced or r.source_review==r.source_review or not (mars & (d.date==dt)).any():continue
        clock=str(r.clock)
        hr=sex(clock.split()[0]) if clock!='nan' else 12
        if 'AM' not in clock and not (dt.startswith(('1593-06','1587-01')) or hr>=15):hr+=12
        for f,v in [('ra',r.ra_deg),('dec',r.dec_deg)]:
            add(dt,hr,f,v,str(r.volume)+'.'+str(r.print_page),weight=.25 if dt=='1594-11-29' else 1)
        replaced.add(dt)
    reject=mars & (d.date.isin(replaced)|d.date.str.startswith('1600')|d.observation_id.isin(
        ['eq_1589-09-15_mars_ra','eq_1593-06-14_mars_ra','mars_0874','mars_0875']))
    save(d[reject],'replaced_or_flagged')
    d=pd.concat([d[~reject],pd.DataFrame(obs)],ignore_index=True)
    w.refs.update(Hamal=ray(np.array([[26+8/60+50/3600,21.525]]))[0],
                  Pegasus_wing_1=ray(np.array([[341+9.5/60,13+4/60]]))[0])
    return d

def paired(d):
    # Derive RA from a measured stellar distance and declination via spherical geometry.
    def sight(dt):
        z=d[(d.date==dt)&(d.body=='Mars')]
        f=z.groupby('field').first()
        if 'lon' in f.index:
            v=ray(np.array([[f.value.lon,f.value.lat]]))[0]
            return f.day.lon,v,'ecliptic'
        dec=f.value.dec if 'dec' in f.index else -f.value.absdec
        if 'ra' in f.index:ra=f.value.ra;hr=f.day.ra;kind='equatorial'
        else:
            star='Spica' if 'Spica' in f.index else 'Hamal'
            a,b=w.lon(w.refs[star]),w.lat(w.refs[star])
            u,v,sep=np.radians([dec,b,f.value[star]])
            da=np.degrees(np.arccos((np.cos(sep)-np.sin(u)*np.sin(v))/(np.cos(u)*np.cos(v))))
            ra=a+(-1 if dt.startswith('1593-12') else 1)*da
            hr=f.day[star];kind=star
        return hr,ray(np.array([[ra,dec]]))[0]@rot.T,kind
    pairs=csv('pairs')
    valid=pairs.date1!='1589-04-20'
    save(pairs[~valid].assign(reason='E: hour_conflict'),'excluded_pair')
    sigma=np.radians(np.array([.18,.10,.18,.09,.09,.12,.12,.06,.10,.10])[valid])
    pairs=pairs[valid].copy()
    rows=[]
    for r in pairs.itertuples():
        for dt in (r.date1,r.date2):
            # The July/August table counts hours from noon on the preceding date.
            alias={'1593-08-11':'1593-08-10','1593-08-18':'1593-08-17'}.get(dt,dt)
            hr,v,kind=sight(alias)
            rows.append([alias,hr,kind,*v])
    tab=pd.DataFrame(rows,columns=['date','day','source','x','y','z'])
    save(tab,'rays')
    U=tab[['x','y','z']].to_numpy().reshape(-1,2,3)
    A=np.stack([U[:,0],-U[:,1]],axis=2)
    inv=np.linalg.pinv(A)
    angle=angular(U[:,0],U[:,1])
    # Replace both raw ray losses with the triangulated distances and ray mismatch.
    # Propagate angular conditioning so near-parallel pairs carry less distance weight.
    def loss(E,M,report=False):
        E=E[-len(tab):].reshape(-1,2,3)
        M=M[-len(tab):].reshape(-1,2,3)
        delta=M[:,1]-M[:,0]
        rhs=E[:,1]-E[:,0]-delta
        rho=np.einsum('ijk,ik->ij',inv,rhs)
        pts=E+rho[:,:,None]*U
        mid=(pts[:,0]+pts[:,1]-delta)/2
        gap=pts[:,1]-pts[:,0]-delta
        if report:
            pairs['intersection_deg']=angle
            pairs['delta_days']=np.diff(tab.day.to_numpy().reshape(-1,2),axis=1).ravel()-pairs.cycles*per_fit[1]
            pairs['range1']=rho[:,0];pairs['range2']=rho[:,1]
            pairs['miss']=np.linalg.norm(gap,axis=1)
            pairs['radius']=np.linalg.norm(mid,axis=1)
            pairs['fitted_radius']=np.linalg.norm(M[:,0],axis=1)
            pairs['phase_shift']=np.linalg.norm(delta,axis=1)
            save(pairs,'triangles')
        # Project errors back onto the two tangent planes; no extra copies of the rays.
        D=M-pts
        transverse=D-U*(D*U).sum(2,keepdims=True)
        scale=np.linalg.norm(M-E,axis=2)
        return np.r_[(transverse/scale[:,:,None]/sigma[:,None,None]).ravel(),np.minimum(rho,0).ravel()]
    return tab,loss

def search(C,P):
    # Search in a general in-plane basis with no major-axis constraint.
    u=np.arange(4096)*P/4096
    B=basis(u,P,4)@C
    axes=np.linalg.svd(B,full_matrices=False)[2][:2].T
    if np.linalg.det(np.vstack([B[:2]@axes]))<0:axes[:,1]*=-1
    xy=B@axes
    rng=np.random.default_rng(1601)
    cfg=dict(degree=3,batch=512,penalty=1e-6)
    shape=fit(xy,dict(cfg,max_terms=6),rng,None)
    samples=np.vstack([np.c_[xy,np.roll(xy,-k,axis=0),np.full(len(xy),k*P/4096)] for k in [6,12,18]])
    area=fit(samples,dict(cfg,max_terms=3),rng,None)
    # Evaluate the full revolution in equal time bins by summing short triangles.
    increments=np.linalg.det(np.stack([xy,np.roll(xy,-1,axis=0)],axis=1))/2
    cv=lambda x:float(np.std(x)/abs(np.mean(x)))
    d=reduce_terms(shape['winner'])
    geo=geometry(d,xy)
    signed=reduce_terms(area['winner'])
    outdata=dict(shape=str(d),area=str(signed),geometry=geo,axes=axes.tolist(),
        shape_candidates=shape['count'],area_candidates=area['count'],
        area_cv=cv(increments),sector_cv=cv(increments.reshape(64,64).sum(1)))
    if set(signed)=={(0,3),(1,2),(4,)}:
        outdata['coef_gap']=abs(-signed[1,2]/signed[0,3]-1)
    return outdata

def reconstruct_once(d,auxiliary=None):
    # Allow a separate observation channel without changing the archived experiment.
    global per_fit
    tab,w.pair_loss=paired(d)
    if auxiliary is not None:
        w.pair_loss=auxiliary(w.pair_loss)
    w.groups=[(k,f,np.array(i)) for (k,f),i in d.groupby(['body','field']).groups.items()]
    w.times=np.r_[d.day,w.times[w.n:],tab.day]
    shift=len(d)-w.n
    for key in ['eidx','oidx','midx','xidx','bidx']:setattr(w,key,getattr(w,key)+shift)
    w.n=len(d);w.y=d.value.to_numpy();w.solar=(d.body=='Sun').to_numpy()
    w.fixed=np.tile(w.fixed[0],(len(w.times),1))
    norm=d.groupby(['date','body','field']).value.transform('size')
    sigma=np.where(d.body=='Sun',.04,np.where(d.observer=='arc',.065,.15))
    w.w=(np.sqrt(d.weight/norm)/sigma).to_numpy().copy()
    # Paired rows used once. Retain independently timed second readings.
    mask=(d.body=='Mars')&d.date.isin(tab.date)&~d.field.eq('Aldebaran')
    mask &= ~((d.date=='1595-10-28')&(d.day>day('1595-10-28')+1))
    w.w[mask]=0
    d['paired']=mask
    w.ini=[np.array(base['coeff'][k]) for k in w.names]
    c=np.zeros((9,3));c[[0,1,2,5,6]]=w.ini[1];w.ini[1]=c
    w.split=np.cumsum([a.size for a in w.ini])[:-1]
    w.design.cache_clear()
    x=np.r_[np.concatenate([a.ravel() for a in w.ini]),(pd.read_csv(w.out/'periods.csv').fit_days.to_numpy()-w.pri)/w.sd]
    assert np.isfinite(w.residual(x)).all()
    res=w.least_squares(w.residual,x,loss='soft_l1',x_scale='jac',max_nfev=300,ftol=1e-7)
    coeff,per_fit=w.unpack(res.x)
    E=basis(tab.day.to_numpy(),per_fit[0],2)@coeff[0]
    w.pair_loss(np.c_[E,np.zeros(len(E))],basis(tab.day.to_numpy(),per_fit[1],4)@coeff[1],True)
    d['error_deg']=w.residual(res.x,True)[0]
    save(d,'observations')
    result=search(coeff[1],per_fit[1])
    result.update(success=res.success,cost=res.cost,nfev=res.nfev,rows=len(d),paired_rows=int(mask.sum()))
    print(result)
    # Opposition reductions are external checks only. The historical day begins at noon.
    opp=csv('oppositions')
    t=opp.date_label.map(day).to_numpy()+.5+opp.equal_time_as_printed.map(sex).to_numpy()/24
    E=basis(t,per_fit[0],2)@coeff[0]
    r=unit(basis(t,per_fit[1],4)@coeff[1]-np.c_[E,np.zeros(len(t))])
    signs='Aries Taurus Gemini Cancer Leo Virgo Libra Scorpio Sagittarius Capricorn Aquarius Pisces'.split()
    ref=ray(np.c_[opp.sign.map(signs.index)*30+opp.observed_ecliptic_within_sign.map(sex),opp.observed_latitude.map(sex)])
    opp['separation_arcmin']=angular(r,ref)*60
    save(opp,'opposition_checks')
    (out/'fit.json').write_text(json.dumps(dict(stats=result,coeff={k:v.tolist() for k,v in zip(w.names,coeff)},periods=dict(zip(w.names,per_fit))),indent=2))

if __name__=='__main__':
    reconstruct_once(prepare())
