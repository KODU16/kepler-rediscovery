"""Typeset the frozen model and independent law diagnostics using the original study layout."""
from pathlib import Path
import csv
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

base = Path(__file__).resolve().parent
out = base.parent/'reports'
def rows(name):
    with (base/'exploration'/(name+'.csv')).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


doc = Document(out/'kepler-study.docx')
# Keep the existing page dimensions, running title and page numbers.
body = doc._element.body
for el in list(body):
    if el.tag!=qn('w:sectPr'):
        body.remove(el)
def put(p,text,size,bold=False,color='181E22'):
    r=p.add_run(text)
    r.font.name='Times New Roman'
    r._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'微软雅黑' if bold else '宋体')
    r.font.size=Pt(size)
    r.bold=bold
    r.font.color.rgb=RGBColor.from_string(color)
def para(text,size=11.5,style='Normal',new=False):
    p=doc.add_paragraph(style=style)
    fmt=p.paragraph_format
    fmt.space_before=Pt(0)
    fmt.space_after=Pt(7)
    fmt.page_break_before=new
    fmt.line_spacing=Pt(size*1.58)
    put(p,text,size,style!='Normal','000000' if style=='Title' else '244D58' if style!='Normal' else '181E22')
    if style=='Title':
        borders=OxmlElement('w:pBdr')
        edge=OxmlElement('w:bottom')
        edge.set(qn('w:val'),'nil')
        borders.append(edge)
        p._p.get_or_add_pPr().append(borders)
def table(data,widths):
    t=doc.add_table(rows=0,cols=len(widths))
    t.autofit=False
    for c,w in zip(t.columns,widths):
        c.width=Inches(w)
    for j,values in enumerate(data):
        for i,(c,v) in enumerate(zip(t.add_row().cells,values)):
            c.width=Inches(widths[i])
            p=c.paragraphs[0]
            p.alignment=1 if i else 0
            p.paragraph_format.space_before=Pt(3)
            p.paragraph_format.space_after=Pt(3)
            p.paragraph_format.line_spacing=Pt(16)
            put(p,v,10.5,j==0)
            bg=OxmlElement('w:shd')
            bg.set(qn('w:fill'),'DCE9EC' if not j else 'F1F5F6' if j%2 else 'FFFFFF')
            c._tc.get_or_add_tcPr().append(bg)
    para('',2)

# Each table uses the same frozen model unless it explicitly compares alternatives.
summary=rows('laws_summary')
model=next(r['case'] for r in summary if r['selected']=='True')
assert model=='joint'
def group(name):
    return [r for r in rows(name) if r['case']==model and r['fold']=='-1']
planets=group('laws_bodies')
scales={r['body']:r for r in group('laws_scales')}
cn=dict(zip([r['body'] for r in planets],['水星','金星','地球','火星','木星','土星']))
def h(text):
    para(text,13,'Heading 1')
def page(text):
    para(text,16,'Heading 1',True)
para('历史观测中的六行星轨道与开普勒定律',17,'Title')
para('以 1600 年前的观测和平均运动资料为基础的联合几何重建',11)
h('摘要')
para('六颗行星的观测能在多大程度上约束轨道形状与运动规律？本研究允许周期和轨迹共同调整，先以留出年份的观测选择模型，再检验三条定律。火星最近焦点距太阳为半长轴的 1.145%，等时面积相对极差为 0.582%。六星周期与轨道尺度的 19 个小整数比例中，3/2 次幂最吻合。火星的面积关系较为稳定，焦点位置对观测年份敏感，土星对周期比例的偏离最大。')
h('1　观测与周期试算')
para('哥白尼的会合次数与历时为六个周期提供初值。以儒略历 1582 年元旦为起点，把地球主圆半径定为 1。太阳与行星的直接资料含 609 项单体量和 14 项天体间角距。水星资料包括哥白尼转引的三次纽伦堡观测。另有东亚 391 条和巴比伦 2 条事件，覆盖五颗地外行星的十种两两组合。')
para('将相犯近似为球面接近，相合近似为黄经接近，试取 1° 容差。利用月份和干支限定日期，取候选窗口内最小的超限量。巴比伦记录只保留方向或近距信息。这些窗口不确定真实观测日，满足事件的数量也不能直接解释为准确率。')
para('各行星由偏心主圆和双速顺行小圆表示。火星另有同速逆行与三倍速顺行小圆。程序轮流调整六星轨迹与周期，比较直接观测绝对角差和加权事件超限量之和。地球位置变化会影响所有地心方向。周期以历史值为中心逐次试调，未从无周期信息的观测中独立求解。')
h('2　模型选择')
para('把六星同一年的观测放入同一组，按年份与 1582 之差除以 3 的余数分组。八次太阳投影宽度均在 1591 年，始终用于仪器尺度校准。其余 615 项各留出一次。各组重新拟合起点，按留出绝对角差总和除以 615 选择可调周期模型。历史事件始终参加训练。')
para('最终模型 joint 采用全部 393 条事件，事件权重为 0.1。用全部 623 项直接观测重算后，平均绝对角差为 9.89′，89 条事件满足试设条件。三个检验组兼用于选择方案，尚无额外盲测样本。',11)
page('3　冻结后的周期与轨道尺度')
para('统一保存六星的相位、主圆、附加圆、倾角、节点及周期后，再从每条轨迹独立取样。下表的尺度为 360 个等时点间最长弦的一半，以地球为 1。留年误差按各天体对应的直接观测量统计。周期保留位数用于复算，不代表历史观测精度。')
data=[['行星','初始周期（日）','拟合周期（日）','尺度','留年误差']]
for r in planets:
    data.append([cn[r['body']],f"{float(r['initial']):.4f}",f"{float(r['period']):.6f}",f"{float(scales[r['body']]['scale']):.5f}",f"{float(r['cv_mae']):.2f}′"])
