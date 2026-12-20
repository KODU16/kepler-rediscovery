# D4 历史资料工作版 v1

优先读 D4_coverage.csv。所有日期均是史料日签，不能直接当成公历或 UTC。空白表示尚未取得。角度为度，赤经也用度表示。保留的数字位数用于复算分数读数，不代表仪器精度。

| 数据表 | 用法 |
|---|---|
| D4_records | Pafko 转录表第 7–929 行的原文与第一轮解析，row 关联原 Excel 行号。flags 反映初筛状态。两行赤经来自原文。 |
| D4_curated | 全部行的工作日签 date_label 和赤纬 dec_candidate。original_date 与 original_dec 保留原值。page 是全集卷内页，pdf_page 是对应英译本 PDF 页。空页码表示无逐条复核记录。 |
| D4_changes | 校订和争议摘录，包括保留原值的冲突。note 为依据。 |
| D4_dec_candidates | diagnostic=1 的赤纬比较子集。排除已标记的归算、争议和时刻不明记录。unspecified 表示没有识别到明确归算标记，仍可能混有归算值。clock_candidate 是暂定本地小时。 |
| D4_mars_reduced | 从双语译本选取的火星赤经、赤纬归算值。clock_label 保留时间语义，不能与原读数重复计权。 |
| D4_star_distances | 选录的角距，单位为度。多次读数保留多行。 |
| D4_sun_index | 按太阳章节日期匹配的候选页，部分日期有多个命中。不是逐项认证的太阳位置。 |
| D4_sun_samples | 从译本选录的两次太阳赤纬绝对值。没有统一恢复符号、赤经和同时刻太阳位置。 |
| D4_coverage | 按工作日签汇总字段可用性。solar_pages 表示卷号和译本日期标题页，读数可能在下一页。same_epoch_complete 为 0 表示缺少同历元完整方向。 |
| sources | 原始表和四册双语译本的下载地址、SHA-256。 |

仅用于初步研究。严禁把空白当作零或把同一归算与原始读数视为独立观测。gregorian_if_julian 仅表示假设儒略历时的换算。1600 年尤其需要先审查历法与地点。
