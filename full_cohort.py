"""Run the exhaustive nested analysis and a development-frozen sensitivity analysis."""
import csv
import json
import os
from pathlib import Path

import numpy as np

from analysis import concordance, summarize
from cohort import PRIVATE, prepare, write_csv
from extension import BLOCKS, candidates, conditional_ci, main as run_kernels
from features import check_omega, extract, setup
from model import median_class, run


def read_rows(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


def frozen_remainder(rows, blocks):
    dev = Path(os.environ['MCAD_DEVELOPMENT_PRIVATE'])
    verification = Path(os.environ['MCAD_VERIFICATION_PRIVATE'])
    original = read_rows(dev/'cohort.csv')
    previous = read_rows(verification/'cohort.csv')
    dev_ids = {r['sub'] for r in original}
    old_ids = dev_ids | {r['sub'] for r in previous}
    ids = [r['sub'] for r in rows]
    assert len(dev_ids)==200 and len(old_ids)==400 and old_ids.issubset(ids)
    original_hash = {r['sub']:r['sha256'] for r in original+previous}
    assert all(original_hash[r['sub']]==r['sha256'] for r in rows if r['sub'] in old_ids)
    penalties = {}
    for r in read_rows(dev/'extension_predictions.csv'):
        if r['kernel']=='rbf' and r['triplets']=='False':
            site = int(r['center'])
            assert penalties.setdefault(site,float(r['penalty']))==float(r['penalty'])
    assert len(penalties)==7
    is_dev = np.array([i in dev_ids for i in ids])
    fresh = np.array([i not in old_ids for i in ids])
    center = np.array([int(r['center']) for r in rows])
    labels = np.array([int(r['Group'])-1 for r in rows])
    s = np.full(len(rows),np.nan)
    predicted = np.full(len(rows),-1)
    records = []
    for site in range(1,8):
        train = is_dev & (center!=site)
        test = fresh & (center==site)
        for key,penalty,pr in candidates(blocks,np.where(is_dev,labels,-1),train,test):
            if key!=('rbf',False) or penalty!=penalties[site]:
                continue
            s[test] = 50*(pr[:,1]+2*pr[:,2])
            predicted[test] = median_class(pr)
            for i,p in zip(np.flatnonzero(test),pr):
                records.append(dict(sub=ids[i],center=site,y=labels[i],score=s[i],p0=p[0],p1=p[1],p2=p[2],penalty=penalty))
    assert len(records)==fresh.sum() and np.isfinite(s[fresh]).all()
    write_csv(PRIVATE/'frozen_remainder_predictions.csv',records)
    s,y,site,cl=s[fresh],labels[fresh],center[fresh],predicted[fresh]
    cs=np.unique(site)
    def rank(adj=None):
        return [concordance(s[site==v],y[site==v],adj) for v in cs]
    return dict(n=len(s),counts=np.bincount(y,minlength=3).tolist(),by_center=rank(),C=np.mean(rank()),
        ci=(np.asarray(conditional_ci(s,np.zeros(len(s)),site,y))+.5).tolist(),
        adj=[np.mean(rank(g)) for g in (0,1)],mae=np.mean([np.abs(cl[site==v]-y[site==v]).mean() for v in cs]))


def main():
    if PRIVATE.exists():
        raise RuntimeError('Use a new private working directory')
    check_omega()
    rows=prepare(census=True)
    assert len({r['sha256'] for r in rows})==len(rows)
    print('Eligible:',len(rows),flush=True)
    config=setup()
    vectors=[extract(r,config) for r in rows]
    blocks={k:np.stack([v[k] for v in vectors]) for k in vectors[0]}
    np.savez_compressed(PRIVATE/'features.npz',**blocks)
    data=frozen_remainder(rows,blocks)
    Path('full_remainder.json').write_text(json.dumps(data,indent=2,allow_nan=False))
    summarize(rows,run(rows,blocks))
    Path('aggregate.json').rename('full_aggregate.json')
    run_kernels(expected_n=len(rows))
    Path('extension.json').rename('full_kernels.json')


if __name__=='__main__':
    main()

