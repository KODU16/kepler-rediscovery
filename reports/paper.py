"""Build the Chinese research article and draw the six-planet plot from frozen results."""
from pathlib import Path
import csv,math
from PIL import Image,ImageDraw,ImageFont
from docx import Document
from docx.shared import Pt,Inches,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH
base=Path(__file__).resolve().parent
rows=list(csv.DictReader((base.parent/'results/stage15/third.csv').open(encoding='utf-8-sig')))[1:]
names='水星 金星 地球 火星 木星 土星'.split()
im=Image.new('RGB',(1560,490),'white')
draw=ImageDraw.Draw(im)
def label(x,y,s,size=33,anchor='mm'):
    draw.text((x,y),s,font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',size),anchor=anchor,fill='#142f40')
def X(a):return 150+355*math.log(a/.3)
def Y(p):return 410-67*math.log(p/65)
for p in [100,365,1000,3000,10000]:
    draw.line((136,Y(p),1445,Y(p)),fill='#cfdbdf',width=2)
    label(122,Y(p),str(p),29,'rm')
for a in [.3,.5,1,2,5,10]:
    label(X(a),438,str(a),29)
draw.line((136,42,136,410,1445,410),fill='#425569',width=3)
k=sum(math.log(float(r['days']))-1.5*math.log(float(r['a'])) for r in rows)/6
draw.line((X(.36),Y(math.exp(k)*.36**1.5),X(11),Y(math.exp(k)*11**1.5)),fill='#087c82',width=5)
for j,r in enumerate(rows):
    x,y=X(float(r['a'])),Y(float(r['days']))
    draw.ellipse((x-12,y-12,x+12,y+12),fill='#c45c24')
    label(x-6,y-32,names[j],31)
label(156,15,'周期 T（日）',29,'lm')
label(1455,468,'相对轨道尺度 a（地球 = 1）',29,'rm')
im.save(base/'planet_scale.png')
doc=Document()
sec=doc.sections[0]
sec.page_height=Inches(11.69);sec.page_width=Inches(8.27)
sec.top_margin=sec.bottom_margin=Inches(.88)
sec.left_margin=sec.right_margin=Inches(.94)
def font(r,size=11.5,bold=False,cn='宋体',color='151D24'):
    r.font.name='Times New Roman'
    r._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),cn)
    r.font.size=Pt(size);r.bold=bold;r.font.color.rgb=RGBColor.from_string(color)
def para(s,size=11.5,b=False,center=False,space=6,style=None):
    p=doc.add_paragraph(style=style)
    p.paragraph_format.line_spacing=Pt(size*1.56)
    p.paragraph_format.space_after=Pt(space);p.paragraph_format.space_before=Pt(0)
    if center:p.alignment=1
    font(p.add_run(s),size,b,'微软雅黑' if b else '宋体')
    return p
def head(s,new=False):
    p=para(s,15,True,style='Heading 1')
    p.paragraph_format.page_break_before=new
    p.paragraph_format.space_before=Pt(0 if new else 7)
def sub(s):para(s,12,True,space=4,style='Heading 2')
def table(txt,widths):
    t=doc.add_table(rows=0,cols=len(widths));t.autofit=False
    for col,z in zip(t.columns,widths):col.width=Inches(z)
    for j,line in enumerate(txt.splitlines()):
        cells=t.add_row().cells
        for i,(c,v) in enumerate(zip(cells,line.split('|'),strict=True)):
            c.width=Inches(widths[i])
            p=c.paragraphs[0];p.paragraph_format.space_after=Pt(2);p.paragraph_format.space_before=Pt(2)
            p.paragraph_format.line_spacing=Pt(15.5)
            if i:p.alignment=1
            font(p.add_run(v),10.5,j==0)
            shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'DCE9EC' if not j else 'F2F6F7' if j%2 else 'FFFFFF')
            c._tc.get_or_add_tcPr().append(shade)
    para('',5,space=0)
