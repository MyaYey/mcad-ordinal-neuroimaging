# 七中心静息态 fMRI 认知损害有序评分

本仓库为 **信息搜索与人工智能-2026秋季** 课程的作业项目。研究比较脑区内动力学、脑区间两两功能连接和三元 O 信息对 HC、MCI、AD 诊断等级排序的贡献。


## 全量 MCAD 结果
论文最终分析逐条筛查 809 条主表记录，纳入 HC 249 人、MCI 242 人、AD 280 人，共 771 人。三元特征的配对增益为 0.010，条件 95% 区间为 −0.008 至 0.029。不含三元特征的径向基核在七个留出中心的平均一致性为 0.755（0.728 至 0.783），HC–MCI 为 0.637，MCI–AD 为 0.749。原 200 人开发及另 200 人锁定验证均为早期阶段，已包含在这 771 人中。

最终图表使用 full_aggregate.json、full_kernels.json 和 full_remainder.json。full_tables.py 生成两种语言的表格；workflow_figure.py 与 evidence_figure.py 生成论文中的矢量图。早期的 aggregate.json、extension.json 和 verification.json 单独保留作历史复核。

## 初始开发研究设计

MCAD 七个中心共选取 200 名受试者（67 HC、67 MCI、66 AD）。每次留出整个中心，并在其余六个中心内另行调参。主要比较的排序一致性从 0.588 提高至 0.606，配对差值 0.018，条件 95% 区间为 −0.032 至 0.070。探索性径向基核模型保留局部、全脑 FC 和记忆系统两两连接，在同一批中心达到 0.723。该结果来自事后比较，需要外部队列验证。

## 运行

使用 Python 3、NumPy 和 SciPy。绘图另外需要 Matplotlib 和 Pillow。完整实验使用已获授权的 MCAD 数据，包含主表、基线 BIDS 元数据及其扩展 Brainnetome 分区时间序列衍生文件。目录结构见 cohort.py。数据拥有者的访问条件适用。仓库提供汇总数据。

在访问受控的个人计算目录中克隆本项目，指定只读数据目录，然后依次运行：

```bash
export MCAD_ROOT=/path/to/authorized/MCAD
bash run.sbatch
bash extension.sbatch
```

使用 Slurm 时可依次提交这两个单作业脚本。第二步读取第一步产生的 private/cohort.csv、特征和折外预测。若只想查看结果，aggregate.json 和 extension.json 已含论文使用的汇总值。tables.py 根据主分析汇总值生成表格。workflow_figure.py 生成方法流程图的中英文矢量版本。evidence_figure.py 使用 full_aggregate.json 绘制双语六面板结果图；运行前将 nature-figure 的 scripts 目录加入 PYTHONPATH，以启用面板对齐审计。中文图使用 Microsoft YaHei，英文图使用 Arial。两种图均写入 figures/revision/。

## 文件

- cohort.py、features.py、study.py 负责分层抽样、质控和特征提取。
- model.py、analysis.py 实现比例优势模型、中心外推验证、配对自助法和 MMSE 关联分析。
- extension.py、extension_protocol.md 实现完整特征线性核及径向基核的探索性比较。
- private/ 用于本地受限数据和逐人预测，已列入 Git 忽略规则。


## 新增 200 人的锁定验证

验证协议排除开发阶段全部 207 名已筛查候选者，在相同七个中心另筛查 212 人，纳入 200 人。预先指定的径向基核配置复用开发折的惩罚参数，各中心的新增个体均由仅在其他六个中心原样本上拟合的模型评分。中心等权一致性为 0.704（条件 95% 区间 0.643–0.763），HC–MCI 和 MCI–AD 分别为 0.589 和 0.738。开发与验证均来自 MCAD，跨队列泛化仍待检验。协议、执行代码和汇总结果见 verification_protocol.md、verification.py、verification.json。

在已运行开发与扩展实验的前提下，将 MCAD_DEVELOPMENT_PRIVATE 指向含 cohort.csv、screening.csv、features.npz 和 extension_predictions.csv 的开发阶段 private 目录。设置 MCAD_ROOT 后，在新的受限工作目录放置仓库 Python 源码和 verification.sbatch，运行一次 sbatch verification.sbatch。该作业会建立新的 private 目录并输出 verification.json。公开仓库中的 figures/revision/ 包含双语流程图 PDF、可编辑 SVG 及图注。

## 全量复现
完成前两个阶段后，在新的受控工作目录放置本仓库的 Python 脚本和 full_cohort.sbatch。设置 MCAD_ROOT 指向已授权的源数据，MCAD_DEVELOPMENT_PRIVATE 和 MCAD_VERIFICATION_PRIVATE 分别指向原开发、验证的 private 目录。一次提交 sbatch full_cohort.sbatch 即可完成全面筛查、提取特征、嵌套中心留出验证及原模型在剩余受试者中的验证。相邻组分析仅在同时具备两个相应诊断组的中心计算。所有中心均参与全队列评估。剩余 371 人敏感性分析的总体排序和相邻排序分别可在六个和四个中心估计。