table(data,[.75,1.55,1.75,1.1,1.2])
para('与同权重的固定周期对照相比，满足条件的事件从 56 条增至 89 条，平均超限量从 5.69° 降至 4.88°。六星合并留年角差从 26.39′ 增至 28.07′。两组留年预测改善，第三组从 45.15′ 增至 51.51′。调节周期提高了古代事件的符合程度，未提高整体留年预测精度。')
h('4　第一定律的几何检验')
para('每条轨迹取 720 个等时点，先令两焦点重合，再允许两点自由分离，比较到两点的距离和极差。太阳不参与焦点选择。火星的极差从 0.016993 降到 0.002283，降低 86.56%。拟合半长轴为 1.526018，长轴与太阳至中心连线的夹角为 0.678°。')
para('火星椭圆中心为（−0.120374，0.074658），最近焦点约为（0.015753，−0.007556）。其到太阳的距离占半长轴的 1.145%。按主圆尺度调整搜索步长后为 1.247%。三次按年份重建的偏差分别为 14.82%、4.40% 和 0.83%，表明整条轨迹的椭圆近似比焦点与太阳重合更容易辨认。')
para('此前固定四颗参照行星、采用 197 条事件的实验曾得到 0.593% 和 19.83′。后者是火星留年角差，单凭绝对误差不能判定系统偏差增大。更早的比较与本次六星同时留年所用样本不同。',11)
page('5　第二定律的面积检验')
para('取相邻等时点的平均日心半径 r 与转角 Δθ，比较 r 的 0 至 4 次幂乘以 Δθ 后的相对极差。再用太阳和两个端点构成的小三角形直接求面积，每 12 个相加，得一周 60 个等时扇区。相对极差为最大值与最小值之差除以均值。')
table([['火星半径幂次','0','1','2','3','4'],['相对极差']+[f"{float(r['relative_range_pct']):.3f}%" for r in group('laws_turns') if r['body']=='Mars']],[1.35,1,1,1,1,1])
para('火星平方项的相对极差为 0.584%，独立用三角形加总得到的面积相对极差为 0.582%，单个扇区距平均面积的最大相对偏差为 0.319%。三次留年重建均选出平方项，面积极差分别为 7.60%、2.99% 和 0.77%。两种检验使用同一轨迹，不能视为独立观测。')
h('六颗行星的三项检验')
data=[['行星','焦点偏差','最优幂次','面积极差','归一化 T²/a³']]
for r in planets:
    data.append([cn[r['body']],f"{float(r['focus_pct']):.3f}%",r['best_power'],f"{float(r['area_range_pct']):.3f}%",f"{float(scales[r['body']]['square_cube']):.4f}"])
table(data,[.8,1.3,1.15,1.3,1.8])
para('地球面积最接近恒定，但拟合长轴与日心方向接近垂直。金星也选出平方项，面积极差仍达 17.49%。六星中仅三颗选出平方项。轨道形状、焦点和运动快慢应分开判断。土星的焦点偏差在调整试算网格后为 12.21%，对搜索尺度较敏感。')
h('6　第三定律的比例检验')
para('在 1 至 5 的互质正整数中枚举 19 对 m、n，以逐次开方求 T/a 的相应幂比，即 T ÷ (aᵐ)⁽¹⁄ⁿ⁾。六星最大值除以最小值越接近 1，比例越一致。3/2 以 1.1334 排第一，5/3 以 1.5827 排第二。上表直接列出平方与立方之比，二者的离散指标不同。')
page('7　模型比较与结论')
para('以下各组均先按观测试算，再检验三条定律。焦点偏差与面积相对极差取火星值，比例离散比取六星 T ÷ a³ᐟ² 的最大值与最小值之比。各组均在完整样本上选中 3/2。')
labels={'joint':'最终模型','fixed':'固定周期','wide':'扩展五星小圆','equal':'事件等权','light':'事件权重 0.01','subset':'仅火星相关事件'}
data=[['方案','留年角差','焦点偏差','面积极差','比例离散比']]
for r in summary:
    data.append([labels[r['case']],f"{float(r['held']):.2f}′",f"{float(r['focus']):.3f}%",f"{float(r['area']):.3f}%",f"{float(r['ratio']):.4f}"])
table(data,[1.75,1.15,1.12,1.12,1.21])
para('扩展组将火星的两个附加小圆也用于水星、金星、木星与土星。仅火星相关事件组取 197 条。其余各组使用 393 条。除等权和权重 0.01 两组外，事件权重均为 0.1。不同方案的单项最低值不能合并成同一模型的性能。')
h('稳健性与可支持的结论')
para('冻结六星后，每次在比例比较中去掉一颗，六次均选中 3/2。去掉土星时离散比降至 1.0309。若重新按年份拟合六星，三组依次选中 3/2、5/3、3/2。周期初值来自历史历算，尺度与周期由同一批资料约束，故该结果支持候选比例的辨识，不能证明两者由相互独立的数据推导而来。')
para('同一模型对火星给出近似椭圆、靠近太阳的焦点和近似相等的等时面积。第二定律的火星平方项在留年重建中最稳定。第三定律在六星完整样本上得到支持。第一定律的太阳焦点条件随年份变化较大，目前无法把火星结果推广为六星均已验证。')
h('资料与复现')
para('哥白尼《天体运行论》第五卷，第谷《观测全集》及 Pafko 火星转录，《宋史》卷五十六、《高丽史》卷四十七至四十九、《日本书纪》卷三十，巴比伦天文日记 X102620、X301342。运行 final_fit.py 选模，final_verify.py 重放观测，final_laws.py 检验规律。模型参数保存在 final_model.json。',10.5)
doc.save(out/'kepler-final.docx')
