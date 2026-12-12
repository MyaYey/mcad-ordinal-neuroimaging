"""Select and QC copies of candidate data under the private project directory."""
import csv
import hashlib
import json
import os
import re
import shutil
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(os.environ.get('MCAD_ROOT', 'MCAD'))
ATLAS = Path('fmriprep/processed/time_series/BNA274')
PRIVATE = Path('private')
SEED = 20261211


def write_csv(path, rows):
    with open(path, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def prepare(excluded=(), seed=SEED, *, census=False):
    PRIVATE.mkdir(exist_ok=True, mode=0o700)
    meta = PRIVATE / 'metadata.csv'
    shutil.copyfile(next(ROOT.glob('*.csv')), meta)
    with meta.open() as f:
        rows = list(csv.DictReader(f))
    if len({r['sub'] for r in rows}) != len(rows):
        raise ValueError('Duplicate master IDs')
    for name in ['brant_roi_info.csv','roi_history.txt','BN_Atlas_274_with_cerebellum_without_255.nii.gz']:
        shutil.copyfile(ROOT/ATLAS/name, PRIVATE/name)
    excluded = set(excluded)
    rows = [r for r in rows if r['sub'] not in excluded]
    rng = np.random.default_rng(seed)
    selected, attempts = [], []
    for group, total in enumerate([67, 67, 66], 1):
        quotas = np.full(7,total//7)
        quotas[rng.permutation(7)[:total%7]] += 1
        pools = {s:list(rng.permutation([r for r in rows if int(r['Group'])==group and int(r['center'])==s])) for s in range(1,8)}
        accepted = Counter()
        while census or sum(accepted.values()) < total:
            sites = sorted((s for s in pools if pools[s]),key=lambda s:(accepted[s]>=quotas[s-1],accepted[s],s))
            if not sites:
                if census:
                    break
                raise RuntimeError('Insufficient eligible subjects')
            site = sites[0]
            r = pools[site].pop()
            sub = r['sub']
            try:
                assert re.fullmatch('sub-[0-9]+',sub)
                if site in (1,2,4,5,7):
                    assert ('_NC','_MC','_AD')[group-1] in r['Subj_fmri']
                assert np.isfinite([float(r[k]) for k in ('Age','Gender','MMSE','mean-FD')]).all()
                if not (0<=float(r['mean-FD'])<=0.5 and 0<=float(r['MMSE'])<=30):
                    raise ValueError('metadata threshold')
                ts = PRIVATE/(sub+'.txt')
                shutil.copyfile(ROOT/ATLAS/'mean_ts'/(sub+'_ts.txt'),ts)
                sidecars = list((ROOT/'BIDS'/sub/'ses-1'/'func').glob('*run-0_bold.json'))
                if len(sidecars)!=1:
                    raise ValueError('sidecar count')
                side = PRIVATE/(sub+'.json')
                shutil.copyfile(sidecars[0],side)
                tr = json.loads(side.read_text())['RepetitionTime']
                x = np.loadtxt(ts)
                if tr!=2 or x.shape!=(int(r['ts_length']),273) or not np.isfinite(x).all() or np.mean(np.ptp(x,axis=0)>0)<0.90:
                    raise ValueError('time series QC')
                selected.append({**{k:r[k] for k in ('sub','Group','center','Age','Gender','MMSE','mean-FD','ts_length')},'TR':tr,'constant':int((np.ptp(x,axis=0)==0).sum()),'sha256':hashlib.sha256(ts.read_bytes()).hexdigest()})
                accepted[site]+=1
                status='included'
            except (FileNotFoundError,ValueError,AssertionError) as e:
                status=type(e).__name__+':'+str(e)
            attempts.append(dict(sub=sub,site=site,group=group,status=status))
    counts = Counter((int(r['Group']),int(r['center'])) for r in selected)
    assert len(counts)==21
    if census:
        assert len(attempts) == len(rows) == len({r['sub'] for r in attempts})
    elif not excluded:
        assert min(counts.values())>=9 and max(counts.values())<=10
    if not census:
        assert [sum(v for (g, _), v in counts.items() if g == group) for group in (1, 2, 3)] == [67, 67, 66]
    write_csv(PRIVATE/'cohort.csv', selected)
    write_csv(PRIVATE/'screening.csv',attempts)
    return selected

