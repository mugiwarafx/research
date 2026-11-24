"""E1: three ways to compute the same output, timed in the same repeats.

    sampled   the engine as shipped: the output curve is sampled and summed on every inference
    exit      the paper's early exit: the certificate first, the sampled sum when it fails
    direct    a closed form of the engine's own sampled sum, from the firing height of each output
              term, on every inference (eligible or not)
    direct_cont   (governor only) the closed form of the continuous centroid, w = 2a - a^2

Workloads, both from the paper:
    tank2 as shipped with pyfuzzylite, the 1,000 uniform inputs of fuzzylite_speedup.py
    the W3 governor, interior layout, four input core shares, in pyfuzzylite and in the NumPy engine,
    on the ticks w3_bci.py times (decoder output of the first evaluation session of each subject)

Everything that decides a number is fixed below and described in PROTOCOL.md.  Outputs are compared
before anything is timed.  Nothing in experiments/reference is modified; its modules are imported as
they are.

    python e1_three_variants.py --out ../out/e1-<stamp>            the full run
    python e1_three_variants.py --out ../out/e1-quick --quick      smoke run, not a result
"""
from __future__ import annotations

import argparse
import collections
import gc
import itertools
import json
import math
import os
import random
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
PKG = os.environ.get("SYMEXIT_PKG", os.path.join(ROOT, "experiments", "reference"))
sys.path.insert(0, HERE)
sys.path.insert(0, PKG)

import srv_common as sc  # noqa: E402

sc.single_thread_env()

import fuzzylite as fl  # noqa: E402
import numpy as np  # noqa: E402

import flcommon  # noqa: E402
import lean_engine  # noqa: E402
import symexit  # noqa: E402
import w3_bci  # noqa: E402

# ---------------------------------------------------------------- frozen parameters
SEED = sc.SEED                       # 20261118, the seed of the package
TANK2_INPUTS = 1000                  # as fuzzylite_speedup.py in the full run
SUBJECTS = tuple(range(1, 10))       # all nine subjects of data set 2b
TICKS = 300                          # timed ticks per subject, as w3_bci.py in the full run
CORE_SHARES = (0.0, 0.25, 0.5, 0.75)
STYLE = "interior"
REPEATS = 24                         # every order of four variants once, every order of three four times
LEAN_PASSES = 20                     # passes over the timed ticks inside one NumPy-engine block
FLAT_SUBJECTS = (3,)                 # decoder output barely moves (experiments/reference/REPORT.md, section 3)
REL_TOL = 1e-9                       # required agreement, as a share of the output range
QUICK = {"TANK2_INPUTS": 100, "SUBJECTS": (1, 4), "TICKS": 60, "REPEATS": 3, "LEAN_PASSES": 5}

V3 = ("sampled", "exit", "direct")
V4 = ("sampled", "exit", "direct", "direct_cont")


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


# ---------------------------------------------------------------- the direct formulas

def make_s_nodes(m):
    """Sum of min(a, 1 - |k|/m) over the nodes k = -m..m (NumPy engine)."""
    floor = math.floor

    def s(a):
        k = floor(m * (1.0 - a))
        if k < 0:
            k = 0
        elif k > m:
            k = m
        return a * (2 * k + 1) + (m - k) * (m - k - 1) / m

    return s


def make_s_midpoints(m):
    """Sum of min(a, 1 - (k + 1/2)/m) over the midpoints k = -m..m-1 (pyfuzzylite)."""
    floor = math.floor

    def s(a):
        k = floor(m * (1.0 - a) + 0.5)
        if k < 0:
            k = 0
        elif k > m:
            k = m
        return 2 * a * k + (m - k) ** 2 / m

    return s


def w_continuous(a):
    return 2.0 * a - a * a


class DirectCentreAverage(fl.Centroid):
    """Product implication, congruent disjoint terms: y = sum(c_k a_k) / sum(a_k)."""

    def __init__(self, resolution, centres):
        super().__init__(resolution)
        self.centres, self.calls, self.fallbacks = centres, 0, 0

    def defuzzify(self, term, minimum, maximum):
        self.calls += 1
        alpha = {}
        for act in term.terms:
            d = float(act.degree)
            if d > 0.0:
                name = act.term.name
                if d > alpha.get(name, 0.0):
                    alpha[name] = d
        if not alpha:                       # no fired rule: let the engine answer as it always does
            self.fallbacks += 1
            return super().defuzzify(term, minimum, maximum)
        centres = self.centres
        num = den = 0.0
        for name, a in alpha.items():
            num += centres[name] * a
            den += a
        return num / den


