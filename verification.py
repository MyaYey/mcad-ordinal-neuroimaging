"""Evaluate frozen development configurations in disjoint MCAD participants."""
import csv
import json
import os
from pathlib import Path

import numpy as np

from analysis import concordance
from cohort import PRIVATE, prepare, write_csv
from extension import BLOCKS, CONFIGS, candidates, conditional_ci
from features import extract, setup
from model import median_class


def read_rows(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


def verify():
    development = Path(os.environ['MCAD_DEVELOPMENT_PRIVATE']).resolve()
    if PRIVATE.resolve() == development or PRIVATE.exists():
        raise RuntimeError('Run in a new, empty private working directory')
    original = read_rows(development/'cohort.csv')
    excluded = {r['sub'] for r in read_rows(development/'screening.csv')}
    assert len(original)==200 and all(r['sub'] in excluded for r in original)
    rows = prepare(excluded=excluded, seed=20261212)
    assert len(rows)==len({r['sub'] for r in rows})==200
    assert not excluded.intersection(r['sub'] for r in rows)
    assert not {r['sha256'] for r in original}.intersection(r['sha256'] for r in rows)
    settings = setup()
    extracted = [extract(r,settings) for r in rows]
    with np.load(development/'features.npz') as archive:
        blocks = {k:np.vstack([archive[k], [f[k] for f in extracted]]) for k in BLOCKS}
    frozen = {}
    for r in read_rows(development/'extension_predictions.csv'):
        key = (int(r['center']), (r['kernel'],r['triplets']=='True'))
        p = float(r['penalty'])
        assert frozen.setdefault(key,p)==p
    assert len(frozen)==28
    sites = np.array([int(r['center']) for r in original+rows])
    in_dev = np.arange(len(sites))<len(original)
    fit_labels = np.r_[[int(r['Group'])-1 for r in original],np.full(len(rows),-1)]
    score = {key:np.full(len(rows),np.nan) for key in CONFIGS}
    classes = {key:np.full(len(rows),-1) for key in CONFIGS}
    records = []
    for site in range(1,8):
        train = in_dev & (sites!=site)
        test = ~in_dev & (sites==site)
        subset = test[~in_dev]
        for key,penalty,pr in candidates(blocks,fit_labels,train,test):
            if frozen[site,key]!=penalty:
                continue
            values = 50*(pr[:,1]+2*pr[:,2])
            score[key][subset] = values
            classes[key][subset] = median_class(pr)
            for i,s,p in zip(np.flatnonzero(subset),values,pr):
                records.append(dict(sub=rows[i]['sub'],center=site,kernel=key[0],triplets=key[1],
                    penalty=penalty,p0=p[0],p1=p[1],p2=p[2],score=s))
    assert len(records)==800 and all(np.isfinite(s).all() for s in score.values())
    write_csv(PRIVATE/'verification_predictions.csv',records)
    y = np.array([int(r['Group'])-1 for r in rows])
    site = sites[~in_dev]
    centers = np.unique(site)
    results = []
    primary = score['rbf',False]
    for key,s in score.items():
        c = [concordance(s[site==v],y[site==v]) for v in centers]
        ci = np.array(conditional_ci(s,np.zeros(len(s)),site,y))+.5
        results.append(dict(kernel=key[0],triplets=key[1],C=np.mean(c),ci=ci.tolist(),by_center=c,
            adjacent=[np.mean([concordance(s[site==v],y[site==v],g) for v in centers]) for g in (0,1)],
            mae=np.mean([abs(y[site==v]-classes[key][site==v]).mean() for v in centers]),
            diff_ci_vs_primary=conditional_ci(s,primary,site,y)))
    report = dict(screened=len(read_rows(PRIVATE/'screening.csv')),n=len(rows),
        counts=[np.bincount(y[site==v],minlength=3).tolist() for v in centers],models=results)
    Path('verification.json').write_text(json.dumps(report,indent=2,allow_nan=False))


if __name__=='__main__':
    verify()

