"""Join v1 to printed pages and keep independent evidence types in different files."""
from originals import work,pages,offsets,write,root,source,hashlib
from curate import table
from scan_data import a,original,extra,weather,months
from solar_v import solar
from pathlib import Path
import csv,json,re,zipfile,collections
dest=root/'data/D4_v2'
dest.mkdir(exist_ok=True)
def save(name,records):
    write(name,list(records),dest)

def verify():
    with (work/'scans.csv').open(encoding='utf-8-sig') as f:
        scans=list(csv.DictReader(f))
    for s in scans:
        v=int(s['volume'])
        if hashlib.sha256(source(v).read_bytes()).hexdigest()!=s['sha256']:
            raise ValueError('Different scan; check pagination')
        s['offset']=offsets[v]
    save('sources',scans)

def reductions():
    old=table('D4_mars_reduced')
    for r,pg in zip(old,original,strict=True):
        v=int(r['volume'])
        yield dict(date_label=r['date'],volume=v,print_page=pg,scan=pg+offsets[v],
            clock=r['clock_label'],ra_deg=r['ra_deg'],dec_deg=r['dec_deg'],method=r['method'],
            origin='v1_crosswalk',translation_page=r['pdf_page'])
    for d,v,pg,h,ra,dec,note in extra:
        yield dict(date_label=d,volume=v,print_page=pg,scan=pg+offsets[v],clock=h,
                   ra_deg=ra,dec_deg=dec,method=note,origin='print_v2',translation_page='')

def journal(d):
    y,m,_=map(int,d.split('-'))
    n=months.get(y,[0]*12)[m-1]
    p,note=weather.get(d,('',''))
    return dict(date_label=d,month_locator=n or '',scan_month=n+16 if n else '',
                daily_page=p,scan_daily=p+16 if p else '',weather_zh=note)

def separations():
    # Distances and coordinates derived from the same distances must not be counted twice.
    old=table('D4_star_distances')
    for r,p in zip(old,[180,180,181,276,276,276,276,330,330,44,44,44,47,48,48,48,48],strict=True):
        v=int(r['volume'])
        yield dict(date_label=r['date'],volume=v,print_page=p,scan=p+offsets[v],
                   time_label=r['clock_label'],star=r['star'],degrees=r['separation_deg'],origin='v1_crosswalk')
    for day,p,t,s,val in [
        ('1589-04-05',332,'11:22:30','Spica',a(19,43)),
        ('1589-04-08',333,'12:50','Spica',a(18,12)),
        ('1589-04-13',333,'11:16:30','Spica',a(16,56.25)),
        ('1589-04-15',333,'11:56','Spica',a(16,11)),
        ('1589-04-20',333,'11:01:30','Spica',a(14,21.75)),
        ('1589-04-22',333,'11:11+','Spica',a(13,36.25)),
        ('1589-04-23',333,'10:42','Spica',a(13,15.75)),
        ('1589-04-24',333,'10:27+','Spica',a(12,54.5)),
        ('1589-05-06',335,'11:20','Spica',a(9,16.5)),
        ('1592-02-06',220,'6:46','Aldebaran',a(43,1.5)),
        ('1593-12-13',297,'7:00','Aldebaran',a(57,54+1/3)),
        ('1593-12-19',298,'5:45','Aldebaran',a(54,34,50)),
        ('1594-01-03',346,'6:20','Aldebaran',a(45,45)),
        ('1594-11-29',347,'6:40','Spica',a(30,20)),
        ('1594-12-10',348,'7:15','Spica',a(37,55.5)),
        ('1595-10-30',453,'8:20','Aldebaran',a(17,12,40))]:
        v=11 if day.startswith('1589') else 12
        yield dict(date_label=day,volume=v,print_page=p,scan=p+offsets[v],
                   time_label=t,star=s,degrees=val,origin='print_v2')

def ecliptic():
    # XII p291 uses an astronomical day label. Preserve the source time as printed.
    for month,day,clock,l,b in [(7,21,'14:00',a(17,45.75),a(5,46.25)),
        (7,24,'13:40',a(17,51+1/3),a(5,54)),(7,30,'13:45',a(17,39.5),a(6,6.25)),
        (8,10,'13:45',a(16,7.5),a(6,18,52)),(8,17,'13:00',a(14,29,5),a(6,16,7)),
        (8,20,'13:00',a(13,44),a(6,14)),(8,21,'12:30',a(13,26,30),a(6,11,36)),
        (8,22,'12:20',a(13,10,15),a(6,8,50)),(8,23,'11:00',a(12,54,20),a(6,7,30)),
        (8,24,'10:30',a(12,37,50),a(6,5,30)),(8,29,'10:20',a(11,15,25),a(5,52.25))]:
        yield dict(source_label=f'1593-{month:02}-{day:02}',source_clock=clock,volume=12,
            print_page=291,scan=305,longitude_deg=330+l,latitude_deg=-b,kind='ex_observatis')
    for day,l,b in [(2,a(29,14,46),a(3,50,51)),(9,a(28,57,4),a(3,37,15)),
                    (15,a(29,12,30),a(3,22,53)),(16,a(29,17,53),a(3,19,45))]:
        yield dict(source_label=f'1600-03-{day:02}',source_clock='',volume=13,print_page=224,
            scan=242,longitude_deg=90+l,latitude_deg=b,kind='observata_calendar_pending')

