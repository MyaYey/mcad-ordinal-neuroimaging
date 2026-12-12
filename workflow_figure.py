"""Build editable workflow schematics at the manuscript's double-column width."""
from pathlib import Path
from xml.etree import ElementTree as ET
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon

OUT = Path(__file__).resolve().parent / 'figures/revision'
WIDTH, HEIGHT = 510, 172
TEXT, LINE, EDGE = '#18313c', '#456873', '#99afb5'
BASE, PALE, ACCENT = '#f3f7f7', '#e5f1ee', '#267366'
plt.rcParams.update({'pdf.fonttype': 42, 'svg.fonttype': 'none'})


class Drawing:
    def __init__(self, lang):
        self.lang = lang
        self.font = 'Arial' if lang == 'en' else 'Microsoft YaHei'
        self.figure = plt.figure(figsize=(WIDTH/72, HEIGHT/72))
        self.axis = self.figure.add_axes([0, 0, 1, 1], xlim=(0, WIDTH), ylim=(HEIGHT, 0))
        self.axis.set_axis_off()
        self.svg = ET.Element('svg', xmlns='http://www.w3.org/2000/svg', width=f'{WIDTH}pt',
                              height=f'{HEIGHT}pt', viewBox=f'0 0 {WIDTH} {HEIGHT}')
        self.group = self.svg
        self.section('canvas')
        self.rect(0, 0, WIDTH, HEIGHT, 'white', 'none')

    def section(self, key):
        self.group = ET.SubElement(self.svg, 'g', id=key)

    def rect(self, x, y, w, h, fill, stroke=EDGE):
        self.axis.add_patch(Rectangle((x, y), w, h, facecolor=fill, edgecolor=stroke, linewidth=.65))
        ET.SubElement(self.group, 'rect', x=str(x), y=str(y), width=str(w), height=str(h),
                      fill=fill, stroke=stroke, **{'stroke-width': '.65'})

    def text(self, x, y, en, zh, bold=False):
        label = en if self.lang == 'en' else zh
        size = 7 if bold else 6.4
        weight = 'bold' if bold else 'normal'
        self.axis.text(x, y, label, ha='center', va='baseline', fontsize=size, fontfamily=self.font,
                       fontweight=weight, color=TEXT)
        ET.SubElement(self.group, 'text', x=str(x), y=str(y), fill=TEXT,
                      **{'text-anchor':'middle', 'font-size':str(size), 'font-family':self.font,
                         'font-weight':weight}).text = label

    def line(self, points, dashed=False, arrow=False):
        xs, ys = zip(*points)
        style = (0, (2.8, 2.2)) if dashed else '-'
        self.axis.plot(xs, ys, color=LINE, lw=.8, ls=style, solid_capstyle='butt')
        attrs = {'stroke-dasharray':'2.8 2.2'} if dashed else {}
        ET.SubElement(self.group, 'polyline', points=' '.join(f'{x},{y}' for x,y in points),
                      fill='none', stroke=LINE, **{'stroke-width':'.8', **attrs})
        if arrow:
            import math
            x,y=points[-1]
            dx,dy=x-points[-2][0],y-points[-2][1]
            scale=math.hypot(dx,dy)
            dx,dy=dx/scale,dy/scale
            triangle=[(x,y),(x-4*dx+1.9*dy,y-4*dy-1.9*dx),(x-4*dx-1.9*dy,y-4*dy+1.9*dx)]
            self.axis.add_patch(Polygon(triangle, facecolor=LINE, edgecolor='none'))
            ET.SubElement(self.group,'polygon', points=' '.join(f'{a},{b}' for a,b in triangle),fill=LINE)

    def card(self,key,x,y,w,h,en,zh,accent=False):
        self.section(key)
        self.rect(x,y,w,h,PALE if accent else BASE,ACCENT if accent else EDGE)
        line_height = 9
        first = y+h/2-(len(en)-1)*line_height/2+2.2
        for i,(e,c) in enumerate(zip(en,zh)):
            self.text(x+w/2,first+i*line_height,e,c)

    def export(self):
        stem = OUT / f'workflow_{self.lang}'
        ET.indent(self.svg)
        ET.ElementTree(self.svg).write(stem.with_suffix('.svg'), encoding='utf-8', xml_declaration=True)
        self.figure.savefig(stem.with_suffix('.pdf'))
        plt.close(self.figure)