p=sec.header.paragraphs[0]
font(p.add_run('天文学史与计算天文学     /     研究简报                                    行星运动规律的再发现'),9,False,'微软雅黑','456271')
p=sec.footer.paragraphs[0];p.alignment=1
f=OxmlElement('w:fldSimple');f.set(qn('w:instr'),'PAGE');p._p.append(f)
para('从第谷的观测到开普勒定律',19,True,True,3)
para('历史天文学知识如何影响无预训练符号回归的发现能力',13,True,True,14)
sub('摘要')
para('从地球上观测火星，只能直接测得它在天空中的方向。本文考察无预训练的符号回归算法能从这类观测中恢复哪些行星运动规律。去掉对地球和火星公转周期的显式约束后，拟合得到的火星周期随初值大幅变化。引入历史周期资料后，算法找到了椭圆，但太阳偏离焦点，等面积检验也未通过。我们随后结合多地观测重建六颗行星的日心轨迹。对最终的火星轨迹拟合一般二次曲线，太阳到最近焦点的距离为半长轴的 5.25%。将火星公转周期等分为 64 段后，各段扫过的面积变异系数为 1.11%。用幂律拟合六颗行星的周期与轨道尺度，得到的指数为 1.478。只有将指数限制为小整数比，搜索才选出 3/2。各轮实验同时调整了资料和模型，因而无法分离每种史料对结果的贡献。',11)
para('关键词　科学再发现　符号回归　第谷·布拉赫　开普勒定律　历史观测',10.5,True)
head('1　引言')
para('第谷用火星与恒星之间的角距记录火星在天空中的位置。即使测角毫无误差，沿同一条视线也有无数个空间位置与观测相符。要从这些记录判断火星沿什么曲线运行，就必须利用不同日期的观测来估计它与地球之间的距离。[1–3]')
para('火星的公转周期为比较不同日期的观测提供了线索。第谷虽然主张地球静止，但在他的体系中，火星等行星也绕太阳运行。[1] 早在 1543 年，哥白尼就记载了火星在约 79 年内发生 37 次会合。若取一年为 365.25 日，根据地球与火星的平均相对运动，可算出火星的公转周期约为 687 日。[2]')
para('开普勒研究火星轨道时，已有前人估算的周期可供参考。我们先检验算法能否从观测中自行估计周期，再把当时已有的周期估计引入模型，考察算法能从重建轨迹中找出哪些数学关系。')
head('2　材料与方法',True)
sub('2.1　从地心方向恢复日心位置')
para('我们以 Pafko 转录的 923 行火星记录为索引，校订后得到 222 个观测日期，其中 213 日纳入主分析。同夜的多次瞄准和据此计算的坐标可能重复反映同一次测量。为避免重复计权，我们按日期整理记录，在拟合时排除 60 个与同日读数相差不足 0.02° 的疑似重复赤纬值。早期取消周期约束的对照实验使用了去重前的数据。[3,4，C1–C2]')
para('设 E(t) 和 M(t) 分别为地球和火星相对于太阳的位置向量。地球上的观测者看向火星时，视线的单位向量为')
para('u(t) = [M(t) − E(t)] / ‖M(t) − E(t)‖。',12,False,True)
para('相隔约 687 日，火星回到接近原来的位置。此时地球已经移到另一处，因而两次观测从不同方向指向火星。我们选取九组这样的视线，求出每组中彼此最近的两点。实际观测间隔很少恰好等于一个周期，所以模型还估计了火星在这段时间差内的位移，用来修正交会位置。这样算出的距离依赖拟合轨迹，若再把它当作独立测距值，就会重复使用同一组证据。下文以地球参考轨道半径为长度单位。[C3]')
sub('2.2　历史观测对距离和周期的约束')
table('资料来源|进入分析的信息|主要作用\n第谷与法布里修斯 [3,4]|多星角距、坐标、太阳投影宽度|约束视线和地日距离变化\n巴比伦、东亚与阿拉伯记录 [5–7]|接近、会合及带方向的间距|限制不同时期的相对位置\n托勒密与马拉盖 [8,9]|外行星冲日、火星黄经黄纬|约束长期相位\n哥白尼与印度历算 [2,10]|各行星平均周期|提供周期软约束',[1.99,2.42,1.98])
para('1591 年，第谷用同一套拼接通道观测太阳投影。扣除孔宽后，投影净宽从 6 月 14 日的约 14.42 格增至 12 月 5 日的约 15.08 格。若太阳直径和仪器尺寸保持不变，投影净宽就与地日距离近似成反比。我们排除原文注明不可靠的一日，用其余八日的读数估计地日距离的变化。[3，C4]')
sub('2.3　轨道重建与符号回归')
para('我们用周期函数表示轨迹，地球展开到二阶，火星到四阶，其余行星到一阶。程序用鲁棒最小二乘法联合拟合各行星的观测，允许周期在历史估计值附近调整。拟合时不约束焦点位置或扫过的面积。轨迹确定后，程序枚举少数几项组成的多项式，用矩阵分解求系数，按误差和复杂度选式。我们预先选定了日心坐标、周期表示和候选项范围。[C3–C5]')
head('3　结果　从周期识别到面积关系',True)
sub('3.1　火星周期估计对初值的敏感性')
para('取消地球和火星周期的显式约束后，我们分四组完成了 32 次初值不同的拟合和 20 次按日期分段的留出检验。排除争议日期后，八次拟合给出的火星周期从 511.73 日到 1006.64 日不等。五折检验中，赤经和赤纬预测的均方根误差（RMS）中位数分别为 80.71° 和 19.08°。尽管沿用了太阳表、参考星和初值估计，拟合周期仍不稳定。[C2]')
sub('3.2　加入历史周期后得到的椭圆')
para('引入历史周期后，算法从第谷资料中选出的椭圆以太阳为中心。由于这条椭圆的两个焦点都偏离中心，该结果与第一定律不符。算法选出的运动关系也缺少时间间隔这一项。早期另一次拟合曾从 55 日的资料中得到面积关系式，但对留出观测的方向预测误差达 40.05′。[C2–C3]')
sub('3.3　补充观测后的焦点位置与等时面积')
para('最后两轮实验都使用了多地史料。末轮补入了 1585、1587、1591 和 1598 年的火星观测，以及金星、木星和土星的相对方向记录。以 x、y 表示火星在重建轨道平面上的坐标，符号回归从 815 个候选式中选出以下方程。[C4–C5]')
para('1 − 0.127820x − 0.429256x² − 0.431429y² ≈ 0',12,False,True)
table('评价指标|补充前|补充后\n太阳到最近焦点的距离（一般二次曲线）|0.2522|0.0806\n等时扇区面积变异系数|1.622%|1.106%\n九次冲日方向误差 RMS|30.42′|6.80′\n帕多瓦异地观测方向误差|77.48′|11.97′',[3.93,1.23,1.23])
para('表中统一用一般二次曲线拟合两轮轨迹。对末轮轨迹，这种方法给出的焦点偏差为 0.0806，占半长轴的 5.25%，径向均方根残差为 0.00131。若用上面的四项方程描述同一条轨迹，焦点偏差虽减至 0.0400，但径向均方根残差增至 0.01127。可见，拟合曲线的选择会影响焦点位置的估计。[C4–C5]',10.5)
para('在 5260 个候选式中，算法选出 x₁y₂ − 0.99999941y₁x₂ ≈ 0.02148112Δt。左端近似为两个位置向量的行列式，取其绝对值的一半就得到两点与太阳围成的三角形面积。我们在一圈轨道上等时取 4096 个点，每 64 个连续小三角形合成一个扇区。64 个扇区面积的标准差除以均值为 1.11%，反映了重建轨迹上等时扫过面积的波动。')
head('4　六颗行星能否给出第三定律',True)
para('要比较六颗行星的公转周期 T，先要用同一方法估计各自的轨道尺度 a。我们固定最终模型的轨道参数，在每颗行星的一圈轨道上等时取 2048 个点，以两点间最大距离的一半估计 a，再把地球的尺度定为 1。模型在估计六颗行星的周期时已使用历史周期资料。[C6]')
table('行星|相对尺度 a|周期 T（日）|留一预测（日）|相对误差\n'+'\n'.join(f"{n}|{float(r['a']):.4f}|{float(r['days']):.2f}|{float(r['pred']):.2f}|{float(r['error_pct']):+.2f}%" for n,r in zip(names,rows)),[.83,1.22,1.42,1.65,1.27])
doc.add_picture(str(base/'planet_scale.png'),width=Inches(6.32))
para('图 1　公转周期与轨道尺度的关系。横轴和纵轴均采用对数刻度。橙点表示六颗行星的重建结果，实线表示小整数比搜索选出的关系 T² ∝ a³。',10)
para('假设 T = K aᵇ，其中 K 为比例常数。在对数坐标下用最小二乘法拟合六个点，得到 b = 1.478。若只允许分子和分母均为 1 至 5 的互质正整数，指数 3/2 给出的对数残差最小，即 T² ∝ a³。我们每次留出一颗行星，用其余五颗重新选择指数并估计 K。六次都选中 3/2，但预测误差因行星而异。其中水星和木星的相对误差最大，分别为 −5.81% 和 +5.18%。')
para('取消幂律假设后，符号回归从 353 个候选式中选出了包含 a³、T²、aT² 和 T³ 的四项式。因此，精确恢复 3/2 这一指数依赖于搜索范围。六颗行星都参与了轨道重建，表中的留一误差只检验从五颗行星得到的关系能否预测第六颗的拟合周期。')
head('5　讨论与结论',True)
para('1591 年 6 月 8 日的冲日记录曾因偏差达 81.14′ 而被列为疑似离群点。我们保留这条记录，并补入 6 月 6、10、11 和 12 日的火星赤经等资料。重新拟合后，同一日期的偏差降至 6.95′。可见，当附近日期的观测稀少时，仅凭一次拟合的残差就剔除记录，可能误删有用的观测。帕多瓦的记录可供异地核对，但第谷同夜也有观测，两处资料的独立性有限。[3，C4]')
para('我们在分析结果后，才把上述发现归为前两条定律的近似恢复。按早期设定的严格标准，焦点偏差和面积检验并未全部达标。研究过程中，除补充多地史料外，我们也调整了轨迹的展开阶数、观测时刻和权重。因此，各轮之间的差异无法单独归因于资料来源，哥白尼时代的周期知识能支持哪些发现也有待单独检验。')
para('在给定日心坐标和历史周期的条件下，重建的火星轨迹最直接地显示了等面积关系。椭圆拟合也把太阳定位在一个焦点附近，但两种拟合方法给出的焦点偏差相差约一倍。对于第三定律，六颗行星给出的自由指数接近 3/2，精确的分数形式只在限定的小整数比搜索中出现。')
head('参考文献与史料')
refs=['[1] Rabin S. Nicolaus Copernicus. Stanford Encyclopedia of Philosophy. plato.stanford.edu/entries/copernicus/.','[2] Copernicus N. De revolutionibus orbium coelestium. Nürnberg, 1543, V. Internet Archive, nicolaicopernici00cope_1.','[3] Brahe T. Opera Omnia. Dreyer J L E 编，卷 V、X–XIII，尤见 XII 卷 142–144、296–297、453–460 页。对照 Scott Weisman 英译 Thesaurus Observationum，卷 I–IV。','[4] Pafko W. Visualizing Tycho Brahe’s Mars Observations. www.pafko.com/tycho/observe.html，数据表 mars.xls。','[5] Sachs A J, Hunger H. Astronomical Diaries and Related Texts from Babylonia, I–III. ORACC ADSD 转录，镜像 github.com/tingyuansen/Babylonian_Dating。','[6] 《宋史》卷五十六《天文志》；《高丽史》卷四十七至四十九；《日本书纪》卷三十，持统六年七月辛酉。维基文库转录本。','[7] Ibn Yūnus. Le Livre de la grande Table Hakémite. Caussin 译。Al-Battānī. Opus astronomicum. Nallino 编译。馆藏编号见附录。','[8] Ptolemy. Almagest. Toomer G J 译，X.7、XI.1、XI.5。Verbunt F, van Gent R H. Astronomy & Astrophysics, 2012, 544, A31. DOI 10.1051/0004-6361/201219596.','[9] Mozaffari S M. Muḥyī al-Dīn al-Maghribī’s Measurements of Mars at the Maragha Observatory. Suhayl, 2019, 16–17，表 1–2。DOI 10.1344/suhayl2019.16-17.5.','[10] Burgess E 译. Translation of the Sûrya-Siddhânta. Journal of the American Oriental Society, 1860, 6，第 I 章第 29–32、37 节。']
for v in refs:para(v.replace('；','，'),9.5,space=3)
head('附录　代码与数据索引',True)
para('正文中的 C1–C6 对应以下程序和数据，路径均从项目根目录算起。程序用 Python 编写，数值计算和数据整理使用 NumPy、SciPy 和 pandas，历法转换使用 lunar_python。符号回归程序直接从数据中搜索隐式多项式，无需预训练模型。')
for a,b in [('C1　观测转录与筛选','stage6/curate.py、stage6/v2.py、stage8/prepare_weighted.py。资料分类和校订见 data/D4_v2/README.md 与 issue_review.csv。'),('C2　周期与历史对照','stage7/history.py、stage8/masked_fit.py、stage8/validation_study.py。服务器原始记录见 results/stage8/validation_server/runs.csv。对照使用去重前的版本，归档代码在 validation_results_ascii/kepler_validation_server/stage8/。'),('C3　多地观测的联合拟合','stage5/reconstruct.py、stage11/gather.py、joint.py、world.py、extend.py、targeted.py。跨周期配对见 results/targeted/pairs.csv。'),('C4　补充观测与跨阶段比较','stage11/radial.py、diagnose_targeted.py、opposition_review.py。阶段 15 的 sources.csv、projections.csv、superseded.csv 和 compare.csv 分别记录来源、投影、被替换的记录和统一拟合结果。'),('C5　符号搜索与几何解释','stage7/compact.py、stage34/evaluate.py、stage11/targeted.py。结果在 results/stage15/fit.json。其中 stats.geometry.focus_au 对应稀疏方程。正文表格采用 compare.csv 的 focus_scaled。两者都以地球参考轨道半径为单位，角度观测本身无法确定绝对距离。'),('C6　跨行星尺度检验','stage11/period_scale.py 读取 results/stage15/fit.json 与 stage34/config.json，输出 results/stage15/third.csv。仅执行关系搜索，不重拟合轨道。')]:
    sub(a);para(b,10.5,space=5)
sub('数字馆藏与复核范围')
para('Internet Archive 标识符包括 NoticesEtExtraitsDesMss1799、nallino-al-battini-opus-astronomicium-pars-1-3-1899、ptolemys-almagest-toomer、surya-siddhanta-english-translation-ebenezer-burgess。星表使用 VizieR J/A+A/544/A31 的历史黄道坐标。',10)
para('利用归档的轨道系数即可复算第三定律的检验结果。若从原始史料重新整理观测数据，需另行取得相应的转录文本和中间存档。',10)
doc.save(base/'kepler-study.docx')
