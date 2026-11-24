"""Tests of the joint controller before Phase 1 runs. Run from the folder that holds `experiments/`:

    experiments/reference/.venv/bin/python -m pytest -q experiments/ur5/test_joint_controller.py
"""
import math
import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "reference"))

import fuzzylite as fl  # noqa: E402

import joint_controller as jc  # noqa: E402
import lean_engine  # noqa: E402
import ur5_exit_rates as ur  # noqa: E402
from flcommon import REL_TOL, axis_of, shared_axis  # noqa: E402

RNG_SEED = 20261123


def random_inputs(n, seed):
    rng = np.random.default_rng(seed)
    return rng.uniform(-1.0, 1.0, n), rng.uniform(-1.0, 1.0, n)


def test_rule_table_is_passino_table_2_1():
    table = jc.rule_table()
    for i in range(5):
        for j in range(5):
            assert table[i][j] == jc.PASSINO_TABLE_2_1[i][j] + 2


@pytest.mark.parametrize("core", jc.CORE_SHARES)
def test_exit_mask_is_the_governor_mask(core):
    x1, x2 = random_inputs(20000, RNG_SEED)
    assert np.array_equal(jc.exit_mask(x1, x2, core), lean_engine.eligible_mask(x1, x2, core, "interior"))


@pytest.mark.parametrize("core,layout", jc.DESIGNS)
def test_exit_mask_agrees_with_the_numpy_engine(core, layout):
    x1, x2 = random_inputs(3000, RNG_SEED + 1)
    mask = jc.exit_mask(x1, x2, core)
    eng = jc.lean(core, layout)
    for flag, a, b in zip(mask, x1, x2):
        alpha = eng.activations(float(a), float(b))
        assert (eng.shared_axis(alpha) is not None) == bool(flag)


def test_core_share_zero_exits_only_in_the_two_corners():
    x1, x2 = random_inputs(50000, RNG_SEED + 2)
    away = np.ones_like(x1, dtype=bool)
    for edge in (-1.0, -0.5, 0.0, 0.5, 1.0):        # leave out the term peaks, where sets of zero area differ
        away &= (np.abs(x1 - edge) > 1e-9) & (np.abs(x2 - edge) > 1e-9)
    expected = (np.abs(x1) >= 0.5) & (np.abs(x2) >= 0.5) & (np.sign(x1) == np.sign(x2))
    assert np.array_equal(jc.exit_mask(x1, x2, 0.0)[away], expected[away])


@pytest.mark.parametrize("layout", jc.LAYOUTS)
def test_every_output_term_is_certified(layout):
    eng = fl.FllImporter().from_string(jc.fll_text(0.5, layout))
    ov = eng.output_variables[0]
    assert [axis_of(t, ov.minimum, ov.maximum) for t in ov.terms] == list(jc.OUT_CENTRES)
    assert jc.lean(0.5, layout).axes == list(jc.OUT_CENTRES)


def test_grid_condition():
    for offsets in (jc.grid_offsets(nodes=jc.NODES), jc.grid_offsets(resolution=jc.RESOLUTION)):
        assert all(abs(v - round(v)) < 1e-9 for v in offsets)
    off = jc.grid_offsets(resolution=jc.RESOLUTION_OFF_GRID)
    on_grid = [abs(v - round(v)) < 1e-9 for v in off]
    assert on_grid == [c == 0.0 for c in jc.OUT_CENTRES]


@pytest.mark.parametrize("core,layout", jc.DESIGNS)
def test_both_engines_agree_and_the_exit_matches_sampling(core, layout):
    fl.lib.abs_tolerance = 0.0
    x1, x2 = random_inputs(300, RNG_SEED + 3)
    mask = jc.exit_mask(x1, x2, core)
    eng = jc.lean(core, layout)
    fle = fl.FllImporter().from_string(jc.fll_text(core, layout))
    ov = fle.output_variables[0]
    axes = {t.name: axis_of(t, ov.minimum, ov.maximum) for t in ov.terms}
    tol = REL_TOL * (ov.maximum - ov.minimum)
    for flag, a, b in zip(mask, x1, x2):
        alpha = eng.activations(float(a), float(b))
        ax = eng.shared_axis(alpha)
        fle.input_variables[0].value = float(a)
        fle.input_variables[1].value = float(b)
        fle.process()
        ax_fl = shared_axis(ov.fuzzy.terms, axes, tol)
        assert (ax_fl is not None) == bool(flag)
        if flag:
            assert ax == ax_fl
            assert abs(ax - eng.centroid(alpha)) <= 1e-9 * jc.SPAN
            assert abs(ax_fl - ov.value) <= 1e-9 * jc.SPAN
        else:
            assert math.isfinite(ov.value)


