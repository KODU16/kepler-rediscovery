"""Score saved paths with identical geometry and angular conventions. No orbit refit."""
from targeted import *
from compact import fit
def check(folder):
    # Read the UTF-8 note alongside the archived coefficients.
    result=json.loads((folder/'fit.json').read_text(encoding='utf-8'))
    earth,mars=[np.asarray(result['coeff'][k]) for k in ('Earth','Mars')]
    if 'periods' in result:pe,pm=[result['periods'][k] for k in ('Earth','Mars')]
    else:pe,pm=pd.read_csv(folder/'periods.csv').set_index('body').fit_days[['Earth','Mars']]
    def M(t):return basis(t,pm,(len(mars)-1)//2)@mars
    opp=csv('oppositions')
    t=opp.date_label.map(day).to_numpy()+.5+opp.equal_time_as_printed.map(sex).to_numpy()/24
    E=basis(t,pe,2)@earth
    signs='Aries Taurus Gemini Cancer Leo Virgo Libra Scorpio Sagittarius Capricorn Aquarius Pisces'.split()
    ref=ray(np.c_[opp.sign.map(signs.index)*30+opp.observed_ecliptic_within_sign.map(sex),opp.observed_latitude.map(sex)])
    err=angular(unit(M(t)-np.c_[E,np.zeros(len(t))]),ref)*60
    # Compare general quadratic geometry on the same uniform phase grid.
    r=M(np.arange(4096)*pm/4096)
    axes=np.linalg.svd(r,full_matrices=False)[2][:2].T
    xy=r@axes
    x,y=xy.T
    mat=np.c_[x*x,x*y,y*y,x,y,np.ones(len(x))]
    c=np.linalg.svd(mat,full_matrices=False)[2][-1]
    geo=geometry(dict(zip([(0,0),(0,1),(1,1),(0,),(1,),()],c)),xy)
    area=np.linalg.det(np.stack([xy,np.roll(xy,-1,axis=0)],axis=1))/2
    cum=area.reshape(64,64).sum(1)
    phase=np.fft.rfft(area/area.mean()-1)
    # Independent representation of the same path, not new measurements.
    return dict(group=folder.name,period=pm,**geo,cv=np.std(area)/abs(area.mean()),
        sector_cv=np.std(cum)/abs(cum.mean()),opp_median9=np.median(err[:9]),opp_rms9=np.sqrt(np.mean(err[:9]**2)),
        opp_under8=int(sum(err[:9]<8)),frequency1=2*abs(phase[1])/4096,frequency2=2*abs(phase[2])/4096),err
if __name__=='__main__':
    rows=[]
    opp=csv('oppositions')
    for folder in [w.out,out]:
        row,errors=check(folder)
        rows.append(row)
        opp[folder.name+'_arcmin']=errors
    save(opp,'oppositions_matched')
    frame=pd.DataFrame(rows).rename(columns={'focus_au':'focus_scaled','radial_rmse_au':'radial_scaled'})
    save(frame,'matched')
    print(frame.to_string(index=False))
    print(opp[['date_label','world_arcmin','stage14_arcmin']].round(2))