class DirectWeighted(fl.Centroid):
    """Minimum implication, congruent disjoint symmetric triangles: y = sum(c_k W(a_k)) / sum(W(a_k))."""

    def __init__(self, resolution, centres, weight):
        super().__init__(resolution)
        self.centres, self.weight, self.calls, self.fallbacks = centres, weight, 0, 0

    def defuzzify(self, term, minimum, maximum):
        self.calls += 1
        alpha = {}
        for act in term.terms:
            d = float(act.degree)
            if d > 0.0:
                name = act.term.name
                if d > alpha.get(name, 0.0):
                    alpha[name] = d
        if not alpha:
            self.fallbacks += 1
            return super().defuzzify(term, minimum, maximum)
        centres, weight = self.centres, self.weight
        num = den = 0.0
        for name, a in alpha.items():
            w = weight(a)
            num += centres[name] * w
            den += w
        return num / den


def make_direct_lean(g, centres, weight):
    activations = g.activations
    nan = float("nan")

    def direct(x1, x2):
        alpha = activations(x1, x2)
        num = den = 0.0
        for k, a in enumerate(alpha):
            if a > 0.0:
                w = weight(a)
                num += centres[k] * w
                den += w
        return num / den if den > 0.0 else nan

    return direct


def triangle_of(term):
    """(left, peak, right) of a triangular FuzzyLite term, or None."""
    kind = type(term).__name__
    if kind == "Triangle":
        return float(term.left), float(term.top), float(term.right)
    if kind == "Trapezoid" and term.top_left == term.top_right:
        return float(term.bottom_left), float(term.top_left), float(term.bottom_right)
    return None


def direct_spec(triangles, lo, hi, step):
    """Design-time conditions of the direct formulas for output terms {name: (left, peak, right)}
    on a grid of the given step whose points are placed symmetrically around every peak."""
    tol = REL_TOL * (hi - lo)
    items = sorted(triangles.items(), key=lambda kv: kv[1][1])
    half = (items[0][1][2] - items[0][1][0]) / 2
    ok = {"symmetric": True, "congruent": True, "inside_universe": True, "disjoint": True, "grid_aligned": True}
    for _, (left, peak, right) in items:
        ok["symmetric"] &= abs((left + right) / 2 - peak) <= tol
        ok["congruent"] &= abs((right - left) / 2 - half) <= tol
        ok["inside_universe"] &= lo - tol <= left and right <= hi + tol
        q = (peak - lo) / step
        ok["grid_aligned"] &= abs(q - round(q)) <= 1e-6
    for (_, a), (_, b) in zip(items, items[1:]):
        ok["disjoint"] &= a[2] <= b[0] + tol
    m = half / step
    ok["grid_aligned"] &= abs(m - round(m)) <= 1e-6
    return {"centres": {name: t[1] for name, t in items}, "half_width": half, "grid_step": step,
            "steps_per_half_width": int(round(m)), "checks": {k: bool(v) for k, v in ok.items()},
            "applies": bool(all(ok.values()))}


# ---------------------------------------------------------------- outputs and gaps

def fired(ov):
    alpha = {}
    for act in ov.fuzzy.terms:
        d = float(act.degree)
        if d > alpha.get(act.term.name, 0.0):
            alpha[act.term.name] = d
    return alpha


def outputs_fl(engine, ov, defuzz, rows, keep_fired=False):
    ov.defuzzifier = defuzz
    ins = engine.input_variables
    out, heights = [], []
    for row in rows:
        for iv, x in zip(ins, row):
            iv.value = x
        engine.process()
        out.append(float(ov.value))
        if keep_fired:
            heights.append(fired(ov))
    return out, heights


def gap(a, b):
    """Largest absolute difference where both are finite, and how often only one of them is."""
    worst, mismatch = 0.0, 0
    for x, y in zip(a, b):
        fx = x is not None and math.isfinite(x)
        fy = y is not None and math.isfinite(y)
        if fx and fy:
            worst = max(worst, abs(x - y))
        elif fx != fy:
            mismatch += 1
    return {"max_abs": worst, "finite_mismatch": mismatch}


def passed(g, span):
    return g["max_abs"] <= REL_TOL * span and g["finite_mismatch"] == 0


# ---------------------------------------------------------------- timed blocks

def time_fl(engine, ov, defuzz, rows):
    ov.defuzzifier = defuzz
    ins = engine.input_variables
    gc.collect()
    w0, c0 = time.perf_counter(), time.process_time()
    for row in rows:
        for iv, x in zip(ins, row):
            iv.value = x
        engine.process()
    return time.perf_counter() - w0, time.process_time() - c0


def time_lean(variant, infer, direct_fn, rows, passes):
    gc.collect()
    w0, c0 = time.perf_counter(), time.process_time()
    if variant == "sampled":
        for _ in range(passes):
            for x1, x2 in rows:
                infer(x1, x2, False)
    elif variant == "exit":
        for _ in range(passes):
            for x1, x2 in rows:
                infer(x1, x2, True)
    else:
        for _ in range(passes):
            for x1, x2 in rows:
                direct_fn(x1, x2)
    return time.perf_counter() - w0, time.process_time() - c0


def time_decode(model, data, first, n):
    tick = w3_bci.TICK
    dec = w3_bci.StreamingDecoder(model)
    for k in range(first):
        dec.tick(data[:, k * tick:(k + 1) * tick])
    gc.collect()
    w0, c0 = time.perf_counter(), time.process_time()
    for k in range(first, first + n):
        dec.tick(data[:, k * tick:(k + 1) * tick])
    return time.perf_counter() - w0, time.process_time() - c0


