"""Compare unchanged and edited readings on the same set of dates."""
from curate import curated,write
from transcribe import root,date,np
import check_sky as sky
from jplephem.spk import SPK

def jd(d,h,offset):
    return date.fromisoformat(d).toordinal()+1721424.5+offset+(h-12.7/15)/24

def summarize(obs,key):
    a=np.array(obs)
    return dict(group=key,n=len(obs),bias_median=np.median(a),abs_median=np.median(abs(a)),
                abs_p90=np.percentile(abs(a),90),within_2=int(sum(abs(a)<=2)),over_8=int(sum(abs(a)>8)))

rows=[r for r in curated() if r['diagnostic']]
stats=[]
with SPK.open(str(root/'data/ephemeris/de440.bsp')) as sky.k:
    for version,day,angle in [('before','original_date','original_dec'),('after','date_label','dec_candidate')]:
        times=np.array([jd(r[day],r['clock_candidate'],10) for r in rows])
        pred=sky.positions(times)[1]
        error=(np.array([r[angle] for r in rows])-pred)*60
        for r,v in zip(rows,error):
            r[version]=v
        stats.append(summarize(error,version+'_rows'))
    # Alternative calendar hypotheses are compared, never selected by residual.
    late=[r for r in curated() if 926<=r['row']<=929]
    for label,offset in [('old_style',10),('new_style',0)]:
        t=np.array([jd(r['date_label'],h,offset) for r,h in zip(late,[22,21.5,21+1/3,21.25])])
        for r,v in zip(late,sky.positions(t)[1]):
            r[label+'_arcmin']=(r['dec_candidate']-v)*60
    write('calendar_sensitivity',late,sky.dest)

groups=[]
for day in sorted({r['date_label'] for r in rows}):
    g=[r for r in rows if r['date_label']==day]
    groups.append(dict(date=day,n=len(g),before=np.median([r['before'] for r in g]),
       after=np.median([r['after'] for r in g]),spread_arcmin=np.ptp([r['after'] for r in g])))
for v in ['before','after']:
    stats.append(summarize([r[v] for r in groups],v+'_dates'))
write('comparison',rows,sky.dest)
write('comparison_dates',groups,sky.dest)
write('precision',stats,sky.dest)
print(stats)
