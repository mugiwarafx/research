"""Property-based differential tests with exact rational arithmetic (no tolerances)."""
from fractions import Fraction as F

from hypothesis import assume, given, settings, strategies as st

from symexit import Trap, centroid_exact, centroid_sampled, shared_axis

LO, HI = F(0), F(100)
import os

N = int(os.environ.get("SYMEXIT_EXAMPLES", "1500"))
frac = lambda lo, hi: st.fractions(min_value=lo, max_value=hi, max_denominator=64)
alpha = st.fractions(min_value=F(1, 64), max_value=1, max_denominator=64)
impl = st.sampled_from(["min", "prod"])
agg = st.sampled_from(["max", "sum"])


@st.composite
def symmetric_about(draw, c, lo=LO, hi=HI):
    reach = min(c - lo, hi - c)
    half_support = draw(frac(F(1, 8), reach))
    half_core = draw(frac(0, half_support))
    return Trap(c - half_support, c - half_core, c + half_core, c + half_support)


@st.composite
def any_trap(draw, lo=LO, hi=HI):
    pts = sorted(draw(st.lists(frac(lo, hi), min_size=4, max_size=4)))
    assume(pts[0] < pts[3])
    return Trap(*pts)


@st.composite
def eligible_case(draw):
    c = draw(frac(F(5), F(95)))
    k = draw(st.integers(1, 6))
    return c, [(draw(symmetric_about(c)), draw(alpha)) for _ in range(k)]


@settings(max_examples=N, deadline=None)
@given(eligible_case(), impl, agg)
def test_shared_axis_implies_centroid_is_the_axis(case, impl, agg):
    c, active = case
    assert shared_axis(active, LO, HI) == c
    assert centroid_exact(active, LO, HI, impl, agg) == c          # exact equality


@settings(max_examples=N, deadline=None)
@given(st.lists(st.tuples(any_trap(), alpha), min_size=1, max_size=5), impl, agg)
def test_certificate_has_no_false_positives(active, impl, agg):
    c = shared_axis(active, LO, HI)
    if c is not None:
        assert centroid_exact(active, LO, HI, impl, agg) == c


@settings(max_examples=N, deadline=None)
@given(eligible_case(), st.tuples(any_trap(), alpha), impl, agg)
def test_inactive_rules_are_ignored_and_one_asymmetric_rule_blocks(case, extra, impl, agg):
    c, active = case
    term, al = extra
    assert shared_axis(active + [(term, 0)], LO, HI) == c
    m0, m1 = term.midpoints()
    if m0 != c or m1 != c:
        assert shared_axis(active + [(term, al)], LO, HI) is None


@settings(max_examples=N, deadline=None)
@given(frac(F(-30), F(130)), frac(F(1), F(40)), frac(0, 1), alpha)
def test_universe_truncation_is_refused_unless_universe_is_centred(c, half, core_share, al):
    term = Trap(c - half, c - half * core_share, c + half * core_share, c + half)
    cut = term.a < LO or term.d > HI
    got = shared_axis([(term, al)], LO, HI)
    if cut and c != (LO + HI) / 2:
        assert got is None
    else:
        assert got == c
        if term.d > LO and term.a < HI:
            assert centroid_exact([(term, al)], LO, HI) == c


@settings(max_examples=N, deadline=None)
@given(st.lists(st.tuples(any_trap(), alpha), min_size=1, max_size=5), impl, agg)
def test_bracketing_centroid_lies_between_extreme_midpoints(active, impl, agg):
    mids = [m for t, _ in active for m in t.midpoints()]
    y = centroid_exact(active, LO, HI, impl, agg)
    assert y is not None and min(mids) <= y <= max(mids)


@settings(max_examples=1000, deadline=None)
@given(st.integers(2, 48), st.integers(1, 20), frac(0, 1), alpha, impl, st.sampled_from([50, 100, 200]),
       st.sampled_from(["nodes", "midpoints"]))
def test_sampled_baseline_equals_axis_when_grid_is_symmetric_about_it(k, half, core_share, al, impl, cells, grid):
    # Step 2, 1 or 0.5 on [0, 100]; an even axis is then a node (or a cell boundary) of every grid.
    n = cells + 1 if grid == "nodes" else cells
    c = F(k * 2)
    half = F(min(half * 2, int(min(c - LO, HI - c))))
    assume(half > 0)
    term = Trap(c - half, c - half * core_share, c + half * core_share, c + half)
    got = centroid_sampled([(term, al)], LO, HI, n, impl, "max", grid)
    assert got is None or got == c      # None: the term falls between samples


def test_sampled_baseline_is_biased_when_axis_is_off_grid():
    # A low-clipped symmetric triangle whose axis sits 0.45 of a step off the grid:
    # 101 samples see one more point on one side, so the discrete centroid is not the axis.
    c = F(40) + F(9, 20)
    term, al = Trap(c - 5, c, c, c + 5), F(1, 20)
    assert shared_axis([(term, al)], LO, HI) == c == centroid_exact([(term, al)], LO, HI)
    got = centroid_sampled([(term, al)], LO, HI, 101, "min", "max", "nodes")
    assert got != c and abs(got - c) < F(1, 2)          # off by less than half a grid step
