"""Typeset the 1600-cutoff study. Run after strict/run.py and strict/check.py."""
from pathlib import Path
from docx import Document
from docx.shared import Pt,Inches,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH
base=Path(__file__).resolve().parent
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

para('以 1600 年为知识截止点的六行星几何重建',13,True,True,14)
sub('摘要')
para('把火星放在天空中的正确方向，与确定它到太阳的距离，是两个难度不同的问题。本文以第谷等人的测量和哥白尼的平均运动资料为基础，限制程序仅用算术、三角表、圆周构造和逐次试算。计算机自动比较候选关系，不调用引力理论、现代星历或先前拟合的参数。对重建的火星轨迹，双焦点距离和比单中心距离更稳定，但太阳距最近焦点仍有半长轴的 12.50%。在五种半径幂次中，半径平方与等时转角的乘积变化最小。六颗行星的周期与轨道尺度在小整数比搜索中选出 3/2。结果显示，有限的历史几何知识足以识别若干近似关系，尚不足以在本实验中完整恢复三条定律。')
para('关键词　历史天文学　自动关系搜索　几何重建　火星　周期',10.5,True)
head('1　历史条件与问题')
para('第谷不接受地球公转，但他的体系允许火星围绕太阳运动。因而，反对日心说并不意味着不能利用火星周期。[1] 哥白尼在《天体运行论》第五卷记载，约 79 年内地球相对火星赶过 37 圈。按年长 365.25 日和表中日数修正计算，得到约 687 日的周期。[2] 本研究把周期列为给定知识。')
para('历史资料可以借助后出的校勘版和转录表读取。允许进入求解的内容限于当时的观测、归算值和已有数学工具。晚出的理论、现代行星位置以及用目标公式生成的坐标均不得用于确定参数。现代程序承担批量算术和候选排序。候选族与试算步长由研究者选择，因而实验考察的是受限搜索能力。')
para('本轮不重做取消周期条件的旧实验。旧实验还使用现代数值方法，不能与本轮直接比较或证明第谷资料在原则上不足。')
head('2　观测与计算方法',True)
sub('2.1　保留哪些观测')
para('从第谷全集、法布里修斯附录和火星转录表取得 288 个工作日签的 551 项数值。[3,4] 其中火星 326 项，太阳方向与投影 135 项，水、金、木、土四星合计 90 项。这里的日签指历史记录中的日期标签。一个日签可能含多次观测，也可能包含同一组测量的归算值。')
para('同日优先采用有钟刻的归算坐标。缺完整坐标时，按观测量分别比较赤纬和恒星角距。仅有转录赤纬时，使用日期未冲突的原值并按日取算术平均。时刻不明者近似放在正午。定向补录沿用此前研究已找到的史料，因此不能排除人工选材偏好。')
sub('2.2　用圆周构造和试算代替现代轨道求解')
para('取地球主圆半径为 1。先由太阳方向和同一拼接通道的八日投影宽度约束地球运动。太阳投影扣去孔宽后，使用相似三角形给出的反比关系。仪器的共同尺度由这些投影测量估计。')
para('对每颗行星，允许主圆有中心偏移，并附加一个同向、每周转动两次的小圆。再用倾角与节点方向把运动放入空间。按日数及已知周期计算转角，用三角表逐项相加、相减，得到预测方向。这个圆周组合属于研究者选定的几何假设，对轨道形状有先验影响。')
para('程序先枚举主圆半径和每隔 5° 的起始方位，再逐项试改圆心、小圆与轨道方向，保留使绝对角差之和更小的取值。每轮把试算步长减半，共 11 轮。行星依次计算，已确定的地球轨迹不再回调。此法不保证找到所有可能构造中的最佳解。')
sub('2.3　历史范围与档案核对')
para('未以现代朔望算法推算东亚记录的日期，也未替巴比伦残缺日记指定观测日。能用儒略历日数核对的较早资料另列 27 项，包括马拉盖归算量、托勒密冲日、阿拉伯记录和帕多瓦异地观测。它们不参与选参。[5–7]')
head('3　火星的轨道形状与面积',True)
sub('3.1　椭圆能否同时解释轨道与太阳的位置')
para('对一周取 720 个等时点，比较两种古典几何构造。第一种寻找一个点，使各位置到它的距离尽量相等。第二种寻找两个点，使到两点的距离和尽量相等。为便于比较，单中心情形也把距离加两遍。试算时不限定任何焦点在太阳处。[8]')
table('几何量|重跑结果\n单中心双倍距离的最大值与最小值之差|0.012187\n双焦点距离和的最大值与最小值之差|0.001217\n由距离和估得的半长轴|1.53025\n太阳到最近焦点的距离|0.19131\n焦点偏差占半长轴比例|12.50%',[4.85,1.54])
para('双焦点构造可将距离和的变化缩小约九成，但它也有更多可调参数。太阳并未与所得焦点重合。结果仅支持椭圆近似，第一定律的完整条件没有通过。')
sub('3.2　等时转角与半径的关系')
para('对相邻两点取平均日心半径 r 和转角 Δθ，枚举 r 的零至四次幂，比较 rᵏΔθ 的极差与均值之比。')
table('幂次 k|0|1|2|3|4\n相对极差|37.65%|17.90%|4.21%|20.92%|39.22%',[1.34,1.01,1.01,1.01,1.01,1.01])
para('平方项最稳定。再用两边及其夹角计算小三角形面积，每 12 份相加得到一个等时扇区。一周 60 个扇区中，最小面积为 0.11959，最大为 0.12473，最大比最小高 4.29%。这个比例与旧研究的变异系数定义不同。')
para('这些点来自圆周构造的重建轨迹，不能当作 720 次独立观测。面积的变化既受历史角度误差影响，也受圆周构造和时间归算影响。')
head('4　行星间的比例与研究结论',True)
para('每条轨道取 360 个等时位置，以最长弦之半估计轨道尺度 a，令地球尺度为 1。枚举 1 至 5 以内互质的正整数 m、n，逐次试开 n 次方，比较 T 与 aᵐ 的 n 次方根之比。以六个比值中最大与最小之商作为不一致程度。')
table('行星|给定周期（日）|相对尺度|留一周期误差\n水星|87.9716|0.4120|+12.19%\n金星|224.6968|0.7134|−2.09%\n地球|365.2500|1.0000|+0.38%\n火星|686.9676|1.5298|+1.10%\n木星|4332.8131|5.1652|−0.88%\n土星|10758.9158|9.0454|−8.82%',[1.12,1.9,1.55,1.82])
para('19 个候选中，m = 3、n = 2 时比值之商最小，为 1.189。由此得到 T² 与 a³ 近似成正比。省略任意一颗行星后其余五颗仍选出相同指数。只能说它在这组候选中表现最好。周期已参与上游轨迹计算，留一检验限于比例选择。')
sub('4.1　误差与外推')
para('1591 年帕多瓦记录没有进入求解，方向差为 16.75′。托勒密时代的九次冲日若按固定平均周期跨千年外推，最大偏差约 29°。同夜异地观测和千年外推回答不同的问题。短期近似成立不能保证跨时代预测准确。')
sub('4.2　结论')
para('在给定历史周期、日心表示和圆周组合的条件下，程序识别出椭圆近似、等面积倾向和周期尺度的简单比例。太阳焦点仍有明显偏差。实验支持有限候选中的自动辨识，不能据此断言已经从观测独立推导出全部三定律，也不能据此确定哪些文明的资料必不可少。')
head('参考文献与程序说明',True)
for line in ['[1] Rabin S. Nicolaus Copernicus. Stanford Encyclopedia of Philosophy. https://plato.stanford.edu/entries/copernicus/。用于历史背景。','[2] Copernicus N. De revolutionibus orbium coelestium. Nürnberg, 1543, V. 馆藏标识 nicolaicopernici00cope_1。会合次数与年数修正见项目历史周期表。','[3] Brahe T. Opera Omnia. Dreyer J L E 编，卷 V、X–XIII。参照 Scott Weisman 英译 Thesaurus Observationum，卷 I–IV。太阳投影见译本卷 XII，第 319–343 页。','[4] Pafko W. Visualizing Tycho Brahe’s Mars Observations. https://www.pafko.com/tycho/observe.html。取工作表原行号及数值列。','[5] Ptolemy. Almagest. Toomer G J 译，X.7、XI.1、XI.5。仅取历史冲日记录。','[6] Mozaffari S M. Muḥyī al-Dīn al-Maghribī’s Measurements of Mars at the Maragha Observatory. Suhayl, 2019, 16–17，表 1–2。DOI 10.1344/suhayl2019.16-17.5。','[7] Ibn Yūnus. Le Livre de la grande Table Hakémite. Caussin 法译，馆藏标识 NoticesEtExtraitsDesMss1799。帕多瓦记录另见 [3] 卷 XII 译本第 433 页起。','[8] Apollonius. Conics, Book III. 椭圆焦点性质作为历史可用的几何候选。']:para(line,10.5)
sub('程序与复核')
para('历史观测读取与日期换算见 strict/records.py。strict/run.py 的 path 与 solve 函数执行圆周试算，discover 函数比较双焦点、半径幂和跨行星比例。strict/check.py 读取冻结结果完成史料核对及逐行星留一。',11)
para('strict/output/observations.csv 保存每条输入和角差，model.json 保存轨道构造与几何参数。turns.csv、sectors.csv、proportions.csv 和 leave_one.csv 保存候选关系及检查结果。仓库中的旧无周期记录只用于说明研究沿革。',11)
para('代码与数据　https://github.com/KODU16/kepler-rediscovery',10.5,True)
doc.save(base/'kepler-study.docx')
