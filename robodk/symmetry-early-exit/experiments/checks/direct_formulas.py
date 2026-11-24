"""Check 2: the direct formulas against the frozen controller definitions.

It compares, on fixed input grids, the output of the engines used in the note with three closed
forms that need only the firing height of each output term:

  tank2 (pyfuzzylite, product implication)      y = sum(c_i a_i) / sum(a_i)
  W3 interior governor, continuous centroid     y = sum(c_i w_i) / sum(w_i),  w_i = 2 a_i - a_i^2
  W3 interior governor, the sampled sum itself  y = sum(c_i S(a_i)) / sum(S(a_i))

S(a) is the sum of the samples of one clipped triangle and has a closed form on each grid (below).
No timing and no random numbers.  Nothing in experiments/reference is modified.  Run from
the folder that holds `experiments/`:

    experiments/reference/.venv/bin/python -B experiments/checks/direct_formulas.py > experiments/checks/direct_formulas.txt
"""
import collections
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "reference"))

import fuzzylite as fl  # noqa: E402
import numpy as np  # noqa: E402

import lean_engine  # noqa: E402
from flcommon import EXAMPLES  # noqa: E402

CENTRES = (-80.0, -40.0, 0.0, 40.0, 80.0)   # W3 interior output terms, half-width 20
M = 20                                      # half-width in grid steps (step 1 on both grids)


def s_nodes(a, m=M):
    """Sum of min(a, 1 - |k|/m) over the nodes k = -m..m (lean engine, 201 nodes on [-100, 100])."""
    k = min(m, max(0, math.floor(m * (1.0 - a))))
    return a * (2 * k + 1) + (m - k) * (m - k - 1) / m


def s_midpoints(a, m=M):
    """Sum of min(a, 1 - (k + 1/2)/m) over the midpoints k = -m..m-1 (pyfuzzylite, resolution 200)."""
    k = min(m, max(0, math.floor(m * (1.0 - a) + 0.5)))
    return 2 * a * k + (m - k) ** 2 / m


def s_brute(a, offsets, m=M):
    return sum(min(a, 1.0 - abs(o) / m) for o in offsets if abs(o) <= m)


def ratio(centres, weights):
    den = sum(weights)
    return sum(c * w for c, w in zip(centres, weights)) / den


class Gap:
    def __init__(self):
        self.n = collections.Counter()
        self.worst = collections.defaultdict(float)

    def add(self, active, **gaps):
        self.n[active] += 1
        for name, g in gaps.items():
            self.worst[(active, name)] = max(self.worst[(active, name)], g)

    def report(self, names, span):
        for active in sorted(self.n):
            cells = "  ".join(f"{name} {self.worst[(active, name)]:.3e} ({100 * self.worst[(active, name)] / span:.2e}% of range)"
                              for name in names)
            print(f"    {active} active output term(s): {self.n[active]:6d} inputs   largest gap: {cells}")


def closed_form_selfcheck():
    worst_n = worst_m = 0.0
    for i in range(0, 100001):
        a = i / 100000
        worst_n = max(worst_n, abs(s_nodes(a) - s_brute(a, range(-M, M + 1))))
        worst_m = max(worst_m, abs(s_midpoints(a) - s_brute(a, [k + 0.5 for k in range(-M, M)])))
    print("closed forms of the sampled sum against brute-force sums, 100,001 heights in [0, 1]:")
    print(f"    nodes     largest difference {worst_n:.2e}")
    print(f"    midpoints largest difference {worst_m:.2e}")
    worst_c = max(abs(s_nodes(i / 100000) - M * (2 * i / 100000 - (i / 100000) ** 2)) for i in range(100001))
    worst_cm = max(abs(s_midpoints(i / 100000) - M * (2 * i / 100000 - (i / 100000) ** 2)) for i in range(100001))
    print(f"    sampled sum minus continuous area 20(2a - a^2): nodes up to {worst_c:.4f}, midpoints up to {worst_cm:.4f} "
          f"(a full triangle is 20)")


