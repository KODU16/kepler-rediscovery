"""Single-process timing of random arithmetic expressions on synthetic arrays."""
import operator, random, time, json, statistics
from pathlib import Path
import numpy as np
from deap import gp

random.seed(1601)
ps = gp.PrimitiveSet("main", 2)
for op in (operator.add, operator.sub, operator.mul):
    ps.addPrimitive(op, 2)
# Fixed inputs and program sizes keep timings comparable across hosts.
x = np.linspace(-1, 1, 2048)
y = np.sin(x)
times = []
for _ in range(4):
    start = time.perf_counter()
    for i in range(3000):
        tree = gp.PrimitiveTree(gp.genFull(ps, 3, 3))
        score = np.mean((gp.compile(tree, ps)(x,y) - y)**2)
    times.append(time.perf_counter()-start)
result = dict(seconds=times, candidates_per_second=3000/statistics.median(times[1:]))
print(result)
out = Path(__file__).resolve().parents[1]/"results/logs"
out.mkdir(parents=True,exist_ok=True)
(out/"benchmark.json").write_text(json.dumps(result,indent=2),encoding="utf8")
