"""Historical inputs only. No saved residuals, diagnostic weights or initial models."""
import csv
from pathlib import Path
from collections import defaultdict
root=Path(__file__).resolve().parents[1]
out=root/'strict/output'
out.mkdir(exist_ok=True)
def read(path):
    with (root/path).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def write(name,rows):
    with (out/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
def day(stamp):
    # Julian four-year cycle.
    y,m,d=map(int,stamp.split('-'))
    months=[31,28+int(y%4==0),31,30,31,30,31,31,30,31,30,31]
    return (y-1582)*365+(y-1)//4-1581//4+sum(months[:m-1])+d-1
def sex(s):
    return (-1 if s.startswith('-') else 1)*sum(abs(float(v))/60**i for i,v in enumerate(s.split(':')))
def collect():
    rows=[]
    def add(d,h,b,f,v,src):
        rows.append(dict(date=d,day=day(d)+h/24,body=b,field=f,value=v,source=src))
    for r in read('data/D4_v2/sun_longitude.csv'):
        add(r['date_label'],12,'Earth','sun',float(r['longitude_deg']),'V.'+r['print_page'])
    for r in read('results/targeted/solar.csv'):
        add(r['date_label'],12,'Earth','absdec',(sex(r['abs_dec_dms_1'])+sex(r['abs_dec_dms_2']))/2,'XII.'+r['print_page'])
    for r in read('stage11/projection.csv'):
        if r['classification']!='unreliable_check':
            add(r['date'],12,'Earth','width',float(r['width'])-10,'XII:L'+r['line'])
    for r in read('stage11/radial.csv'):
        if r['kind']=='Padua_check':continue
        for j in '12':
            f=r['field'+j]
            if f:add(r['date'],sex(r['hour']),r['body'],f,sex(r['dms'+j]),r['volume']+':L'+r['line'])
    def occupied():return {(r['date'],r['body']) for r in rows}
    seen=occupied()
    for r in read('stage11/readings.csv'):
        if (r['date'],r['body']) not in seen:
            add(r['date'],12,r['body'],r['field'],sex(r['dms']),r['volume']+':L'+r['line'])
    for r in read('results/targeted/mars_arcs.csv'):
        if r['remark']=='input_to_second_reduction' or (r['group']=='D23' and r['quantity']=='ra'):continue
        h=sex(r['clock_as_printed'])+(0 if r['group']=='B28' else 12)
        add(r['date_label'],h,'Mars',r['target'] if r['quantity']=='separation' else r['quantity'],sex(r['dms']),'XII.'+r['print_page'])
    seen=occupied()
    for r in read('data/D4_v2/mars_equatorial.csv'):
        d=r['date_label']
        if (d,'Mars') in seen or d.startswith('1600') or r['source_review'] in ('printed_RA_vs_longitude','conflicting_declination'):continue
        clock=r['clock']
        h=sex(clock.split()[0]) if clock else 12
        if clock and 'AM' not in clock and not d.startswith(('1587-01','1593-06','1593-07','1593-08-11','1593-08-18','1593-08-21')):h+=12
        for f in ['ra','dec']:add(d,h,'Mars',f,float(r[f+'_deg']),r['volume']+'.'+r['print_page'])
    seen=occupied()
    for r in read('data/D4_v2/star_separations.csv'):
        d=r['date_label']
        if (d,'Mars') not in seen and not d.startswith('1600'):
            add(d,12,'Mars',r['star'],float(r['degrees']),r['volume']+'.'+r['print_page'])
    # Use original values for nights without reductions; no ephemeris-based selection.
    singles=defaultdict(list)
    for r in read('data/historical_clean/D4_records.csv'):
        d=r['julian_numeric']
        if d.startswith('1600') or not r['mars_dec_deg'] or (d,'Mars') in seen:continue
        if r['julian_text'] and r['julian_text']!=d:continue
        singles[d].append(r)
    for d,g in singles.items():
        add(d,12,'Mars','dec',sum(float(r['mars_dec_deg']) for r in g)/len(g),'xls:'+','.join(r['row'] for r in g))
    return rows
