# 从第谷的观测到开普勒定律

**以 1600 年为知识截止点的六行星几何重建** · Historical astronomy with pre-1601 methods

[论文 PDF](reports/kepler-study.pdf) · [可编辑稿](reports/kepler-study.docx) · [复现说明](REPRODUCE.md) · [数据与引用](SOURCES.md) · [方法审计](AUDIT.md)

本版只采用历史观测、已有周期、圆周与三角几何、算术试值和整数比例。计算机用数组并行执行相同的几何运算。没有重力方程、现代星历或预训练权重。自动搜索在研究者指定的候选族内进行，不能等同于独立发现全部三定律。

| 检验 | 重跑结果 |
|---|---|
| 火星轨道 | 双焦点距离和变化小于单中心构造，太阳距最近焦点仍有半长轴的 12.50% |
| 等时运动 | 0 至 4 次幂中平方项最稳定。最大等时面积比最小高 4.29% |
| 六行星比例 | 19 个小整数比中选出 3/2，六次逐一留出均选出相同比例。水星留一误差约 12.19% |

## 运行

```bash
python -m pip install -r requirements.txt
python strict/run.py
python strict/check.py
```

- [观测提取](strict/records.py) · [历史圆周构造与候选搜索](strict/run.py) · [史料核对和留一](strict/check.py)
- [模型](strict/output/model.json) · [551 个字段](strict/output/observations.csv) · [面积](strict/output/sectors.csv) · [比例](strict/output/proportions.csv) · [留一结果](strict/output/leave_one.csv)
- 旧无周期对照仅存档于 results/stage8/validation_server，不进入本轮。早期模拟及现代优化不在当前版本。旧提交可供核查研究沿革。引用时注明提交号和底层数据来源。
