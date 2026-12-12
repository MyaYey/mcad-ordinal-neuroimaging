"""Typeset bilingual cohort, proportional-odds and kernel tables from released aggregates."""
import json
from pathlib import Path

data=json.loads(Path('full_aggregate.json').read_text())
kernels=json.loads(Path('full_kernels.json').read_text())


def table(caption,label,columns,header,rows):
    contents=[r'\begin{table}[!t]\centering\caption{'+caption+r'}\label{tab:'+label+'}',
        r'{\setlength{\tabcolsep}{3pt}\begin{tabular}{'+columns+r'}\hline',
        ' & '.join(header)+r'\\\hline']
    contents.extend(' & '.join(map(str,row))+r'\\' for row in rows)
    contents.append(r'\hline\end{tabular}}\end{table}')
    return '\n'.join(contents)


def render(zh):
    t=lambda en,cn:cn if zh else en
    cohort=[]
    for row in data['cohort']:
        cohort.append([row['center'],*row['counts'],f"{row['age']:.1f}",f"{row['FD']:.3f}"])
    output=[table(t('All eligible participants by center','各中心全部合格受试者构成'),'cohort','crrrrr',
        [t('Site','中心'),'HC','MCI','AD',t('Mean age (y)','平均年龄（岁）'),t('Mean FD (mm)','平均 FD（mm）')],cohort)]
    names=[t('Age, sex, FD','年龄、性别、FD'),t('Local','局部动力学'),'FC',t('Triplets','三元组'),
        t('Local + FC','局部＋FC'),t('Fusion','融合'),t('Matched edges','匹配连接'),t('Edge control','连接对照')]
    order=['Covariates','Local','FC','Triplets','Local+FC','Fusion','Matched edges','Edge control']
    models=[]
    for name,key in zip(names,order):
        row=data['models'][key]
        models.append([name,*[f'{n:.3f}' for n in [row['C'],*row['adj'],row['MAE']]]])
    output.append(table(t('Ordinal models refitted in the full cohort','在全队列中重新拟合的有序模型'),'models','lrrrr',
        [t('Representation','特征组合'),'$C$','HC--MCI','MCI--AD','MAE'],models))
    models=[]
    for row in kernels:
        model=t('Linear','线性') if row['kernel']=='linear' else t('Radial','径向基')
        addition=t('Yes','有') if row['triplets'] else t('No','无')
        models.append([model,addition,*[f'{n:.3f}' for n in [row['C'],*row['adjacent'],row['mae']]]])
    output.append(table(t('Kernel models refitted in the full cohort','在全队列中重新拟合的核模型'),'fullkernels','llrrrr',
        [t('Kernel','核'),t('Triplets','三元组'),'$C$','HC--MCI','MCI--AD','MAE'],models))
    return '\n\n'.join(output)


if __name__=='__main__':
    for language in ('en','zh'):
        Path(f'full_tables_{language}.tex').write_text(render(language=='zh'),encoding='utf8')
