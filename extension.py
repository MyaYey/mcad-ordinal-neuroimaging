"""Post hoc, nested evaluation of blockwise kernel ordinal scores."""
import csv
import json
from pathlib import Path

import numpy as np
from scipy.linalg import eigh

from analysis import concordance
from cohort import PRIVATE, SEED, write_csv

PENALTIES = [10.0, 1.0, 0.1, 0.01]
BLOCKS = ['local', 'fc', 'edges', 'omega']
CONFIGS = [(kernel, triplets) for kernel in ('linear', 'rbf') for triplets in (False, True)]


def kernels(raw, train, valid):
    a, b = raw[train], raw[valid]
    keep = np.isfinite(a).any(0)
    a, b = a[:, keep], b[:, keep]
    med = np.nanmedian(a, axis=0)
    a, b = np.where(np.isfinite(a), a, med), np.where(np.isfinite(b), b, med)
    mean, sd = a.mean(0), a.std(0)
    keep = sd > 1e-10
    a, b = (a[:, keep]-mean[keep])/sd[keep], (b[:, keep]-mean[keep])/sd[keep]
    gram = a@a.T/a.shape[1]
    cross = b@a.T/a.shape[1]
    diag = gram.diagonal()
    d = np.maximum(diag[:, None]+diag[None, :]-2*gram, 0)
    db = np.maximum((b*b).mean(1)[:, None]+diag[None, :]-2*cross, 0)
    bandwidth = np.median(d[np.triu_indices(len(d), 1)][d[np.triu_indices(len(d), 1)]>0])
    return {'linear': (gram, cross), 'rbf': (np.exp(-d/bandwidth), np.exp(-db/bandwidth))}


def candidates(data, y, train, valid):
    matrices = {k:kernels(data[k], train, valid) for k in BLOCKS}
    targets = np.column_stack((y[train]>=1, y[train]>=2)).astype(float)
    base = targets.mean(0)
    for kernel, triplets in CONFIGS:
        active = BLOCKS if triplets else BLOCKS[:3]
        gram, cross = [np.mean([matrices[k][kernel][i] for k in active], axis=0) for i in (0,1)]
        col = gram.mean(0)
        centered = gram-col[:,None]-col[None,:]+col.mean()
        cross = cross-cross.mean(1)[:,None]-col+col.mean()
        values, basis = eigh(centered)
        lhs = cross@basis
        rhs = basis.T@(targets-base)
        for penalty in PENALTIES:
            q = lhs@(rhs/(np.maximum(values,0)+penalty)[:,None])+base
            violation = q[:,0]<q[:,1]
            q[violation] = q[violation].mean(1)[:,None]
            q = np.clip(q,0,1)
            probs = np.column_stack((1-q[:,0],q[:,0]-q[:,1],q[:,1]))
            assert np.isfinite(probs).all() and (probs>=0).all() and np.allclose(probs.sum(1),1)
            yield (kernel, triplets), penalty, probs


def conditional_ci(score, ref, site, y):
    rng = np.random.default_rng(SEED)
    draws = []
    for center in np.unique(site):
        idx = np.concatenate([rng.choice(np.flatnonzero((site==center)&(y==g)),
            (2000,np.sum((site==center)&(y==g))), replace=True) for g in range(3)],axis=1)
        a,b = np.where(y[idx[0]][:,None]>y[idx[0]][None,:])
        def concord(s):
            diff = s[idx[:,a]]-s[idx[:,b]]
            return ((diff>0)+.5*(diff==0)).mean(1)
        draws.append(concord(score)-concord(ref))
    return np.quantile(np.mean(draws,0),[.025,.975]).tolist()


def main(expected_n=200, absolute_intervals=False):
    rows = list(csv.DictReader((PRIVATE/'cohort.csv').open()))
    ids = [r['sub'] for r in rows]
    y = np.array([int(r['Group'])-1 for r in rows])
    site = np.array([int(r['center']) for r in rows])
    sites = np.unique(site)
    assert len(set(ids))==len(ids)==expected_n and len(sites)==7
    with np.load(PRIVATE/'features.npz') as archive:
        data = {k:archive[k] for k in BLOCKS}
    baseline = {r['sub']:float(r['score']) for r in csv.DictReader((PRIVATE/'predictions.csv').open()) if r['model']=='Edge control'}
    ref = np.array([baseline[i] for i in ids])
    scores = {key:np.full(len(y),np.nan) for key in CONFIGS}
    pred = {key:np.full(len(y),-1) for key in CONFIGS}
    records = []
    for held in sites:
        outer = site!=held
        inner_scores = {(key,p):[] for key in CONFIGS for p in PENALTIES}
        for v in sites[sites!=held]:
            for key,p,pr in candidates(data,y,outer&(site!=v),site==v):
                inner_scores[key,p].append(concordance(50*(pr[:,1]+2*pr[:,2]),y[site==v]))
        chosen = {key:max(PENALTIES,key=lambda p:round(np.mean(inner_scores[key,p]),12)) for key in CONFIGS}
        for key,p,pr in candidates(data,y,outer,~outer):
            if p!=chosen[key]: continue
            score = 50*(pr[:,1]+2*pr[:,2])
            scores[key][~outer] = score
            pred[key][~outer] = (np.cumsum(pr,axis=1)[:,:2]<.5).sum(1)
            for i,prob,s in zip(np.flatnonzero(~outer),pr,score):
                records.append(dict(sub=ids[i],center=held,kernel=key[0],triplets=key[1],penalty=p,p0=prob[0],p1=prob[1],p2=prob[2],score=s))
        print('Completed',held,flush=True)
    write_csv(PRIVATE/'extension_predictions.csv',records)
    report = []
    for key in CONFIGS:
        s = scores[key]
        assert np.isfinite(s).all()
        per = [concordance(s[site==v],y[site==v]) for v in sites]
        c_ref = np.mean([concordance(ref[site==v],y[site==v]) for v in sites])
        report.append(dict(kernel=key[0],triplets=key[1],centers=per,C=np.mean(per),
            adjacent=[np.mean([concordance(s[site==v],y[site==v],g) for v in sites]) for g in (0,1)],
            mae=np.mean([abs(y[site==v]-pred[key][site==v]).mean() for v in sites]),
            delta=np.mean(per)-c_ref,ci=conditional_ci(s,ref,site,y)))
        if absolute_intervals:
            report[-1]['absolute_ci']=(np.asarray(conditional_ci(s,np.zeros(len(s)),site,y))+.5).tolist()
    Path('extension.json').write_text(json.dumps(report,indent=2,allow_nan=False))


if __name__=='__main__':
    main()

