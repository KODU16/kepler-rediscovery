# 阶段 5 CPU 复现

在解压根目录使用 Python 3.13，安装依赖，然后运行主程序。单进程默认，可选双进程。

```sh
python -m pip install -r stage34/requirements.txt
python stage5/execute.py --workers 2
```

中断后重新执行相同命令。已写出 model.json 的主任务将跳过。更换配置或代码后先归档 results/stage5。正常完成后回传 kepler-results-stage5.zip，包含逐批搜索候选、轨道参数、验证结果、反例和分组表。汇总应有 85 条主任务记录。画图为可选步骤，需要 matplotlib 和中文字体，命令为 python stage5/plot.py。

若要物理隔离真值，可先仅放入 D2 和 D3 数据，运行 python stage5/fit.py 和 python stage5/control.py。待模型全部写出后再放入 D1_Earth.csv 和 D1_Mars.csv，运行 python stage5/score.py。数据目录均为 data/synthetic。
