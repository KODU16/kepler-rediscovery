"""Separate historical reductions from raw readings. Dates use source labels."""
from transcribe import write,raw,collect
import re
def angle(d,m,s=0):
    return d+(m+s/60)/60

# One historical reduction per date. For multiple star solutions retain the first
# unless a combined value is explicitly selected. Never average different times.
pos=[
('1582-12-27',10,460,'7:15 AM',angle(109,30+1/3),angle(26,22+1/3),'derived from ecliptic coordinates'),
('1582-12-30',10,452,'8:10',angle(107,56),angle(26,36),'meridian declination plus stellar distance'),
('1587-01-09',11,609,'6:00',angle(183,54,50),angle(1,39.75),'Spica'),
('1587-01-10',11,610,'5:06 AM',angle(184,4,49),angle(1,34.5),'Regulus'),
('1587-01-14',11,611,'7:04 AM',angle(184,45),angle(1,25.75),'Arcturus'),
('1587-01-15',11,612,'15:57',angle(184,57,45),angle(1,21),'Spica; clock convention uncertain'),
('1588-02-12',11,1002,'6:20 PM',angle(354,7),-angle(3,15+1/3),'disputed: direct reading on p1001 differs'),
('1588-12-05',11,1006,'6:00 AM',angle(189,38,30),-angle(2,3),'historical reduction'),
('1591-07-16',12,424,'9:32:20',angle(258,31),-angle(27,57),'corrected'),
('1591-09-26',12,425,'7:00',angle(290,33+1/6),-angle(25,2),'adopted'),
('1591-09-27',12,426,'6:52',angle(291,14),-angle(24,55),'adopted'),
('1591-10-02',12,427,'6:42',angle(294,39),-angle(24,16),'corrected'),
('1591-10-09',12,428,'6:20',angle(299,22,47),-angle(23,14.5),'adopted'),
('1591-10-10',12,429,'6:23',angle(300,7),-angle(23,5),'adopted'),
('1591-10-16',12,429,'6:28',angle(304,14,30),-angle(22,2),'corrected'),
('1591-11-10',12,430,'6:51',angle(321,40),-angle(16,42),'adopted'),
('1591-11-11',12,431,'5:56',angle(322,19),-angle(16,27),'adopted'),
('1596-01-16',13,130,'6:08',angle(47,13,47),angle(19,40),'first star'),
('1596-01-26',13,131,'5:03',angle(51,27,59),angle(20,45),'first star'),
('1596-01-29',13,132,'6:11:30',angle(52,53,50),angle(21,4.25),'first star'),
('1596-02-03',13,134,'6:04:40',angle(55,14,56),angle(21,36),'first star'),
('1596-03-05',13,136,'7:14:40',angle(72,.5),angle(23,17+1/3),'first star'),
('1596-03-09',13,137,'',angle(74,22+5/6),angle(24,33),'adopted'),
('1596-03-14',13,138,'7:46',angle(77,17+1/6),angle(24,46.5),'first star'),
('1596-04-25',13,140,'9:25',angle(103,44+2/3),angle(24,30),'Regulus'),
('1600-03-02',13,578,'10:00 PM',angle(122,16,54),angle(24,8),'calendar pending'),
('1600-03-09',13,578,'9:30 PM',angle(121,55,22),angle(23,59),'calendar pending'),
('1600-03-15',13,578,'9:20',angle(122,8,39),angle(23,41,40),'calendar pending'),
('1600-03-16',13,579,'9:15',angle(122,13,25),angle(23,37,30),'calendar pending')]
write('D4_mars_reduced',[dict(date=d,volume=v,pdf_page=p,clock_label=t,ra_deg=a,dec_deg=b,method=k) for d,v,p,t,a,b,k in pos])
# Unsigned solar measurements. The printed sign must not be silently inferred.
sun=[('1587-01-14',11,413,angle(19,15.5),angle(19,15+1/3),'before noon'),
     ('1587-01-15',11,414,angle(19,2/3),angle(19,.75),'continuation of p413'),
     ('1588-02-12',11,890,angle(10,21+5/6),angle(10,21.75),'armillae'),
     ('1588-12-05',11,925,angle(23,16),angle(23,16.5),'explicit south'),
     ('1591-09-26',12,340,angle(4,58),angle(4,57+1/3),'meridian'),
     ('1591-09-27',12,340,angle(5,20),angle(5,20+1/6),'meridian'),
     ('1591-10-02',12,340,angle(7,14.5),angle(7,14.75),'slightly past meridian'),
     ('1591-10-09',12,341,angle(9,50.5),angle(9,50.75),'meridian'),
     ('1591-11-11',12,342,angle(19,52),angle(19,51+2/3),'meridian'),
     ('1596-03-09',13,11,angle(0,22.5),angle(0,22),'meridian'),
     ('1596-03-14',13,12,angle(1,35),angle(1,35+2/3),'continued from p11'),
     ('1596-04-25',13,14,angle(16,22.75),angle(16,22),'meridian')]
