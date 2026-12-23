# 从第谷的观测到开普勒定律

**把近两千年的观测放在一起，能从中读出什么规律？**

[阅读新版全文 PDF](reports/kepler-story.pdf) · [下载 Word 版](reports/kepler-story.docx) · [六星技术报告](reports/kepler-final.pdf) · [复现说明](REPRODUCE.md) · [数据与引用](SOURCES.md)

从公元前 3 世纪的巴比伦泥板到第谷时代的观测簿，行星在天空中一次次相遇。我们想知道，程序能否在不把开普勒定律写进轨道计算的情况下，先借这些记录校准行星平均运动，再从画出的轨迹里认出三条定律。

## 第一部分　第谷的观测能告诉我们什么

利用第谷观测资料和哥白尼的历史周期，程序选中了火星日心距离的平方项，也从六颗行星中选出了 3/2 次幂。最初的圆周组合给出的火星长轴方向却偏了 84.52°，最近焦点离太阳有半长轴的 12.50%。

## 第二部分　把近两千年的观测接起来

加入东亚和巴比伦的 393 条相遇记录后，程序可以在历史周期初值附近试调六颗行星的平均运动。[分步试算](strict/exploration/staged_results.csv)中，先试周期、再固定周期重建轨道，符合记载的事件由 44 条增至 78 条。改善火星焦点位置还需要放宽轨迹构造并共同调整行星位置。

[最终模型](strict/exploration/final_model.json)采用六星周期与轨迹联合试算，事件权重为 0.1。下面三项结果均来自同一组冻结轨迹。

| 规律 | 主要结果 |
|---|---|
| 第一定律 | 火星最近焦点距太阳为半长轴的 1.145%，长轴夹角 0.678°。三组留年偏差为 0.83% 至 14.82% |
| 第二定律 | 火星 60 个等时扇区的面积相对极差为 0.582%，六星中三颗选中平方项 |
| 第三定律 | 19 个候选中 3/2 排第一。冻结后依次去掉一颗行星，六次均选中 3/2 |

五种可调周期方案中，最终模型的直接观测留年平均绝对角差最低，为 28.07′。固定周期对照为 26.39′。更多相遇事件符合记录，并未带来整体预测精度的提高。详见[选模结果](strict/exploration/final_selection.csv)、[三条规律的比较](strict/exploration/laws_summary.csv)和[逐星结果](strict/exploration/laws_bodies.csv)。

## 初版资料

[初版论文 PDF](reports/kepler-study.pdf) · [初版 Word](reports/kepler-study.docx) · [初版方法审计](AUDIT.md) · [联合重建增补稿](reports/six-supplement.pdf)

本版只采用历史观测、已有周期、圆周与三角几何、算术试值和整数比例。计算机用数组并行执行相同的几何运算。没有重力方程、现代星历或预训练权重。自动搜索在研究者指定的候选族内进行，不能等同于独立发现全部三定律。

| 检验 | 重跑结果 |
|---|---|
| 火星轨道 | 双焦点距离和变化小于单中心构造，太阳距最近焦点仍有半长轴的 12.50% |
| 等时运动 | 0 至 4 次幂中平方项最稳定。最大等时面积比最小高 4.29% |
| 六行星比例 | 19 个小整数比中选出 3/2，六次逐一留出均选出相同比例。水星留一误差约 12.19% |

## 运行初版

```bash
python -m pip install -r requirements.txt
python strict/run.py
python strict/check.py
```

- [观测提取](strict/records.py) · [历史圆周构造与候选搜索](strict/run.py) · [史料核对和留一](strict/check.py)
- [模型](strict/output/model.json) · [551 个字段](strict/output/observations.csv) · [面积](strict/output/sectors.csv) · [比例](strict/output/proportions.csv) · [留一结果](strict/output/leave_one.csv)
- 旧无周期对照仅存档于 results/stage8/validation_server，不进入本轮。早期模拟及现代优化不在当前版本。旧提交可供核查研究沿革。引用时注明提交号和底层数据来源。
