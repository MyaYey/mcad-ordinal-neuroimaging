"""Build editable workflow schematics at the manuscript's double-column width."""
import json
from pathlib import Path
from xml.etree import ElementTree as ET
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon, Circle, PathPatch
from matplotlib.path import Path as MplPath

OUT = Path(__file__).resolve().parent / 'figures/revision'
WIDTH, HEIGHT = 510, 215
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

    def curve(self, start, segments, fill='none', stroke=LINE, width=.9, close=False):
        """One cubic Bézier scene drives both the live SVG and the PDF."""
        vertices = [start]
        codes = [MplPath.MOVETO]
        path = f'M {start[0]} {start[1]}'
        for segment in segments:
            vertices.extend(zip(segment[::2], segment[1::2]))
            codes.extend([MplPath.CURVE4]*3)
            path += ' C ' + ' '.join(str(x) for x in segment)
        if close:
            vertices.append(start)
            codes.append(MplPath.CLOSEPOLY)
            path += ' Z'
        self.axis.add_patch(PathPatch(MplPath(vertices, codes), facecolor=fill, edgecolor=stroke,
                                      lw=width, capstyle='round', joinstyle='round'))
        ET.SubElement(self.group, 'path', d=path, fill=fill, stroke=stroke,
                      **{'stroke-width':str(width),'stroke-linejoin':'round','stroke-linecap':'round'})

    def dot(self,x,y,r,fill=TEXT,stroke='none',width=.7):
        self.axis.add_patch(Circle((x,y),r,facecolor=fill,edgecolor=stroke,lw=width))
        ET.SubElement(self.group,'circle',cx=str(x),cy=str(y),r=str(r),fill=fill,
                      stroke=stroke,**{'stroke-width':str(width)})

    def trajectory(self,pts,color=LINE,width=.8):
        x,y=zip(*pts)
        self.axis.plot(x,y,color=color,lw=width,solid_capstyle='round',solid_joinstyle='round')
        ET.SubElement(self.group,'polyline',points=' '.join(f'{a},{b}' for a,b in pts),
                      stroke=color,fill='none',**{'stroke-width':str(width),'stroke-linejoin':'round',
                                                    'stroke-linecap':'round'})


def scanner(d,x,y,unit=1):
    """Frontal magnet with visible bore, table and feet."""
    def xy(a,b): return x+a*unit,y+b*unit
    d.curve(xy(0,8),[(*xy(0,-2),*xy(16,-2),*xy(16,8)),
                      (*xy(16,10),*xy(16,12),*xy(16,12)),
                      (*xy(11,12),*xy(5,12),*xy(0,12)),
                      (*xy(0,12),*xy(0,10),*xy(0,8))],
            '#dce8e9',LINE,.6,True)
    d.dot(*xy(8,6.2),3.6*unit,'white',LINE,.65)
    d.rect(*xy(6.1,7.8),3.8*unit,5.7*unit,'#7c9fa4',LINE)
    d.trajectory([xy(4.8,13.5),xy(11.2,13.5)],LINE,.7)


