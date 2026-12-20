"""Historical fits use only D4 tables. No modern positions or empirical residuals."""
from trials import hist,cfg,np,out,write,date,json,reconstruct
from reconstruct import ray,basis,predict,unit,tangent,project
from compact import symbolic,angle,rms,geometry,reduce_terms
from scipy.signal import find_peaks

def days(labels):
    return np.array([(date.fromisoformat(d)-date(1582,1,1)).days for d in labels],float)

def spectrum(label,t,y):
    # Floating offset and one frequency. Select by training loss only.
    n=round(.8*len(t))
    periods=1/np.linspace(1/cfg['grid'][1],1/cfg['grid'][0],cfg['grid'][2])
    def model(p):
        B=basis(t,p,1)
        pred=B@np.linalg.lstsq(B[:n],y[:n],rcond=None)[0]
        return rms(pred[:n]-y[:n]),pred
    err=np.array([model(p)[0] for p in periods])
    peaks=sorted(find_peaks(-err)[0],key=lambda i:err[i])[:5]
    if np.argmin(err) not in peaks:
        peaks.insert(0,np.argmin(err))
    rows=[]
    for j,i in enumerate(peaks):
        p=periods[i]
        train,v=model(p)
        test=rms(v[n:]-y[n:]) if y.shape[1]==1 else rms(angle(v[n:],y[n:]))/60
        rows.append(dict(group=label,n_train=n,n_test=len(t)-n,rank=j+1,days=p,
            train_loss=train,holdout_deg=test,first_test_day=t[n]))
    return rows

def ecliptic(lon):
    a=np.radians(lon)
    e=np.radians(cfg['obliquity'])
    return np.c_[np.cos(a),np.sin(a)*np.cos(e),np.sin(a)*np.sin(e)]

def rd(X):
    x,y,z=unit(X).T
    return np.c_[np.degrees(np.arctan2(y,x))%360,np.degrees(np.arcsin(z))]

def historical_sun(t):
    # Fit periodic correction to uniform solar motion on the historical table alone.
    rows=hist('sun_longitude')
    x=days([r['date_label'] for r in rows])
    y=np.array([float(r['longitude_deg']) for r in rows])
    def features(a):
        return np.c_[a,basis(a,365.25,2)]
    trend=360*x/365.25
    y+=360*np.round((trend-y)/360)
    coef=np.linalg.lstsq(features(x),y,rcond=None)[0]
    return features(t)@coef

def condition(model,t,X):
    # Fixed-period linearized sightline constraints including a scale anchor.
    A,B=(basis(t-t[0],p,model['h']) for p in model['periods'])
    S,N=tangent(-ray(X[:,3:])),tangent(ray(X[:,1:3]))
    U,V,W=project(A,S),project(A,N),project(B,N)
    g=np.r_[(A.T@-ray(X[:,3:])).ravel()/len(t),np.zeros(W.shape[1])]
    Z=np.vstack([np.block([[U,np.zeros_like(U)],[V,-W]]),g])
    return np.linalg.cond(Z)

def study(label,labels,mars,lon):
    t=days(labels)
    n=round(.8*len(t))
    for h in [1,2,3,4]:
        for fixed in [None,687.]:
            # Same date labels, no hidden inference of local clock.
            X=np.c_[t,mars,rd(ecliptic(lon))]
            dof=4*n-(6*(2*h+1)-1+(1 if fixed else 2))
            name=f'{label}_{h}_{fixed or "free"}'
            row=dict(group=label,h=h,fixed=bool(fixed),n_train=n,n_test=len(t)-n,
                     first_test=labels[n],nominal_surplus=dof)
            try:
                model=reconstruct(X[:n],h,fixed)
                E,M=predict(model,t)
                err=angle(M-E,ray(mars))
                s=angle(-E,ray(X[:,3:]))
                row.update(pe=model['periods'][0],pm=model['periods'][1],condition=condition(model,t[:n],X[:n]),
                    train=rms(err[:n]),test=rms(err[n:]),test_sun=rms(s[n:]),max_error=max(err[n:]))
                symbolic(model,cfg,t[:n])
                geo=geometry(reduce_terms(model['shape']),M[n:]@model['axes'])
                row.update(ecc=geo.get('e'),focus=geo.get('focus_au'),
                    area_form=set(reduce_terms(model['area']))=={(0,3),(1,2),(4,)})
                for i,d in enumerate(labels):
                    residuals.append(dict(model=name,date=d,heldout=int(i>=n),mars_arcmin=err[i],sun_arcmin=s[i]))
                models[name]=model
            except (ValueError,RuntimeError,np.linalg.LinAlgError) as ex:
                row['failure']=str(ex)
            fits.append(row)

def stars():
    # Two intersections of the small circles from the January 10 observations.
    # Regulus from XI p180. Spica uses XI pp180,332, a different date for declination.
    S=ray(np.array([[146+33/60+45/3600,13+57/60+40/3600],[195+52/60+50/3600,-8-57.5/60]]))
    obs=[r for r in hist('star_separations') if r['date_label']=='1587-01-10']
    c=np.cos(np.radians([float(r['degrees']) for r in obs]))
    center=S.T@np.linalg.solve(S@S.T,c)
    axis=unit(np.cross(S[0],S[1])[None,:])[0]
    solutions=center+np.array([1,-1])[:,None]*axis*np.sqrt(1-center@center)
    ref=next(r for r in hist('mars_equatorial') if r['date_label']=='1587-01-10')
    target=ray(np.array([[float(ref['ra_deg']),float(ref['dec_deg'])]]))
    write('H3',[dict(ra_deg=x,dec_deg=y,arcmin_to_historical_reduction=z)
          for (x,y),z in zip(rd(solutions),angle(solutions,np.repeat(target,2,axis=0)))])

if __name__=='__main__':
    fits,residuals,models=[],[],{}
    d={}
    for r in hist('mars_records'):
        if r['diagnostic']=='1':
            d.setdefault(r['date_label'],[]).append(float(r['dec_candidate']))
    a=sorted(d)
    peaks=spectrum('H0',days(a),np.array([[np.median(d[k])] for k in a]))
    clean=[r for r in hist('mars_equatorial') if not r['source_review']]
    b=[r['date_label'] for r in clean]
    m=np.array([[float(r['ra_deg']),float(r['dec_deg'])] for r in clean])
    peaks.extend(spectrum('H1',days(b),ray(m)))
    write('periods',peaks)
    for group,accepted in [('direct',{'time_standard_unverified'}),('boundary',{'time_standard_unverified','day_boundary_review'})]:
        pairs=[r for r in hist('daily_prior_candidates') if r['review'] in accepted]
        study(group,[r['date_label'] for r in pairs],
            np.array([[float(r['mars_ra']),float(r['mars_dec'])] for r in pairs]),
            np.array([float(r['solar_table_lon']) for r in pairs]))
    study('extended',b,m,historical_sun(days(b)))
    write('H2',fits)
    write('historical_errors',residuals)
    (out/'historical_models.json').write_text(json.dumps(models))
    stars()
