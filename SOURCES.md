# 历史知识与观测出处

## 六星联合重建

新版沿用下表历史资料。新增水星坐标见 strict/mercury_extra.csv 和 strict/mercury_review.csv。纽伦堡三次记录取自[哥白尼第五卷第 30 章](https://de.wikisource.org/wiki/Nicolaus_Coppernicus_aus_Thorn_über_die_Kreisbewegungen_der_Weltkörper/Fünftes_Buch_Teil_B)。东亚相遇事件来自 data/world/song.csv 和 east.csv 的原文、年、月与天体字段，干支由原文提取。历日锚点为儒略历 1582 年 10 月 5 日甲戌。巴比伦日记 X102620 o 12 和 X301342 o 3 的纪年、月份与夜次见 strict/ancient.py，最终采用的方向约束和日期范围见 strict/six.py。其余巴比伦候选未纳入。具体记录及误差见 strict/exploration/final_events.csv。

新版文章重写参考 [starx237 的自然语言写作规则](https://github.com/starx237/readable-ai-writing)。

## 初版

[论文第 5 页](reports/kepler-study.pdf)列出引用信息。数据表可能含现代语言转录、历史研究者的校注或额外列。程序实际读取字段以 [records.py](strict/records.py)、[run.py](strict/run.py) 和 [check.py](strict/check.py) 为准。

| 来源 | 用途 |
|---|---|
| [哥白尼，1543，第五卷](https://archive.org/details/nicolaicopernici00cope_1) | data/historical_knowledge/pre1600_planet_periods.csv 的会合次数及年数，结合史料日数改正从头换算周期 |
| [Pafko 火星表](https://www.pafko.com/tycho/observe.html) | data/historical_clean/D4_records.csv 的原数值、历史日期与行号 |
| [第谷全集目录](https://dsl.dk/publication?id=150)、[译本及网址](data/historical_clean/sources.csv) | data/D4_v2 下的赤道坐标、恒星角距、太阳表，stage11 中的 readings、radial、projection，results/targeted 中的 solar 和 mars_arcs。L 表示译本转录行号。两种坐标与夹角可能同源 |
| [托勒密](https://archive.org/details/ptolemys-almagest-toomer)、[马拉盖](https://doi.org/10.1344/suhayl2019.16-17.5)、[伊本·尤努斯](https://archive.org/details/NoticesEtExtraitsDesMss1799) | 只用于旧历方向和事件核对，不用于试值排序 |
| [巴比伦](https://github.com/tingyuansen/Babylonian_Dating/tree/main/data/source/adsd)、[宋史](https://zh.wikisource.org/wiki/宋史/卷056)、[高丽史](https://zh.wikisource.org/wiki/高麗史/卷四十七)、[日本书纪](https://zh.wikisource.org/wiki/日本書紀/卷第三十) | 保存既有转录以供追溯。日期存在歧义或依赖后世转换，本轮未使用。原文贡献及许可见各页 |
| [印度历算](https://archive.org/details/surya-siddhanta-english-translation-ebenezer-burgess)、[开普勒，1609](https://archive.org/details/Astronomianovaa00Kepl) | 前者存档，后者仅为先前查找观测的线索，不用于本轮选参或评分 |

来源索引只表明曾调查过该来源，完整外部文献、扫描图片及网页全文未随项目分发。
