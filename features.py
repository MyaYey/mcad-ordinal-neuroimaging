"""Regional dynamics and anatomically grouped pair and triplet features."""
import csv
from itertools import combinations, combinations_with_replacement
import numpy as np
from scipy.special import ndtri, xlogy
from scipy.stats import rankdata
from cohort import PRIVATE

MEMORY = [('rHipp','cHipp'),('A35_36r','A35_36c','A28_34','TH'),('A23d','A23v','A23c'),('A7m','A5m','dmPOS','A31'),('A9m','A10m','A14m','A11m')]


def omega(a,b,c):
    determinant = 1-a*a-b*b-c*c+2*a*b*c
    return 0.5*(np.log(determinant)-np.log1p(-a*a)-np.log1p(-b*b)-np.log1p(-c*c))


def setup():
    with (PRIVATE/'brant_roi_info.csv').open() as f:
        labels=[r['label'] for r in csv.DictReader(f)]
    assert len(labels)==len(set(labels))==273
    boundaries=[labels.index(k) for k in ['A4hf_l','A38m_l','A7r_l','A1_2_3ulhf_l','G_l','A23d_l','cLinG_l','mAmyg_l','Cerebellum_Left_I_IV']]
    atlas_groups=np.searchsorted(boundaries,np.arange(len(labels)),side='right')
    i,j=np.triu_indices(len(labels),1)
    pairs=[(atlas_groups[i]==a)&(atlas_groups[j]==b) for a,b in combinations_with_replacement(range(10),2)]
    roi=[labels.index(k+'_'+h) for family in MEMORY for k in family for h in ('l','r')]
    family=np.repeat(np.arange(5),[len(s)*2 for s in MEMORY])
    t=np.array(list(combinations(range(len(roi)),3))).T
    types=family[t].T
    masks=[(types==key).all(axis=1) for key in combinations_with_replacement(range(5),3)]
    assert all(m.any() for m in masks)
    return i,j,pairs,roi,t,masks


def extract(row,settings):
    i,j,pairs,roi,(u,v,w),masks=settings
    x=np.loadtxt(PRIVATE/(row['sub']+'.txt'))
    x[:,np.ptp(x,axis=0)==0]=np.nan
    with np.errstate(invalid='ignore',divide='ignore'):
        a,b=x[:-1],x[1:]
        a0,b0=a-a.mean(0),b-b.mean(0)
        corr=(a0*b0).sum(0)/np.sqrt((a0*a0).sum(0)*(b0*b0).sum(0))
        ratio=np.sqrt(np.mean((a-b)**2,0))/x.std(0,ddof=1)
        first,second,third=x[:-2],x[1:-1],x[2:]
        counts=np.stack([((p<q)&(q<r)).sum(0) for p,q,r in __import__('itertools').permutations((first,second,third))])
        freq=counts/counts.sum(0)
        entropy=-xlogy(freq,freq).sum(0)/np.log(6)
        local=np.concatenate([corr,ratio,entropy])
        fc=np.corrcoef(x.T)
        z=np.arctanh(np.clip(fc,-0.999999,0.999999))
        pair=np.array([np.nanmean(z[i,j][m]) for m in pairs])
        matched=z[np.ix_(roi,roi)][np.triu_indices(len(roi),1)]
        mem=x[:,roi]
        valid=np.isfinite(mem[0])
        norm=np.full(mem.shape,np.nan)
        norm[:,valid]=ndtri((rankdata(mem[:,valid],axis=0)-0.5)/len(x))
        r=0.95*np.corrcoef(norm.T)
        o=omega(r[u,v],r[u,w],r[v,w])
        trip=np.array([np.nanmean(np.maximum(sign*o[m],0)) for m in masks for sign in (1,-1)])
    return dict(local=local,fc=pair,omega=trip,edges=matched,cov=np.array([float(row[k]) for k in ('Age','Gender','mean-FD')]))


def check_omega():
    assert omega(0,0,0)==0 and omega(.4,.4,.4)>0 and omega(.4,.4,-.1)<0
    assert np.isclose(omega(.3,.2,-.1),omega(-.1,.3,.2))