def cortex(d):
    # Left lateral view. Anatomy is a schematic, not an atlas registration.
    def p(x,y): return (88+x*1.05,30+y*1.05)
    def curve(start,segments,fill='none',stroke='#75949a',w=.8,closed=False):
        seg=[tuple(a for xy in zip(z[::2],z[1::2]) for a in p(*xy)) for z in segments]
        d.curve(p(*start),seg,fill,stroke,w,closed)
    # A short brainstem and fine folia establish caudal orientation.
    curve((57,52),[(63,55,66,58,65,64),(65,70,69,74,71,78),
                   (68,80,64,78,61,75),(57,69,53,63,53,59)],'#e8ebdf','#8c9a8b',.85,True)
    curve((64,49),[(75,45,85,47,88,54),(93,63,87,70,77,70),
                   (69,70,61,65,60,61),(57,56,60,52,64,49)],'#dae8e2','#769384',.9,True)
    for k in range(4):
        curve((63+k,55+2.5*k),[(70,56+2.7*k,81,57+2.6*k,87-k,55+2.7*k)],w=.56)
    # Frontal pole on the left and occipital pole on the right.
    outline=[(0,39,2,32,5,29),(4,24,8,20,12,19),(13,13,20,10,25,11),
             (29,6,36,4,42,6),(48,1,56,3,60,4),(68,1,76,6,79,10),
             (87,10,93,17,94,24),(102,27,105,35,103,42),(105,49,99,53,94,55),
             (90,60,83,60,77,58),(70,61,63,58,59,57),(53,63,43,67,35,66),
             (28,66,25,61,25,56),(19,55,15,51,14,48),(8,50,3,46,2,41)]
    curve((2,41),outline,'#e4eeee','#537783',1.4,True)
    # Segmented territories, with margins following the curved cortical contour.
    curve((14,21),[(17,16,22,14,27,15),(32,18,32,24,27,27),
                   (22,31,19,30,15,31),(11,29,11,24,14,21)],'#bdd6d5','none',0,True)
    curve((43,11),[(49,5,55,7,57,11),(59,16,53,18,55,23),
                   (51,28,47,28,44,23),(42,18,39,16,43,11)],'#90c0b7','none',0,True)
    curve((51,40),[(57,35,63,34,69,38),(72,40,74,44,70,47),
                   (61,49,58,55,50,54),(44,51,48,45,51,40)],'#76afa3','none',0,True)
    curve((78,19),[(84,16,89,22,88,27),(88,31,82,32,79,35),
                   (75,36,71,33,72,29),(73,25,78,23,78,19)],'#bed6d8','none',0,True)
    sulci=[
        ((10,33),[(12,28,17,28,18,24),(19,20,24,20,26,18)]),
        ((8,39),[(14,34,22,37,25,32),(28,26,35,29,36,24)]),
        ((17,44),[(22,39,29,42,33,38),(38,34,39,31,43,30)]),
        ((29,13),[(33,15,31,19,35,21),(37,23,40,22,40,26)]),
        ((37,10),[(40,12,37,16,41,19)]),
        ((49,8),[(43,14,49,18,48,23),(47,27,51,28,51,33)]),
        ((61,8),[(66,15,58,17,59,22),(60,28,54,29,55,34)]),
        ((68,10),[(72,15,68,18,66,22),(63,25,66,27,61,31)]),
        ((78,14),[(80,18,74,21,74,24),(75,27,70,28,68,31)]),
        ((91,29),[(86,27,84,33,80,34),(75,35,76,39,72,40)]),
        ((24,52),[(30,48,37,47,41,43),(48,36,56,35,64,34)]),
        ((32,58),[(38,51,45,52,48,47),(51,43,57,43,61,40)]),
        ((41,60),[(45,56,51,57,55,52),(60,48,68,50,71,45)]),
        ((73,52),[(77,49,81,51,85,47),(89,44,93,45,98,41)]),
        ((91,37),[(95,37,96,34,99,35)])]
    for start,segments in sulci:
        curve(start,segments,w=.85)


def matrix(d,x,y):
    shades=['#eff5f4','#c5dedd','#9ec7c3','#6eaaa1','#367c75']
    pattern=[[4,3,1,2],[3,4,2,0],[1,2,4,3],[2,0,3,4]]
    for i,row in enumerate(pattern):
        for j,value in enumerate(row):
            d.rect(x+3.4*j,y+3.4*i,3.1,3.1,shades[value],'none')


