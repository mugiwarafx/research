"""The joint controller of experiments/ur5/PROTOCOL.md: a fuzzy PD controller built with the recipe of
Passino and Yurkovich (1998, Section 2.2, Figure 2.9 and Table 2.1), in eight designs.

Inputs: the normalised tracking error and its rate of change of one robot joint, each on [-1, 1] with
the five input terms of the governor (lean_engine.input_partition, unchanged).
Rules: Passino and Yurkovich's Table 2.1.
Output: five triangles centred on -20, -10, 0, 10 and 20 on [-30, 30], with half-width 10 (the
Passino layout, neighbours overlap) or 5 (the interior layout, no overlap).
Operators: minimum for AND and implication, maximum for aggregation, centroid.
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(os.path.dirname(HERE), "reference")
if REF not in sys.path:
    sys.path.insert(0, REF)

import numpy as np  # noqa: E402

from lean_engine import CENTRES as IN_CENTRES  # noqa: E402
from lean_engine import LABELS, LeanMamdani, input_partition  # noqa: E402
from symexit import Trap  # noqa: E402

LO, HI = -30.0, 30.0
SPAN = HI - LO
OUT_CENTRES = (-20.0, -10.0, 0.0, 10.0, 20.0)
HALF_WIDTH = {"passino": 10.0, "interior": 5.0}
LAYOUTS = ("passino", "interior")
CORE_SHARES = (0.0, 0.25, 0.5, 0.75)
DESIGNS = tuple((core, layout) for layout in LAYOUTS for core in CORE_SHARES)

NODES = 241                 # NumPy engine: -30, -29.75, ..., 30 (step 0.25)
RESOLUTION = 240            # pyfuzzylite Centroid: midpoints of 240 cells (step 0.25)
RESOLUTION_OFF_GRID = 200   # pyfuzzylite Centroid for the untimed off-grid check (step 0.3)

# Passino and Yurkovich, Table 2.1, as printed: rows are the error from -2 to 2, columns the change in
# error from -2 to 2, entries the output from -2 to 2.
PASSINO_TABLE_2_1 = (
    (2, 2, 2, 1, 0),
    (2, 2, 1, 0, -1),
    (2, 1, 0, -1, -2),
    (1, 0, -1, -2, -2),
    (0, -1, -2, -2, -2),
)


def rule_table():
    """Output term index for error term i and change term j, all counted 0 (NB) to 4 (PB).

    Table 2.1 gives -(i + j) held in [-2, 2] with indexes from -2 to 2; with indexes from 0 to 4 this
    is 6 - i - j held in [0, 4].
    """
    return [[min(4, max(0, 6 - i - j)) for j in range(5)] for i in range(5)]


def output_terms(layout):
    w = HALF_WIDTH[layout]
    return [Trap(c - w, c, c, c + w) for c in OUT_CENTRES]


def lean(core, layout, n=NODES):
    """The design in the NumPy engine of the note, sampled at n points from -30 to 30."""
    ins = input_partition(core)
    return LeanMamdani(ins, ins, output_terms(layout), rule_table(), lo=LO, hi=HI, n=n)


def fll_text(core, layout, resolution=RESOLUTION, name="joint"):
    """The same design as FuzzyLite Language text, for pyfuzzylite."""
    ins = input_partition(core)
    w = HALF_WIDTH[layout]
    in_terms = "\n".join(f"  term: {lab} Trapezoid {t.a:.6f} {t.b:.6f} {t.c:.6f} {t.d:.6f}" for lab, t in zip(LABELS, ins))
    out_terms = "\n".join(f"  term: {lab} Triangle {c - w:.6f} {c:.6f} {c + w:.6f}" for lab, c in zip(LABELS, OUT_CENTRES))
    rules = "\n".join(f"  rule: if error is {LABELS[i]} and change is {LABELS[j]} then u is {LABELS[k]}"
                      for i, row in enumerate(rule_table()) for j, k in enumerate(row))
    return f"""Engine: {name}
