"""Generate CPU-only control data. No formula search is performed here."""
import csv, hashlib, json
from datetime import date, timedelta
from pathlib import Path
import numpy as np
import xlrd
from jplephem.spk import SPK

root = Path(__file__).resolve().parents[2]
data = root/'data'
out = data/'synthetic'
meta = data/'metadata'
for folder in (out, meta):
    folder.mkdir(parents=True, exist_ok=True)
kernel = data/'ephemeris/de440.bsp'
book = data/'historical_raw/mars.xls'
def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

if digest(kernel) != 'a4ce9bf9b3282becc9f4b2ac3cebe03a2ae7599981aabd7265fd8482fff7c4b5' or digest(book) != '0e1c95d3e61514a5d4120a56988801b13c31be32cb69ec51603b23fab6b2e845':
    raise ValueError('Unexpected input version')

start = date(1576,1,1)
days = np.arange((date(1602,1,1)-start).days)
jd = days + start.toordinal() + 1721425 + 8/24
names = ['Mercury','Venus','Earth','Mars','Jupiter','Saturn']
stats = {}
def save(name, header, values):
    if not np.isfinite(values).all():
        raise ValueError(name)
    path = out/(name+'.csv')
    np.savetxt(path, values, fmt='%.12f', delimiter=',',header=header,comments='')
    stats[name] = dict(rows=len(values),sha256=digest(path))

# Ideal coplanar ellipses with arbitrary phases and rounded scales.
a_list = [.387,.723,1,1.524,5.203,9.537]
e_list = [.206,.007,.017,.093,.048,.054]
periods = 365.256*np.array(a_list)**1.5
save('D0_scales','a_au,period_days',np.column_stack((a_list,periods)))
residual = 0
for i,(name,a,e,p) in enumerate(zip(names,a_list,e_list,periods)):
    M = (days*2*np.pi/p+i)%(2*np.pi)
    E = M.copy()
    for _ in range(8):
        E -= (E-e*np.sin(E)-M)/(1-e*np.cos(E))
    residual = max(residual,float(abs(E-e*np.sin(E)-M).max()))
    save('D0_'+name,'day,x_au,y_au',np.c_[days,a*(np.cos(E)-e),a*np.sqrt(1-e*e)*np.sin(E)])

def angles(v):
    x,y,z = v
    return np.column_stack((np.degrees(np.arctan2(y,x))%360,
                            np.degrees(np.arctan2(z,np.hypot(x,y)))))

# Geometric, simultaneous vectors in the fixed ICRF axes.
with SPK.open(str(kernel)) as k:
    sun = k[0,10].compute(jd)
    earth = k[0,3].compute(jd)+k[3,399].compute(jd)
    solar = angles(sun-earth)
    save('D2_Sun','jd_tdb,ra_deg,dec_deg',np.column_stack((jd,solar)))
    for i,name in enumerate(names,1):
        pos = earth if i==3 else k[0,i].compute(jd)
        save('D1_'+name,'jd_tdb,x_au,y_au,z_au',np.column_stack((jd,(pos-sun).T/149597870.7)))
        if i!=3:
            sky = angles(pos-earth)
            save('D2_'+name,'jd_tdb,ra_deg,dec_deg',np.column_stack((jd,sky)))
            if i==4:
                mars = sky

# Only the numeric date columns determine sampling. Never use historical angles.
sheet = xlrd.open_workbook(str(book)).sheet_by_index(0)
schedule = {}
with (meta/'source_index.csv').open('w',encoding='utf8',newline='') as f:
    writer = csv.writer(f)
    writer.writerow(['excel_row','volume','page','date_as_entered','gregorian_proxy','day'])
    for i in range(6,sheet.nrows):
        row = sheet.row_values(i)
        d = date(*map(int,row[8:11]))
        proxy = d+timedelta(days=10)
        day = (proxy-start).days
        if not 0<=day<len(days):
            raise ValueError(i)
        schedule[day] = schedule.get(day,0)+1
        writer.writerow([i+1,int(row[5]),int(row[6]),d,proxy,day])

idx = sorted(schedule)
base = np.column_stack((mars[idx],solar[idx]))
noise = np.random.default_rng(1601).standard_normal(base.shape)
for sigma in [0,0.5,1,2,4,8,15,30,60]:
    # Scale RA by cos(dec) to approximate equal tangent-plane component errors.
    err = sigma/60*noise
    err[:,::2] /= np.cos(np.radians(base[:,1::2]))
    obs = base+err
    obs[:,::2] %= 360
    if np.max(abs(obs[:,1::2]))>=90:
        raise ValueError('pole crossing')
    save(f'D3_{sigma}arcmin','jd_tdb,mars_ra_deg,mars_dec_deg,sun_ra_deg,sun_dec_deg',np.column_stack((jd[idx],obs)))
info = dict(inputs={p.name:digest(p) for p in (kernel,book)},seed=1601,
            raw_rows=sum(schedule.values()),unique_days=len(idx),kepler_residual_rad=residual,
            files=stats)
(meta/'manifest.json').write_text(json.dumps(info,indent=2),encoding='utf8')
print(len(days),len(idx),len(stats),residual)
