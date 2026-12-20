"""Compare historical mean recurrence times with ancient opposition intervals."""
from joint import period,out,pd
# Toomer X.7 and XI.1,5. Egyptian years have 365 days.
rows=[]
for body,chapter,line,intervals in [
    ('Mars','X.7',31234,[(4,69,20),(4,96,1)]),
    ('Jupiter','XI.1',32396,[(3,106,23),(1,37,7)]),
    ('Saturn','XI.5',33360,[(6,70,22),(3,35,20)])]:
    syn=1/(1/period.Earth-1/period[body])
    for i,(yr,day,hour) in enumerate(intervals,1):
        dt=365*yr+day+hour/24
        # Infer integer cycle count from the existing prior only.
        cycles=round(dt/syn)
        rows.append(dict(body=body,chapter=chapter,ocr_start=line,pair=f'{i}-{i+1}',
                         egyptian_years=yr,days=day,hours=hour,elapsed=dt,
                         cycles_assumed=cycles,mean_model_days=cycles*syn,
                         difference_days=dt-cycles*syn))
pd.DataFrame(rows).to_csv(out/'ancient_intervals.csv',index=False)
