"""Plot six complementary held-out summaries from aggregate.json in English and Chinese.

Set PYTHONPATH to the nature-figure scripts directory before running.
"""
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from audit_panel_alignment import require_matplotlib_panel_alignment

ROOT = Path(__file__).resolve().parent
OUT = ROOT/'figures/revision'
DATA = json.loads((ROOT/'aggregate.json').read_text(encoding='utf8'))
INK = '#24596a'
ACCENT = '#aa5b37'
FAINT = '#a3bbc1'
SHADE = '#d1e0e3'
plt.rcParams.update({'font.family':'sans-serif','font.sans-serif':['Arial','Microsoft YaHei'],
                     'font.size':7,'axes.titlesize':8,'axes.titleweight':'bold','axes.spines.right':False,
                     'axes.spines.top':False,'axes.linewidth':.65,'pdf.fonttype':42,'svg.fonttype':'none',
                     'legend.frameon':False,'axes.unicode_minus':False})


def draw(lang):
    def tr(en, zh):
        return en if lang=='en' else zh
    plt.rcParams['font.sans-serif'] = [tr('Arial','Microsoft YaHei'),'DejaVu Sans']
    fig,axes=plt.subplots(3,2,figsize=(7.08,6.6))
    fig.subplots_adjust(left=.158,right=.965,bottom=.085,top=.955,hspace=.61,wspace=.68)
    a,b,c,d,e,f=axes.flat
    titles=[('Ranking by representation','各特征组合的排序表现'),('Increment from triplets','三元特征的增益'),
            ('Score distributions','诊断组评分分布'),('Ordinal classification','诊断等级分类'),
            ('Cognitive association','同期认知关联'),('Center omission','逐一剔除中心的敏感性')]
    for i,(ax,title) in enumerate(zip(axes.flat,titles)):
        ax.set_title(chr(97+i)+'   '+tr(*title),loc='left',pad=7)
        ax.tick_params(length=2.5,width=.65,pad=2)
    names=list(DATA['models'])
    labels=tr(['Age, sex, FD','Local','FC','Triplets','Local + FC','Fusion','Matched edges','Edge control'],
              ['年龄、性别、FD','局部动力学','FC','三元组','局部 + FC','融合','匹配连接','连接对照'])
    a.axvline(.5,color=FAINT,lw=.8,ls='--')
    for i,k in enumerate(names):
        vals=DATA['models'][k]['by_center']
        a.plot(vals,np.repeat(i,len(vals)),'o',mfc='none',mec=FAINT,mew=.6,ms=2.8)
        a.plot(DATA['models'][k]['C'],i,'D',color=ACCENT if k=='Fusion' else INK,ms=3.8)
    a.set(yticks=range(8),yticklabels=labels,ylim=(7.6,-.6),xlim=(.32,.80),xticks=[.4,.5,.6,.7,.8],
          xlabel=tr('Within-center concordance','中心内排序一致性'))

    delta=DATA['delta']
    b.axvline(0,color=FAINT,lw=.8,ls='--')
    for i,v in enumerate(delta['by_center']):
        b.plot(v,i,'o',color=INK,ms=4)
    b.hlines(7,*delta['ci'],color=ACCENT,lw=1.6)
    b.plot(delta['mean'],7,'D',color=ACCENT,ms=4.6)
    site=tr('Site ','中心 ')
    b.set(yticks=range(8),yticklabels=[site+str(i) for i in range(1,8)]+[tr('Mean','平均')],
          ylim=(7.6,-.6),xlim=(-.065,.12),xticks=[-.05,0,.05,.10],xlabel=tr('Paired change in concordance','一致性的配对变化'))

    for i,q in enumerate(DATA['score_quantiles']):
        c.plot([q[0],q[4]],[i,i],color=INK,lw=1)
        c.plot([q[1],q[3]],[i,i],color=INK,lw=6,solid_capstyle='butt')
        c.plot(q[2],i,'o',ms=3.6,mec=INK,mfc='white')
    c.set(yticks=[0,1,2],yticklabels=['HC','MCI','AD'],ylim=(2.6,-.6),xlim=(0,100),
          xlabel=tr('Fusion score (0–100)','融合评分（0–100）'))
    cm=np.array(DATA['models']['Fusion']['confusion'])
    prop=cm/cm.sum(1,keepdims=True)
    palette=LinearSegmentedColormap.from_list('counts',['#f8faf9','#c9e1e1','#75a6ac','#24596a'])
    d.imshow(prop,aspect='auto',interpolation='nearest',vmin=0,vmax=1,cmap=palette)
    for row,col in np.ndindex(cm.shape):
        d.text(col,row,str(cm[row,col]),ha='center',va='center',color='white' if prop[row,col]>.65 else '#172f38',fontsize=8)
    d.set(xticks=[0,1,2],xticklabels=['HC','MCI','AD'],yticks=[0,1,2],yticklabels=['HC','MCI','AD'],
          xlabel=tr('Predicted diagnosis','预测诊断'),ylabel=tr('Observed diagnosis','实际诊断'))
    d.tick_params(length=0)
    for side in d.spines.values():
        side.set_visible(False)

    e.axvline(0,color=FAINT,lw=.8,ls='--')
    for i,(rho,_) in enumerate(DATA['rho']):
        e.plot([0,rho],[i,i],color=SHADE,lw=1.4)
        e.plot(rho,i,'D' if i==0 else 'o',color=ACCENT if i==0 else INK,ms=4.5)
    e.set(yticks=range(4),yticklabels=[tr('Pooled','总体'),'HC','MCI','AD'],ylim=(3.55,-.55),
          xlim=(-.55,.13),xticks=[-.5,-.4,-.3,-.2,-.1,0],xlabel=tr('Spearman correlation with MMSE','与 MMSE 的 Spearman 秩相关'))
    f.axvline(delta['mean'],color=ACCENT,lw=.9,ls='--')
    for i,val in enumerate(delta['leave_one']):
        f.plot(val,i,'o',color=INK,ms=4)
    f.set(yticks=range(7),yticklabels=[site+str(i) for i in range(1,8)],ylim=(6.5,-.5),
          xlim=(0,.032),xticks=[0,.01,.02,.03],xlabel=tr('Mean gain among six remaining sites','其余六个中心的平均增益'))
    path=OUT/f'evidence_{lang}'
    fig.canvas.draw()
    require_matplotlib_panel_alignment(fig,json_out=str(path)+'.alignment.json',strict=True,tolerance_pt=1.5)
    fig.savefig(path.with_suffix('.pdf'))
    fig.savefig(path.with_suffix('.svg'))
    fig.savefig(path.with_suffix('.tiff'),dpi=600,pil_kwargs={'compression':'tiff_lzw'})
    plt.close(fig)


if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    for language in ('en','zh'):
        draw(language)

