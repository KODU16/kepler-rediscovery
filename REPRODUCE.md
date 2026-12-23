# 复核历史几何试验

## 最新版

使用仓库内已保存的候选参数，从根目录运行以下命令即可检查观测重放、六星周期反馈及三条规律。程序会重新生成对应结果表，建议在副本中运行。

```bash
python -m pip install -r requirements.txt
python strict/final_verify.py
python strict/final_laws.py
```

如需重算，先运行下面各步。运行时间会随机器变化。全部数据均在仓库中，计算无须联网。

```bash
python strict/run.py
python strict/check.py
python strict/explore.py
python strict/review.py
python strict/crossings.py
python strict/arc_holdout.py
python strict/ancient.py
python strict/six.py
python strict/six_check.py
python strict/staged.py
python strict/final_fit.py
python strict/final_verify.py
python strict/final_laws.py
```

staged.py 固定初步轨迹试周期，再锁定周期重建几何。final_fit.py 联合试算周期与轨迹，按六星合计 615 个留出量的平均绝对角差选择可调周期方案。其余 8 个太阳投影宽度始终用于校准。第谷和纽伦堡资料共 623 个直接观测量。古代 393 个相遇事件使用候选日期窗口，未读取旧表的精确儒略日列。每条事件保留窗口内最小偏离，只用于训练。程序将解释力与预测误差分别报告。

strict/exploration/final_model.json 保存选中模型。config 依次为事件权重、是否调整周期、是否扩展所有地外行星的小圆、是否仅使用涉及火星的事件。坐标参数按 fields 排列，角度单位为度，周期单位为日。final_tracks.csv 每星 720 个点，x、y 为轨道平面坐标，大写 X、Y、Z 为黄道系坐标。fold 为 −1 表示全样本。laws_relations.csv 中 m、n 表示 Tⁿ 与 aᵐ 的候选关系。

排版另需 python-docx、仓库中的初版 Word 模板和中文字体。运行 python strict/story.py 生成新版文章，python strict/final_paper.py 生成技术报告，使用 Word 导出 PDF。各版本文稿中有依据当次实验撰写的固定叙述，改动输入后需重新核对文字。

## 初版

在仓库根目录运行 README 的两个 Python 命令。使用 Python 3.13 和 NumPy 2.4.6，CPU 即可。仅制版另需 python-docx、Windows 中文字体和 Word。输出写入 strict/output，运行前可用 sha256sum -c SHA256SUMS 核对发布文件。

## 计算规则

1. strict/records.py 只读原始转录数字、历史角度、归算坐标及仪器记录。用儒略历四年周期计日。未调用现代历算库。星位取既有第谷卷页的历史数值。时间转换具有歧义，部分以正午近似。1600 年历法存疑的火星转录不参加拟合。
2. 由《天体运行论》第五卷会合计数和 365.25 日构造公转周期，日数改正按一日的六十进位分数换算。以主圆、一次中心平移和同向双速小圆构造位置。用球面角差绝对值之和比较试值。Python 的三角函数模拟查表与反查，未模拟印刷表的舍入误差。试值范围与步长是实验设计。没有求导、矩阵拟合或现代动力学。先定地球，再依次定火星、土星、金星、木星和水星。地日距离尺度取地球主圆半径为一。
3. 以两定点距离和比较圆和椭圆，以角度与半径的乘积比较等时运动，以三角形累加比较等时面积。比较 1 至 5 的互质整数指数，用二分试开方使不同幂次可比。候选族包含预期关系，计算并未预置获胜者。
4. 核对程序只读新模型及史料。跨千年对照采用原件中可识别的儒略历日签，马拉盖黄经按历史岁差近似，日期仍可能有现代译者换算误差。帕多瓦为同夜异地核对。样本数量按字段计算，不是独立观测次数。星表、距离和历法造成的误差未单独分离。

## 存档与限制

阶段 6 史料处理和阶段 11 手工转录表作为数据来源保留。早期工作表中的现代日期换算、质量标记或其他分析字段不作为新程序输入。历史选材曾受旧分析启发，本轮不是独立盲测。没有重新开展旧无周期实验。不同目标函数产生的误差不能直接与旧论文比较。
