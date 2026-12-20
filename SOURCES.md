# 史料与数据出处

完整书目信息见[论文](reports/kepler-study.pdf)第 5 页，代码与结果索引见第 6 页。以下仅列再获取入口，未收录参考文献文件、全文 OCR 和扫描截图。

| 数据来源 | 本仓库中的记录或用途 |
|---|---|
| [Pafko 火星表](https://www.pafko.com/tycho/observe.html)、[第谷全集目录](https://dsl.dk/publication?id=150) | data/D4_v2 与 data/historical_clean。传承相关的观测和归算不可视为独立重复 |
| [Dreyer 版卷页校验](data/D4_v2/sources.csv)、[译本及网址](data/historical_clean/sources.csv) | stage11/readings.csv、radial.csv、projection.csv。Scott Weisman 译本正文未分发 |
| [哥白尼，1543](https://archive.org/details/nicolaicopernici00cope_1)、[Burgess 英译本](https://archive.org/details/surya-siddhanta-english-translation-ebenezer-burgess) | data/historical_knowledge/pre1600_planet_periods.csv 和 data/world/indian_periods.csv，均为知识先验。前者日的小数按六十进位处理 |
| [托勒密](https://archive.org/details/ptolemys-almagest-toomer)、[星表](https://doi.org/10.1051/0004-6361/201219596)、[马拉盖研究](https://doi.org/10.1344/suhayl2019.16-17.5) | data/world/oppositions.csv、stage11/world.py 与 maragha.csv。仅使用历史星位和归算量 |
| [巴比伦转录与目录镜像](https://github.com/tingyuansen/Babylonian_Dating/tree/main/data/source/adsd) | data/world/babylon.csv，泥板号、行号和观测字段。未引用该项目的模型断代结果 |
| [宋史卷五十六](https://zh.wikisource.org/wiki/宋史/卷056)、[高丽史](https://zh.wikisource.org/wiki/高麗史/卷四十七)、[日本书纪](https://zh.wikisource.org/wiki/日本書紀/卷第三十) | data/world/song.csv 和 east.csv，按日期与重复标记筛选。维基文库文本由相应贡献者整理，参见各页历史和许可 |
| [伊本·尤努斯](https://archive.org/details/NoticesEtExtraitsDesMss1799)、[巴塔尼](https://archive.org/details/nallino-al-battini-opus-astronomicium-pars-1-3-1899) | data/world/hakemite.csv 和季节时长约束 |
| [开普勒，1609](https://archive.org/details/Astronomianovaa00Kepl) | 查找更早的记录和核对冲日，后世理论列未作为答案输入 |
| [JPL DE440](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/planets/de440.bsp) | 模拟及早期误差分析的外部输入。生成的合成数据保存在 data/synthetic |

历史资料选择、时制、符号和合并规则有不确定性。目录文件列出过候选资料，不保证每项都已训练。引用时须区分实测、归算、预测表和现代模拟。
