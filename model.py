"""Nested, center-held-out proportional odds models."""
from itertools import product
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit
from cohort import PRIVATE,write_csv

MODELS={'Covariates':['cov'],'Local':['local'],'FC':['fc'],'Triplets':['omega'],'Local+FC':['local','fc'],'Fusion':['local','fc','omega'],'Matched edges':['edges'],'Edge control':['local','fc','edges']}
PENALTIES=[100.,10.,1.,0.1]


def transform(block,tr,te):
    a,b=block[tr],block[te]
    keep=np.isfinite(a).any(0)
    a,b=a[:,keep],b[:,keep]
    median=np.nanmedian(a,axis=0)
    a,b=np.where(np.isfinite(a),a,median),np.where(np.isfinite(b),b,median)
    mean,sd=a.mean(0),a.std(0)
    sd[sd<1e-10]=1
    a,b=(a-mean)/sd,(b-mean)/sd
    _,s,v=np.linalg.svd(a,full_matrices=False)
    k=min(10,1+np.searchsorted(np.cumsum(s*s),0.90*np.sum(s*s)))
    return a@v[:k].T,b@v[:k].T


def probabilities(theta,x):
    eta=x@theta[:-2]
    lo=expit(theta[-2]-eta)
    hi=expit(theta[-2]+theta[-1]-eta)
    return np.column_stack((lo,hi-lo,1-hi))


def fit(x,y,penalty):
    def objective(theta):
        prob=probabilities(theta,x)
        likelihood=np.maximum(prob[np.arange(len(y)),y],1e-300)
        lo,hi=prob[:,0],1-prob[:,2]
        dlo=lo*(1-lo)*((y==0).astype(float)-(y==1))/likelihood
        dhi=hi*(1-hi)*((y==1).astype(float)-(y==2))/likelihood
        beta=theta[:-2]
        grad=np.r_[x.T@(dlo+dhi)+penalty*beta,-(dlo+dhi).sum(),-dhi.sum()]
        return -np.log(likelihood).sum()+penalty*(beta@beta)/2,grad
    initial=np.r_[np.zeros(x.shape[1]),-.7,1.4]
    res=minimize(objective,initial,jac=True,method='L-BFGS-B',bounds=[(None,None)]*(len(initial)-1)+[(.0001,None)],options={'maxiter':500,'ftol':1e-12})
    if not res.success:
        raise RuntimeError(res.message)
    return res.x


def median_class(p):
    return (np.cumsum(p,axis=1)[:,:2]<.5).sum(1)


def run(rows,blocks):
    y=np.array([int(r['Group'])-1 for r in rows])
    site=np.array([int(r['center']) for r in rows])
    records=[]
    for held in np.unique(site):
        train=site!=held
        test=~train
        losses={name:np.zeros(len(PENALTIES)) for name in MODELS}
        for inner in np.unique(site[train]):
            it=train&(site!=inner)
            iv=train&(site==inner)
            mapped={k:transform(b,it,iv) for k,b in blocks.items()}
            for name,keys in MODELS.items():
                a,b=[np.column_stack([mapped[k][j] for k in keys]) for j in (0,1)]
                for j,penalty in enumerate(PENALTIES):
                    pred=probabilities(fit(a,y[it],penalty),b)
                    losses[name][j]+=np.abs(y[iv]-median_class(pred)).mean()
        mapped={k:transform(b,train,test) for k,b in blocks.items()}
        for name,keys in MODELS.items():
            idx=np.flatnonzero(np.isclose(losses[name],losses[name].min(),rtol=0,atol=1e-10))[0]
            penalty=PENALTIES[idx]
            a,b=[np.column_stack([mapped[k][j] for k in keys]) for j in (0,1)]
            p=probabilities(fit(a,y[train],penalty),b)
            assert (p>=0).all() and np.allclose(p.sum(1),1)
            for i,pr,cls in zip(np.flatnonzero(test),p,median_class(p)):
                records.append(dict(sub=rows[i]['sub'],center=held,y=y[i],model=name,penalty=penalty,p0=pr[0],p1=pr[1],p2=pr[2],score=50*(pr[1]+2*pr[2]),pred=cls))
        write_csv(PRIVATE/'predictions.csv',records)
        print('Completed center',held,flush=True)
    assert len(records)==len(MODELS)*len(rows)
    return records

