"""Shared helpers for the pyfuzzylite-based experiments: the certificate for FuzzyLite terms and an
early-exit centroid defuzzifier that can replace the library's own without touching anything else."""
from __future__ import annotations

import math
import os

import fuzzylite as fl

REL_TOL = 1e-9  # tolerance on parameter symmetry, relative to the output range
EXAMPLES = os.path.join(os.path.dirname(fl.__file__), "examples", "mamdani")


def axis_of(term, lo, hi):
    """Certified symmetry axis of a FuzzyLite output term on [lo, hi], or None."""
    tol = REL_TOL * (hi - lo)
    kind = type(term).__name__
    if kind == "Triangle":
        s0, s1, m1 = term.left, term.right, term.top
    elif kind in ("Trapezoid", "PiShape"):
        s0, s1, m1 = term.bottom_left, term.bottom_right, (term.top_left + term.top_right) / 2
    elif kind == "Rectangle":
        s0, s1, m1 = term.start, term.end, (term.start + term.end) / 2
    elif kind == "Cosine":
        s0, s1, m1 = term.center - term.width / 2, term.center + term.width / 2, term.center
    elif kind in ("Gaussian", "Bell", "Spike"):
        centre = term.mean if kind == "Gaussian" else term.center
        s0, s1, m1 = -math.inf, math.inf, centre  # unbounded support: the universe always cuts it
    else:
        return None
    m0 = m1 if math.isinf(s0) else (s0 + s1) / 2
    if abs(m0 - m1) > tol:
        return None
    inside = lo - tol <= s0 and s1 <= hi + tol
    centred = abs((lo + hi) / 2 - m1) <= tol
    return m1 if (inside or centred) else None


def shared_axis(activated, axes, tol, eps=0.0):
    """Common certified axis of all activated terms with degree > eps, else None."""
    c = None
    seen = False
    for act in activated:
        if not act.degree > eps:
            continue
        seen = True
        ax = axes[act.term.name]
        if ax is None:
            return None
        if c is None:
            c = ax
        elif abs(ax - c) > tol:
            return None
    return c if seen else None


class EarlyExitCentroid(fl.Centroid):
    """The library's centroid with the certificate in front of it."""

    def __init__(self, resolution, axes, tol):
        super().__init__(resolution)
        self.axes, self.tol, self.calls, self.exits = axes, tol, 0, 0

    def defuzzify(self, term, minimum, maximum):
        self.calls += 1
        c = shared_axis(term.terms, self.axes, self.tol)
        if c is not None:
            self.exits += 1
            return c
        return super().defuzzify(term, minimum, maximum)


def load(path, resolution=None):
    """Load an example engine; return it with a plain and an early-exit defuzzifier per centroid output."""
    engine = fl.FllImporter().from_file(path if os.path.isabs(path) else os.path.join(EXAMPLES, path))
    plain, fast = {}, {}
    for ov in engine.output_variables:
        if type(ov.defuzzifier).__name__ != "Centroid":
            continue
        res = resolution or ov.defuzzifier.resolution
        axes = {t.name: axis_of(t, ov.minimum, ov.maximum) for t in ov.terms}
        plain[ov.name] = fl.Centroid(res)
        fast[ov.name] = EarlyExitCentroid(res, axes, REL_TOL * (ov.maximum - ov.minimum))
    return engine, plain, fast


def use(engine, defuzzifiers):
    for ov in engine.output_variables:
        if ov.name in defuzzifiers:
            ov.defuzzifier = defuzzifiers[ov.name]
