"""Historical comparison and integer-ratio cross-checks after the search is frozen."""
from run import *
model=json.loads((out/'model.json').read_text())
params=model['paths']
P=model['periods']
def direction(b,t):
    return sky(params[b],t,P[b],path(params['Earth'],t,P['Earth']))
# Compare older records only where the date can be counted in the Julian calendar.
checks=[]
def add(source,d,b,field,delta):
    checks.append(dict(source=source,date=d,body=b,field=field,arcmin=float(delta)*60))
for r in read('stage11/maragha.csv'):
    d=r['date']
    t=day(d)+{'1266-12-19':1,'1270-10-15':2.5/24}.get(d,0)
    f=r['field']
    add('Maragha',d,'Mars',f,wrap(direction('Mars',t)[f]-sex(r['dms'])+(t/365.25/66 if f=='lon' else 0)))
for r in read('data/world/oppositions.csv'):
    d=r['date'];t=day(d)+float(r['hour'])/24;b=r['body']
    add('Ptolemy',d,b,'mean opposition',wrap(direction(b,t)['lon']-params['Earth'][1]-360*t/P['Earth']))
for r in read('data/world/hakemite.csv'):
    raw=r['date'];d=raw[:-4]+'-'+raw[-4:-2]+'-'+raw[-2:]
    t=day(d)+.5;b=r['body'];o=r['other']
    s=direction(b,t)
    if o=='Regulus':
        a,v=142+13/60+(1582-1437)/66,.15
    else:
        z=direction(o,t);a,v=z['lon'],z['lat']
    add('Hakemite',d,b,'separation '+o,sep(s['lon'],s['lat'],a,v))
for r in read('stage11/radial.csv'):
    if r['kind']=='Padua_check':
        d=r['date'];s=direction('Mars',day(d)+sex(r['hour'])/24)
        add('Padua',d,'Mars','separation',sep(s['lon'],s['lat'],sex(r['dms1']),sex(r['dms2'])))
write('historical_checks',checks)
# Direct numerical checks using only arithmetic on the saved paths.
z=model['results'];a=z['semimajor'];u,v=z['center'];h,k=z['half_focal_segment']
assert abs(z['focus_distance']**2-min((u+h)**2+(v+k)**2,(u-h)**2+(v-k)**2))<1e-9
assert a>np.sqrt(h*h+k*k)
scales={r['body']:float(r['scale']) for r in read('strict/output/scales.csv')}
leave=[]
for omit in scales:
    def key(r):
        m,n=int(r['m']),int(r['n'])
        # Extract the nth root by successive subdivision.
        values={}
        for b in scales:
            lo,hi=0.,1.
            while hi**n<scales[b]**m:hi*=2
            for _ in range(32):
                mid=(lo+hi)/2
                if mid**n<scales[b]**m:lo=mid
                else:hi=mid
            values[b]=P[b]/hi
        five=[v for b,v in values.items() if b!=omit]
        return max(five)/min(five),sum(five)/len(five)/values[omit]-1
    options=read('strict/output/proportions.csv')
    best=min(options,key=lambda r:key(r)[0])
    leave.append(dict(omitted=omit,m=best['m'],n=best['n'],error_pct=100*key(best)[1]))
write('leave_one',leave)
print('checks',len(checks),'focus fraction',z['focus_distance']/a)
