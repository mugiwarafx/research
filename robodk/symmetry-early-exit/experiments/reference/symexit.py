"""Symmetry early exit for centroid defuzzification: certificate, exact reference, sampled baselines.

Works with float or fractions.Fraction coordinates, so the same code is used for
timing (float) and for exact differential tests (Fraction).

Terms are trapezoids (a, b, c, d) with a <= b <= c <= d and a < d; b == c is a triangle.
An "active term" is a pair (term, activation) with activation in (0, 1].
Implication: "min" (clip) or "prod" (scale).  Aggregation: "max" or "sum".
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Sequence


@dataclass(frozen=True)
class Trap:
    a: object
    b: object
    c: object
    d: object

    def __post_init__(self):
        if not (self.a <= self.b <= self.c <= self.d and self.a < self.d):
            raise ValueError("need a <= b <= c <= d and a < d")

    def midpoints(self):
        """(support midpoint, core midpoint). Every alpha-cut midpoint lies between the two."""
        return (self.a + self.d) / 2, (self.b + self.c) / 2

    def axis(self, lo, hi, tol=0):
        """Certified symmetry axis on the universe [lo, hi], or None.

        Certified when the support and core midpoints coincide (within tol) and the
        universe does not cut the term asymmetrically: either the support lies inside
        [lo, hi], or the universe is itself centred on the axis.
        """
        m0, m1 = self.midpoints()
        if abs(m0 - m1) > tol:
            return None
        inside = lo <= self.a and self.d <= hi
        centred = abs((lo + hi) / 2 - m0) <= tol
        return m0 if (inside or centred) else None


def shared_axis(active: Iterable[tuple[Trap, object]], lo, hi, tol=0):
    """The early-exit certificate. Returns the common axis c, or None if not certified.

    Cost: one comparison per active rule. In a deployed engine Trap.axis() is
    precomputed per output term at design time, so this is a table lookup per rule.
    """
    c = None
    for term, alpha in active:
        if alpha <= 0:
            continue
        ax = term.axis(lo, hi, tol)
        if ax is None:
            return None
        if c is None:
            c = ax
        elif abs(ax - c) > tol:
            return None
    return c


# ---------------------------------------------------------------- exact reference

def _polyline(term: Trap, alpha, impl: str):
    """Vertices of the activated term as a polyline that is 0 outside [a, d]."""
    a, b, c, d = term.a, term.b, term.c, term.d
    if impl == "min":
        return [(a, 0), (a + alpha * (b - a), alpha), (d - alpha * (d - c), alpha), (d, 0)]
    if impl == "prod":
        return [(a, 0), (b, alpha), (c, alpha), (d, 0)]
    raise ValueError(impl)


def _line_on(poly, x0, x1):
    """Values at x0+ and x1- of a polyline that is linear on the open interval (x0, x1)."""
    xm = (x0 + x1) / 2
    for (p, yp), (q, yq) in zip(poly, poly[1:]):
        if p < q and p <= xm <= q:
            s = (yq - yp) / (q - p)
            return yp + s * (x0 - p), yp + s * (x1 - p)
    return 0, 0  # outside the support (vertical edges have zero width and are skipped)


def centroid_exact(active: Sequence[tuple[Trap, object]], lo, hi, impl="min", agg="max"):
    """Exact centroid of the aggregated output on [lo, hi]; None when the area is zero.

    With Fraction inputs the result is exact. Pieces are linear between consecutive
    breakpoints once pairwise crossings are added, so each piece integrates in closed form.
    """
    polys = [_polyline(t, al, impl) for t, al in active if al > 0]
    if not polys:
        return None
    xs = {lo, hi}
    for poly in polys:
        xs.update(x for x, _ in poly if lo < x < hi)
    xs = sorted(xs)
    if agg == "max":
        extra = set()
        for x0, x1 in zip(xs, xs[1:]):
            ends = [_line_on(p, x0, x1) for p in polys]
            for i in range(len(ends)):
                for j in range(i + 1, len(ends)):
                    d0 = ends[i][0] - ends[j][0]
                    d1 = ends[i][1] - ends[j][1]
                    if (d0 > 0 and d1 < 0) or (d0 < 0 and d1 > 0):
                        extra.add(x0 + (x1 - x0) * d0 / (d0 - d1))
        xs = sorted(set(xs) | extra)
    area = moment = 0
    for x0, x1 in zip(xs, xs[1:]):
        ends = [_line_on(p, x0, x1) for p in polys]
        if agg == "max":
            m0 = max(e[0] for e in ends)
            m1 = max(e[1] for e in ends)
        elif agg == "sum":
            m0 = sum(e[0] for e in ends)
            m1 = sum(e[1] for e in ends)
        else:
            raise ValueError(agg)
        w = x1 - x0
        area += w * (m0 + m1) / 2
        moment += w * (m0 * (2 * x0 + x1) + m1 * (x0 + 2 * x1)) / 6
    return moment / area if area > 0 else None


# ---------------------------------------------------------------- sampled baselines

def membership(term: Trap, alpha, y, impl="min"):
    a, b, c, d = term.a, term.b, term.c, term.d
    if y <= a or y >= d:
        m = 0
    elif y < b:
        m = (y - a) / (b - a)
    elif y <= c:
        m = 1
    else:
        m = (d - y) / (d - c)
    return min(alpha, m) if impl == "min" else alpha * m


def centroid_sampled(active, lo, hi, n, impl="min", agg="max", grid="nodes"):
    """Discrete centroid sum(y*mu)/sum(mu), as in MATLAB ("nodes": n points including
    both ends) or FuzzyLite ("midpoints": centres of n equal cells). None if the sum is zero.
    """
    act = [(t, al) for t, al in active if al > 0]
    num = den = 0
    for i in range(n):
        y = lo + (hi - lo) * i / (n - 1) if grid == "nodes" else lo + (hi - lo) * (2 * i + 1) / (2 * n)
        vals = [membership(t, al, y, impl) for t, al in act]
        mu = (max(vals) if agg == "max" else sum(vals)) if vals else 0
        num += y * mu
        den += mu
    return num / den if den > 0 else None


def defuzzify(active, lo, hi, general, tol=0):
    """Early exit in front of any general centroid routine."""
    c = shared_axis(active, lo, hi, tol)
    return c if c is not None else general(active, lo, hi)
