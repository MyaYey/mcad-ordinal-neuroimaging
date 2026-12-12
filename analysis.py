"""Aggregate held-out predictions and cognition associations for publication."""
import json
from pathlib import Path
import numpy as np
from scipy.stats import spearmanr, t as student_t
from cohort import SEED
from model import MODELS

def concordance(score,y,adj=None):
    a,b=np.where(y[:,None]>y[None,:])
    if adj is not None:
        keep=(y[a]==adj+1)&(y[b]==adj)
        a,b=a[keep],b[keep]
    return np.mean((score[a]>score[b])+.5*(score[a]==score[b]))


def summarize(rows,records):
    site=np.array([int(r['center']) for r in rows])
    y=np.array([int(r['Group'])-1 for r in rows])
    centers=np.unique(site)
    subj=[r['sub'] for r in rows]
    age,gender,fd,length,mmse=[np.array([float(r[k]) for r in rows]) for k in ('Age','Gender','mean-FD','ts_length','MMSE')]
    result={}
    result['cohort']=[dict(center=int(s),counts=np.bincount(y[site==s],minlength=3).tolist(),age=age[site==s].mean(),gender1=int((gender[site==s]==1).sum()),FD=fd[site==s].mean(),frames=sorted(set(length[site==s]))) for s in centers]
    result['models']={}
    scores={}
    for name in MODELS:
        d={r['sub']:r for r in records if r['model']==name}
        assert len(d)==len(rows)
        score=np.array([d[k]['score'] for k in subj])
        pred=np.array([d[k]['pred'] for k in subj])
        scores[name]=score
        per_site=[concordance(score[site==s],y[site==s]) for s in centers]
        cm=np.zeros((3,3),int)
        np.add.at(cm,(y,pred),1)
        result['models'][name]=dict(by_center=per_site,C=np.mean(per_site),MAE=np.mean([np.abs(y[site==s]-pred[site==s]).mean() for s in centers]),adj=[np.mean([concordance(score[site==s],y[site==s],g) for s in centers]) for g in (0,1)],confusion=cm.tolist())
    rng=np.random.default_rng(SEED)
    draws=[]
    for s in centers:
        ix=np.concatenate([rng.choice(np.flatnonzero((site==s)&(y==g)),size=(2000,np.sum((site==s)&(y==g))),replace=True) for g in range(3)],axis=1)
        a,b=np.where(y[ix[0]][:,None]>y[ix[0]][None,:])
        def sampled(name):
            d=scores[name][ix[:,a]]-scores[name][ix[:,b]]
            return ((d>0)+.5*(d==0)).mean(1)
        draws.append(sampled('Fusion')-sampled('Local+FC'))
    delta=np.subtract(result['models']['Fusion']['by_center'],result['models']['Local+FC']['by_center'])
    result['delta']=dict(mean=delta.mean(),ci=np.quantile(np.mean(draws,0),[.025,.975]).tolist(),leave_one=[np.delete(delta,i).mean() for i in range(7)],by_center=delta.tolist())
    score=scores['Fusion']
    result['rho']=[list(spearmanr(score[m],mmse[m])) for m in [np.ones(len(y),bool),y==0,y==1,y==2]]
    design=np.column_stack([np.ones(len(y)),score/10,y==1,y==2,age,gender,fd]+[site==s for s in centers[1:]])
    assert np.linalg.matrix_rank(design)==design.shape[1]
    pinv=np.linalg.pinv(design)
    beta=pinv@mmse
    leverage=np.einsum('ij,ji->i',design,pinv)
    se=np.linalg.norm(pinv[1]*(mmse-design@beta)/(1-leverage))
    df=len(y)-design.shape[1]
    result['adjusted']=dict(beta=beta[1],se=se,ci=(beta[1]+np.array([-1,1])*student_t.ppf(.975,df)*se).tolist(),p=2*student_t.sf(abs(beta[1]/se),df))
    result['score_quantiles']=[np.percentile(score[y==g],[10,25,50,75,90]).tolist() for g in range(3)]
    result['screened']=sum(1 for _ in open('private/screening.csv'))-1
    result['reasons']=dict(__import__('collections').Counter(r['status'].split(':')[0] if r['status'].startswith('FileNotFound') else r['status'] for r in __import__('csv').DictReader(open('private/screening.csv'))))
    result['n_constant']=sum(int(r['constant'])>0 for r in rows)
    Path('aggregate.json').write_text(json.dumps(result,indent=2,allow_nan=False))

