# 分析复现

## 环境

正式数值分析使用 Windows、Python 3.13、NumPy 2.4.6、SciPy 1.18.1、pandas 3.0.3。部分对照在 Linux 服务器完成。依赖见 requirements.txt。无需显卡或神经网络权重。

## 三种复核范围

1. **关系搜索**。运行 python stage11/period_scale.py。仅需上游冻结输出和代码。third.csv 首行为六点，后六行依次省略一颗行星。a 是一圈 2048 点中最长弦的一半，以地球归一化。误差为预测周期减原拟合周期，再除以原拟合周期。指数候选由分子和分母不超过 5 的互质正整数组成。自由回归和残差计算用对数，属于现代评价方法。
2. **从结构化资料重建最终模型**。保留版本库中的各阶段输入，先执行 python stage11/radial.py，再执行 python stage11/period_scale.py。前者读取已保存的初值、配对视线来源、阶段 14 比较模型、历史周期与事件表。发布版 joint.py、radial.py 使用 page_lookup.csv 查得译本页序，原文不随仓库分发。浮点库不同可能改变优化路径，核对 compare.csv 与 fit.json 的数值及终止状态。stage11/diagnose_targeted.py 是阶段 14 分析脚本，阶段 15 复用了其中的 check 函数。
3. **从文献起始重做整理**。需自行取得 SOURCES.md 所列材料，部分步骤含人工选录。模拟从 src/simulation/generate.py 开始，早期搜索从 stage34/execute.py 开始。阶段 5、6 的说明见各自 README。阶段 7 运行 trials.py、stats.py 和 history.py。阶段 8 和 9 服务器入口见 server_results_ascii 与 validation_results_ascii 中的脚本，勿在登录节点照搬进程数。阶段 11 起依次涉及 gather.py、joint.py、extend.py、world.py、targeted.py 和 radial.py。原始网页与扫描文本未打包，无法直接从空目录重做原始转录。

## 口径与版本

- [阶段 9 原始清单](results/stage8/validation_server/manifest.json)对应 52 个旧任务。validation 子目录的低预算结果仅验证运行流程。旧版 weighted_periods.csv 在测试段重估系数，不能用其中的 holdout 字段衡量外推。第三定律脚本在每折只使用其余五颗行星估计尺度关系。
- 阶段 12 输入含 D4 1077 个标量、56 个正文补充和 39 个附录补充，共 1172 个。东亚及阿拉伯事件共 383 个。阶段 11/12 的早期文字说明与后续表格可能有差异，按逐行输出计数。
- 阶段 15 的 899 行主表包含配对替代项。另有太阳投影、历史事件与软先验。阶段 15 未按旧模型残差删除 1591 年的训练资料。九次核对排除历法待查的 1600 年，八次额外单列 1591 年。
- 论文由 reports/paper.py 在 Windows 上使用 python-docx、Pillow、微软雅黑和宋体生成。PDF 为 Word 导出版本。SHA256SUMS 列出发布时文件的字节校验值，在重跑前可用 sha256sum -c SHA256SUMS 检查。
