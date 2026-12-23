"""Generate a separate two-page supplement using the study's existing layout."""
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
s = {r['mode']:r for r in rows('six_summary')}
bodies = {(r['mode'],r['body']):r for r in rows('six_bodies') if r['fold']=='-1'}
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
para('历史行星相遇记录与六行星轨道联合重建',17,'Title')
para('从第谷的观测到开普勒定律　补充研究',11)
para('一条火星与木星相遇的记载既约束火星，也约束木星。若把木星轨迹固定，计算程序只能改变火星或地球的位置来解释偏差。允许六颗行星共同调整后，393 条相遇记录中满足设定条件的数量从 29 条增至 119 条，留出年份的火星平均角差从 17.61′ 降至 16.70′。')
para('1　从固定参照行星到共同调整',13,'Heading 1')
para('早期实验以第谷的太阳和火星观测为基础，另取 195 条东亚事件与 2 条巴比伦记录，固定其他四颗行星。拟合完成后，自由搜索的最近焦点与太阳相距半长轴的 0.593%，长轴夹角为 0.89°。留出年份的火星平均绝对角差为 19.83′。该值衡量预测偏差的大小，无法区分系统偏差与随机误差。')
para('本次统一使用 609 项单体观测量和 14 项天体间角距，水星采用复核后的 87 项资料。沿用哥白尼平均运动，固定地球主圆半径，依次试调六条轨迹。每次改变地球位置，重算全部地心方向。改变其他行星时，重算它的观测和涉及它的全部事件。只保留使总绝对角差减小的调整。')
para('2　相同资料下的对照',13,'Heading 1')
data=[['资料与调整范围','满足事件','焦点偏差','轴向夹角','留年角差']]
for key,title in [('fixed197','197 条，固定四星'),('mars','197 条，六星联调'),('fixed','393 条，固定四星'),('full','393 条，六星联调'),('weak','393 条，事件降权'),('local','仅直接观测与角距')]:
    r=s[key]
    data.append([title,r['satisfied'] if key!='local' else '—',f"{float(r['focus_pct']):.3f}%",f"{float(r['angle']):.2f}°",f"{float(r['pooled']):.2f}′"])
table(data,[1.99,1.03,1.13,1.1,1.1])
para('197 条均涉及火星，393 条覆盖五颗地外行星的全部十种两两组合。固定四星组只调整地球和火星。各组均从相同的分组初值开始，每档最多试算 12 轮，共 8 档。新对照采用复核后的水星表并纳入参照行星观测，故与早期实验分列。',10.5)
para('3　各行星的观测误差',15,'Heading 1',True)
para('若古代事件与精确角度观测按相同的角分误差计分，模型可通过大幅改变金星和木星轨道来满足更多相遇记录。下表列出各星单体观测的平均绝对角差，单位为角分。地球一行采用太阳资料，14 项天体间角距另计。')
data=[['行星','观测量','无相遇记录','全部等权','事件权重 0.1']]
for b,title in zip(('Earth','Mercury','Venus','Mars','Jupiter','Saturn'),'地水金火木土'):
    data.append([title+('球' if title=='地' else '星'),bodies['full',b]['n']]+[f"{float(bodies[m,b]['mae']):.2f}" for m in ('local','full','weak')])
table(data,[.85,1,1.55,1.4,1.55])
para('事件权重降至十分之一时，56 条记录满足条件。火星留年角差为 15.58′，与不使用相遇记录时的 15.76′ 接近。角距观测的平均绝对误差由等权组的 75.22′ 降至 20.75′。权重是试算选择，尚无充分依据将其解释为历史仪器精度之比。')
para('4　结果对观测与试算条件的依赖',13,'Heading 1')
para('按火星观测年份轮流留出三组，同时移除同年涉及火星的行星间角距。393 条等权组的三次焦点偏差为 1.84% 至 3.59%。将每档试算上限从 12 轮提高至 48 轮，完整样本的事件满足数从 119 增至 120，焦点偏差却由 0.901% 变为 1.495%。观测更吻合并不保证自由焦点更接近太阳。')
para('东亚的“犯”按球面近距、“合”按黄经接近试算，容差暂取 1°。按月份与干支构造候选日期，取窗口内最小偏差。巴比伦仅保留方向和近距信息。记录语义、跨世纪周期外推和观测仪器均可能影响结果，本实验无法分离各项贡献。')
para('史料与复现',12,'Heading 2')
para('哥白尼《天体运行论》第五卷，第谷《观测全集》及原研究所列转录，《宋史》卷五十六、《高丽史》卷四十七至四十九、《日本书纪》卷三十，巴比伦天文日记 X102620 与 X301342。早期结果见 ancient.py，联合试算与步数复核见 six.py 和 six_check.py。',10)
doc.save(out/'six-supplement.docx')
