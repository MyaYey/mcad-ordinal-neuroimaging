from pathlib import Path
import csv
import numpy as np
from cohort import prepare,PRIVATE
from features import setup,extract,check_omega
from model import run
from analysis import summarize

if __name__=='__main__':
    check_omega()
    rows=prepare()
    settings=setup()
    features=[extract(r,settings) for r in rows]
    blocks={k:np.stack([f[k] for f in features]) for k in features[0]}
    np.savez_compressed(PRIVATE/'features.npz',**blocks)
    summarize(rows,run(rows,blocks))

