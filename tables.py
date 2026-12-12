"""Typeset the two study tables from aggregate results."""
import json
from pathlib import Path
d=json.loads(Path('aggregate.json').read_text())
rows=[r'\begin{table}[!t]\caption{Sample composition by imaging center}\label{tab:cohort}\centering',
      r'\begin{tabular}{crrrrrrr}\hline Site & HC & MCI & AD & Age & Sex 1 & FD & Frames\\\hline']
for s in d['cohort']:
    hc,mci,ad=s['counts']
    frames='/'.join(str(int(t)) for t in s['frames'])
    rows.append(f"{s['center']} & {hc} & {mci} & {ad} & {s['age']:.1f} & {s['gender1']} & {s['FD']:.3f} & {frames}"+r'\\')
rows+= [r'\hline\end{tabular}\par\smallskip',r'\parbox{\columnwidth}{\footnotesize Age and mean framewise displacement (FD, mm) are center means. Sex 1 is the count with source sex code 1. Frames is the observed scan length.}\end{table}']
rows+= [r'\begin{table}[!t]\caption{Performance in held-out centers}\label{tab:models}\centering',r'\begin{tabular}{lrrrr}\hline Representation & $C$ & HC--MCI & MCI--AD & MAE\\\hline']
names={'Covariates':'Age, sex, FD','Local':'Local dynamics','FC':'Whole-brain FC','Triplets':'Triplets','Local+FC':'Local and FC','Fusion':'Local, FC and triplets','Matched edges':'Matched edges','Edge control':'Local, FC and edges'}
for k,m in d['models'].items():
    rows.append(f"{names[k]} & {m['C']:.3f} & {m['adj'][0]:.3f} & {m['adj'][1]:.3f} & {m['MAE']:.3f}"+r'\\')
rows+= [r'\hline\end{tabular}\par\smallskip',r'\parbox{\columnwidth}{\footnotesize All metrics give equal weight to the seven centers. $C$ uses all different-diagnosis pairs. The middle columns restrict concordance to adjacent diagnoses. MAE measures absolute error in diagnostic ranks.}\end{table}']
Path('tables.tex').write_text('\n'.join(rows))