if __name__=='__main__':
    verify()
    docs={v:['']+pages(v) for v in offsets}
    raw={r['row']:r for r in table('D4_records')}
    curated=table('D4_curated')
    issues={r['row'] for r in table('D4_changes')}
    rows=[]
    for r in curated:
        i=int(r['row'])
        v,n=int(r['volume']),int(r['page'])
        pdf=n+offsets[v]
        if not re.search(r'\b'+str(n)+r'\b',docs[v][pdf][:52]):
            raise ValueError((v,n))
        src=raw[str(i)]
        # Extra pages host adjacent heading or historical calculated values.
        span={321:144,322:144,323:145,324:145,325:145,326:145,335:146}
        direct=span.get(i,n)
        r['translation_page']=r.pop('pdf_page')
        r.update(scan_by_xls_page=pdf,scan_evidence=direct+offsets[v],
                 review_level='issue_checked' if str(i) in issues else 'page_mapped',
                 time_text=src['time_text'],day_text=src['day_text'],excerpt=src['quote'])
        if 321<=i<=326:
            r['note']='26 September; heading p144, continuation p145'
        if i==894:
            r['note']='March 5: readings on left have 24 degrees; reduction on right has 23; unresolved'
        rows.append(r)
    save('mars_records',rows)
    save('issue_review',[r for r in rows if r['review_level']=='issue_checked'])
    save('mars_ecliptic',ecliptic())
    save('star_separations',separations())
    save('solar_declination_v1',table('D4_sun_samples'))
    red=sorted(reductions(),key=lambda r:r['date_label'])
    for r in red:
        d=r['date_label']
        r['source_review']={'1588-02-12':'conflicting_declination','1589-09-15':'printed_RA_vs_longitude',
            '1593-06-14':'review_reduction','1596-03-05':'conflicting_declination'}.get(d,
            'calendar_pending' if d.startswith('1600') else '')
    save('mars_equatorial',red)
    dates=sorted(set(r['date_label'] for r in rows))
    sun={r['date_label']:r for r in solar()}
    if set(sun)!={d for d in dates if '1586'<=d[:4]<='1592'}:
        raise ValueError('Solar and observation dates differ')
    save('sun_longitude',sun.values())
    save('weather',[journal(d) for d in dates])
    observed={r['date']:r for r in table('D4_sun_samples')}
    coords={r['date_label']:r for r in red}
    if len(coords)!=len(red):
        raise ValueError('Review duplicate solutions')
    coverage=[]
    for d in sorted(set(dates)|set(coords)):
        m=coords.get(d,{})
        coverage.append(dict(date_label=d,xls_rows=sum(r['date_label']==d for r in rows),
            mars_ra=m.get('ra_deg',''),mars_dec=m.get('dec_deg',''),solar_table_lon=sun.get(d,{}).get('longitude_deg',''),
            solar_dec_sample=int(d in observed),weather_note=int(d in weather),same_epoch_measured_pair=0))
    save('coverage',coverage)
    candidates=[]
    for r in coverage:
        if r['solar_table_lon']=='' or r['mars_ra']=='':
            continue
        d=r['date_label']
        m=coords[d]
        flag='time_standard_unverified'
        if m['source_review']:
            flag=m['source_review']
        if d in ('1587-01-15','1589-04-08','1589-04-15'):
            flag='day_boundary_review'
        candidates.append(dict(**r,clock_label=m['clock'],mars_volume=m['volume'],
            mars_scan=m['scan'],method=m['method'],solar_scan=sun[d]['scan'],
            weather_scan=journal(d)['scan_daily'],review=flag))
    save('daily_prior_candidates',candidates)
    print('rows, unique pages, issues, dates, RA, solar, weather, overlap, solar_dec_samples')
    print(len(rows),len(set((r['volume'],r['page']) for r in rows)),len(issues),len(dates),
          len(coords),len(sun),len(set(weather)&set(dates)),len(set(coords)&set(sun)),len(set(coords)&set(observed)))
    print('unmatched',set(coords)-set(dates),'weather locators',sum(bool(journal(d)['month_locator']) for d in dates))
    print('review pages',sorted(set((r['volume'],r['page']) for r in rows if r['review_level']=='issue_checked')))
    print('solar dates',sorted(set(coords)&set(sun)))
