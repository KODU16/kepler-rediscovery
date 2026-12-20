# 从第谷的观测到开普勒定律

**Kepler rediscovery from historical observations** · 计算天文学与科学史研究

[研究论文 PDF](reports/kepler-study.pdf) · [可编辑稿 DOCX](reports/kepler-study.docx) · [方法与证据](reports/阶段15-火星运动规律近似重发现.md) · [复现说明](REPRODUCE.md) · [数据来源](SOURCES.md)

如果把四百年前的角度观测交给无预训练符号回归，哪些运动规律可以恢复？本项目在日心几何和历史周期知识下重建多行星轨迹，再搜索轨道形状、面积和周期尺度关系。

| 问题 | 研究结果 | 证据边界 |
|---|---|---|
| 只靠第谷工作集能稳定识别周期吗？ | 去掉显式周期惩罚后，多初值与日期块预测不稳定 | 仍包含星位、太阳表与初始化假设。没有证明历史数据不足的普遍命题 |
| 加入历史周期知识后呢？ | 早期搜索出现椭圆，太阳未落在焦点 | 第谷的宇宙体系也容许火星绕太阳运行 |
| 联合多地资料能恢复哪些结构？ | 太阳焦点偏差为半长轴的 5.25%，等时面积变异系数 1.11% | 轨迹内诊断，探索性近似恢复 |
| 六颗行星是否呈现幂律？ | 自由指数 1.478，小整数指数搜索选出 3/2 | 更宽泛的多项式搜索首选四项式。仅在关系层留一 |

![六行星周期与轨道尺度](reports/planet_scale.png)

## 快速复核

Python 3.13 环境下，在仓库根目录执行以下命令。

```bash
python -m pip install -r requirements.txt
python stage11/period_scale.py
```

查看 [六行星结果](results/stage15/third.csv)、[模型参数](results/stage15/fit.json)、[同口径比较](results/stage15/compare.csv) 和 [冲日核对](results/stage15/oppositions.csv)。代码会更新工作目录里的结果，复现实验宜用新克隆。

## 材料结构

- `src/`、`stage34/`、`stage5/` 包含理想轨道、模拟、符号搜索与重建程序。
- `stage6/`、`stage7/`、`stage8/` 包含转录整理、噪声实验、掩码拟合、历史基线与失败对照。
- `stage11/` 包含多地观测提取、阶段 11–15 联合模型与第三定律事后检验。
- `data/`、`results/` 包含结构化资料、模拟数据、运行结果和中间产物。两份以 ascii 结尾的目录保留服务器实际使用的版本。
- `reports/` 包含论文、制图排版脚本与历次研究记录。早期报告保存当时的假设和结果，部分数值与解释已被后续修订，引用最终结果请采用论文和阶段 15 存档。

引用请使用 [CITATION.cff](CITATION.cff)，并注明所用提交和原始资料来源。