InputVariable: error
  enabled: true
  range: -1.000000 1.000000
  lock-range: false
{in_terms}
InputVariable: change
  enabled: true
  range: -1.000000 1.000000
  lock-range: false
{in_terms}
OutputVariable: u
  enabled: true
  range: {LO:.6f} {HI:.6f}
  lock-range: false
  aggregation: Maximum
  defuzzifier: Centroid {resolution}
  default: nan
  lock-previous: false
{out_terms}
RuleBlock: rules
  enabled: true
  conjunction: Minimum
  disjunction: Maximum
  implication: Minimum
  activation: General
{rules}
"""


def active_range(x, core):
    """Lowest and highest index of the input terms with membership above zero at each x in [-1, 1].

    The input terms form a partition, so the active terms are one term or two neighbours.
    """
    half = 0.5 - 0.25 * core                       # half support of an input term
    c = np.asarray(IN_CENTRES)
    x = np.asarray(x, dtype=float)[:, None]
    act = np.abs(x - c[None, :]) < half            # strict: membership > 0
    act[:, 0] |= x[:, 0] <= c[0]                   # the outer terms stay at 1 beyond the range
    act[:, -1] |= x[:, 0] >= c[-1]
    lo = act.argmax(axis=1)
    hi = act.shape[1] - 1 - act[:, ::-1].argmax(axis=1)
    return lo, hi, act.any(axis=1)


def exit_mask(en, edn, core):
    """True where every fired rule points to one output term, so the early exit applies.

    All five output terms are certified in both layouts, so the layout does not matter. The fired rules
    cover every index sum i + j between the lowest and the highest active pair, and the output index
    6 - (i + j), held in [0, 4], falls as the sum grows.
    """
    i_lo, i_hi, ok1 = active_range(en, core)
    j_lo, j_hi, ok2 = active_range(edn, core)
    k_hi = np.clip(6 - i_lo - j_lo, 0, 4)
    k_lo = np.clip(6 - i_hi - j_hi, 0, 4)
    return (k_lo == k_hi) & ok1 & ok2


def grid_offsets(resolution=None, nodes=None):
    """2(c - y0)/step for every output centre: integers mean the samples pair up around that centre."""
    if nodes is not None:
        y0, step = LO, SPAN / (nodes - 1)
    else:
        step = SPAN / resolution
        y0 = LO + step / 2
    return [2.0 * (c - y0) / step for c in OUT_CENTRES]


# ---------------------------------------------------------------- closed forms for Phase 2
#
# The output terms are symmetric triangles centred on grid points, and in the Passino layout only two
# neighbouring terms are above zero at any point. Pointwise, max(A, B) = A + B - min(A, B), and the
# minimum of two clipped neighbours is a small triangle (a "tent") centred on the midpoint between
# their centres: min(a_k, a_k+1, T_k, T_k+1) = min(h, tent) with h = min(a_k, a_k+1, 0.5), height 0.5
# and half-width 5. Each piece is symmetric about its own centre, so
#     centroid = (sum c_k S_k - sum m_k O_k) / (sum S_k - sum O_k)
# where S_k is the area of clipped term k, O_k the area of the tent between k and k + 1 and m_k its
# centre. This is the modified transformation function method of Van Broekhoven (2007, Section 3.2.4)
# for this partition. With the engine's own sampled sums for S and O it reproduces the sampled
# centroid; with exact areas it gives the continuous one. In the interior layout no terms overlap and
# the O terms vanish: this is the direct formula of the note.

import math  # noqa: E402

STEP = SPAN / (NODES - 1)                       # 0.25 on both aligned grids
assert abs(STEP - SPAN / RESOLUTION) < 1e-12
TENT_HALF_WIDTH = 5.0
MIDPOINTS = tuple((a + b) / 2 for a, b in zip(OUT_CENTRES, OUT_CENTRES[1:]))


def s_nodes(a, m):
    """Sum of min(a, 1 - |k|/m) over the nodes k = -m..m: a clipped triangle sampled at its own nodes."""
    k = math.floor(m * (1.0 - a))
    k = 0 if k < 0 else (m if k > m else k)
    return a * (2 * k + 1) + (m - k) * (m - k - 1) / m


def s_midpoints(a, m):
    """Sum of min(a, 1 - |k + 1/2|/m) over k = -m..m-1: a clipped triangle sampled at cell midpoints."""
    k = math.floor(m * (1.0 - a) + 0.5)
    k = 0 if k < 0 else (m if k > m else k)
    return 2 * a * k + (m - k) ** 2 / m


def weights(layout, grid):
    """(term weight S(a), tent weight O(h)) for a layout on a grid: 'nodes', 'midpoints' or 'continuous'.

    Sampled weights are sums of memberships over the samples (the grid step cancels in the ratio);
    continuous weights are areas. O is None for the interior layout, where no terms overlap.
    """
    m_term = int(round(HALF_WIDTH[layout] / STEP))
    m_tent = int(round(TENT_HALF_WIDTH / STEP))
    if grid == "nodes":
        S = lambda a: s_nodes(a, m_term)                     # noqa: E731
        O = lambda h: 0.5 * s_nodes(2.0 * h, m_tent)         # noqa: E731
    elif grid == "midpoints":
        S = lambda a: s_midpoints(a, m_term)                 # noqa: E731
        O = lambda h: 0.5 * s_midpoints(2.0 * h, m_tent)     # noqa: E731
    elif grid == "continuous":
        w = HALF_WIDTH[layout]
        S = lambda a: w * (2.0 * a - a * a)                  # noqa: E731
        O = lambda h: 2.0 * TENT_HALF_WIDTH * h * (1.0 - h)  # noqa: E731
    else:
        raise ValueError(grid)
    return S, (O if layout == "passino" else None)


def closed_form(alpha, S, O):
    """Centroid from the activation of each output term (a list of five), or nan when none fired."""
    num = den = 0.0
    prev = 0.0
    for k in range(5):
        a = alpha[k]
        if a > 0.0:
            s = S(a)
            num += OUT_CENTRES[k] * s
            den += s
            if O is not None and prev > 0.0:
                h = a if a < prev else prev
                if h > 0.5:
                    h = 0.5
                o = O(h)
                num -= MIDPOINTS[k - 1] * o
                den -= o
        prev = a
    return num / den if den > 0.0 else float("nan")


def make_lean_closed(eng, S, O):
    """The closed form on top of the NumPy engine's rule evaluation, for timing."""
    activations = eng.activations

    def run(x1, x2):
        return closed_form(activations(x1, x2), S, O)

    return run


def make_fl_closed(S, O, resolution=RESOLUTION):
    """The closed form as a pyfuzzylite defuzzifier: it reads the activation of each output term from
    the aggregated term and falls back to the library's centroid when no rule fired."""
    import fuzzylite as fl

    index = {lab: k for k, lab in enumerate(LABELS)}

    class ClosedForm(fl.Centroid):
        def __init__(self):
            super().__init__(resolution)
            self.calls = self.fallbacks = 0

        def defuzzify(self, term, minimum, maximum):
            self.calls += 1
            alpha = [0.0, 0.0, 0.0, 0.0, 0.0]
            seen = False
            for act in term.terms:
                d = float(act.degree)
                if d > 0.0:
                    k = index[act.term.name]
                    if d > alpha[k]:
                        alpha[k] = d
                        seen = True
            if not seen:
                self.fallbacks += 1
                return super().defuzzify(term, minimum, maximum)
            return closed_form(alpha, S, O)

    return ClosedForm()
