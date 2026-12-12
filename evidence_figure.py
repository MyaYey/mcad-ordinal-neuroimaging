"""Plot six complementary held-out summaries from full_aggregate.json in English and Chinese.

Set PYTHONPATH to the nature-figure scripts directory before running.
"""
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
from matplotlib.colors import LinearSegmentedColormap
from audit_panel_alignment import require_matplotlib_panel_alignment

ROOT = Path(__file__).resolve().parent
OUT = ROOT/'figures/revision'
DATA = json.loads((ROOT/'full_aggregate.json').read_text(encoding='utf8'))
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
    names=['Covariates','Local','FC','Triplets','Local+FC','Fusion','Matched edges','Edge control']
    labels=tr(['Age, sex, FD','Local','FC','Triplets','Local + FC','Fusion','Matched edges','Edge control'],
              ['年龄、性别、FD','局部动力学','FC','三元组','局部 + FC','融合','匹配连接','连接对照'])
    a.axvline(.5,color=FAINT,lw=.8,ls='--')
    for i,k in enumerate(names):
        vals=DATA['models'][k]['by_center']
        a.plot(vals,np.repeat(i,len(vals)),'o',mfc='none',mec=FAINT,mew=.6,ms=2.8)
        a.plot(DATA['models'][k]['C'],i,'D',color=ACCENT if k=='Fusion' else INK,ms=3.8)
    a.set(yticks=range(8),yticklabels=labels,ylim=(7.6,-.6),
          xlabel=tr('Within-center concordance','中心内排序一致性'))

    delta=DATA['delta']
    b.axvline(0,color=FAINT,lw=.8,ls='--')
    for i,v in enumerate(delta['by_center']):
        b.plot(v,i,'o',color=INK,ms=4)
    b.hlines(7,*delta['ci'],color=ACCENT,lw=1.6)
    b.plot(delta['mean'],7,'D',color=ACCENT,ms=4.6)
    site=tr('Site ','中心 ')
    b.set(yticks=range(8),yticklabels=[site+str(i) for i in range(1,8)]+[tr('Mean','平均')],
          ylim=(7.6,-.6),xlabel=tr('Paired change in concordance','一致性的配对变化'))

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
          xlabel=tr('Spearman correlation with MMSE','与 MMSE 的 Spearman 秩相关'))
    f.axvline(delta['mean'],color=ACCENT,lw=.9,ls='--')
    for i,val in enumerate(delta['leave_one']):
        f.plot(val,i,'o',color=INK,ms=4)
    f.set(yticks=range(7),yticklabels=[site+str(i) for i in range(1,8)],ylim=(6.5,-.5),
          xlabel=tr('Mean change in remaining sites','其余六个中心的平均变化'))
    for panel in (a,b,e,f):
        panel.margins(x=.10)
        panel.xaxis.set_major_locator(MaxNLocator(nbins=4))
    path=OUT/f'evidence_{lang}'
    fig.canvas.draw()
    require_matplotlib_panel_alignment(fig,json_out=str(path)+'.alignment.json',strict=True,tolerance_pt=1.5)
    fig.savefig(path.with_suffix('.pdf'))
    fig.savefig(path.with_suffix('.svg'))
    fig.savefig(path.with_suffix('.tiff'),dpi=600,pil_kwargs={'compression':'tiff_lzw'})
    plt.close(fig)



def write_caption(lang):
    cells = np.asarray([center['counts'] for center in DATA['cohort']], dtype=int)
    counts = cells.sum(axis=0)
    hc, mci, ad = counts
    n = sum(counts)
    confusion = np.asarray(DATA['models']['Fusion']['confusion'], dtype=int)
    if not np.array_equal(confusion.sum(axis=1), counts):
        raise ValueError('Cohort and confusion matrix group counts disagree')
    gain = DATA['delta']['mean']
    if lang == 'en':
        cap = (f'Full-cohort out-of-center predictions for {n} eligible participants from seven centers. '
               '(a) Within-center concordance for eight ordinal models. Circles are center estimates and diamonds are equal-center means. The dashed line marks chance ordering. '
               f'(b) The paired mean change after adding triplets to local dynamics and FC was {gain:+.3f}. The line through the diamond is the conditional 95\% interval from 2,000 participant bootstrap samples stratified by center and diagnosis. '
               '(c) Medians, interquartile ranges (thick lines), and 10th to 90th percentiles (thin lines) for fusion scores by diagnosis. '
               '(d) Posterior-median classifications. Numerals are counts; shading shows proportions within the observed diagnostic group. '
               f'(e) Descriptive Spearman correlations with MMSE across all participants and within HC ($n={hc}$), MCI ($n={mci}$) and AD ($n={ad}$). '
               '(f) Mean paired change after omitting each center from the summary of fixed predictions. The dashed line is the seven-center mean.')
    else:
        cap = (f'七个中心全队列 {n} 名合格受试者的折外预测。'
               '（a）八种有序模型在各中心的排序一致性。圆点为单中心估计，菱形为中心等权均值，虚线为随机排序水平。'
               f'（b）在局部动力学与 FC 基础上加入三元特征后，中心平均一致性的配对变化为 {gain:+.3f}。菱形处的横线为按中心和诊断分层、以受试者为单位进行 2,000 次自助重采样所得的条件 95\% 区间。'
               '（c）融合评分的组内中位数、四分位距（粗线）及第 10 至第 90 百分位数范围（细线）。'
               '（d）按后验中位数预测的等级混淆矩阵，数值为人数，底色深浅表示在真实诊断组内所占的比例。'
               f'（e）全体受试者和 HC（$n={hc}$）、MCI（$n={mci}$）、AD（$n={ad}$）组内评分与 MMSE 的描述性 Spearman 相关。'
               '（f）固定折外预测，依次从汇总中剔除一个中心后的平均配对变化，虚线表示七个中心的均值。')
    content = (r'\begin{figure*}[!t]\centering'+'\n'+
               r'\includegraphics[width=\textwidth]{figures/revision/evidence_'+lang+r'.pdf}'+'\n'+
               r'\caption{'+cap+r'}\label{fig:evidence}'+'\n'+r'\end{figure*}'+'\n')
    (OUT / f'evidence_{lang}.tex').write_text(content, encoding='utf8')


if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    for language in ('en','zh'):
        draw(language)
        write_caption(language)