def test_reader_accepts_one_header_line_and_rejects_short_rows(tmp_path):
    good = tmp_path / "good.csv"
    names = ",".join(f"c{k}" for k in range(ur.N_COLS))
    row = ",".join(str(0.001 * k) for k in range(ur.N_COLS))
    good.write_text(names + "\n" + row + "\n" + row + "\n")
    a, info = ur.read_recording(str(good))
    assert a.shape == (2, ur.N_COLS) and info["header_lines"] == 1 and info["delimiter"] == ","
    bad = tmp_path / "bad.csv"
    bad.write_text(row + "\n" + ",".join(str(0.0) for _ in range(ur.N_COLS - 1)) + "\n")
    with pytest.raises(SystemExit):
        ur.read_recording(str(bad))


def test_reader_accepts_the_nist_tuple_format(tmp_path):
    f = tmp_path / "tuple.csv"
    groups = [[1.5]] + [[0.1 * k + g for k in range(6)] for g in range(12)]
    line = "(" + ", ".join("[" + ", ".join(repr(v) for v in grp) + "]" for grp in groups) + ")"
    f.write_text(line + "\n" + line + "\n")
    a, info = ur.read_recording(str(f))
    assert a.shape == (2, ur.N_COLS) and info["header_lines"] == 0
    assert a[0, 0] == 1.5 and a[0, 1] == 0.0 and a[0, 7] == 1.0 and a[0, 13] == 2.0 and a[0, 72] == 11.5


def test_position_unit():
    a = np.zeros((2, ur.N_COLS))
    a[:, 1:13] = 3.0
    assert ur.position_unit(a) == "rad"
    a[0, 2] = -79.9
    assert ur.position_unit(a) == "deg"


def test_signals_use_the_documented_columns():
    a = np.zeros((3, ur.N_COLS))
    a[:, 1:7] = 2.0        # target positions
    a[:, 7:13] = 0.5       # actual positions
    a[:, 13:19] = 1.0      # target velocities
    a[:, 19:25] = 0.25     # actual velocities
    a[1, 9] = np.nan       # one row with a value that is not finite
    s = ur.signals(a)
    assert s["dropped_rows"] == 1
    assert np.allclose(s["e"], 1.5) and np.allclose(s["ed"], 0.75) and s["e"].shape == (2, 6)


@pytest.mark.parametrize("m", [20, 40])
def test_sampled_sums_have_closed_forms(m):
    for i in range(0, 2001):
        a = i / 2000
        assert abs(jc.s_nodes(a, m) - sum(min(a, 1.0 - abs(k) / m) for k in range(-m, m + 1))) < 1e-9
        assert abs(jc.s_midpoints(a, m) - sum(min(a, 1.0 - abs(k + 0.5) / m) for k in range(-m, m))) < 1e-9


@pytest.mark.parametrize("core,layout", jc.DESIGNS)
def test_closed_forms_reproduce_both_engines(core, layout):
    fl.lib.abs_tolerance = 0.0
    x1, x2 = random_inputs(200, RNG_SEED + 4)
    eng = jc.lean(core, layout)
    fle = fl.FllImporter().from_string(jc.fll_text(core, layout))
    ov = fle.output_variables[0]
    S_n, O_n = jc.weights(layout, "nodes")
    S_m, O_m = jc.weights(layout, "midpoints")
    ov.defuzzifier = jc.make_fl_closed(S_m, O_m)
    closed_fl, sampled_fl = [], []
    for a, b in zip(x1.tolist(), x2.tolist()):
        alpha = eng.activations(a, b)
        assert abs(jc.closed_form(alpha, S_n, O_n) - eng.centroid(alpha)) <= 1e-9 * jc.SPAN
        fle.input_variables[0].value, fle.input_variables[1].value = a, b
        fle.process()
        closed_fl.append(ov.value)
    ov.defuzzifier = fl.Centroid(jc.RESOLUTION)
    for a, b in zip(x1.tolist(), x2.tolist()):
        fle.input_variables[0].value, fle.input_variables[1].value = a, b
        fle.process()
        sampled_fl.append(ov.value)
    assert max(abs(p - q) for p, q in zip(closed_fl, sampled_fl)) <= 1e-9 * jc.SPAN


def test_continuous_closed_form_is_the_exact_centroid():
    from fractions import Fraction as F

    import symexit

    rng = np.random.default_rng(RNG_SEED + 5)
    for layout in jc.LAYOUTS:
        S, O = jc.weights(layout, "continuous")
        terms = [symexit.Trap(*(F(v) for v in (t.a, t.b, t.c, t.d))) for t in jc.output_terms(layout)]
        for _ in range(200):
            alpha = [float(a) if rng.random() < 0.6 else 0.0 for a in rng.random(5)]
            if not any(alpha):
                continue
            ex = symexit.centroid_exact([(t, F(a)) for t, a in zip(terms, alpha) if a > 0.0], F(jc.LO), F(jc.HI), "min", "max")
            assert abs(jc.closed_form(alpha, S, O) - float(ex)) <= 1e-12 * jc.SPAN
