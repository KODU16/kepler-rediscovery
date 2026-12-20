"""Versioned editorial decisions based on the bilingual volumes only."""
from transcribe import collect,write,out,raw,date,timedelta,csv,hashlib
from collections import Counter

def table(name):
    with (out/(name+'.csv')).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))

def curated():
    for r in collect():
        i=r['row']
        d,v,h=r['julian_numeric'],r['mars_dec_deg'],r['local_h_candidate']
        basis=note=''
        flags=set(filter(None,r['flags'].split('|')))
        # Page numbers here refer to the English edition, not the Dreyer pagination.
        if 95<=i<=102:
            d=r['julian_text']
            basis=str(609+(i-95)//2 if i<99 else (611 if i<=101 else 612))
            note='January heading'
            flags.discard('date_conflict')
            if i in (97,98,99):
                h=r['clock_h']
                flags.discard('daypart_review')
        if i==152:
            d,v,h=r['julian_text'],-v,18+20/60
            basis,note='1001-1002','Feb 12 PM, south; reduction differs from direct reading'
            flags={'conflicting_sources'}
        if 163<=i<=165:
            v=-v
            basis,note='1006','south in first row, same series'
        if i in (166,167):
            basis,note='1262','meridian result 12 deg 27 differs from recorded 13 deg'
            flags.add('conflicting_sources')
        if 212<=i<=217:
            v=-v
            basis,note='128','north in table heading'
        if 321<=i<=326:
            d='1591-09-26'
            basis,note='424-425','September 26 heading and matching times'
        if 327<=i<=335:
            v+=1
            basis,note=('426' if i<=330 else '427'),'24 degrees south in excerpt and bilingual text'
        if 339<=i<=341:
            d='1591-10-16'
            basis,note='429','October 16 heading'
        if i==894:
            basis,note='135-136','24 in observation block, 23 in reduction; unresolved'
            flags.add('conflicting_sources')
        if r['year']==1600:
            flags.add('calendar_site_review')
        # Keep explicit reductions out of the direct-reading subset.
        kind='unspecified'
        if i in (8,9,152,326,335,338,341,894) or 923<=i<=929 or any(
                w in r['quote'].lower() for w in ('emend','vera','refr.','correct')):
            kind='reduction_or_correction'
        greg=(date.fromisoformat(d)+timedelta(days=10)).isoformat()
        yield dict(row=i,volume=r['volume'],page=r['page'],pdf_page=basis,
                   original_date=r['julian_numeric'],date_label=d,gregorian_if_julian=greg,
                   original_dec=r['mars_dec_deg'],dec_candidate=v,clock_candidate=h,
                   kind=kind,note=note,review='|'.join(sorted(flags)),
                   diagnostic=int(not flags and kind=='unspecified' and h!=''))

if __name__=='__main__':
    rows=list(curated())
    write('D4_curated',rows)
    write('D4_changes',[r for r in rows if r['note']])
    write('D4_dec_candidates',[r for r in rows if r['diagnostic']])
    mars={r['date']:r for r in table('D4_mars_reduced')}
    sun={r['date']:r for r in table('D4_sun_samples')}
    dates=sorted({r['date_label'] for r in rows}|set(mars))
    index=table('D4_sun_index')
    masks=[]
    for d in dates:
        g=[r for r in rows if r['date_label']==d]
        m,s=mars.get(d,{}),sun.get(d,{})
        masks.append(dict(date_label=d,rows=len(g),timed_candidates=sum(r['diagnostic'] for r in g),
            mars_ra=m.get('ra_deg',''),mars_dec_reduced=m.get('dec_deg',''),mars_method=m.get('method',''),
            solar_pages=' '.join(str(v['volume'])+'/'+v['pdf_page'] for v in index if v['date']==d),
            sun_dec_abs_1=s.get('dec_abs_1',''),sun_dec_abs_2=s.get('dec_abs_2',''),
            sun_ra='',same_epoch_complete=0))
    write('D4_coverage',masks)
    write('sources',[dict(file=p.name,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),url=u)
        for p,u in [(raw/'mars.xls','https://www.pafko.com/tycho/mars.xls')]+[
        (raw/f'volumes/{n}.pdf',f'https://books.arsastronomica.com/Tycho_Brahe_Thesaurus_Observationum_Tomus_{k}.pdf')
        for n,k in enumerate(['Primus','Secundus','Tertius','Quartus'],10)]])
    print(len(rows),len(dates),len(mars),len(sun),len(set(mars)&set(sun)),len(index))
    print('date edits',sum(r['date_label']!=r['original_date'] for r in rows),
          'angle edits',sum(r['dec_candidate']!=r['original_dec'] for r in rows))
    print('repeats',sum(a['rows']>1 for a in masks),'timed',sum(r['diagnostic'] for r in rows))
