"""A small two-input Mamdani engine (min implication, max aggregation, sampled centroid over output
terms pre-sampled at design time) and the governor designs used by W3 and W4.

It stands for "an efficient Python implementation": about 20 microseconds per inference instead of
the milliseconds of the general-purpose libraries.  The early exit is the same certificate as in
symexit.py, with the axis of every output term fixed at design time.
"""
from __future__ import annotations

import numpy as np

from symexit import Trap, membership

LABELS = ("NB", "NS", "Z", "PS", "PB")
CENTRES = (-1.0, -0.5, 0.0, 0.5, 1.0)


def input_partition(core_share):
    """Five trapezoids on [-1, 1] that sum to one everywhere (a Ruspini partition).

    core_share is the fraction of the universe where exactly one term is active (its core):
    0 gives the textbook fully-overlapping triangles, larger values give flat cores (dead zones).
    The two outer terms are shoulders that stay at one beyond the universe.
    """
    if not 0.0 <= core_share < 1.0:
        raise ValueError("core_share must be in [0, 1)")
    w = 0.25 * core_share
    terms = []
    for k, m in enumerate(CENTRES):
        a, b, c, d = m - 0.5 + w, m - w, m + w, m + 0.5 - w
        if k == 0:
            a = b = -2.0
        if k == len(CENTRES) - 1:
            c = d = 2.0
        terms.append(Trap(a, b, c, d))
    return terms


def output_terms(style):
    """Five triangular speed terms on [-100, 100] percent.

    "interior": narrow triangles at -80, -40, 0, 40, 80 that all lie inside the universe (all certified).
    "edge":     wide triangles at -100, -50, 0, 50, 100; the universe cuts the two outer ones (not certified).
    """
    if style == "interior":
        return [Trap(m - 20.0, m, m, m + 20.0) for m in (-80.0, -40.0, 0.0, 40.0, 80.0)]
    if style == "edge":
        return [Trap(m - 50.0, m, m, m + 50.0) for m in (-100.0, -50.0, 0.0, 50.0, 100.0)]
    raise ValueError(style)


def rule_table():
    """The standard 5 x 5 PD-like table: output index = clamp(i + j - 2, 0, 4)."""
    return [[min(4, max(0, i + j - 2)) for j in range(5)] for i in range(5)]


def fll_text(core_share, style, resolution=200, name="governor"):
    """The same design as FuzzyLite Language text, for pyfuzzylite."""
    def terms(ts):
        return "\n".join(f"  term: {lab} Trapezoid {t.a:.6f} {t.b:.6f} {t.c:.6f} {t.d:.6f}" for lab, t in zip(LABELS, ts))
    ins = input_partition(core_share)
    rules = "\n".join(f"  rule: if confidence is {LABELS[i]} and rate is {LABELS[j]} then speed is {LABELS[k]}"
                      for i, row in enumerate(rule_table()) for j, k in enumerate(row))
    return f"""Engine: {name}
InputVariable: confidence
  enabled: true
  range: -1.000 1.000
  lock-range: false
{terms(ins)}
InputVariable: rate
  enabled: true
  range: -1.000 1.000
  lock-range: false
{terms(ins)}
OutputVariable: speed
  enabled: true
  range: -100.000 100.000
  lock-range: false
  aggregation: Maximum
  defuzzifier: Centroid {resolution}
  default: nan
  lock-previous: false
{terms(output_terms(style))}
RuleBlock: rules
  enabled: true
  conjunction: Minimum
  disjunction: Maximum
  implication: Minimum
  activation: General
{rules}
"""


class LeanMamdani:
    """Two inputs on [-1, 1], one output on [lo, hi]; output terms sampled once at n grid nodes."""

    def __init__(self, in1, in2, out, table, lo=-100.0, hi=100.0, n=201, tol=1e-9):
        self.in1, self.in2, self.out, self.table = list(in1), list(in2), list(out), table
        self.lo, self.hi = lo, hi
        self.grid = np.linspace(lo, hi, n)
        self.sampled = np.array([[membership(t, 1.0, y) for y in self.grid] for t in self.out])
        self.axes = [t.axis(lo, hi, tol * (hi - lo)) for t in self.out]
        self.n_out = len(self.out)

    def activations(self, x1, x2):
        """Activation of each output term: max over rules of min of the two input memberships."""
        mu1 = [membership(t, 1.0, x1) for t in self.in1]
        mu2 = [membership(t, 1.0, x2) for t in self.in2]
        alpha = [0.0] * self.n_out
        for i, a in enumerate(mu1):
            if a <= 0.0:
                continue
            row = self.table[i]
            for j, b in enumerate(mu2):
                if b <= 0.0:
                    continue
                w = a if a < b else b
                k = row[j]
                if w > alpha[k]:
                    alpha[k] = w
        return alpha

    def shared_axis(self, alpha):
        c = None
        for k, a in enumerate(alpha):
            if a <= 0.0:
                continue
            ax = self.axes[k]
            if ax is None or (c is not None and ax != c):
                return None
            c = ax
        return c

    def centroid(self, alpha):
        act = [k for k, a in enumerate(alpha) if a > 0.0]
        if not act:
            return float("nan")
        mu = np.minimum(self.sampled[act[0]], alpha[act[0]])
        for k in act[1:]:
            np.maximum(mu, np.minimum(self.sampled[k], alpha[k]), out=mu)
        return float(self.grid @ mu / mu.sum())

    def infer(self, x1, x2, early_exit=False):
        alpha = self.activations(x1, x2)
        if early_exit:
            c = self.shared_axis(alpha)
            if c is not None:
                return c
        return self.centroid(alpha)


def governor(core_share, style, n=201):
    ins = input_partition(core_share)
    return LeanMamdani(ins, ins, output_terms(style), rule_table(), n=n)


def eligible_mask(x1, x2, core_share, style):
    """Vectorised certificate for the governor designs: True where the early exit applies.

    For a Ruspini partition the active terms of an input are one term or two neighbours, so the fired
    rules cover every table index between clamp(i_lo + j_lo - 2) and clamp(i_hi + j_hi - 2).
    """
    w = 0.25 * core_share
    half = 0.5 - w                                   # half support of a term
    centres = np.asarray(CENTRES)

    def active_range(x):
        x = np.asarray(x, dtype=float)[:, None]
        act = np.abs(x - centres[None, :]) < half     # strict: membership > 0
        act[:, 0] |= x[:, 0] <= centres[0]            # shoulders
        act[:, -1] |= x[:, 0] >= centres[-1]
        lo = act.argmax(axis=1)
        hi = act.shape[1] - 1 - act[:, ::-1].argmax(axis=1)
        return lo, hi, act.any(axis=1)

    i_lo, i_hi, ok1 = active_range(x1)
    j_lo, j_hi, ok2 = active_range(x2)
    k_lo = np.clip(i_lo + j_lo - 2, 0, 4)
    k_hi = np.clip(i_hi + j_hi - 2, 0, 4)
    single = (k_lo == k_hi) & ok1 & ok2
    if style == "edge":
        single &= (k_lo >= 1) & (k_lo <= 3)           # the two outer terms are cut by the universe
    return single