def tank2():
    engine = fl.FllImporter().from_file(os.path.join(EXAMPLES, "matlab", "tank2.fll"))
    ov = engine.output_variables[0]
    level, change = engine.input_variables
    centre = {t.name: t.top for t in ov.terms}
    span = ov.maximum - ov.minimum
    dx = span / ov.defuzzifier.resolution
    on_edge = {n: abs((c - ov.minimum) / dx - round((c - ov.minimum) / dx)) < 1e-9 for n, c in centre.items()}
    print(f"\ntank2 as shipped: output [{ov.minimum:g}, {ov.maximum:g}], midpoint rule with {ov.defuzzifier.resolution} "
          f"intervals (step {dx:g}); implication {type(engine.rule_blocks[0].implication).__name__}, "
          f"aggregation {type(ov.aggregation).__name__}")
    print(f"    every term centre lies on an interval boundary, so the midpoints pair up around it: {all(on_edge.values())}")
    gap, no_output = Gap(), 0
    for lv in np.linspace(level.minimum, level.maximum, 81):
        for ch in np.linspace(change.minimum, change.maximum, 41):
            level.value, change.value = float(lv), float(ch)
            engine.process()
            y = ov.value
            alpha = collections.defaultdict(float)
            for act in ov.fuzzy.terms:
                alpha[act.term.name] = max(alpha[act.term.name], act.degree)
            alpha = {n: a for n, a in alpha.items() if a > 0.0}
            if not alpha or not math.isfinite(y):
                no_output += 1
                continue
            direct = ratio([centre[n] for n in alpha], list(alpha.values()))
            gap.add(len(alpha), direct=abs(y - direct))
    print(f"    grid 81 x 41 = 3,321 inputs; {no_output} with no fired rule (the engine returns its default)")
    gap.report(["direct"], span)


def w3_lean():
    print("\nW3 interior governor, NumPy engine (201 nodes, step 1, minimum implication, maximum aggregation):")
    xs = np.linspace(-1.0, 1.0, 161)
    for core in (0.0, 0.25, 0.5, 0.75):
        g = lean_engine.governor(core, "interior")
        gap = Gap()
        for x1 in xs:
            for x2 in xs:
                alpha = g.activations(float(x1), float(x2))
                act = [k for k, a in enumerate(alpha) if a > 0.0]
                y = g.centroid(alpha)
                cs = [CENTRES[k] for k in act]
                cont = ratio(cs, [2 * alpha[k] - alpha[k] ** 2 for k in act])
                disc = ratio(cs, [s_nodes(alpha[k]) for k in act])
                gap.add(len(act), sampled_form=abs(y - disc), continuous_form=abs(y - cont))
        print(f"  core share {core:g}, grid 161 x 161 = 25,921 inputs")
        gap.report(["sampled_form", "continuous_form"], 200.0)


def w3_pyfuzzylite():
    print("\nW3 interior governor, pyfuzzylite (midpoint rule, 200 intervals, step 1):")
    xs = np.linspace(-1.0, 1.0, 41)
    centre = dict(zip(lean_engine.LABELS, CENTRES))
    for core in (0.0, 0.25, 0.5, 0.75):
        engine = fl.FllImporter().from_string(lean_engine.fll_text(core, "interior"))
        ov = engine.output_variables[0]
        in1, in2 = engine.input_variables
        gap, no_output = Gap(), 0
        for x1 in xs:
            for x2 in xs:
                in1.value, in2.value = float(x1), float(x2)
                engine.process()
                y = ov.value
                alpha = collections.defaultdict(float)
                for act in ov.fuzzy.terms:
                    alpha[act.term.name] = max(alpha[act.term.name], act.degree)
                alpha = {n: a for n, a in alpha.items() if a > 0.0}
                if not alpha or not math.isfinite(y):
                    no_output += 1
                    continue
                cs = [centre[n] for n in alpha]
                cont = ratio(cs, [2 * a - a * a for a in alpha.values()])
                disc = ratio(cs, [s_midpoints(a) for a in alpha.values()])
                gap.add(len(alpha), sampled_form=abs(y - disc), continuous_form=abs(y - cont))
        print(f"  core share {core:g}, grid 41 x 41 = 1,681 inputs, {no_output} with no fired rule")
        gap.report(["sampled_form", "continuous_form"], 200.0)


if __name__ == "__main__":
    print(f"pyfuzzylite firing threshold (lib.abs_tolerance): {fl.lib.abs_tolerance:g}; gaps are absolute, in output units")
    closed_form_selfcheck()
    tank2()
    w3_lean()
    w3_pyfuzzylite()
