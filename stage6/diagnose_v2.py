"""Independent date sensitivity only. No corrected observations are written."""
from originals import work,root,csv,write
from datetime import date
import check_sky as sky
import numpy as np
from jplephem.spk import SPK
from pathlib import Path

with (root/'data/D4_v2/mars_equatorial.csv').open(encoding='utf-8-sig') as f:
    rows=list(csv.DictReader(f))
with SPK.open(str(root/'data/ephemeris/de440.bsp')) as sky.k:
    for offset,key in [(10,'julian'),(0,'gregorian')]:
        # Scan a wide time window around the labelled date without estimating a clock.
        grid=np.arange(-6,31)/24
        t=np.array([date.fromisoformat(r['date_label']).toordinal()+1721424.5+offset for r in rows])
        ra,dec=sky.positions((t[:,None]+grid).ravel())
        for r,x,y in zip(rows,ra.reshape(len(rows),-1),dec.reshape(len(rows),-1)):
            d=np.radians(y)
            delta=np.radians(float(r['dec_deg']))
            a=np.radians(x-float(r['ra_deg']))
            sep=np.degrees(2*np.arcsin(np.sqrt(np.sin((d-delta)/2)**2+
                np.cos(d)*np.cos(delta)*np.sin(a/2)**2)))*60
            r[key+'_min_arcmin']=float(sep.min())
            r[key+'_max_arcmin']=float(sep.max())
write('calendar_windows',rows,work)
print([(r['date_label'],round(r['julian_min_arcmin'],2),round(r['gregorian_min_arcmin'],2)) for r in rows
       if r['julian_min_arcmin']>15 or r['date_label'].startswith('1600')])
