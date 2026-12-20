"""Paired descriptive sensitivity analysis of saved opposition checks only."""
from pathlib import Path
import numpy as np
import pandas as pd
out=Path(__file__).resolve().parents[1]/'results/stage14'
x=pd.read_csv(out/'oppositions_matched.csv')
x['flag']=np.where(x.role=='calendar_review','calendar_review',
                   np.where(x.date_label=='1591-06-08','posthoc_outlier','retain'))
x.to_csv(out/'oppositions_flagged.csv',index=False,encoding='utf-8-sig')
rows=[]
def compare(tag,d):
    a,b=d.world_arcmin.to_numpy(),d.stage14_arcmin.to_numpy()
    row=dict(group=tag,n=len(d),improved=int((b<a).sum()))
    for k,v in [('before',a),('after',b)]:
        row.update({k+'_median':np.median(v),k+'_rms':np.sqrt(np.mean(v*v)),k+'_max':v.max(),
                    k+'_mean':v.mean(),k+'_lt8':int(sum(v<8))})
    rows.append(row)
valid=x[x.flag!='calendar_review']
compare('original',valid)
compare('exclude_1591',valid[valid.flag=='retain'])
# Remove each date in turn with both models fixed to quantify single-night influence.
for i,r in valid.iterrows():
    compare('omit_'+r.date_label,valid.drop(i))
summary=pd.DataFrame(rows)
summary.to_csv(out/'sensitivity.csv',index=False)
print(summary.round(3).to_string(index=False))
q1,q3=np.percentile(valid.stage14_arcmin,[25,75])
print(q1,q3,q3+1.5*(q3-q1))