def empty_times(variants):
    return {v: {"wall": [], "cpu": []} for v in variants}


def cell_stats(times, decode=None):
    """Distribution per variant and the paired ratios of one cell.  Times are seconds per inference."""
    base = times["sampled"]["wall"]
    out = {"us": {v: [1e6 * x for x in sc.five(t["wall"])] for v, t in times.items()},
           "speedup": {v: sc.boot(sc.ratio_of_medians, [base, t["wall"]]) for v, t in times.items() if v != "sampled"},
           "direct_over_exit": sc.boot(sc.ratio_of_medians, [times["exit"]["wall"], times["direct"]["wall"]]),
           "blocks": sum(len(t["wall"]) for t in times.values()),
           "blocks_off_cpu": sum(1 for t in times.values() for w, c in zip(t["wall"], t["cpu"]) if c < 0.98 * w)}
    if decode is not None:
        d = decode["wall"]
        out["decode_us"] = 1e6 * statistics.median(d)
        out["fuzzy_share_of_tick"] = statistics.median(base) / (statistics.median(base) + statistics.median(d))
        out["tick_saving"] = {v: sc.boot(sc.saving_of_tick, [base, t["wall"], d]) for v, t in times.items() if v != "sampled"}
    return out


# ---------------------------------------------------------------- tank2

def run_tank2(cfg, perms):
    engine = fl.FllImporter().from_file(os.path.join(flcommon.EXAMPLES, "matlab", "tank2.fll"))
    ov = engine.output_variables[0]
    lo, hi = float(ov.minimum), float(ov.maximum)
    span = hi - lo
    res = ov.defuzzifier.resolution
    tri = {t.name: triangle_of(t) for t in ov.terms}
    if any(v is None for v in tri.values()):
        return {"applies": False, "reason": "an output term is not a triangle"}
    spec = direct_spec(tri, lo, hi, span / res)
    spec.update(implication=type(engine.rule_blocks[0].implication).__name__, aggregation=type(ov.aggregation).__name__,
                defuzzifier=type(ov.defuzzifier).__name__, resolution=res)
    spec["applies"] = bool(spec["applies"] and spec["implication"] == "AlgebraicProduct"
                           and spec["aggregation"] == "Maximum" and spec["defuzzifier"] == "Centroid")
    result = {"controller": "matlab/tank2.fll", "spec": spec, "inputs": cfg["TANK2_INPUTS"]}
    if not spec["applies"]:
        return result

    rng = random.Random(SEED)                       # the inputs of fuzzylite_speedup.compare
    rows = [[rng.uniform(iv.minimum, iv.maximum) for iv in engine.input_variables] for _ in range(cfg["TANK2_INPUTS"])]
    axes = {t.name: flcommon.axis_of(t, lo, hi) for t in ov.terms}
    defs = {"sampled": fl.Centroid(res),
            "exit": flcommon.EarlyExitCentroid(res, axes, flcommon.REL_TOL * span),
            "direct": DirectCentreAverage(res, spec["centres"])}

    y, heights = outputs_fl(engine, ov, defs["sampled"], rows, keep_fired=True)
    y_exit, _ = outputs_fl(engine, ov, defs["exit"], rows)
    y_direct, _ = outputs_fl(engine, ov, defs["direct"], rows)
    traps = {n: symexit.Trap(t[0], t[1], t[1], t[2]) for n, t in tri.items()}
    y_cont = [symexit.centroid_exact([(traps[n], a) for n, a in h.items()], lo, hi, "prod", "max") if h else None for h in heights]
    eq = {"exit_vs_sampled": gap(y_exit, y), "direct_vs_sampled": gap(y_direct, y),
          "direct_vs_continuous": gap(y_direct, y_cont), "sampled_vs_continuous": gap(y, y_cont)}
    result["equivalence"] = eq
    result["equivalent"] = passed(eq["exit_vs_sampled"], span) and passed(eq["direct_vs_sampled"], span)
    result["exit_share_as_shipped"] = defs["exit"].exits / max(1, defs["exit"].calls)
    result["direct_fallbacks"] = defs["direct"].fallbacks
    result["active_terms"] = {str(k): v for k, v in sorted(collections.Counter(len(h) for h in heights).items())}
    result["output_range"] = span
    log(f"tank2: outputs compared on {len(rows)} inputs, equivalent = {result['equivalent']}, "
        f"exits {100 * result['exit_share_as_shipped']:.1f}%")

    times, orders, machine = empty_times(V3), [], []
    perms3 = perms[3]
    for r in range(cfg["REPEATS"]):
        order = perms3[r % len(perms3)]
        snap = sc.snapshot()
        for vi in order:
            w, c = time_fl(engine, ov, defs[V3[vi]], rows)
            times[V3[vi]]["wall"].append(w / len(rows))
            times[V3[vi]]["cpu"].append(c / len(rows))
        machine.append(sc.interval(snap, sc.snapshot()))
        orders.append([V3[i] for i in order])
    result.update(times=times, orders=orders, machine_by_repeat=machine, stats=cell_stats(times))
    log("tank2: timed, " + ", ".join(f"{v} {result['stats']['us'][v][2]:.1f} us" for v in V3))
    return result


