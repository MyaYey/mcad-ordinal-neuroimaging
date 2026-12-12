# 七中心静息态 fMRI 认知损害有序评分

本仓库为 **信息搜索与人工智能-2026秋季** 课程的作业项目。研究比较脑区内动力学、脑区间两两功能连接和三元 O 信息对 HC、MCI、AD 诊断等级排序的贡献。

## 研究设计

MCAD 七个中心共选取 200 名受试者（67 HC、67 MCI、66 AD）。每次留出整个中心，并在其余六个中心内另行调参。主要比较的排序一致性从 0.588 提高至 0.606，配对差值 0.018，条件 95% 区间为 −0.032 至 0.070。探索性径向基核模型保留局部、全脑 FC 和记忆系统两两连接，在同一批中心达到 0.723。该结果来自事后比较，需要外部队列验证。

## 运行

使用 Python 3、NumPy 和 SciPy。绘图另外需要 Matplotlib 和 Pillow。完整实验使用已获授权的 MCAD 数据，包含主表、基线 BIDS 元数据及其扩展 Brainnetome 分区时间序列衍生文件。目录结构见 cohort.py。数据拥有者的访问条件适用。仓库提供汇总数据。

在访问受控的个人计算目录中克隆本项目，指定只读数据目录，然后依次运行：

```bash
export MCAD_ROOT=/path/to/authorized/MCAD
bash run.sbatch
bash extension.sbatch
```

使用 Slurm 时可依次提交这两个单作业脚本。第二步读取第一步产生的 private/cohort.csv、特征和折外预测。若只想查看结果，aggregate.json 和 extension.json 已含论文使用的汇总值。tables.py 根据主分析汇总值生成表格。workflow_figure.py 生成方法流程图的中英文矢量版本。evidence_figure.py 使用 aggregate.json 绘制双语六面板结果图；运行前将 nature-figure 的 scripts 目录加入 PYTHONPATH，以启用面板对齐审计。中文图使用 Microsoft YaHei，英文图使用 Arial。两种图均写入 figures/revision/。

## 文件

- cohort.py、features.py、study.py 负责分层抽样、质控和特征提取。
- model.py、analysis.py 实现比例优势模型、中心外推验证、配对自助法和 MMSE 关联分析。
- extension.py、extension_protocol.md 实现完整特征线性核及径向基核的探索性比较。
- private/ 用于本地受限数据和逐人预测，已列入 Git 忽略规则。

