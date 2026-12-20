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
para('若把四百年前的观测交给一个没有预训练知识的算法，它能走到哪一步？本研究用历史角度记录重建日心轨迹，再让符号回归搜索数学关系。取消地球与火星周期的显式约束后，模型未能稳定恢复火星周期。给定哥白尼时代可用的周期后，模型识别出椭圆候选，但太阳焦点和等面积条件均未通过当轮检验。综合多地史料并补充关键轨道方位后，火星轨迹的一般椭圆拟合显示，太阳至最近焦点的距离约为半长轴的 5.25%，等时扇区面积的变异系数为 1.11%。六颗行星的周期与轨道尺度呈近似幂律，自由拟合指数为 1.478。结果支持在明确先验下近似重发现行星运动规律。各阶段同时改变了资料和算法，尚无法认定某一种资料组合是成功的必要条件。',11)
para('关键词　科学再发现　符号回归　第谷·布拉赫　开普勒定律　历史观测',10.5,True)
head('1　引言')
para('第谷记录的是行星在天空中的方向。要判断火星是否沿椭圆运行，还得知道一条视线上哪个位置属于火星。同一晚即使把角度测得很准，也不能直接读出这个距离。开普勒面对的第一个难题，便是如何把不同夜晚的方向连成一条空间轨迹。[1–3]')
para('第谷拒绝地球绕太阳公转，却在自己的体系中让火星等行星绕太阳运行。[1] 因此，不能从他反对哥白尼推断他无法使用火星的周期。哥白尼在 1543 年列出火星约 79 年发生 37 次会合的资料。取年长 365.25 日，用平均相对运动换算，可得火星周期约 687 日。这项知识早于椭圆与面积定律。[2]')
para('据此，研究将“能否自行识别周期”和“知道周期后能否发现轨道规律”分开。前者考察现有资料与优化算法能提供多少信息，后者更接近开普勒可以借用前人知识的历史条件。')
head('2　材料与方法',True)
sub('2.1　从地心方向恢复日心位置')
para('以 Pafko 的 923 行火星转录为索引，校订后得到 222 个工作日签。主分析保留 213 日。重复瞄准、当夜读数和归算坐标可能源自同一测量，因此按日期归组，并屏蔽 60 条与同日读数相差小于 0.02° 的疑似重复赤纬。较早的无周期对照在这一步之前完成。[3,4；C1–C2]')
para('设 E(t) 和 M(t) 为地球和火星相对太阳的位置。从地球看向火星的单位向量为')
para('u(t) = [M(t) − E(t)] / ‖M(t) − E(t)‖。',12,False,True)
para('相隔约 687 日，火星回到相近的轨道位置，地球却处在另一方位。模型利用九组这样的观测视线，计算最接近的两个空间点，并修正观测间隔偏离整周期产生的位移。距离以地球参考轨道半径为单位。修正用到了模型估计的位移，因此交会距离不能再作为独立测距证据。[C3]')
sub('2.2　哪些史料补足了距离与时间信息')
table('资料来源|进入分析的信息|主要作用\n第谷与法布里修斯 [3,4]|多星角距、坐标、太阳投影宽度|约束视线和地日距离变化\n巴比伦、东亚与阿拉伯记录 [5–7]|接近、会合及带方向的间距|限制不同时期的相对位置\n托勒密与马拉盖 [8,9]|外行星冲日、火星黄经黄纬|约束长期相位\n哥白尼与印度历算 [2,10]|各行星平均周期|提供周期软约束',[1.99,2.42,1.98])
para('第谷在 1591 年用同一组拼接通道测量太阳投影。扣除孔宽，6 月 14 日的净宽约 14.42 格，12 月 5 日约 15.08 格。若太阳直径和仪器几何保持不变，投影越宽，地日距离越短。模型使用八日读数估计相对变化，排除一日原文标为不可靠的测量。[3；C4]')
sub('2.3　把轨道拟合与公式搜索分开')
para('程序以周期函数表示轨迹，用鲁棒最小二乘联合拟合。地球取二阶、火星四阶，其余行星一阶。随后从重建轨迹搜索隐式多项式。目标函数不奖励焦点重合或面积守恒。现代优化与矩阵分解承担计算工作，日心坐标、周期性和算子范围属于人为提供的结构假设。[C3–C5]')
head('3　结果　从周期识别到面积关系',True)
sub('3.1　去掉周期约束后，解随初值改变')
para('四种资料处理方案共完成 32 次多初值拟合和 20 次日期块留出。排除争议日期的一组中，八次拟合的火星周期为 511.73–1006.64 日。五折留出赤经和赤纬 RMS 的中位数分别为 80.71° 和 19.08°。该组仍使用太阳表、参考星和既有初值，结果说明这一算法未能稳定识别周期。[C2]')
sub('3.2　给定周期后，能画出椭圆，仍要找到太阳')
para('在第谷资料与历史周期结合的实验中，模型得到以太阳为中心的椭圆候选。偏心椭圆的中心与焦点分离，因而仅有椭圆形状尚不满足第一定律。该轮首选运动关系还缺少时间间隔。另一组较早的 55 日拟合曾出现面积式，留出方向误差却达到 40.05′。公式出现和可靠恢复是两种证据。[C2–C3]')
sub('3.3　加入关键方位后，两项偏差同时下降')
para('最后两轮都使用多地区史料。末轮补入 1585、1587、1591、1598 年火星观测弧，以及金星、木星、土星提供的相对方向。形状搜索在 815 个候选中选出下式，其中 x、y 为火星在重建轨道平面上的坐标。[C4–C5]')
para('1 − 0.127820x − 0.429256x² − 0.431429y² ≈ 0',12,False,True)
table('同一评价方法下的指标|补充前|补充后\n一般椭圆拟合的太阳焦点偏差|0.2522|0.0806\n等时扇区面积变异系数|1.622%|1.106%\n九次冲日方向误差 RMS|30.42′|6.80′\n帕多瓦异地观测方向误差|77.48′|11.97′',[3.93,1.23,1.23])
para('表中焦点偏差采用统一的一般二次曲线拟合。上面的稀疏公式给出较小的焦点偏差 0.0400，但径向残差较大，说明焦点估计对曲线选择仍然敏感。',10.5)
para('面积搜索在 5260 个候选中选出 x₁y₂ − 0.99999941y₁x₂ ≈ 0.02148112Δt。左端接近两位置向量的行列式，其绝对值的一半是三角形面积。每个公转周期取 4096 个等时点，累加为 64 个等时扇区，所得 1.11% 衡量轨迹内的面积波动。')
head('4　六颗行星能否给出第三定律',True)
para('第三定律提出的是行星之间的关系。用最终模型保存的系数，在每颗行星的一周内取 2048 个等时点，以最长弦的一半作为轨道尺度 a，并取地球尺度为 1。六个周期 T 已受到历史周期资料约束。以下为事后分析，原轨道参数保持不变。[C6]')
table('行星|相对尺度 a|周期 T（日）|留一预测（日）|相对误差\n'+'\n'.join(f"{n}|{float(r['a']):.4f}|{float(r['days']):.2f}|{float(r['pred']):.2f}|{float(r['error_pct']):+.2f}%" for n,r in zip(names,rows)),[.83,1.22,1.42,1.65,1.27])
doc.add_picture(str(base/'planet_scale.png'),width=Inches(6.32))
para('图 1　六颗行星的周期与轨道尺度。两轴均用对数刻度。橙点为联合重建值，实线表示限定小整数比搜索选出的 T² ∝ a³。',10)
para('令 T = K aᵇ，对数最小二乘给出 b = 1.478。进一步将指数限定为分子、分母均为 1 至 5 的互质正整数之比，以对数残差最小为准，全部六点及逐一去掉一颗行星后的六次搜索均选出 3/2，即 T² ∝ a³。表中相对误差按留一预测与原拟合周期之差计算。')
para('放开幂律形式后，原有搜索器在 353 个候选中选择了包含 a³、T²、aT² 和 T³ 的四项式。第三定律因此获得有条件的支持。留一只发生在关系搜索阶段，六颗行星都参与过上游重建，不能把表中的预测当成对未知行星的盲测。')
head('5　讨论与结论',True)
para('1591 年 6 月 8 日是最能说明问题的一晚。旧模型与冲日表相差 81.14′，一度被视为疑似离群点。补入 6 月 6、10、11、12 日的赤经等记录后，同一偏差降至 6.95′。仅凭早期残差删除这个日期，会掩盖模型在该方位缺少信息的问题。帕多瓦的记录来自另一地点，但第谷同夜也有观测，仍不构成完全独立的盲测。[3；C4]')
para('本研究把前两条定律的近似恢复认定为探索性有效结果。该判断在观察结果后作出，早期更严格的焦点与面积阈值仍未全部满足。跨地区资料使多行星联合重建成为可能，但早期与后期还改变了轨迹阶数、时刻处理及观测权重。无法从这些比较中断言必须汇集世界各地资料，也无法给哥白尼知识单独划定只能发现第一定律的上限。')
para('可以确定的是，历史周期帮助模型确定何时比较，跨年视线帮助确定行星在哪里，连续观测帮助判断运动有多快。跨行星规律还需要可比的距离尺度。每一步的证据强度不同，其中等面积关系具有直接的代数对应，太阳焦点仍有可测偏差，第三定律的恢复则依赖幂律假设。')
head('参考文献与史料')
refs=['[1] Rabin S. Nicolaus Copernicus. Stanford Encyclopedia of Philosophy. plato.stanford.edu/entries/copernicus/.','[2] Copernicus N. De revolutionibus orbium coelestium. Nürnberg, 1543, V. Internet Archive, nicolaicopernici00cope_1.','[3] Brahe T. Opera Omnia. Dreyer J L E 编，卷 V、X–XIII，尤见 XII 卷 142–144、296–297、453–460 页。对照 Scott Weisman 英译 Thesaurus Observationum，卷 I–IV。','[4] Pafko W. Visualizing Tycho Brahe’s Mars Observations. www.pafko.com/tycho/observe.html，数据表 mars.xls。','[5] Sachs A J, Hunger H. Astronomical Diaries and Related Texts from Babylonia, I–III. ORACC ADSD 转录，镜像 github.com/tingyuansen/Babylonian_Dating。','[6] 《宋史》卷五十六《天文志》；《高丽史》卷四十七至四十九；《日本书纪》卷三十，持统六年七月辛酉。维基文库转录本。','[7] Ibn Yūnus. Le Livre de la grande Table Hakémite. Caussin 译。Al-Battānī. Opus astronomicum. Nallino 编译。馆藏编号见附录。','[8] Ptolemy. Almagest. Toomer G J 译，X.7、XI.1、XI.5。Verbunt F, van Gent R H. Astronomy & Astrophysics, 2012, 544, A31. DOI 10.1051/0004-6361/201219596.','[9] Mozaffari S M. Muḥyī al-Dīn al-Maghribī’s Measurements of Mars at the Maragha Observatory. Suhayl, 2019, 16–17，表 1–2。DOI 10.1344/suhayl2019.16-17.5.','[10] Burgess E 译. Translation of the Sûrya-Siddhânta. Journal of the American Oriental Society, 1860, 6，第 I 章第 29–32、37 节。']
for v in refs:para(v.replace('；','，'),9.5,space=3)
head('附录　代码与数据索引',True)
para('下表使用项目根目录下的相对路径。正文的 C1–C6 标记对应具体程序和结果。项目使用 Python、NumPy、SciPy 和 pandas，历法转换使用 lunar_python。公式搜索为自编的稀疏隐式回归，未调用预训练模型。')
for a,b in [('C1　观测转录与筛选','stage6/curate.py、stage6/v2.py、stage8/prepare_weighted.py。资料分类和校订见 data/D4_v2/README.md 与 issue_review.csv。'),('C2　周期与历史对照','stage7/history.py、stage8/masked_fit.py、stage8/validation_study.py。服务器原始记录见 results/stage8/validation_server/runs.csv。对照使用去重前的版本，归档代码在 validation_results_ascii/kepler_validation_server/stage8/。'),('C3　几何与跨来源约束','stage5/reconstruct.py、stage11/gather.py、joint.py、world.py、extend.py、targeted.py。跨周期配对见 results/targeted/pairs.csv。'),('C4　关键观测与统一诊断','stage11/radial.py、diagnose_targeted.py、opposition_review.py。阶段 15 的 sources.csv、projections.csv、superseded.csv 和 compare.csv 分别记录来源、投影、替代项和同口径诊断。'),('C5　符号搜索与几何解释','stage7/compact.py、stage34/evaluate.py、stage11/targeted.py。结果在 results/stage15/fit.json。geometry 中的 focus_au 使用归一化尺度，不能据角位置独立确定绝对距离。'),('C6　跨行星尺度检验','stage11/period_scale.py 读取 results/stage15/fit.json 与 stage34/config.json，输出 results/stage15/third.csv。仅执行关系搜索，不重拟合轨道。')]:
    sub(a);para(b,10.5,space=5)
sub('数字馆藏与复核范围')
para('Internet Archive 标识符包括 NoticesEtExtraitsDesMss1799、nallino-al-battini-opus-astronomicium-pars-1-3-1899、ptolemys-almagest-toomer、surya-siddhanta-english-translation-ebenezer-burgess。星表使用 VizieR J/A+A/544/A31 的历史黄道坐标。',10)
para('配套归档提供分析代码、冻结系数、汇总与来源索引，可复核第三定律分析。从原始资料开始的完整历史重建另需原项目中的转录文本和中间存档。',10)
doc.save(base/'kepler-study.docx')
