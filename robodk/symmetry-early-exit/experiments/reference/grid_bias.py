"""How far is a sampled centroid from the axis of a symmetric output, as a function of where the axis
sits relative to the sample grid?  Exact rational arithmetic; universe [0, 100]."""
from fractions import Fraction as F
from symexit import Trap, centroid_sampled, centroid_exact

LO, HI = F(0), F(100)

def worst(n, grid, half_widths, offsets, alphas, core_shares=(F(0), F(1, 2))):
    step = (HI - LO) / (n - 1 if grid == "nodes" else n)
    worst_dev, arg = F(0), None
    zero_count = total = 0
    for off in offsets:
        c = F(40) + off * step
        for hw in half_widths:
            for cs in core_shares:
                t = Trap(c - hw, c - hw * cs, c + hw * cs, c + hw)
                for al in alphas:
                    got = centroid_sampled([(t, al)], LO, HI, n, "min", "max", grid)
                    assert centroid_exact([(t, al)], LO, HI) == c
                    dev = abs(got - c)
                    total += 1
                    zero_count += dev == 0
                    if dev > worst_dev:
                        worst_dev, arg = dev, (off, hw, cs, al)
    return worst_dev, arg, zero_count, total

alphas = [F(k, 20) for k in range(1, 21)]
half_widths = [F(5), F(10), F(15), F(25), F(73, 10)]
on_grid = [F(0), F(1, 2)]
off_grid = [F(k, 20) for k in range(1, 10)]          # 0.05 .. 0.45 of a step
print(f"{'grid':10s} {'n':>5s} {'axis position':>14s} {'max |sampled - axis|':>22s} {'as % of range':>14s} {'exact hits':>12s}")
for grid, ns in (("nodes", (101, 201, 1001)), ("midpoints", (100, 200, 1000))):
    for n in ns:
        for name, offs in (("on grid", on_grid), ("off grid", off_grid)):
            w, arg, z, tot = worst(n, grid, half_widths, offs, alphas)
            print(f"{grid:10s} {n:5d} {name:>14s} {float(w):22.3e} {float(w) / 100 * 100:13.5f}% {z:6d}/{tot}")
