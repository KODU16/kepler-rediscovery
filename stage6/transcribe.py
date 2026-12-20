"""Extract the historical fields independently of any modern ephemeris."""
import csv,re,hashlib
from datetime import date,timedelta
from fractions import Fraction
from pathlib import Path
import xlrd
import numpy as np

root=Path(__file__).resolve().parents[1]
raw=root/'data/historical_raw'
out=root/'data/historical_clean'
out.mkdir(exist_ok=True)
def write(name,rows,dest=out):
    with (dest/(name+'.csv')).open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
        w.writeheader()
        w.writerows(rows)

def clock(value):
    # Parse fractions of an hour separately from fractions of a minute.
    value=re.sub(r"(P\.M\.|A\.M\.|corr\.|')",'',value).strip()
    m=re.fullmatch(r'H\.\s*(\d+)(?:[. ]+(?:M\.\s*)?(\d+(?:/\d+)?)(?:\s+(?:S\.)?(\d+(?:/\d+)?)"?)?)?',value)
    if not m:
        return None
    h,b,c=m.groups()
    z=Fraction(int(h))
    if b:
        z+=Fraction(b)/(1 if '/' in b else 60)
    if c:
        z+=Fraction(c)/(60 if '/' in c else 3600)
    return float(z) if 0<=z<24 else None

def collect():
    p=raw/'mars.xls'
    if hashlib.sha256(p.read_bytes()).hexdigest()!='0e1c95d3e61514a5d4120a56988801b13c31be32cb69ec51603b23fab6b2e845':
        raise ValueError('Review changed workbook before using row-specific annotations')
    s=xlrd.open_workbook(str(p)).sheet_by_index(0)
    rows=[]
    months='JAN FEB MAR APR MAI JUN JUL AUG SEP OCT NOU DEC'.split()
    for i in range(6,s.nrows):
        a=s.row_values(i)
        day,time,q=a[2:5]
        flags=[]
        y,m,d=map(int,a[8:11])
        given=date(y,m,d)
        label=re.search(r'(\d+)\.?\s+([A-Z]{3})',day.upper())
        latin=date(int(a[1]),months.index(label[2])+1,int(label[1]))
        if latin!=given or '?' in day:
            flags.append('date_conflict')
        # Interpret the table as Julian conditionally, preserving both labels.
        greg=given+timedelta(days=10)
        dec=a[16]*(a[17]+a[18]/60+(a[19] or 0)/3600)
        if abs(dec-a[20])>1e-9:
            flags.append('dms_conflict')
        if '…' in q or not q.strip():
            flags.append('incomplete_quote')
        if 'minus bona' in q.lower():
            flags.append('quality_warning')
        h=clock(time)
        if h is None:
            flags.append('unknown_clock' if not time else 'clock_review')
        if h is not None and a[12]!='' and int(h)!=int(a[12]):
            flags.append('hour_conflict')
        tag=(day+' '+time).upper()
        am=bool(re.search(r'MANE|A\.M\.',tag))
        pm=bool(re.search(r'VESPER|P\.M\.',tag))
        part='AM' if am and not pm else 'PM' if pm and not am else '?'
        local=''
        if part=='?' or h is None or h>=13 or h<1 or 'P.M.N.' in time:
            flags.append('daypart_review')
        else:
            local=round(h+(12 if pm else 0),8)
            if h>=12:
                flags.append('midnight_review')
        # Explicit right ascensions in degrees, including one third of an arcminute.
        ra={8:107+56/60,9:109+(30+1/3)/60}.get(i+1,'')
        rows.append(dict(row=i+1,volume=int(a[5]),page=int(a[6]),year=int(a[1]),day_text=day,time_text=time,
            quote=q,julian_numeric=given.isoformat(),julian_text=latin.isoformat(),gregorian_if_julian=greg.isoformat(),
            clock_h=round(h,8) if h is not None else '',part=part,local_h_candidate=local,
            xls_hour=a[12],xls_min=a[13],sign=a[16],deg=a[17],minute=a[18],second=a[19],
            mars_dec_deg=dec,mars_ra_deg=ra,sun_ra_deg='',sun_dec_deg='',site='',flags='|'.join(flags)))
    return rows

if __name__=='__main__':
    rows=collect()
    write('D4_records',rows)
    groups=[]
    for day in sorted(set(r['julian_numeric'] for r in rows)):
        g=[r for r in rows if r['julian_numeric']==day]
        vals=[r['mars_dec_deg'] for r in g]
        groups.append(dict(julian_numeric=day,gregorian_if_julian=g[0]['gregorian_if_julian'],n=len(g),
            rows=' '.join(str(r['row']) for r in g),median_dec_deg=np.median(vals),
            spread_arcmin=(max(vals)-min(vals))*60,has_mars_ra=int(any(r['mars_ra_deg']!='' for r in g)),
            has_sun=0,conflict=int(any('date_conflict' in r['flags'] for r in g))))
    write('D4_dates',groups)
    write('D4_review',[r for r in rows if r['flags']])
    write('D4_timed',[r for r in rows if not r['flags']])
    print(len(rows),len(groups),sum(r['clock_h']!='' for r in rows),sum(not r['flags'] for r in rows))
