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

# The narrative compares the historical baseline, the staged experiment and the frozen joint model.
def sub(t):
    para(t,13,'Heading 2')
def page(t):
    para(t,16,'Heading 1',True)
para('从第谷的观测到开普勒定律',19,'Title')
para('把近两千年的观测放在一起，能从中读出什么规律？',12)
para('公元前 263 年前后，一位巴比伦观测者把金星和火星的位置记在了泥板上。那天夜里，金星在火星下方三指，偏西两指。约一千八百六十年后，第谷和他的助手也在夜空中寻找火星。他们留下的观测簿里，有时连火星与一颗亮星的夹角都记到了角秒。')
para('今天，我们知道火星沿椭圆绕太阳运行。假如把这条知识连同另外两条开普勒定律一起从计算程序里拿掉，单凭这些观测和当时已有的历算知识，程序还能把它们找回来吗？')
para('第一部分　第谷的观测能告诉我们什么',15,'Heading 1')
sub('同一颗火星的两个方向')
para('1591 年 9 月 26 日，第谷的观测簿记下了火星的赤经和赤纬。这两个数像地图上的经纬度，标出了火星在天球上的位置。沿着这个方向，无论把火星放在多远的地方，从地球上看去，它都落在同一个点上。')
para('要量出距离，可以换个地方再看一次。地球每天都在绕太阳走，过几个月，观测者就到了另一个地方。麻烦的是，火星也在移动，两次瞄准的方向通常指向火星轨道上的不同位置。')
para('哥白尼记载，地球在约 79 年里追上火星 37 次。由此可以估出火星绕太阳一周约需 687 天。等上这么久，火星大致回到原处，地球离走完两圈还差约 44 天。这时再看火星，就有机会从两个方向确定它的位置。')
para('从那次九月的观测往后数 687 天，正好落在 1593 年 8 月的几次观测之间。我们用相邻两次记录估计当天的方向，再从两处地球位置各画一条视线。两条线在黄道面上的交点就给出了火星在这个平面上的位置。')
para('按这个办法，231 个火星观测日只凑出了五组交会，而且都落在同一小段轨道上。要把整条轨道画出来，我们还得利用其余那些只能确定方向的观测。')
page('火星走得忽快忽慢，什么量保持不变')
para('我们先只用第谷观测簿及其附录中的测量，保留哥白尼时代已有的周期知识。程序先根据太阳的方向和投影宽度估计地球的位置，再试着用几个圆周运动合成行星的轨迹。每改一次圆的大小或位置，程序就从地球上重新计算行星的方向，检查它与观测簿上的角度相差多少。')
para('等到轨迹定下来，我们才开始寻找规律。把火星绕太阳一周的时间分成 720 份，在每一份的首尾各画一条从太阳指向火星的线。火星离太阳近时，两条线张开的角较大。把两条线的末端连起来，就能看出一个有趣的现象。')
sub('第二定律藏在三角形的面积里')
para('火星靠近太阳时，三角形的两条边一起缩短，张角却增大了。小角度下，三角形的面积约等于日心距离的平方乘以张角的一半，张角用弧度表示。边长和张角的变化恰好能抵消多少？我们把距离的零次方到四次方都试了一遍。')
table([['距离的幂次','0','1','2','3','4'],['乘积相对极差','37.65%','17.90%','4.21%','20.92%','39.22%']],[1.35,1,1,1,1,1])
para('表中的相对极差是最大值与最小值之差占平均值的百分比。平方项最稳定。再把每 12 个小三角形的面积加起来，一周得到 60 个等时扇区，面积相对极差为 4.20%。火星与太阳的连线在相等时间内扫过近似相等的面积，这就是开普勒第二定律。')
sub('第三定律也出现了，太阳的位置却对不上')
para('比较六颗行星时，我们用轨道上最远两点的距离之半估计半长轴 a，再用 T 表示公转周期。程序把 1 到 5 组成的 19 个互质指数比逐个代入。六星的 T ÷ a³ᐟ² 最接近同一个数，最大值约为最小值的 1.189 倍。两边平方，就得到第三定律的形式 T² ∝ a³。')
para('第一定律还有一个更苛刻的要求。即使轨道看起来像椭圆，太阳也得在它的一个焦点上。程序找到的最近焦点离太阳有半长轴的 12.50%，长轴与太阳到椭圆中心的连线几乎垂直，夹角达 84.52°。火星究竟在哪个方向上离太阳最远？这次重建给出的答案很可疑。')
page('第二部分　把近两千年的观测接起来')
sub('十分钟的差别，过了一千年会有多大')
para('假设我们把火星绕太阳一周的时间多算了十分钟。在第谷留下的十几年记录中，火星只绕了约八圈，累计相差约八十分钟。把同一套算法往前推一千年，火星已经绕了约 532 圈，累计相差将近四天。古人若记下了那几天火星恰好从木星旁边经过，我们就多了一次检验周期的机会。')
para('《宋史》记有“建隆三年十一月甲戌，熒惑犯歲星于房”。熒惑是火星，歲星是木星。那天在房宿附近，两颗行星看上去挨得很近。要重现这次相遇，程序得把地球、火星和木星同时放到合适的位置。')
para('我们从《宋史》《高丽史》和《日本书纪》中整理出 391 条相遇记录，又从巴比伦泥板中选出两条能辨认纪年、月份和夜次的记载。加上哥白尼转引的纽伦堡水星观测和第谷时代的测量，这批资料从公元前 3 世纪延伸到公元 16 世纪末。')
para('“犯”没有给出确切的角距。我们暂按相距 1° 以内试算，把“合”解释为黄经相差不超过 1°。遇到几个日期都符合月份和干支的情况，只要有一天符合记载就算相符。巴比伦人用手指描述的方位也保留了下来。')
sub('先求平均运动，再画轨道')
para('把 360° 除以公转周期，就得到行星平均每天走过的角度，天文学上称为平均运动。我们从哥白尼时代的周期估计出发，先把初步画出的轨道固定下来，逐颗试改周期。程序按观测角度和相遇记录取舍，整个过程都用不到开普勒定律。')
para('等六个周期定下来，我们再锁定周期，重画轨道。加入相遇记录后，火星周期从对照组的 686.9664 天变为 686.9726 天，相差约九分钟。用两组轨道分别回算同一批 393 条记录，符合条件的次数从 44 次增至 78 次。')
para('这次校准让更多行星如期相遇，火星的焦点偏差却从 0.65% 增至 1.57%。为什么连公转周期都改得更合乎古代记录了，太阳仍会偏离焦点？')
page('重新画出火星的轨道')
para('最初画出的火星椭圆有多接近圆？如果把长轴画成一米，短轴只短约四毫米。用几个圆拼出轨道时，只要某个方向稍微宽了一点，程序就可能把长轴和短轴认反。我们给火星增加了一个反向旋转的小圆和一个转得更快的小圆，让观测来确定它们各有多大、从哪里起转。')
para('仅靠第谷时代的观测，增加这两个小圆就使长轴夹角从 84.52° 降到 11.61°。让火星观测也参与修正地球的位置后，夹角又降到 3.04°。这解释了最初那条轨道为什么会偏得那么远。')
para('接下来，每当史书记载两颗行星相遇，我们都允许程序修正双方的轨迹。六颗行星的周期也可以随观测一起调整。程序每轮都检查所有受影响的观测，直到试算结束才把六条轨道交给另一段程序寻找规律。')
sub('在同一组轨道上找回三条定律')
para('怎样找椭圆的焦点？想象在纸上钉两枚图钉，把一根线的两端固定在图钉上。用笔尖绷紧线画一圈，笔尖到两枚图钉的距离之和始终等于线长。程序也在轨道平面上移动两个点，寻找距离之和变化最小的位置。找完以后，再去量太阳离最近的那个点有多远。')
table([['检验','最终模型给出的结果'],['第一定律','火星的距离和极差比拟合圆时小 86.56%。太阳距最近焦点为半长轴的 1.145%，长轴夹角为 0.678°。'],['第二定律','火星的 60 个等时扇区面积相对极差为 0.582%。其中偏离平均面积最多的扇区相差 0.319%。'],['第三定律','六星仍选出 T² ∝ a³。依次去掉一颗行星再比较，其余五颗在六次检验中都选出了同一个指数比。']],[1.15,5.2])
para('这三条规律中，哪一条最容易随观测改变？我们轮流拿掉一组年份，重画了三次轨道。火星的距离平方项三次都最稳定，六星周期与尺度的指数比有两次是 3/2。火星焦点偏差却从 0.83% 到 14.82% 不等。')
para('回到最初的问题，近两千年的记录让我们能在不用开普勒定律的情况下校准六颗行星的平均运动。结合第谷的精细测量和更灵活的圆周组合，我们从同一组轨道中辨认出了三条定律的近似形式。其中，最难从观测中确定的仍是火星轨道的焦点位置。')
page('数据与复算说明')
sub('六颗行星的最终重建结果')
para('公转周期以日计。把地球的轨道尺度定为 1，就能直接比较各行星轨道的大小。表中最后一列给出日心连线在 60 段相等时间内扫过的面积相对极差。')
data=[['行星','历史周期初值','最终周期','轨道尺度','面积极差']]
sc={r['body']:r for r in rows('laws_scales') if r['case']=='joint' and r['fold']=='-1'}
g=[r for r in rows('laws_bodies') if r['case']=='joint' and r['fold']=='-1']
for c,r in zip(['水星','金星','地球','火星','木星','土星'],g):
    data.append([c,f"{float(r['initial']):.4f}",f"{float(r['period']):.5f}",f"{float(sc[r['body']]['scale']):.5f}",f"{float(r['area_range_pct']):.3f}%"])