def draw(lang,n,screened):
    import math
    d=Drawing(lang)
    d.section('stage-headings')
    for x,en,zh in [(34,'Acquisition','多中心采集'),(144,'Brain parcellation','脑区划分'),
                    (260,'Feature families','特征提取'),(360,'Full-cohort validation','全队列逐中心验证'),(463,'Ordinal score','有序评分')]:
        d.text(x,11,en,zh,True)
    d.section('seven-scanners')
    for y,xs in [(32,[3,20,37,54]),(52,[11.5,28.5,45.5])]:
        for x in xs: scanner(d,x,y,.91)
    d.text(35,85,'7 imaging centers','7 个影像中心',True)
    d.text(35,99,f'{screened} screened',f'筛查 {screened} 人')
    d.text(35,110,f'{n} eligible',f'纳入 {n} 人')
    d.text(35,122,'HC · MCI · AD','HC · MCI · AD')
    d.section('parcelled-cortex')
    cortex(d)
    d.text(144,124,'273 labeled parcels','273 个有标签的脑区',True)
    d.text(144,136,'2 s TR · 170–230 frames','TR 2 秒 · 170–230 帧')
    d.section('feature-glyphs')
    d.trajectory([(214+i*1.5,42+y) for i,y in enumerate([0,1,-1,-4,1,3,0,-2,4,0,-5,3,1])],ACCENT,1.2)
    matrix(d,215,65)
    tri=[(216,108),(230,108),(223,96)]
    d.trajectory(tri+[tri[0]],ACCENT,.9)
    d.dot(223,104,2,'#a6c8c1')
    for x,y in tri:d.dot(x,y,2.3,'white',ACCENT,.9)
    for y,a,b,c,e in [(40,'Local dynamics','脑区内动力学','819 summaries','819 项指标'),
                       (71,'Pairwise FC','两两功能连接','55 means / 561 edges','55 项均值 / 561 条边'),
                       (102,'Triplet O-information','三元 O 信息','70 signed summaries','70 项分符号汇总')]:
        d.text(267,y,a,b,True)
        d.text(269,y+11,c,e)
    d.section('training-centers')
    for y in [34,53]:
        for x in [327,342,357]:scanner(d,x,y,.74)
    d.text(350,81,'Train: 6 sites','训练：6',True)
    d.text(350,93,'Inner-center tuning','内层按中心调参')
    scanner(d,382,44,1.01)
    d.text(390,81,'Test: 1','测试：1')
    d.section('score-scale')
    cx,cy=463,76
    points=[(cx+30*math.cos(t),cy-30*math.sin(t)) for t in [math.pi-i*math.pi/60 for i in range(61)]]
    d.trajectory(points,LINE,2)
    for i in range(5):
        t=math.pi-i*math.pi/4
        d.trajectory([(cx+r*math.cos(t),cy-r*math.sin(t)) for r in (26,30)],LINE,.8)
    d.text(433,89,'0','0')
    d.text(493,89,'100','100')
    d.text(463,76,'S','S',True)
    d.text(463,103,'Expected diagnostic rank','期望诊断等级')
    d.text(463,115,'50 × [P(MCI) + 2P(AD)]','50 × [P(MCI) + 2P(AD)]')
    d.section('feature-flow')
    d.line([(70,61),(86,61)],arrow=True)
    d.line([(199,73),(205,73)])
    d.trajectory([(205,42),(205,103)],LINE,.75)
    for y in [42,73,103]:d.line([(205,y),(212,y)],arrow=True)
    d.trajectory([(307,42),(312,42),(312,103),(307,103)],LINE,.75)
    d.line([(307,73),(323,73)],arrow=True)
    d.line([(402,59),(426,59)],arrow=True)
    d.section('cohort-verification')
    d.rect(2,151,416,60,'#f1f6f5','none')
    d.text(45,166,'Frozen radial kernel','冻结径向核模型',True)
    d.text(145,166,'Development','前期开发',True)
    d.text(145,179,'200 participants','200 名受试者')
    d.text(145,191,'Six sites fit each fold','每折用六个中心拟合')
    d.text(255,166,'Locked verification','锁定复核',True)
    d.text(255,179,'200 other participants','另 200 名受试者')
    d.text(255,191,'Original site-specific fits','使用原有各折模型')
    d.text(365,166,'Remaining cohort','其余合格受试者',True)
    d.text(365,179,f'{n-400} additional participants',f'另 {n-400} 名受试者')
    d.text(365,191,'Same frozen fits','沿用冻结的各折模型')
    d.line([(181,177),(202,177)],arrow=True)
    d.line([(303,177),(320,177)],arrow=True)
    d.section('external-cognition')
    d.text(464,164,'Cognition analysis','认知关联评估',True)
    d.text(464,178,'Score vs. MMSE','评分与实测 MMSE')
    d.text(464,190,'Evaluation only','仅参与评估')
    d.line([(463,120),(463,153)],dashed=True,arrow=True)
    d.export()


if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    data=json.loads((OUT.parents[1]/'full_aggregate.json').read_text(encoding='utf8'))
    n=sum(sum(cell['counts']) for cell in data['cohort'])
    for language in ['en','zh']:
        draw(language,n,data['screened'])


