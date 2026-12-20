"""Collect historical constraints without computing or fitting orbits."""
import re,json
from pathlib import Path
import pandas as pd
from fractions import Fraction
from lunar_python import Lunar
root=Path(__file__).resolve().parents[1]
raw=root/'data/historical_raw'
out=root/'data/world'
out.mkdir(exist_ok=True)
def save(name,rows):
    df=pd.DataFrame(rows)
    df.to_csv(out/(name+'.csv'),index=False,encoding='utf-8-sig')
    print(name,len(df))

def jd(y,m,d):
    a=(14-m)//12
    yy=y+4800-a
    return d+(153*(m+12*a-3)+2)//5+365*yy+yy//4-32083

# Use the sexagenary day as a check, never the predicted position.
era=dict(zip('建隆 乾德 開寶 太平興國 雍熙 端拱 淳化 至道 咸平 景德 大中祥符 天禧 天聖 景祐 康定 慶曆 皇祐 嘉祐 治平 熙甯 元豐 元祐 紹聖 元符 崇甯 大觀 政和 宣和 靖康 建炎 紹興 隆興 乾道 淳熙 紹熙 慶元 嘉泰 開禧 嘉定 寶慶 紹定 端平 嘉熙 淳祐 寶祐 開慶 景定 咸淳 德祐'.split(),
[960,963,968,976,984,988,990,995,998,1004,1008,1017,1023,1034,1040,1041,1049,1056,1064,1068,1078,1086,1094,1098,1102,1107,1111,1119,1126,1127,1131,1163,1165,1174,1190,1195,1201,1205,1208,1225,1228,1234,1237,1241,1253,1259,1260,1265,1275],strict=True))
def num(v):
    if v in ('元','正'):return 1
    if '十' in v:
        a,b=v.split('十')
        return num(a or '一')*10+num(b or '零')
    return '零一二三四五六七八九'.index(v)
mapping=dict(zip('辰星 太白 熒惑 歲星 填星'.split(),'Mercury Venus Mars Jupiter Saturn'.split()))
P='|'.join(mapping)
song=(raw/'song.txt').read_text(encoding='utf8').split('五緯相犯')[-1].split('老人星')[0]
parts=re.split(' ('+P+') ',song)
events=[]
seen=set()
for j in range(0,len(parts),2):
    section=parts[j-1] if j else ''
    y0=y=m=None
    for block in parts[j].replace('太中祥符','大中祥符').split():
        if block.startswith('咸熙'):y0=y=None
        for key,start in era.items():
            if block.startswith(key):y0=start
        if '俱犯填星' in block:
            block=block.replace('、','，熒惑犯填星。').replace('俱犯','犯')
        for chunk in re.split('。|，(?=[一二三四五六七八九十]+月)',block):
            for key,start in era.items():
                if chunk.startswith(key):y0=start
            yr=re.search('(元|[一二三四五六七八九十]+)年',chunk)
            if yr:y=y0+num(yr[1])-1 if y0 else None;m=None
            mo=re.search('(閏?)([正一二三四五六七八九十]+)月',chunk)
            if mo:m=num(mo[2])*(-1 if mo[1] else 1)
            gz=re.search('([甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥])，',chunk)
            if not gz:continue
            txt=chunk[gz.end():]
            pair=re.findall(P,txt)
            if section and '合' in txt and txt.startswith('與'):pair=[section]+pair
            if not re.search('犯|掩|觸|合',txt) or '不相犯' in txt or len(pair)!=2 or pair[0]==pair[1]:continue
            dt=None
            if y and m:
                try:
                    first=Lunar.fromYmd(y,m,1)
                    for i in range(30):
                        x=first.next(i)
                        if x.getMonth()==m and x.getDayInGanZhi()==gz[1]:
                            dt=round(x.getSolar().getJulianDay()+.5)
                except Exception:pass
            key=(dt,*sorted(pair))
            flag='date_review' if not dt else 'duplicate' if key in seen else 'active'
            seen.add(key)
            events.append(dict(source='Song56',year=y,month=m,text=chunk,section=section,jdn=dt,
                      body=mapping[pair[0]],other=mapping[pair[1]],kind='longitude' if section else 'near',status=flag))
save('song',events)

# Goryeo regnal first full years. Only use explicit planet pairs.
reign=dict(zip('太祖 成宗 穆宗 顯宗 德宗 靖宗 文宗 宣宗 獻宗 肅宗 睿宗 仁宗 毅宗 明宗 神宗 熙宗 康宗 高宗 元宗 忠烈王 忠宣王 忠肅王 忠惠王後 忠穆王 忠定王 恭愍王 辛禑 恭讓王'.split(),
 [918,982,998,1010,1032,1035,1047,1084,1095,1096,1106,1123,1147,1171,1198,1205,1212,1214,1260,1275,1309,1314,1340,1345,1349,1352,1375,1389],strict=True))
