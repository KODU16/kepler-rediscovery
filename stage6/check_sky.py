"""Independent diagnostics only. Never impute missing observations."""
from transcribe import root,collect,write,date,np
import erfa
from jplephem.spk import SPK
from collections import Counter

dest=root/'results/stage6'
dest.mkdir(parents=True,exist_ok=True)
def positions(jd):
    # Apparent geocentric comparison, approximate TT-UT offset for sensitivity only.
    tt=jd+120/86400
    emb,v=k[0,3].compute_and_differentiate(tt)
    offset,w=k[3,399].compute_and_differentiate(tt)
    earth=emb+offset
    c=299792.458*86400
    v=(v+w)/c
    light=np.zeros(len(jd))
    for _ in range(3):
        diff=k[0,4].compute(tt-light)-earth
        light=np.linalg.norm(diff,axis=0)/c
    u=diff/np.linalg.norm(diff,axis=0)
    u=u+v-u*np.sum(u*v,axis=0)
    x,y,z=np.einsum('nij,jn->in',erfa.pnm06a(2451545.,tt-2451545.),u)
    return np.degrees(np.arctan2(y,x))%360,np.degrees(np.arctan2(z,np.hypot(x,y)))

def evaluate(rows,key):
    # Evaluate two day labels independently. Never choose by best-fit residual.
    jd=np.array([date.fromisoformat(r[key]).toordinal()+10+1721424.5 for r in rows])
    h=np.array([r['local_h_candidate'] if r['local_h_candidate']!='' else 12 for r in rows])
    t=jd+(h-12.7/15)/24
    ra,dec=positions(t)
    low=positions(jd)[1]
    high=positions(jd+1)[1]
    return [(x,y,min(l,g),max(l,g)) for x,y,l,g in zip(ra,dec,low,high)]

if __name__=='__main__':
    rows=collect()
    with SPK.open(str(root/'data/ephemeris/de440.bsp')) as k:
        sky=evaluate(rows,'julian_numeric')
        other=evaluate(rows,'julian_text')
    checks=[]
    for r,(ra,dec,lo,hi),(_,alt,_,_) in zip(rows,sky,other):
        v=r['mars_dec_deg']
        checks.append(dict(row=r['row'],date=r['julian_numeric'],candidate_clock=r['local_h_candidate'],
            eligible=int(not r['flags']),dec_obs=v,dec_ref=dec,residual_arcmin=(v-dec)*60,
            residual_text_date_arcmin=(v-alt)*60,ref_start_end_min=lo,ref_start_end_max=hi,
            ra_ref_deg=ra if r['mars_ra_deg']!='' else '',flags=r['flags']))
    write('sky_audit',checks,dest)
    eligible=[r for r in checks if r['eligible']]
    groups=[]
    for day in sorted(set(r['date'] for r in eligible)):
        residual=[r['residual_arcmin'] for r in eligible if r['date']==day]
        groups.append(dict(date=day,n=len(residual),median_arcmin=np.median(residual),spread=np.ptp(residual)))
    write('date_residuals',groups,dest)
    for v in [[r['residual_arcmin'] for r in eligible],[r['median_arcmin'] for r in groups]]:
        print(len(v),np.median(v),np.percentile(np.abs(v),[50,75,90,95,100]),sum(abs(x)<=2 for x in v))
    print(Counter(f for r in rows for f in r['flags'].split('|') if f))
    print(sorted(groups,key=lambda x:-abs(x['median_arcmin']))[:6])
