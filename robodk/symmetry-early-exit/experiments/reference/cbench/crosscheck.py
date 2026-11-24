"""Cross-check the C routines against the Python reference (and, for the exact one, rational arithmetic)."""
import math
import sys
from fractions import Fraction as F

sys.path.insert(0, ".")
from symexit import Trap, centroid_exact, centroid_sampled, shared_axis

OUT = [Trap(0, 15, 15, 30), Trap(17.5, 32.5, 32.5, 47.5), Trap(35, 50, 50, 65), Trap(52.5, 67.5, 67.5, 82.5), Trap(70, 85, 85, 100)]
OUTF = [Trap(*(F(v) for v in (t.a, t.b, t.c, t.d))) for t in OUT]
worst = {"sampled": 0.0, "table": 0.0, "exact_vs_py": 0.0, "exact_vs_rational": 0.0, "shortcut_vs_exact": 0.0}
flags = 0
rows = 0
for line in open("cbench/verify.txt"):
    p = line.split()
    n, cls, ok = int(p[0]), int(p[1]), int(p[2])
    al = [float(v) for v in p[3:8]]
    c, samp, tab, ex = (float(v) for v in p[8:12])
    active = list(zip(OUT, al))
    py_ok = shared_axis(active, 0.0, 100.0, 1e-9)
    flags += (py_ok is not None) != bool(ok)
    assert ok == (cls == 0), (cls, ok)
    worst["sampled"] = max(worst["sampled"], abs(samp - centroid_sampled(active, 0.0, 100.0, n)))
    worst["table"] = max(worst["table"], abs(tab - samp))
    worst["exact_vs_py"] = max(worst["exact_vs_py"], abs(ex - centroid_exact(active, 0.0, 100.0)))
    exact_q = centroid_exact(list(zip(OUTF, (F(a) for a in al))), F(0), F(100))
    worst["exact_vs_rational"] = max(worst["exact_vs_rational"], abs(ex - float(exact_q)))
    if ok:
        worst["shortcut_vs_exact"] = max(worst["shortcut_vs_exact"], abs(c - float(exact_q)))
    rows += 1
print(rows, "rows; certificate disagreements:", flags)
for k, v in worst.items():
    print(f"  max |diff| {k:20s} {v:.3e}")
