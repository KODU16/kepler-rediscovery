# D4 v2　原版扫描校勘工作表

六卷文件的名称、SHA-256 和 PDF 页码偏移见 sources.csv。scan 和 scan_evidence 从 1 起算。印刷页码加 offset 得到对应 PDF 页序，该关系用于本次核对的正文段落。译本页号另记为 translation_page。空白表示缺失或未核定。

| 文件 | 用法 |
|---|---|
| mars_records.csv | 原 Excel 的 923 行与原卷位置。row 是原行号，page 是原表所引印刷页。scan_by_xls_page 沿用其引页，scan_evidence 为工作定位。day_text、time_text、excerpt 来自原转录表，非本次重新誊抄。date_label 与 dec_candidate 是工作值。 |
| issue_review.csv | 已对照原版重点核查的 39 行，含未解决争议。其余 page_mapped 仅表示页号定位。diagnostic 沿用 v1 赤纬评价筛选值。 |
| mars_equatorial.csv | 66 个日签，赤经和有符号赤纬均为度。v1_crosswalk 表示以前的选录与印刷页关联，print_v2 为本轮选录。method 描述选取的归算或配套读数，部分时刻不同。source_review 标注已发现的问题，空白不表示无误。 |
| mars_ecliptic.csv | 1593、1600 年汇总表的观测归算黄经和黄纬。黄纬北正南负，按表中原日签和原时刻保留。不要按日签直接与现代民用日期拼接。 |
| star_separations.csv | 原有 17 条和新增 16 条角距，单位度。时间的 + 表示分数部分待确定。 |
| sun_longitude.csv | 第 V 卷的太阳表算黄经，黄道宫序从白羊宫 0 起，表内度分秒与换算值均保留。未定标到当夜火星观测时刻。 |
| solar_declination_v1.csv | 沿用译本单独选录的 12 组太阳赤纬绝对值，此文件 pdf_page 为译本页，不能作为原卷页序使用。 |
| weather.csv | 月份检索起点及选录天气中文摘要。仅 daily_page 非空表示已查阅当日记事。月标题在前页底部时应接看下一页。 |
| coverage.csv | 工作日期、火星归算坐标、太阳表算黄经、天气和太阳赤纬资料的覆盖情况。 |
| daily_prior_candidates.csv | 火星赤道坐标和太阳表算黄经同日的候选。仅供允许使用历史太阳表的实验。review 中标记时制、日期边界或数值争议。 |

日签未统一成现代 UTC。clock 和 time_label 保留历史计时含义，部分按相应分数换算为时分秒。工作表中的 gregorian_if_julian 为条件转换。1600 年不应默认采用旧历。所有拟合均应按日期或观测夜切分，禁止将地平坐标、恒星角距、原读数和由其推得的坐标作为互相独立的重复证据。