east=[]
for label in ['卷四十七','卷四十八','卷四十九']:
    text=(raw/(label+'.txt')).read_text(encoding='utf8').split('月五星凌犯及星變')[-1].split('註釋')[0]
    for sec in text.split('○')[1:]:
        king=next((v for v in reign if sec.startswith(v)),None)
        if not king:continue
        y=m=None
        for part in sec.replace('鎭星','填星').replace('鎮星','填星').split('。'):
            if '後元年' in part and king=='忠肅王':break
            yr=re.search('(元|[一二三四五六七八九十]+)年',part)
            if yr:y=reign[king]+num(yr[1])-1;m=None
            mo=re.search('(閏?)([正一二三四五六七八九十]+)月',part)
            if mo:m=num(mo[2])*(-1 if mo[1] else 1)
            elif '閏月' in part and m:m=-abs(m)
            gz=re.search('([甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥])，',part)
            hit=re.search(f'({P})([、與]?相?犯|合|掩|近|、)({P})',part)
            if not (gz and hit and y and m) or hit[1]==hit[3]:continue
            if hit[2]=='、' and not re.match('相[犯合]',part[hit.end():]):continue
            dt=None
            try:
                start=Lunar.fromYmd(y,m,1)
                for i in range(30):
                    x=start.next(i)
                    if x.getMonth()==m and x.getDayInGanZhi()==gz[1]:
                        dt=round(x.getSolar().getJulianDay()+.5)
            except Exception:pass
            key=(dt,*sorted([hit[1],hit[3]]))
            flag='date_review' if not dt else 'duplicate' if key in seen else 'active'
            seen.add(key)
            east.append(dict(source=label,year=y,month=m,text=part,section=king,jdn=dt,body=mapping[hit[1]],
                     other=mapping[hit[3]],kind='longitude' if '合' in part else 'near',status=flag))
assert Lunar.fromYmd(692,7,28).getDayInGanZhi()=='辛酉'
east.append(dict(source='日本書紀卷第三十',year=692,month=7,text='辛酉，是夜，熒惑與歲星，於一步內',section='持統六年',
                 jdn=jd(692,9,14),body='Mars',other='Jupiter',kind='near',status='active'))
save('east',east)

# Keep source year ranges and directional displacements, without inferred modern dates.
cat=json.loads((raw/'adsd_all.json').read_text(encoding='utf8'))['members']
p='|'.join(mapping.values())
tablets=[]
for line in (raw/'adsd.jsonl').read_text(encoding='utf8').splitlines():
    doc=json.loads(line)
    info=cat.get(doc['tablet'],{})
    year=re.fullmatch(r'(\d+)/\d+',info.get('date_bce',''))
    for item in doc['lines']:
        for hit in re.finditer(f'({p}) was ([0-9/ ]+) (cubits?|fingers?) (above|below|behind|in front of) ({p})',item['translation']):
            a,val,u,d,b=hit.groups()
            magnitude=float(sum(Fraction(z) for z in val.split()))*(2 if u.startswith('cubit') else 2/24)
            tablets.append(dict(tablet=doc['tablet'],line=item['label'],date=info.get('date_bce'),months=info.get('months_recorded'),body=a,other=b,phrase=hit[0],direction=d,
                shift_deg=magnitude*(1 if d in ('above','behind') else -1),year=1-int(year[1]) if year else None))
save('babylon',tablets)
# Caussin's headings, allowing only readable dates. Regulus comparisons use an epoch shift.
islam=[]
for line,stamp,a,b in [(8463,8640906,'Jupiter','Regulus'),(8474,8641010,'Venus','Mars'),
 (8561,8961023,'Venus','Mars'),(9478,9871010,'Jupiter','Mars'),(9623,9900622,'Venus','Regulus'),
 (9704,9920916,'Venus','Regulus'),(10468,10020314,'Mars','Regulus'),(10540,10020321,'Mars','Regulus'),
 (10551,10020418,'Jupiter','Venus'),(10699,10071107,'Saturn','Jupiter')]:
    islam.append(dict(source='Hakemite',line=line,date=stamp,jdn=jd(stamp//10000,stamp//100%100,stamp%100),body=a,other=b,kind='near'))
save('hakemite',islam)
# Toomer X.7, XI.1 and XI.5, nights expressed as fractions of the first civil date.
opps=[]
for body,ref,ds in [('Mars','X.7',[(130,12,14,25),(135,2,21,21),(139,5,27,22)]),
 ('Jupiter','XI.1',[(133,5,17,23),(136,8,31,22),(137,10,7,29)]),
 ('Saturn','XI.5',[(127,3,26,18),(133,6,3,16),(136,7,8,12)])]:
    for y,m,d,h in ds:
        opps.append(dict(body=body,ref=ref,date=f'{y}-{m}-{d}',hour=h,day=jd(y,m,d)+h/24-2298884))
save('oppositions',opps)
save('indian_periods',[dict(body=k,revolutions=v,civil_days=1577917828,days=1577917828/v) for k,v in
    zip('Earth Mercury Venus Mars Jupiter Saturn'.split(),[4320000,17937060,7022376,2296832,364220,146568])])