table(data,[.75,1.5,1.55,1.25,1.3])
para('最终模型中，六星 T ÷ a³ᐟ² 的最大值为最小值的 1.133 倍。去掉土星后，这个比值降到 1.031。水星的等时面积变化最大，所以文中用火星展示第二定律。')
sub('怎样选定最终模型')
para('每轮检验都把六星在同一年里的直接观测一起留出。八次太阳投影宽度始终用于校准仪器尺度，其余 615 项各留出一次。五种可调周期方案中，给古代事件十分之一权重的方案预测误差最小，平均为 28.07′。固定周期对照为 26.39′。允许周期变化后，符合古代记载的事件从 56 条增至 89 条。')
para('早期实验固定四颗参照行星，只用涉及火星的 197 条事件，得到 0.593% 的焦点偏差和 19.83′ 的火星留年预测误差。两次实验的预测对象不同。仪器、时刻和“犯”的含义都有不确定性，现有角差无法分清各自贡献。')
sub('史料与程序')
para('哥白尼《天体运行论》第五卷，第谷《观测全集》及 Pafko 火星转录，《宋史》卷五十六、《高丽史》卷四十七至四十九、《日本书纪》卷三十，巴比伦天文日记 X102620 与 X301342。程序按记录中的数值或当时的归算值试算，未用现代星历校正。',10.5)
para('第谷资料的初次重建见 run.py。先求周期再定轨道的对照见 staged.py。六星联合试算、复核与三条定律的检验分别见 final_fit.py、final_verify.py、final_laws.py。',10.5)
doc.save(out/'kepler-story.docx')