write('D4_sun_samples',[dict(date=d,volume=v,pdf_page=p,dec_abs_1=a,dec_abs_2=b,notes=t) for d,v,p,a,b,t in sun])
stars=[('1587-01-10',11,610,'5:06 AM','Regulus',angle(39,5.75)),
('1587-01-10',11,610,'5:17 AM','Spica',angle(15,48+1/3)),
('1587-01-15',11,612,'15:57','Spica',angle(14,59)),
('1588-12-05',11,1006,'5:57:30','Regulus',angle(45,17.5)),
('1588-12-05',11,1006,'6:03:50','Regulus',angle(45,17.25)),
('1588-12-05',11,1006,'6:12:30','Regulus',angle(45,16.75)),
('1588-12-05',11,1006,'6:15','Regulus',angle(45,17+1/6)),
('1589-02-12',11,1262,'5:08 AM','Spica',angle(21,7.5)),
('1589-02-12',11,1262,'5:08 AM','Spica',angle(21,7+2/3)),
('1590-03-04',12,128,'7:05:50','Aldebaran',angle(40,.75)),
('1590-03-04',12,128,'7:09:40','Aldebaran',angle(39,59+1/3)),
('1596-01-16',13,130,'6:18','Aldebaran',angle(15,45)),
('1596-03-14',13,138,'7:46','Aldebaran',angle(16,3+2/3)),
('1596-04-25',13,140,'9:25','Regulus',angle(41,43.5)),
('1596-05-10',13,140,'9:24:40','Regulus',angle(32,52.75)),
('1596-05-10',13,140,'9:39:15','Regulus',angle(32,50.5)),
('1596-05-10',13,140,'9:50:10','Regulus',angle(32,51))]
write('D4_star_distances',[dict(date=d,volume=v,pdf_page=p,clock_label=t,star=a,separation_deg=b) for d,v,p,t,a,b in stars])

# Locate date headings within solar sections. Hits require manual measurement review.
dates={r['julian_numeric'] for r in collect()}|{r[0] for r in pos}
hits=[]
months='JAN FEB MAR APR MAI JUN JUL AUG SEP OCT NOU DEC'.split()
# Volume XI lacks running solar headers. Use conservative chapter ranges.
pages=(raw/'volumes/11.txt').read_text(encoding='utf8').split(chr(12))
for year,lo,hi in [(1586,9,54),(1587,412,461),(1588,883,931),(1589,1172,1236)]:
    for j in range(lo-1,hi):
        for day,mon in re.findall(r'DIE +([0-9]+) +([A-Z]{3})',pages[j].upper()):
            if mon in months:
                d=f'{year}-{months.index(mon)+1:02}-{int(day):02}'
                if d in dates:
                    hits.append(dict(date=d,volume=11,pdf_page=j+1))
for vol,starts in [(12,[9,313,524,724,844,990]),(13,[10])]:
    pages=(raw/f'volumes/{vol}.txt').read_text(encoding='utf8').split(chr(12))
    for y,start in enumerate(starts,1590 if vol==12 else 1596):
        for j in range(start-1,len(pages)):
            page=pages[j]
            if not re.search('SᴜN …|SUN …',page[:88]):
                break
            for day,mon in re.findall(r'DIE +([0-9]+) +([A-Z]{3})',page.upper()):
                if mon in months:
                    d=f'{y}-{months.index(mon)+1:02}-{int(day):02}'
                    if d in dates:
                        hits.append(dict(date=d,volume=vol,pdf_page=j+1))
write('D4_sun_index',[dict(date=d,volume=v,pdf_page=p) for d,v,p in
                      sorted(set((a['date'],a['volume'],a['pdf_page']) for a in hits))])
print('Solar dates',len(set(h['date'] for h in hits)))
