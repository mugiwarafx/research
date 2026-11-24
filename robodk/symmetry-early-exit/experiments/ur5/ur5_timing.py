"""Phase 2 of experiments/ur5/PROTOCOL.md: the joint controller timed on recorded UR5 inputs.

    sampled       the engine as shipped: the output is sampled and summed on every inference
    exit          the symmetry check, then the sampled sum when it fails
    overlap       (Passino layout) the closed form of the engine's sampled sum, corrected for each
                  overlapping pair of output terms
    overlap_cont  (Passino layout) the same with exact areas: the continuous centroid
    direct        (interior layout) the closed form of the sampled sum, sum c S(a) / sum S(a)

Inputs: for each moving joint, 300 consecutive rows from the middle of HalfSpeed_payload1.6lb_2,
normalised with the P99 gains of the calibration recording (Phase 1). The rules of the timed
experiments of experiments/follow-ups/PROTOCOL.md apply unchanged. Outputs are compared before
anything is timed; a cell that fails is reported and timed nowhere.

    python ur5_timing.py --out NEW_FOLDER            the run
    python ur5_timing.py --out NEW_FOLDER --quick    smoke run, not a result
"""
from __future__ import annotations

import argparse
import collections
import gc
import itertools
import json
import os
import random
import statistics
import sys
import time
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
for _p in (os.path.join(ROOT, "experiments", "follow-ups"), os.path.join(ROOT, "experiments", "reference"), HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import srv_common as sc  # noqa: E402

sc.single_thread_env()

import fuzzylite as fl  # noqa: E402
import numpy as np  # noqa: E402

import flcommon  # noqa: E402
import joint_controller as jc  # noqa: E402
import symexit  # noqa: E402
import ur5_exit_rates as ur  # noqa: E402

# ---------------------------------------------------------------- parameters fixed by the protocol
SEED = sc.SEED                       # 20261118: orders of the variants and bootstrap, as in E1 to E4
CHECK_SEED = 20261123                # random activation vectors of the exactness checks
TIMED_RECORDING = "HalfSpeed_payload1.6lb_2"
ROWS = 300
REPEATS = 24
LEAN_PASSES = 20
RANDOM_VECTORS = 2000
REL_TOL = 1e-9                       # sampled against closed form, share of the range
EXACT_TOL = 1e-12                    # continuous closed form against exact arithmetic, share of the range
QUICK = {"ROWS": 60, "REPEATS": 3, "LEAN_PASSES": 5, "RANDOM_VECTORS": 200, "JOINTS": ("J1",)}

VARIANTS = {"passino": ("sampled", "exit", "overlap", "overlap_cont"), "interior": ("sampled", "exit", "direct")}
CLOSED = {"passino": "overlap", "interior": "direct"}


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


# ---------------------------------------------------------------- designs and variants

def build(core, layout):
    """Both engines of one design with every variant ready to run."""
    eng_fl = fl.FllImporter().from_string(jc.fll_text(core, layout, jc.RESOLUTION))
    ov = eng_fl.output_variables[0]
    axes = {t.name: flcommon.axis_of(t, ov.minimum, ov.maximum) for t in ov.terms}
    S_mid, O_mid = jc.weights(layout, "midpoints")
    S_nod, O_nod = jc.weights(layout, "nodes")
    S_con, O_con = jc.weights(layout, "continuous")
    defs = {"sampled": fl.Centroid(jc.RESOLUTION),
            "exit": flcommon.EarlyExitCentroid(jc.RESOLUTION, axes, flcommon.REL_TOL * jc.SPAN),
            CLOSED[layout]: jc.make_fl_closed(S_mid, O_mid)}
    lean = jc.lean(core, layout)
    lean_fns = {CLOSED[layout]: jc.make_lean_closed(lean, S_nod, O_nod)}
    if layout == "passino":
        defs["overlap_cont"] = jc.make_fl_closed(S_con, O_con)
        lean_fns["overlap_cont"] = jc.make_lean_closed(lean, S_con, O_con)
    return {"core": core, "layout": layout, "engine": eng_fl, "ov": ov, "defs": defs, "lean": lean, "lean_fns": lean_fns,
            "weights": {"nodes": (S_nod, O_nod), "midpoints": (S_mid, O_mid), "continuous": (S_con, O_con)}}


def fl_outputs(d, variant, rows):
    eng, ov = d["engine"], d["ov"]
    ov.defuzzifier = d["defs"][variant]
    x1v, x2v = eng.input_variables
    out = []
    for a, b in rows:
        x1v.value, x2v.value = a, b
        eng.process()
        out.append(float(ov.value))
    return out


def lean_outputs(d, variant, rows):
    g = d["lean"]
    if variant == "sampled":
        return [g.infer(a, b, False) for a, b in rows]
    if variant == "exit":
        return [g.infer(a, b, True) for a, b in rows]
    return [d["lean_fns"][variant](a, b) for a, b in rows]


def gap(a, b):
    worst, mismatch = 0.0, 0
    for x, y in zip(a, b):
        fx, fy = x == x and abs(x) != float("inf"), y == y and abs(y) != float("inf")
        if fx and fy:
            worst = max(worst, abs(x - y))
        elif fx != fy:
            mismatch += 1
    return {"max_abs": worst, "finite_mismatch": mismatch}


def ok(g, tol=REL_TOL):
    return g["max_abs"] <= tol * jc.SPAN and g["finite_mismatch"] == 0


# ---------------------------------------------------------------- checks before timing

def brute_checks():
    """Closed forms of the sampled sums against brute-force sums, 100,001 heights in [0, 1]."""
    out = {}
    for m in sorted({int(round(w / jc.STEP)) for w in jc.HALF_WIDTH.values()} | {int(round(jc.TENT_HALF_WIDTH / jc.STEP))}):
        wn = wm = 0.0
        for i in range(100001):
            a = i / 100000
            bn = sum(min(a, 1.0 - abs(k) / m) for k in range(-m, m + 1))
            bm = sum(min(a, 1.0 - abs(k + 0.5) / m) for k in range(-m, m))
            wn = max(wn, abs(jc.s_nodes(a, m) - bn))
            wm = max(wm, abs(jc.s_midpoints(a, m) - bm))
        out[f"m={m}"] = {"nodes": wn, "midpoints": wm}
    out["passed"] = all(v["nodes"] < 1e-9 and v["midpoints"] < 1e-9 for k, v in out.items() if k != "passed")
    return out


def random_vector_checks(designs, n):
    """Closed forms against both sampled engines and against exact arithmetic on random activations.

    The activations of the rules do not depend on the core share or on the engine, so one design per
    layout suffices; every pattern of zero and non-zero terms is drawn."""
    rng = random.Random(CHECK_SEED)
    out = {}
    for layout in jc.LAYOUTS:
        d = next(x for x in designs if x["layout"] == layout)
        g, terms = d["lean"], jc.output_terms(layout)
        S_nod, O_nod = d["weights"]["nodes"]
        S_mid, O_mid = d["weights"]["midpoints"]
        S_con, O_con = d["weights"]["continuous"]
        ys = [jc.LO + (i + 0.5) * jc.STEP for i in range(jc.RESOLUTION)]
        exact_terms = [symexit.Trap(*(Fraction(v) for v in (t.a, t.b, t.c, t.d))) for t in terms]
        w_nod = w_mid = w_con = 0.0
        for _ in range(n):
            alpha = [0.0] * 5
            while not any(alpha):
                alpha = [rng.random() if rng.random() < 0.6 else 0.0 for _ in range(5)]
            w_nod = max(w_nod, abs(jc.closed_form(alpha, S_nod, O_nod) - g.centroid(alpha)))
            num = den = 0.0
            for y in ys:                                    # pyfuzzylite's midpoint rule, written out
                b = max(min(a, max(0.0, 1.0 - abs(y - c) / jc.HALF_WIDTH[layout])) for a, c in zip(alpha, jc.OUT_CENTRES))
                num += y * b
                den += b
            w_mid = max(w_mid, abs(jc.closed_form(alpha, S_mid, O_mid) - num / den))
            exact = symexit.centroid_exact([(t, Fraction(a)) for t, a in zip(exact_terms, alpha) if a > 0.0],
                                           Fraction(jc.LO), Fraction(jc.HI), "min", "max")
            w_con = max(w_con, abs(jc.closed_form(alpha, S_con, O_con) - float(exact)))
        out[layout] = {"vectors": n, "nodes_vs_numpy_engine": w_nod / jc.SPAN, "midpoints_vs_midpoint_rule": w_mid / jc.SPAN,
                       "continuous_vs_exact": w_con / jc.SPAN}
    out["passed"] = all(v["nodes_vs_numpy_engine"] <= REL_TOL and v["midpoints_vs_midpoint_rule"] <= REL_TOL
                        and v["continuous_vs_exact"] <= EXACT_TOL for k, v in out.items() if k != "passed")
    return out


def check_cell(d, rows):
    """Outputs of every variant on the timed rows, in both engines, before timing."""
    layout, closed = d["layout"], CLOSED[d["layout"]]
    res = {}
    for eng, outputs in (("pyfuzzylite", fl_outputs), ("numpy", lean_outputs)):
        y = {v: outputs(d, v, rows) for v in VARIANTS[layout]}
        eq = {"exit_vs_sampled": gap(y["exit"], y["sampled"]), f"{closed}_vs_sampled": gap(y[closed], y["sampled"])}
        if layout == "passino":
            eq["overlap_cont_vs_sampled"] = gap(y["overlap_cont"], y["sampled"])
        res[eng] = {"equivalence": eq, "equivalent": ok(eq["exit_vs_sampled"]) and ok(eq[f"{closed}_vs_sampled"])}
    if d["layout"] == "passino":                  # the continuous closed form against exact arithmetic on these rows
        terms = [symexit.Trap(*(Fraction(v) for v in (t.a, t.b, t.c, t.d))) for t in jc.output_terms("passino")]
        S_con, O_con = d["weights"]["continuous"]
        worst = 0.0
        for a, b in rows:
            alpha = d["lean"].activations(a, b)
            ex = symexit.centroid_exact([(t, Fraction(x)) for t, x in zip(terms, alpha) if x > 0.0], Fraction(jc.LO), Fraction(jc.HI), "min", "max")
            if ex is not None:
                worst = max(worst, abs(jc.closed_form(alpha, S_con, O_con) - float(ex)))
        res["overlap_cont_vs_exact"] = worst / jc.SPAN
        res["numpy"]["equivalent"] = res["numpy"]["equivalent"] and worst <= EXACT_TOL * jc.SPAN
    alphas = [d["lean"].activations(a, b) for a, b in rows]
    res["exit_share"] = float(np.mean(jc.exit_mask(np.array([r[0] for r in rows]), np.array([r[1] for r in rows]), d["core"])))
    res["active_terms"] = {str(k): v for k, v in sorted(collections.Counter(sum(1 for a in al if a > 0.0) for al in alphas).items())}
    return res


# ---------------------------------------------------------------- timing

def time_fl(d, variant, rows):
    eng, ov = d["engine"], d["ov"]
    ov.defuzzifier = d["defs"][variant]
    x1v, x2v = eng.input_variables
    gc.collect()
    w0, c0 = time.perf_counter(), time.process_time()
    for a, b in rows:
        x1v.value = a
        x2v.value = b
        eng.process()
    return time.perf_counter() - w0, time.process_time() - c0


def time_lean(d, variant, rows, passes):
    g = d["lean"]
    gc.collect()
    w0, c0 = time.perf_counter(), time.process_time()
    if variant == "sampled":
        infer = g.infer
        for _ in range(passes):
            for a, b in rows:
                infer(a, b, False)
    elif variant == "exit":
        infer = g.infer
        for _ in range(passes):
            for a, b in rows:
                infer(a, b, True)
    else:
        fn = d["lean_fns"][variant]
        for _ in range(passes):
            for a, b in rows:
                fn(a, b)
    return time.perf_counter() - w0, time.process_time() - c0


def cell_stats(times, layout):
    base = times["sampled"]["wall"]
    closed = CLOSED[layout]
    return {"us": {v: [1e6 * x for x in sc.five(t["wall"])] for v, t in times.items()},
            "speedup": {v: sc.boot(sc.ratio_of_medians, [base, t["wall"]]) for v, t in times.items() if v != "sampled"},
            "closed_over_exit": sc.boot(sc.ratio_of_medians, [times["exit"]["wall"], times[closed]["wall"]]),
            "blocks": sum(len(t["wall"]) for t in times.values()),
            "blocks_off_cpu": sum(1 for t in times.values() for w, c in zip(t["wall"], t["cpu"]) if c < 0.98 * w)}


def run_joint(joint, rows, designs, cfg, perms):
    cells = [(di, eng) for di in range(len(designs)) for eng in ("pyfuzzylite", "numpy")]
    result = {"joint": joint, "rows": len(rows), "designs": []}
    for d in designs:
        result["designs"].append({"core_share": d["core"], "layout": d["layout"], **check_cell(d, rows)})
    failed = [(x["core_share"], x["layout"], e) for x in result["designs"] for e in ("pyfuzzylite", "numpy") if not x[e]["equivalent"]]
    log(f"{joint}: outputs compared on {len(rows)} rows; failed cells: {failed or 'none'}")
    times = {cell: {v: {"wall": [], "cpu": []} for v in VARIANTS[designs[cell[0]]["layout"]]} for cell in cells}
    machine, orders = [], []
    for r in range(cfg["REPEATS"]):
        snap = sc.snapshot()
        k = r % len(cells)
        order = cells[k:] + cells[:k]
        if r % 2:
            order = order[::-1]
        this = []
        for cell in order:
            di, eng = cell
            d = designs[di]
            names = VARIANTS[d["layout"]]
            plist = perms[len(names)]
            perm = plist[(r + cells.index(cell)) % len(plist)]
            for vi in perm:
                v = names[vi]
                if eng == "pyfuzzylite":
                    w, c = time_fl(d, v, rows)
                    per = len(rows)
                else:
                    w, c = time_lean(d, v, rows, cfg["LEAN_PASSES"])
                    per = len(rows) * cfg["LEAN_PASSES"]
                times[cell][v]["wall"].append(w / per)
                times[cell][v]["cpu"].append(c / per)
            this.append([d["core"], d["layout"], eng, [names[i] for i in perm]])
        machine.append(sc.interval(snap, sc.snapshot()))
        orders.append(this)
        log(f"{joint}: repeat {r + 1} of {cfg['REPEATS']}")
    for (di, eng), t in times.items():
        result["designs"][di][eng].update(times=t, stats=cell_stats(t, designs[di]["layout"]))
    result.update(machine_by_repeat=machine, orders=orders)
    return result


# ---------------------------------------------------------------- summary

def over(vals):
    vals = [v for v in vals if v is not None]
    if not vals:
        return None
    return {"median": statistics.median(vals), "min": min(vals), "max": max(vals), "n": len(vals)}


def cf(a, scale=1.0, unit="", digits=2):
    if a is None:
        return "n/a"
    return f"{scale * a['median']:.{digits}f}{unit} [{scale * a['min']:.{digits}f}, {scale * a['max']:.{digits}f}]"


def summarize(res):
    out = ["# UR5 Phase 2: timing" + (" (QUICK smoke run, not a result)" if res["quick"] else ""), ""]
    m = res["machine"]
    out.append(f"Machine: {m['host']}, {', '.join(m['cpu_model']) or 'unknown CPU'}, {m['dmi_vendor']} {m['dmi_product']}, "
               f"{m['logical_cpus']} logical CPUs, pinned to {m['pinned_to']}, Python {m['python']}. Started {m['time']}.")
    q = res.get("quiet_wait") or {}
    out.append(f"Quiet check before timing: readings {q.get('readings')}, limit {q.get('limit')}, quiet = {q.get('quiet')}.")
    params = {k: v for k, v in res["parameters"].items() if k != "orders"}
    out.append(f"Libraries: {res['versions']}. Parameters: {params}. The orders of the variants are in phase2.json.")
    gi = res.get("inputs", {})
    out.append(f"Timed rows: {ROWS if not res['quick'] else QUICK['ROWS']} consecutive rows of {TIMED_RECORDING} from row "
               f"{gi.get('first_row')} of {gi.get('recording_rows')}, normalised with the P99 gains of {ur.CALIBRATION}.")
    out.append("")
    bc, rv = res.get("brute_checks", {}), res.get("random_vector_checks", {})
    out.append(f"Closed forms of the sampled sums against brute force: passed = {bc.get('passed')} "
               f"({ {k: v for k, v in bc.items() if k != 'passed'} }).")
    out.append(f"Closed forms on {RANDOM_VECTORS if not res['quick'] else QUICK['RANDOM_VECTORS']} random activation vectors per layout "
               f"(largest gap, share of the range): passed = {rv.get('passed')} ({ {k: v for k, v in rv.items() if k != 'passed'} }).")
    out.append("")
    joints = res.get("joints", [])
    if not joints:
        out.append("No joint was timed.")
        return "\n".join(out)
    failed = [(j["joint"], x["core_share"], x["layout"], e) for j in joints for x in j["designs"]
              for e in ("pyfuzzylite", "numpy") if not x[e]["equivalent"]]
    out.append(f"Joints timed: {[j['joint'] for j in joints]}, {joints[0]['rows']} rows each. Cells that failed a required "
               f"output check: {failed or 'none'}.")
    out.append("")
    out.append("Tables: median over joints, lowest and highest joint in brackets. Times are per inference, in microseconds. "
               "\"Closed form over exit\" above 1 means the closed form is faster than the early exit.")
    out.append("")
    for layout in jc.LAYOUTS:
        closed = CLOSED[layout]
        for eng, title in (("pyfuzzylite", "pyfuzzylite, Centroid 240"), ("numpy", "NumPy engine, 241 points")):
            out.append(f"## {layout} layout, {title}")
            out.append("")
            cols = ["Core share", "Exit share", "Sampled", "Exit", closed.capitalize()]
            if layout == "passino":
                cols.append("Overlap_cont")
            cols += ["Exit speed-up", f"{closed.capitalize()} speed-up", "Closed form over exit", "Cells with interval of closed over exit above 1"]
            out.append("| " + " | ".join(cols) + " |")
            out.append("|" + " --- |" * len(cols))
            for core in jc.CORE_SHARES:
                xs = [x for j in joints for x in j["designs"] if x["core_share"] == core and x["layout"] == layout]
                good = [x for x in xs if x[eng]["equivalent"] and "stats" in x[eng]]
                st = [x[eng]["stats"] for x in good]
                above = sum(1 for s in st if s["closed_over_exit"] and s["closed_over_exit"][1] is not None and s["closed_over_exit"][1] > 1.0)
                row = [f"{core:.2f}", cf(over([x["exit_share"] for x in xs]), 100, "%", 1),
                       cf(over([s["us"]["sampled"][2] for s in st]), digits=1), cf(over([s["us"]["exit"][2] for s in st]), digits=1),
                       cf(over([s["us"][closed][2] for s in st]), digits=1)]
                if layout == "passino":
                    row.append(cf(over([s["us"]["overlap_cont"][2] for s in st]), digits=1))
                row += [cf(over([s["speedup"]["exit"][0] for s in st]), unit="x"), cf(over([s["speedup"][closed][0] for s in st]), unit="x"),
                        cf(over([s["closed_over_exit"][0] for s in st]), unit="x"), f"{above} of {len(st)}"]
                out.append("| " + " | ".join(row) + " |")
            out.append("")
    out.append("## Largest output gaps over all joints (share of the output range)")
    out.append("")
    out.append("| Layout | Core share | Engine | Exit vs sampled | Closed form vs sampled | Continuous closed form vs sampled |")
    out.append("| --- | --- | --- | --- | --- | --- |")
    for layout in jc.LAYOUTS:
        closed = CLOSED[layout]
        for core in jc.CORE_SHARES:
            for eng in ("pyfuzzylite", "numpy"):
                xs = [x[eng]["equivalence"] for j in joints for x in j["designs"] if x["core_share"] == core and x["layout"] == layout]

                def worst(key, xs=xs):
                    vals = [e[key]["max_abs"] / jc.SPAN for e in xs if key in e]
                    return f"{max(vals):.1e}" if vals else "—"

                out.append(f"| {layout} | {core:.2f} | {eng} | {worst('exit_vs_sampled')} | {worst(closed + '_vs_sampled')} | "
                           f"{worst('overlap_cont_vs_sampled')} |")
    cont = [x["overlap_cont_vs_exact"] for j in joints for x in j["designs"] if "overlap_cont_vs_exact" in x]
    if cont:
        out.append("")
        out.append(f"Continuous closed form against exact arithmetic on the timed rows: largest gap {max(cont):.1e} of the range.")
    reps = [m for j in joints for m in j.get("machine_by_repeat", [])]
    if reps:
        own = [m["own_cpu_share_of_wall"] for m in reps if m["own_cpu_share_of_wall"] is not None]
        out.append("")
        out.append("## What else the machine did during the timed repeats")
        out.append("")
        if own:
            out.append(f"- {len(reps)} repeats. Share of the wall time this process was on a CPU: median {100 * statistics.median(own):.1f}%, "
                       f"lowest {100 * min(own):.1f}%.")
        for name in sorted({n for m in reps for n in m["cpus"]}):
            busy = [m["cpus"][name]["busy"] for m in reps if name in m["cpus"]]
            steal = [m["cpus"][name]["steal"] for m in reps if name in m["cpus"]]
            out.append(f"- {name}: busy median {100 * statistics.median(busy):.1f}%, highest {100 * max(busy):.1f}%; "
                       f"steal median {100 * statistics.median(steal):.2f}%, highest {100 * max(steal):.2f}%.")
        off = sum(x[e]["stats"]["blocks_off_cpu"] for j in joints for x in j["designs"] for e in ("pyfuzzylite", "numpy") if "stats" in x[e])
        tot = sum(x[e]["stats"]["blocks"] for j in joints for x in j["designs"] for e in ("pyfuzzylite", "numpy") if "stats" in x[e])
        out.append(f"- Blocks in which the process was off the CPU for more than 2% of the time: {off} of {tot}.")
    out.append("")
    return "\n".join(out)


def save(res, out_dir):
    with open(os.path.join(out_dir, "phase2.json"), "w") as fh:
        json.dump(ur.plain(res), fh, indent=1)
    with open(os.path.join(out_dir, "phase2_summary.md"), "w") as fh:
        fh.write(summarize(ur.plain(res)))


# ---------------------------------------------------------------- main

def timed_rows(data_dir, joints_wanted, n_rows):
    """Calibration gains (P99) and, per moving joint, n_rows consecutive normalised rows from the
    middle of the timed recording."""
    expected = ur.expected_hashes(data_dir)
    recs = {}
    for tag in (ur.CALIBRATION, TIMED_RECORDING):
        path = ur.file_of(tag, data_dir)
        if expected.get(os.path.basename(path)) != ur.sha256(path):
            raise SystemExit(f"{path}: SHA-256 does not match SHA256SUMS")
        recs[tag] = ur.signals(ur.read_recording(path)[0])
    g = ur.gains(recs[ur.CALIBRATION], ur.PCT_MAIN)
    rec = recs[TIMED_RECORDING]
    start = (rec["rows"] - n_rows) // 2
    out = {}
    for j, name in enumerate(ur.JOINTS):
        moving = bool(recs[ur.CALIBRATION]["target_span"][j] >= recs[ur.CALIBRATION]["static_span"]
                      and rec["target_span"][j] >= rec["static_span"])
        if not moving or not ur.usable(g, j) or (joints_wanted and name not in joints_wanted):
            continue
        en = np.clip(g["g0"][j] * rec["e"][start:start + n_rows, j], -1.0, 1.0)
        edn = np.clip(g["g1"][j] * rec["ed"][start:start + n_rows, j], -1.0, 1.0)
        out[name] = list(zip(en.tolist(), edn.tolist()))
    return out, {"gains_P99": g, "first_row": int(start), "recording_rows": int(rec["rows"])}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, help="new results directory (must not exist)")
    ap.add_argument("--data-dir", default=ur.DATA)
    ap.add_argument("--lock", default=os.path.join(ROOT, "timed.lock"))
    ap.add_argument("--core", type=int, default=1, help="CPU to pin to (-1: do not pin)")
    ap.add_argument("--quick", action="store_true", help="smoke run with small sizes; its numbers are not results")
    args = ap.parse_args()

    cfg = {"ROWS": ROWS, "REPEATS": REPEATS, "LEAN_PASSES": LEAN_PASSES, "RANDOM_VECTORS": RANDOM_VECTORS, "JOINTS": ()}
    if args.quick:
        cfg.update(QUICK)
    lock = sc.take_lock(args.lock)
    sc.new_output_dir(args.out)
    pinned = sc.pin(args.core)
    # The certificate counts a rule as fired above zero; pyfuzzylite must too (as in E4 and Phase 1).
    fl.lib.abs_tolerance = 0.0

    shuffle = random.Random(SEED)
    perms = {}
    for k in (3, 4):
        perms[k] = list(itertools.permutations(range(k)))
        shuffle.shuffle(perms[k])

    res = {"experiment": "UR5 phase 2", "quick": bool(args.quick), "machine": sc.machine(pinned),
           "versions": sc.versions(["pyfuzzylite", "numpy"]),
           "parameters": {**{k: (list(v) if isinstance(v, tuple) else v) for k, v in cfg.items()}, "SEED": SEED, "CHECK_SEED": CHECK_SEED,
                          "TIMED_RECORDING": TIMED_RECORDING, "REL_TOL": REL_TOL, "EXACT_TOL": EXACT_TOL, "NODES": jc.NODES,
                          "RESOLUTION": jc.RESOLUTION, "firing_threshold": 0.0, "bootstrap_resamples": 10000,
                          "orders": {str(k): [list(p) for p in v] for k, v in perms.items()}}}
    rows, info = timed_rows(args.data_dir, cfg["JOINTS"], cfg["ROWS"])
    res["inputs"] = info
    designs = [build(core, layout) for core, layout in jc.DESIGNS]

    res["brute_checks"] = brute_checks()
    res["random_vector_checks"] = random_vector_checks(designs, cfg["RANDOM_VECTORS"])
    save(res, args.out)
    log(f"brute-force checks passed = {res['brute_checks']['passed']}, random vectors passed = {res['random_vector_checks']['passed']}")
    if not (res["brute_checks"]["passed"] and res["random_vector_checks"]["passed"]):
        lock.close()
        raise SystemExit("a closed form failed its check; nothing is timed")

    log(f"Phase 2 {'QUICK ' if args.quick else ''}on {res['machine']['host']}, pinned to {pinned}; waiting for a quiet machine")
    res["quiet_wait"] = sc.wait_quiet()
    log(f"quiet check: {res['quiet_wait']}")
    res["joints"] = []
    for joint, jrows in rows.items():
        res["joints"].append(run_joint(joint, jrows, designs, cfg, perms))
        save(res, args.out)
    res["finished"] = time.strftime("%Y-%m-%d %H:%M:%S %z")
    save(res, args.out)
    lock.close()
    log(f"finished; read {os.path.join(args.out, 'phase2_summary.md')}")


if __name__ == "__main__":
    main()