# ---------------------------------------------------------------- W3 governor

def build_designs():
    designs = []
    for core in CORE_SHARES:
        engine = fl.FllImporter().from_string(lean_engine.fll_text(core, STYLE))
        ov = engine.output_variables[0]
        lo, hi = float(ov.minimum), float(ov.maximum)
        res = ov.defuzzifier.resolution
        tri = {t.name: triangle_of(t) for t in ov.terms}
        if any(v is None for v in tri.values()):
            raise SystemExit(f"governor design {core}: an output term is not a triangle")
        spec_fl = direct_spec(tri, lo, hi, (hi - lo) / res)
        spec_fl.update(implication=type(engine.rule_blocks[0].implication).__name__, aggregation=type(ov.aggregation).__name__,
                       grid="midpoints", resolution=res)
        spec_fl["applies"] = bool(spec_fl["applies"] and spec_fl["implication"] == "Minimum" and spec_fl["aggregation"] == "Maximum")
        axes = {t.name: flcommon.axis_of(t, lo, hi) for t in ov.terms}
        defs = {"sampled": fl.Centroid(res),
                "exit": flcommon.EarlyExitCentroid(res, axes, flcommon.REL_TOL * (hi - lo)),
                "direct": DirectWeighted(res, spec_fl["centres"], make_s_midpoints(spec_fl["steps_per_half_width"])),
                "direct_cont": DirectWeighted(res, spec_fl["centres"], w_continuous)}

        g = lean_engine.governor(core, STYLE)
        step = (g.hi - g.lo) / (len(g.grid) - 1)
        spec_lean = direct_spec({lab: (float(t.a), float(t.b), float(t.d)) for lab, t in zip(lean_engine.LABELS, g.out)}, g.lo, g.hi, step)
        spec_lean.update(implication="Minimum", aggregation="Maximum", grid="nodes", nodes=len(g.grid))
        centres = [float(t.b) for t in g.out]
        lean = {"direct": make_direct_lean(g, centres, make_s_nodes(spec_lean["steps_per_half_width"])),
                "direct_cont": make_direct_lean(g, centres, w_continuous)}
        designs.append({"core": core, "engine": engine, "ov": ov, "defs": defs, "spec_fl": spec_fl,
                        "g": g, "lean": lean, "spec_lean": spec_lean, "span": hi - lo})
    return designs