def make(lang):
    d=Drawing(lang)
    headings=[(42,'Cohort','队列'),(130,'Regional signals','脑区信号'),(236,'Feature extraction','特征提取'),
              (353,'Center-held-out model','留一中心建模'),(461,'Evaluation','评估')]
    d.section('stages')
    for x,en,zh in headings:
        d.text(x,10,en,zh,True)

    d.card('cohort',2,37,80,75,['7 imaging centers','809 records in frame','207 screened','200 retained','67 HC · 67 MCI · 66 AD'],
           ['7 个影像中心','主表共 809 人','筛查 207 人','纳入 200 人','HC 67 · MCI 67 · AD 66'])
    d.card('time-series',93,41,76,67,['273 atlas parcels','170–230 frames','2 s per frame','Mean FD ≤ 0.5 mm'],
           ['273 个图谱脑区','170–230 帧','每帧 2 秒','平均 FD ≤ 0.5 mm'])
    rows=[(19,'local',['Regional dynamics','Lag, difference, entropy','273 × 3 = 819 features'],
           ['脑区内动力学','时滞相关、差分、排列熵','273 × 3 = 819 项']),
          (58,'pair',['Whole-brain connectivity','Fisher-transformed edges','10 divisions → 55 means'],
           ['全脑功能连接','两两连接经 Fisher 变换','10 个分区 → 55 项均值']),
          (97,'triplet',['Triplet O-information','34 parcels · 5,984 triplets','35 anatomical sets × 2 signs'],
           ['三元 O 信息','34 个脑区 · 5,984 个三元组','35 种解剖组合 × 2 种符号'])]
    for y,key,en,zh in rows:
        d.card(key,184,y,105,33,en,zh,key=='triplet')
    d.card('model',307,30,93,89,['Outer fold: one site out','Six sites for training','Inner site-wise tuning','Training-fold scaling','Blockwise PCA','Ordinal probabilities'],
           ['外层留出一个中心','六个中心用于训练','内层按中心调参','训练折内标准化','分块主成分分析','预测诊断等级概率'])
    d.card('ordinal-score',417,37,85,42,['Held-out score (0–100)','50 × [P(MCI) + 2P(AD)]','One score per participant'],
           ['折外评分（0–100）','50 × [P(MCI) + 2P(AD)]','每位受试者一个评分'])
    d.card('ordering',417,94,85,31,['Within-center ordering','Equal weight across sites'],
           ['中心内比较诊断排序','七中心等权汇总'])
    d.card('cognitive-association',417,140,85,28,['Cognitive association','Overall and by diagnosis'],
           ['认知关联评估','总体及各诊断组'])
    d.card('mmse',2,139,92,29,['Observed MMSE','Evaluation only'],
           ['实测 MMSE','仅用于认知关联评估'])
    d.section('flow')
    d.line([(82,74.5),(93,74.5)],arrow=True)
    d.line([(169,74.5),(176,74.5)])
    d.line([(176,35.5),(176,113.5)])
    d.line([(296,35.5),(296,113.5)])
    for y in (35.5,74.5,113.5):
        d.line([(176,y),(184,y)],arrow=True)
        d.line([(289,y),(296,y)])
    d.line([(296,74.5),(307,74.5)],arrow=True)
    d.line([(400,58),(417,58)],arrow=True)
    d.line([(462,79),(462,94)],arrow=True)
    d.line([(502,58),(509,58),(509,154),(502,154)],arrow=True)
    # A direct second output uses a separate port, routed outside the ordering card.
    d.line([(42,112),(42,139)],dashed=True,arrow=True)
    d.line([(94,154),(417,154)],dashed=True,arrow=True)
    d.export()


if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    for language in ('en','zh'):
        make(language)