def w3_inputs(data_dir, subject, n_ticks):
    """The decoder, the contiguous samples and the control inputs of the ticks that w3_bci.py times."""
    fs, tick = w3_bci.FS, w3_bci.TICK

    def load(tag):
        path = os.path.join(data_dir, f"B{subject:02d}{tag}.gdf")
        if not os.path.exists(path):
            return None
        data, cues, starts, rejected = w3_bci.read_session(path)
        return {"data": data, "feats": w3_bci.band_power_features(data), "cues": cues, "starts": starts, "rejected": rejected}

    train = {}
    for tag in ("01T", "02T", "03T"):
        session = load(tag)
        if session is not None:
            train[tag] = session
    ev_tag, ev = None, None
    for tag in ("04E", "05E"):
        ev = load(tag)
        if ev is not None:
            ev_tag = tag
            break
    if len(train) < 2 or ev is None:
        return None
    sets = [w3_bci.training_set(s["feats"], s["cues"], s["starts"], s["rejected"]) for s in train.values()]
    model = w3_bci.make_model(SEED).fit(np.concatenate([s[0] for s in sets]), np.concatenate([s[1] for s in sets]))
    c, _ = w3_bci.control_signal(model, ev["feats"])
    k0 = max(0, (min(ev["starts"]) - 3 * fs) // tick)
    k1 = min(len(c), (max(ev["starts"]) + 9 * fs) // tick)
    data0 = ev["data"][:, k0 * tick:k1 * tick]
    c0, r0 = w3_bci.control_signal(model, w3_bci.band_power_features(data0))
    first = w3_bci.WINDOW // tick + w3_bci.SMOOTH
    n = min(n_ticks, len(c0) - first)
    return {"model": model, "data": data0, "first": first, "n": int(n), "c": c0[first:first + n], "rate": r0[first:first + n],
            "train_sessions": list(train), "eval_session": ev_tag}


def check_design(d, inp, rows):
    """Outputs of every variant on the timed ticks, before timing."""
    span, g = d["span"], d["g"]
    y, heights = outputs_fl(d["engine"], d["ov"], d["defs"]["sampled"], rows, keep_fired=True)
    d["defs"]["exit"].calls = d["defs"]["exit"].exits = 0
    y_exit, _ = outputs_fl(d["engine"], d["ov"], d["defs"]["exit"], rows)
    y_direct, _ = outputs_fl(d["engine"], d["ov"], d["defs"]["direct"], rows)
    y_cont, _ = outputs_fl(d["engine"], d["ov"], d["defs"]["direct_cont"], rows)
    eq_fl = {"exit_vs_sampled": gap(y_exit, y), "direct_vs_sampled": gap(y_direct, y), "direct_cont_vs_sampled": gap(y_cont, y)}
    fl_part = {"spec": d["spec_fl"], "equivalence": eq_fl,
               "equivalent": bool(d["spec_fl"]["applies"] and passed(eq_fl["exit_vs_sampled"], span) and passed(eq_fl["direct_vs_sampled"], span)),
               "exit_share_as_shipped": d["defs"]["exit"].exits / max(1, d["defs"]["exit"].calls),
               "active_terms": {str(k): v for k, v in sorted(collections.Counter(len(h) for h in heights).items())}}

    alphas = [g.activations(x1, x2) for x1, x2 in rows]
    z = [g.centroid(a) for a in alphas]
    z_exit = [g.infer(x1, x2, True) for x1, x2 in rows]
    z_direct = [d["lean"]["direct"](x1, x2) for x1, x2 in rows]
    z_cont = [d["lean"]["direct_cont"](x1, x2) for x1, x2 in rows]
    exact = [symexit.centroid_exact([(g.out[k], a) for k, a in enumerate(al) if a > 0.0], g.lo, g.hi, "min", "max") for al in alphas]
    eq_lean = {"exit_vs_sampled": gap(z_exit, z), "direct_vs_sampled": gap(z_direct, z), "direct_cont_vs_sampled": gap(z_cont, z),
               "direct_cont_vs_continuous": gap(z_cont, exact), "sampled_vs_continuous": gap(z, exact)}
    lean_part = {"spec": d["spec_lean"], "equivalence": eq_lean,
                 "equivalent": bool(d["spec_lean"]["applies"] and passed(eq_lean["exit_vs_sampled"], span)
                                    and passed(eq_lean["direct_vs_sampled"], span) and passed(eq_lean["direct_cont_vs_continuous"], span)),
                 "active_terms": {str(k): v for k, v in sorted(collections.Counter(sum(1 for a in al if a > 0.0) for al in alphas).items())}}
    eligible = float(lean_engine.eligible_mask(inp["c"], inp["rate"], d["core"], STYLE).mean())
    return {"core_share": d["core"], "eligible_share_timed_ticks": eligible, "pyfuzzylite": fl_part, "lean": lean_part}


def run_subject(subject, designs, cfg, perms, data_dir):
    inp = w3_inputs(data_dir, subject, cfg["TICKS"])
    if inp is None:
        log(f"subject {subject}: recordings missing, skipped")
        return None
    rows = list(zip(inp["c"].tolist(), inp["rate"].tolist()))
    n = len(rows)
    result = {"subject": subject, "timed_ticks": n, "train_sessions": inp["train_sessions"], "eval_session": inp["eval_session"],
              "confidence_quantiles": [float(q) for q in np.quantile(inp["c"], [0.05, 0.5, 0.95])],
              "designs": [check_design(d, inp, rows) for d in designs]}
    ok = all(x[e]["equivalent"] for x in result["designs"] for e in ("pyfuzzylite", "lean"))
    log(f"subject {subject}: {n} ticks from session {inp['eval_session']}, outputs compared, all cells equivalent = {ok}")

    cells = [(di, eng) for di in range(len(designs)) for eng in ("pyfuzzylite", "lean")]
    times = {cell: empty_times(V4) for cell in cells}
    decode = {"wall": [], "cpu": []}
    machine, orders = [], []
    perms4 = perms[4]

    def one_decode():
        w, c = time_decode(inp["model"], inp["data"], inp["first"], n)
        decode["wall"].append(w / n)
        decode["cpu"].append(c / n)

    for r in range(cfg["REPEATS"]):
        snap = sc.snapshot()
        if r % 2 == 0:
            one_decode()
        k = r % len(cells)
        order = cells[k:] + cells[:k]
        if r % 2:
            order = order[::-1]
        this = []
        for cell in order:
            di, eng = cell
            d = designs[di]
            perm = perms4[(r + cells.index(cell)) % len(perms4)]
            for vi in perm:
                v = V4[vi]
                if eng == "pyfuzzylite":
                    w, c = time_fl(d["engine"], d["ov"], d["defs"][v], rows)
                    per = n
                else:
                    w, c = time_lean(v, d["g"].infer, d["lean"].get(v), rows, cfg["LEAN_PASSES"])
                    per = n * cfg["LEAN_PASSES"]
                times[cell][v]["wall"].append(w / per)
                times[cell][v]["cpu"].append(c / per)
            this.append([d["core"], eng, [V4[i] for i in perm]])
        if r % 2:
            one_decode()
        machine.append(sc.interval(snap, sc.snapshot()))
        orders.append(this)

    for (di, eng), t in times.items():
        result["designs"][di][eng].update(times=t, stats=cell_stats(t, decode))
    result.update(decode=decode, machine_by_repeat=machine, orders=orders)
    best = result["designs"][-1]["pyfuzzylite"]["stats"]
    log(f"subject {subject}: timed; core 0.75 pyfuzzylite tick saving exit {sc.fmt(best['tick_saving']['exit'], '%', 100, 1)}, "
        f"direct {sc.fmt(best['tick_saving']['direct'], '%', 100, 1)}")
    return result


# ---------------------------------------------------------------- summary

def over_subjects(subjects, pick):
    vals = [pick(s) for s in subjects]
    vals = [v for v in vals if v is not None]
    if not vals:
        return None
    return {"median": statistics.median(vals), "min": min(vals), "max": max(vals), "subjects": len(vals)}


def cellfmt(a, scale=1.0, unit="", digits=2):
    if a is None:
        return "n/a"
    return f"{scale * a['median']:.{digits}f}{unit} [{scale * a['min']:.{digits}f}, {scale * a['max']:.{digits}f}]"


def machine_lines(result):
    reps = list(result.get("tank2", {}).get("machine_by_repeat", []))
    for s in result.get("w3", []):
        reps.extend(s.get("machine_by_repeat", []))
    lines = []
    if not reps:
        return lines
    pinned = result["machine"]["pinned_to"]
    core = f"cpu{pinned[0]}" if isinstance(pinned, list) and pinned else None
    own = [m["own_cpu_share_of_wall"] for m in reps if m["own_cpu_share_of_wall"] is not None]
    lines.append(f"- {len(reps)} repeats recorded. Share of the wall time this process was on a CPU: "
                 f"median {100 * statistics.median(own):.1f}%, lowest {100 * min(own):.1f}%.")
    for name in sorted({n for m in reps for n in m["cpus"]}):
        busy = [m["cpus"][name]["busy"] for m in reps if name in m["cpus"]]
        steal = [m["cpus"][name]["steal"] for m in reps if name in m["cpus"]]
        tag = " (pinned)" if name == core else ""
        lines.append(f"- {name}{tag}: busy median {100 * statistics.median(busy):.1f}%, highest {100 * max(busy):.1f}%; "
                     f"steal median {100 * statistics.median(steal):.2f}%, highest {100 * max(steal):.2f}%.")
    load = [m["loadavg_end"][0] for m in reps if m["loadavg_end"]]
    if load:
        lines.append(f"- One-minute load average at the end of each repeat: median {statistics.median(load):.2f}, highest {max(load):.2f}.")
    total = collections.Counter()
    for m in reps:
        for p in m["busiest_other_processes"]:
            total[p["name"]] += p["cpu_seconds"]
    others = sum(m["other_processes_cpu_seconds"] for m in reps)
    wall = sum(m["seconds"] for m in reps)
    lines.append(f"- Other processes used {others:.1f} s of CPU during {wall:.0f} s of timed repeats. Busiest: "
                 + (", ".join(f"{n} {t:.1f} s" for n, t in total.most_common(5)) or "none visible") + ".")
    return lines


def summarize(result):
    quick = result["quick"]
    out = ["# E1: sampled sum, early exit and direct formula" + (" (QUICK smoke run, not a result)" if quick else ""), ""]
    m = result["machine"]
    out.append(f"Machine: {m['host']}, {', '.join(m['cpu_model']) or 'unknown CPU'}, {m['dmi_vendor']} {m['dmi_product']}, "
               f"{m['logical_cpus']} logical CPUs, pinned to {m['pinned_to']}, Python {m['python']}, {m['platform']}. "
               f"Started {m['time']}.")
    q = result.get("quiet_wait") or {}
    out.append(f"Quiet check before timing: readings of the busy share over {q.get('window_s')} s windows {q.get('readings')}, "
               f"limit {q.get('limit')}, quiet = {q.get('quiet')}.")
    out.append(f"Libraries: {result['versions']}.")
    out.append(f"Parameters: {result['parameters']}.")
    out.append("")
    out.append("Times are wall-clock medians over the repeats, per inference. Intervals are 95% bootstrap intervals over repeats; "
               "for the governor, the tables give the median over subjects and, in brackets, the lowest and highest subject.")
    out.append("")

    t2 = result.get("tank2")
    out.append("## tank2 as shipped, pyfuzzylite, uniform inputs")
    out.append("")
    if not t2 or "stats" not in t2:
        out.append("not timed: " + json.dumps((t2 or {}).get("spec", {}).get("checks", "not run")))
    else:
        st, eq, span = t2["stats"], t2["equivalence"], t2["output_range"]
        out.append(f"{t2['inputs']} inputs, {len(t2['times']['sampled']['wall'])} repeats. Required checks passed: {t2['equivalent']}. "
                   f"Exits: {100 * t2['exit_share_as_shipped']:.1f}% of the inferences. Active output terms per inference: {t2['active_terms']}.")
        out.append("")
        out.append("| Variant | Time per inference (us): median [quartiles] (lowest to highest) | Speed-up over sampled [95% interval] | Largest gap to sampled (share of range) |")
        out.append("| --- | --- | --- | --- |")
        gaps = {"sampled": None, "exit": eq["exit_vs_sampled"], "direct": eq["direct_vs_sampled"]}
        for v in V3:
            u = st["us"][v]
            sp = "1" if v == "sampled" else sc.fmt(st["speedup"][v])
            gp = "" if gaps[v] is None else f"{gaps[v]['max_abs'] / span:.1e}"
            out.append(f"| {v} | {u[2]:.1f} [{u[1]:.1f}, {u[3]:.1f}] ({u[0]:.1f} to {u[4]:.1f}) | {sp} | {gp} |")
        out.append("")
        out.append(f"Direct formula against the early exit: {sc.fmt(st['direct_over_exit'])}. "
                   f"Direct formula against the exact continuous centroid: largest gap {eq['direct_vs_continuous']['max_abs'] / span:.1e} of the range. "
                   f"Blocks in which the process was off the CPU for more than 2% of the time: {st['blocks_off_cpu']} of {st['blocks']}.")
    out.append("")

    subs = result.get("w3", [])
    out.append("## W3 governor, interior layout, decoder output of data set 2b")
    out.append("")
    if not subs:
        out.append("not run")
    else:
        vary = [s for s in subs if s["subject"] not in FLAT_SUBJECTS]
        out.append(f"Subjects timed: {[s['subject'] for s in subs]}; {subs[0]['timed_ticks']} ticks each, "
                   f"{len(subs[0]['decode']['wall'])} repeats. Decode stage: {cellfmt(over_subjects(subs, lambda s: 1e6 * statistics.median(s['decode']['wall'])), digits=0)} us.")
        failed = [(s["subject"], x["core_share"], e) for s in subs for x in s["designs"] for e in ("pyfuzzylite", "lean") if not x[e]["equivalent"]]
        out.append(f"Cells that failed a required output check: {failed or 'none'}.")
        out.append("")
        for eng, title in (("pyfuzzylite", "pyfuzzylite (midpoint rule, 200 intervals)"), ("lean", "NumPy engine (201 nodes)")):
            for label, group in (("all subjects", subs), (f"without subject(s) {list(FLAT_SUBJECTS)}", vary)):
                if not group:
                    continue
                out.append(f"### {title}, {label}")
                out.append("")
                out.append("| Core share | Eligible ticks | Sampled (us) | Early exit (us) | Direct (us) | Exit speed-up | Direct speed-up | "
                           "Direct over exit | Fuzzy share of tick | Exit tick saving | Direct tick saving | Continuous-form tick saving |")
                out.append("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
                for di, core in enumerate(CORE_SHARES):
                    def st(s, di=di, eng=eng):
                        x = s["designs"][di][eng]
                        return x["stats"] if x["equivalent"] and "stats" in x else None

                    def pick(f):
                        return over_subjects(group, lambda s: f(st(s)) if st(s) is not None else None)

                    row = [f"{core:.2f}",
                           cellfmt(over_subjects(group, lambda s, di=di: s["designs"][di]["eligible_share_timed_ticks"]), 100, "%", 1),
                           cellfmt(pick(lambda t: t["us"]["sampled"][2]), digits=1),
                           cellfmt(pick(lambda t: t["us"]["exit"][2]), digits=1),
                           cellfmt(pick(lambda t: t["us"]["direct"][2]), digits=1),
                           cellfmt(pick(lambda t: t["speedup"]["exit"][0]), unit="x"),
                           cellfmt(pick(lambda t: t["speedup"]["direct"][0]), unit="x"),
                           cellfmt(pick(lambda t: t["direct_over_exit"][0]), unit="x"),
                           cellfmt(pick(lambda t: t["fuzzy_share_of_tick"]), 100, "%", 1),
                           cellfmt(pick(lambda t: t["tick_saving"]["exit"][0]), 100, "%", 1),
                           cellfmt(pick(lambda t: t["tick_saving"]["direct"][0]), 100, "%", 1),
                           cellfmt(pick(lambda t: t["tick_saving"]["direct_cont"][0]), 100, "%", 1)]
                    out.append("| " + " | ".join(row) + " |")
                out.append("")
        out.append("### Largest output gaps over all subjects (share of the output range)")
        out.append("")
        out.append("| Core share | Engine | Exit vs sampled | Direct vs sampled | Continuous form vs sampled | Continuous form vs exact continuous centroid | Sampled vs exact continuous centroid |")
        out.append("| --- | --- | --- | --- | --- | --- | --- |")
        for di, core in enumerate(CORE_SHARES):
            for eng in ("pyfuzzylite", "lean"):
                def worst(key, di=di, eng=eng):
                    vals = [s["designs"][di][eng]["equivalence"][key]["max_abs"] / 200.0 for s in subs if key in s["designs"][di][eng]["equivalence"]]
                    return f"{max(vals):.1e}" if vals else "not computed"

                out.append(f"| {core:.2f} | {eng} | {worst('exit_vs_sampled')} | {worst('direct_vs_sampled')} | {worst('direct_cont_vs_sampled')} | "
                           f"{worst('direct_cont_vs_continuous')} | {worst('sampled_vs_continuous')} |")
        out.append("")
        out.append("### Per subject, pyfuzzylite: share of the tick removed [95% interval]")
        out.append("")
        out.append("| Subject | " + " | ".join(f"{c:.2f} exit | {c:.2f} direct" for c in CORE_SHARES) + " |")
        out.append("| --- | " + " | ".join("--- | ---" for _ in CORE_SHARES) + " |")
        for s in subs:
            cells = []
            for di in range(len(CORE_SHARES)):
                x = s["designs"][di]["pyfuzzylite"]
                if x["equivalent"] and "stats" in x:
                    cells.append(sc.fmt(x["stats"]["tick_saving"]["exit"], "%", 100, 1))
                    cells.append(sc.fmt(x["stats"]["tick_saving"]["direct"], "%", 100, 1))
                else:
                    cells.extend(["failed check", "failed check"])
            out.append(f"| {s['subject']} | " + " | ".join(cells) + " |")
        off = sum(x[e]["stats"]["blocks_off_cpu"] for s in subs for x in s["designs"] for e in ("pyfuzzylite", "lean") if "stats" in x[e])
        tot = sum(x[e]["stats"]["blocks"] for s in subs for x in s["designs"] for e in ("pyfuzzylite", "lean") if "stats" in x[e])
        out.append("")
        out.append(f"Blocks in which the process was off the CPU for more than 2% of the time: {off} of {tot}.")
    out.append("")
    out.append("## What else the machine did during the timed repeats")
    out.append("")
    out.extend(machine_lines(result) or ["not recorded"])
    out.append("")
    return "\n".join(out)


def save(result, out_dir):
    with open(os.path.join(out_dir, "e1.json"), "w") as fh:
        json.dump(result, fh, indent=1)
    with open(os.path.join(out_dir, "e1_summary.md"), "w") as fh:
        fh.write(summarize(result))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, help="new results directory (must not exist)")
    ap.add_argument("--data-dir", default=os.path.join(ROOT, "inputs", "bci-competition-iv-2b", "dataset"))
    ap.add_argument("--lock", default=os.path.join(ROOT, "timed.lock"))
    ap.add_argument("--core", type=int, default=1, help="CPU to pin to (-1: do not pin)")
    ap.add_argument("--quick", action="store_true", help="smoke run with small sizes; its numbers are not results")
    args = ap.parse_args()

    cfg = {"TANK2_INPUTS": TANK2_INPUTS, "SUBJECTS": SUBJECTS, "TICKS": TICKS, "REPEATS": REPEATS, "LEAN_PASSES": LEAN_PASSES}
    if args.quick:
        cfg.update(QUICK)
    lock = sc.take_lock(args.lock)
    sc.new_output_dir(args.out)
    pinned = sc.pin(args.core)

    shuffle = random.Random(SEED)
    perms = {}
    for k in (3, 4):
        perms[k] = list(itertools.permutations(range(k)))
        shuffle.shuffle(perms[k])

    result = {"experiment": "E1", "quick": bool(args.quick), "machine": sc.machine(pinned),
              "versions": sc.versions(["pyfuzzylite", "numpy", "scipy", "scikit-learn", "mne"]),
              "parameters": {**{k: (list(v) if isinstance(v, tuple) else v) for k, v in cfg.items()}, "SEED": SEED,
                             "CORE_SHARES": list(CORE_SHARES), "STYLE": STYLE, "REL_TOL": REL_TOL, "bootstrap_resamples": 10000,
                             "firing_threshold": float(fl.lib.abs_tolerance)},
              "package": os.path.abspath(PKG), "data_dir": os.path.abspath(args.data_dir)}
    log(f"E1 {'QUICK ' if args.quick else ''}on {result['machine']['host']}, pinned to {pinned}; waiting for a quiet machine")
    result["quiet_wait"] = sc.wait_quiet()
    log(f"quiet check: {result['quiet_wait']}")

    result["tank2"] = run_tank2(cfg, perms)
    save(result, args.out)

    result["w3"] = []
    if os.path.exists(os.path.join(args.data_dir, "B0101T.gdf")):
        designs = build_designs()
        for subject in cfg["SUBJECTS"]:
            res = run_subject(subject, designs, cfg, perms, args.data_dir)
            if res is not None:
                result["w3"].append(res)
                save(result, args.out)
    else:
        log(f"no recordings in {args.data_dir}: the governor part is skipped")
    result["finished"] = time.strftime("%Y-%m-%d %H:%M:%S %z")
    save(result, args.out)
    lock.close()
    log(f"finished; read {os.path.join(args.out, 'e1_summary.md')}")


if __name__ == "__main__":
    main()
