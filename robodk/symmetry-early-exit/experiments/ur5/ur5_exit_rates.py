"""Phase 1 of experiments/ur5/PROTOCOL.md: how often the early exit applies to the joint controller on
the NIST UR5 recordings. Nothing is timed.

Run from the folder that holds `experiments/`:

    experiments/reference/.venv/bin/python -B experiments/ur5/ur5_exit_rates.py --out NEW_FOLDER
    experiments/reference/.venv/bin/python -B experiments/ur5/ur5_exit_rates.py --out NEW_FOLDER --quick

--quick reads only the calibration and the two primary test recordings and checks 20 rows per cell.
Its numbers are not results.

Order of work, as in the protocol: SHA-256 of every recording against SHA256SUMS, gains from the
calibration recording, the required checks (any failure stops the run before an exit rate is
written), then the exit rates.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))                 # the folder that holds experiments/
REF = os.path.join(ROOT, "experiments", "reference")
FOLLOW = os.path.join(ROOT, "experiments", "follow-ups")
for _p in (FOLLOW, REF, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import srv_common as sc  # noqa: E402

sc.single_thread_env()

import numpy as np  # noqa: E402

import joint_controller as jc  # noqa: E402

DATA = os.path.join(ROOT, "inputs", "replication", "nist-ur5")
N_COLS = 73                                   # UR5TestResult_header.txt: columns A to BU
POS_T, POS_A = slice(1, 7), slice(7, 13)      # target and actual joint positions, rad
VEL_T, VEL_A = slice(13, 19), slice(19, 25)   # target and actual joint velocities, rad/s
JOINTS = tuple(f"J{k}" for k in range(1, 7))

# Fixed by PROTOCOL.md before any value of the recordings was read.
SEED = 20261123
CHECK_ROWS = 400
STATIC_SPAN_DEG = 1.0                         # a joint whose target spans less than 1 degree is static
PCT_MAIN = 99.0
PCT_ALT = (95.0, 99.9)
CONDITIONS = ("HalfSpeed_payload1.6lb", "FullSpeed_payload1.6lb", "HalfSpeed_payload4.5lb",
              "FullSpeed_payload4.5lb", "coldStart_HalfSpeed_payload4.5lb", "coldStart_FullSpeed_payload4.5lb")
CALIBRATION = "HalfSpeed_payload1.6lb_1"
PRIMARY = ("HalfSpeed_payload1.6lb_2", "HalfSpeed_payload1.6lb_3")
ALL = tuple(f"{c}_{t}" for c in CONDITIONS for t in (1, 2, 3))
OTHERS = tuple(r for r in ALL if r != CALIBRATION and r not in PRIMARY)
QUICK = {"CHECK_ROWS": 20}


def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def file_of(tag, data_dir=DATA):
    return os.path.join(data_dir, f"UR5TestResult_{tag}.csv")


# ---------------------------------------------------------------- reading

def expected_hashes(data_dir):
    out = {}
    with open(os.path.join(data_dir, "SHA256SUMS")) as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            digest, name = line.split(None, 1)
            out[name.strip().lstrip("*")] = digest
    return out


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


BRACKETS = str.maketrans("", "", "()[]")


def read_recording(path):
    """All rows as an (n, 73) array. The delimiter is the most frequent of comma, semicolon and tab in
    the first 64 kB. The NIST files write each row as a Python tuple of lists, "([t], [J1, ..., J6], ...)",
    so brackets and parentheses are removed before splitting. Only one line that is not numbers is
    accepted, and only as the first line."""
    with open(path, newline="") as fh:
        head = fh.read(1 << 16)
    counts = {d: head.count(d) for d in (",", ";", "\t")}
    delim = max(counts, key=counts.get)
    rows, non_numeric = [], []
    with open(path, newline="") as fh:
        for lineno, line in enumerate(fh, 1):
            line = line.strip().translate(BRACKETS)
            if not line:
                continue
            parts = [p.strip() for p in line.split(delim)]
            while parts and parts[-1] == "":
                parts.pop()
            try:
                vals = [float(p) for p in parts]
            except ValueError:
                non_numeric.append(lineno)
                continue
            if len(vals) != N_COLS:
                raise SystemExit(f"{path}: line {lineno} has {len(vals)} numeric fields, expected {N_COLS}")
            rows.append(vals)
    if non_numeric and non_numeric != [1]:
        raise SystemExit(f"{path}: lines that are not numbers, other than one first header line: {non_numeric[:5]}")
    if not rows:
        raise SystemExit(f"{path}: no numeric rows")
    return np.asarray(rows, dtype=float), {"delimiter": delim, "header_lines": len(non_numeric), "rows": len(rows)}


def position_unit(a):
    """'deg' when some joint position exceeds 2*pi in magnitude, which radians cannot; else 'rad'.
    The header does not state the unit. The gains make the exit rates independent of it; only the
    static-joint threshold of 1 degree needs it."""
    return "deg" if float(np.nanmax(np.abs(a[:, 1:13]))) > 2.0 * np.pi * 1.01 else "rad"


def signals(a):
    """Tracking error and its rate per joint. Rows with a value that is not finite in the four signal
    groups are dropped and counted."""
    ok = np.isfinite(a[:, 1:25]).all(axis=1)
    a = a[ok]
    if len(a) == 0:
        raise SystemExit("no row with finite joint positions and velocities")
    unit = position_unit(a)
    return {"e": a[:, POS_T] - a[:, POS_A], "ed": a[:, VEL_T] - a[:, VEL_A],
            "dropped_rows": int((~ok).sum()), "rows": int(len(a)), "unit": unit,
            "static_span": STATIC_SPAN_DEG if unit == "deg" else np.deg2rad(STATIC_SPAN_DEG),
            "target_span": a[:, POS_T].max(axis=0) - a[:, POS_T].min(axis=0)}


# ---------------------------------------------------------------- gains and normalised inputs

def gains(s, pct):
    p_e = np.percentile(np.abs(s["e"]), pct, axis=0)
    p_ed = np.percentile(np.abs(s["ed"]), pct, axis=0)
    with np.errstate(divide="ignore"):
        g0 = np.where(p_e > 0, 1.0 / np.where(p_e > 0, p_e, 1.0), np.nan)
        g1 = np.where(p_ed > 0, 1.0 / np.where(p_ed > 0, p_ed, 1.0), np.nan)
    return {"percentile": pct, "p_abs_error": p_e, "p_abs_change": p_ed, "g0": g0, "g1": g1}


def usable(g, j):
    return bool(np.isfinite(g["g0"][j]) and np.isfinite(g["g1"][j]))


def scaled(recs, g, j):
    """Scaled inputs of joint j over the given recordings, before and after clipping to [-1, 1]."""
    u = np.concatenate([g["g0"][j] * r["e"][:, j] for r in recs])
    v = np.concatenate([g["g1"][j] * r["ed"][:, j] for r in recs])
    return u, v, np.clip(u, -1.0, 1.0), np.clip(v, -1.0, 1.0)


def exit_rates(recs, g):
    """Per joint over the pooled rows of recs: exit rate per core share (the same for both layouts,
    because the exit condition does not depend on the layout), clipping and input percentiles."""
    out = []
    for j, name in enumerate(JOINTS):
        moving = all(bool(r["target_span"][j] >= r["static_span"]) for r in recs)
        row = {"joint": name, "moving": moving, "usable": usable(g, j),
               "min_target_span": float(min(r["target_span"][j] for r in recs))}
        if row["usable"]:
            u, v, en, edn = scaled(recs, g, j)
            row["rows"] = int(len(en))
            row["clipped_share"] = float(np.mean((np.abs(u) > 1.0) | (np.abs(v) > 1.0)))
            row["abs_error_n_p5_p50_p95"] = [float(q) for q in np.percentile(np.abs(en), [5, 50, 95])]
            row["abs_change_n_p5_p50_p95"] = [float(q) for q in np.percentile(np.abs(edn), [5, 50, 95])]
            row["exit_rate"] = {str(core): float(jc.exit_mask(en, edn, core).mean()) for core in jc.CORE_SHARES}
        out.append(row)
    return out


def medians(rows):
    keep = [r for r in rows if r["moving"] and r["usable"]]
    return {"joints": [r["joint"] for r in keep],
            "exit_rate": {str(core): (statistics.median(r["exit_rate"][str(core)] for r in keep) if keep else None)
                          for core in jc.CORE_SHARES}}


# ---------------------------------------------------------------- required checks

def run_checks(recs, tags, g, n_rows):
    """Vector-form exit decision against both engines, and the exit against the sampled centroid."""
    import fuzzylite as fl

    from flcommon import REL_TOL, axis_of, shared_axis

    # As in E4: the certificate counts a rule as fired above zero, so pyfuzzylite must too.
    fl.lib.abs_tolerance = 0.0
    engines = {}
    for core, layout in jc.DESIGNS:
        e240 = fl.FllImporter().from_string(jc.fll_text(core, layout, jc.RESOLUTION))
        e200 = fl.FllImporter().from_string(jc.fll_text(core, layout, jc.RESOLUTION_OFF_GRID))
        ov = e240.output_variables[0]
        engines[(core, layout)] = {"lean": jc.lean(core, layout), "fl240": e240, "fl200": e200,
                                   "axes": {t.name: axis_of(t, ov.minimum, ov.maximum) for t in ov.terms},
                                   "tol": REL_TOL * (ov.maximum - ov.minimum)}
    cells = {f"{core}/{layout}": {"core_share": core, "layout": layout, "rows": 0, "exits": 0,
                                  "disagreements_numpy": 0, "disagreements_pyfuzzylite": 0,
                                  "max_gap_numpy_rel": 0.0, "max_gap_pyfuzzylite_rel": 0.0,
                                  "max_gap_off_grid": 0.0} for core, layout in jc.DESIGNS}

    def run(eng, x1, x2):
        eng.input_variables[0].value = x1
        eng.input_variables[1].value = x2
        eng.process()
        return eng.output_variables[0]

    for ti, tag in enumerate(tags):
        for j in range(len(JOINTS)):
            if not usable(g, j):
                continue
            _, _, en, edn = scaled([recs[tag]], g, j)
            rng = np.random.default_rng([SEED, ti, j])
            pick = rng.choice(len(en), size=min(n_rows, len(en)), replace=False)
            x1s, x2s = en[pick], edn[pick]
            for (core, layout), E in engines.items():
                c = cells[f"{core}/{layout}"]
                mask = jc.exit_mask(x1s, x2s, core)
                for flag, a, b in zip(mask, x1s.tolist(), x2s.tolist()):
                    c["rows"] += 1
                    alpha = E["lean"].activations(a, b)
                    ax = E["lean"].shared_axis(alpha)
                    c["disagreements_numpy"] += (ax is not None) != bool(flag)
                    ov = run(E["fl240"], a, b)
                    ax_fl = shared_axis(ov.fuzzy.terms, E["axes"], E["tol"])
                    c["disagreements_pyfuzzylite"] += (ax_fl is not None) != bool(flag)
                    if ax is not None:
                        c["max_gap_numpy_rel"] = max(c["max_gap_numpy_rel"], abs(ax - E["lean"].centroid(alpha)) / jc.SPAN)
                    if ax_fl is not None:
                        c["max_gap_pyfuzzylite_rel"] = max(c["max_gap_pyfuzzylite_rel"], abs(ax_fl - ov.value) / jc.SPAN)
                        c["exits"] += 1
                        ov200 = run(E["fl200"], a, b)
                        c["max_gap_off_grid"] = max(c["max_gap_off_grid"], abs(ax_fl - ov200.value))
        log(f"checks: {tag} done")
    step200 = jc.SPAN / jc.RESOLUTION_OFF_GRID
    for c in cells.values():
        c["max_gap_off_grid_steps"] = c["max_gap_off_grid"] / step200
    passed = all(c["disagreements_numpy"] == 0 and c["disagreements_pyfuzzylite"] == 0
                 and c["max_gap_numpy_rel"] <= 1e-9 and c["max_gap_pyfuzzylite_rel"] <= 1e-9 for c in cells.values())
    return {"rows_per_cell_per_recording_and_joint": n_rows, "seed": SEED, "firing_threshold": 0.0,
            "cells": list(cells.values()), "passed": passed}


# ---------------------------------------------------------------- output

def plain(x):
    if isinstance(x, dict):
        return {str(k): plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [plain(v) for v in x]
    if isinstance(x, np.ndarray):
        return [plain(v) for v in x.tolist()]
    if isinstance(x, (np.floating, float)):
        return None if not np.isfinite(x) else float(x)
    if isinstance(x, np.integer):
        return int(x)
    if isinstance(x, np.bool_):
        return bool(x)
    return x


def pct(x):
    return "—" if x is None else f"{100 * x:.1f}%"


def summary_md(res):
    cores = [str(c) for c in jc.CORE_SHARES]
    head = "| Joint | moving | " + " | ".join(f"core {c}" for c in cores) + " |\n|---|---|" + "---|" * len(cores) + "\n"

    def joint_table(rows):
        s = head
        for r in rows:
            if not r["usable"]:
                s += f"| {r['joint']} | {r['moving']} | gain undefined (percentile 0) |" + " |" * (len(cores) - 1) + "\n"
                continue
            s += f"| {r['joint']} | {'yes' if r['moving'] else 'static'} | " + " | ".join(pct(r["exit_rate"][c]) for c in cores) + " |\n"
        return s

    def med_line(m):
        return "| median over moving joints | | " + " | ".join(pct(m["exit_rate"][c]) for c in cores) + " |\n"

    out = [f"# UR5 Phase 1: exit rates{' (QUICK, not a result)' if res['quick'] else ''}\n",
           f"\nStarted {res['started']}, finished {res.get('finished', '—')}. Protocol: `experiments/ur5/PROTOCOL.md`.\n\n",
           "The exit condition does not depend on the output layout, so each rate holds for both the Passino "
           "and the interior layout.\n\n"]
    ch = res.get("checks")
    if ch:
        out.append(f"## Required checks: {'passed' if ch['passed'] else 'FAILED'}\n\n")
        out.append("| Design | rows | exits | disagreements NumPy / pyfuzzylite | largest gap at 240/241 samples (share of range) | largest gap at 200 samples (units / steps) |\n|---|---|---|---|---|---|\n")
        for c in ch["cells"]:
            out.append(f"| {c['core_share']}/{c['layout']} | {c['rows']} | {c['exits']} | {c['disagreements_numpy']} / {c['disagreements_pyfuzzylite']} | "
                       f"{max(c['max_gap_numpy_rel'], c['max_gap_pyfuzzylite_rel']):.1e} | {c['max_gap_off_grid']:.4f} / {c['max_gap_off_grid_steps']:.3f} |\n")
    if "primary" in res:
        p = res["primary"]
        out.append("\n## Primary: HalfSpeed_payload1.6lb tests 2 and 3, gains from test 1 (P99)\n\n")
        out.append(joint_table(p["per_joint"]) + med_line(p["median"]))
        for key, s in res.get("sensitivity", {}).items():
            out.append(f"\n### Sensitivity: gains from P{key}\n\n" + joint_table(s["per_joint"]) + med_line(s["median"]))
        out.append("\n### Context per joint (primary test rows, P99 gains)\n\n| Joint | rows | clipped | abs error n: P5 / P50 / P95 | abs change n: P5 / P50 / P95 |\n|---|---|---|---|---|\n")
        for r in p["per_joint"]:
            if r["usable"]:
                out.append(f"| {r['joint']} | {r['rows']} | {pct(r['clipped_share'])} | " + " / ".join(f"{q:.3f}" for q in r["abs_error_n_p5_p50_p95"]) +
                           " | " + " / ".join(f"{q:.3f}" for q in r["abs_change_n_p5_p50_p95"]) + " |\n")
    if res.get("secondary_a"):
        out.append("\n## Secondary A: calibration gains on every other recording (median over moving joints)\n\n| Recording | " +
                   " | ".join(f"core {c}" for c in cores) + " |\n|---|" + "---|" * len(cores) + "\n")
        for tag, v in res["secondary_a"].items():
            out.append(f"| {tag} | " + " | ".join(pct(v["median"]["exit_rate"][c]) for c in cores) + " |\n")
    if res.get("secondary_b"):
        out.append("\n## Secondary B: gains from test 1 of each condition, tests 2 and 3 (median over moving joints)\n\n| Condition | " +
                   " | ".join(f"core {c}" for c in cores) + " |\n|---|" + "---|" * len(cores) + "\n")
        for cond, v in res["secondary_b"].items():
            out.append(f"| {cond} | " + " | ".join(pct(v["median"]["exit_rate"][c]) for c in cores) + " |\n")
    out.append("\n## Recordings\n\n| Recording | rows | header lines | dropped rows | position unit | static joints |\n|---|---|---|---|---|---|\n")
    for tag, r in res["recordings"].items():
        out.append(f"| {tag} | {r['rows']} | {r['header_lines']} | {r['dropped_rows']} | {r['position_unit']} | {', '.join(r['static_joints']) or 'none'} |\n")
    return "".join(out)


def save(res, out_dir):
    with open(os.path.join(out_dir, "phase1.json"), "w") as fh:
        json.dump(plain(res), fh, indent=1)
    with open(os.path.join(out_dir, "phase1_summary.md"), "w") as fh:
        fh.write(summary_md(plain(res)))


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, help="new results directory (must not exist)")
    ap.add_argument("--data-dir", default=DATA)
    ap.add_argument("--quick", action="store_true", help="smoke run on three recordings; not a result")
    args = ap.parse_args()

    n_check = QUICK["CHECK_ROWS"] if args.quick else CHECK_ROWS
    tags = [CALIBRATION, *PRIMARY] if args.quick else [CALIBRATION, *PRIMARY, *OTHERS]
    sc.new_output_dir(args.out)
    res = {"experiment": "UR5 phase 1", "quick": bool(args.quick), "started": time.strftime("%Y-%m-%d %H:%M:%S %z"),
           "machine": sc.machine("not pinned"), "versions": sc.versions(["pyfuzzylite", "numpy"]),
           "parameters": {"SEED": SEED, "CHECK_ROWS": n_check, "STATIC_SPAN_DEG": STATIC_SPAN_DEG, "PCT_MAIN": PCT_MAIN,
                          "PCT_ALT": list(PCT_ALT), "CALIBRATION": CALIBRATION, "PRIMARY": list(PRIMARY),
                          "NODES": jc.NODES, "RESOLUTION": jc.RESOLUTION, "RESOLUTION_OFF_GRID": jc.RESOLUTION_OFF_GRID,
                          "DESIGNS": [list(d) for d in jc.DESIGNS]}}

    expected = expected_hashes(args.data_dir)
    recs = {}
    res["recordings"] = {}
    for tag in tags:
        path = file_of(tag, args.data_dir)
        name = os.path.basename(path)
        if expected.get(name) != sha256(path):
            raise SystemExit(f"{name}: SHA-256 does not match SHA256SUMS; stopping before reading it")
        a, info = read_recording(path)
        s = signals(a)
        recs[tag] = s
        res["recordings"][tag] = {**info, "dropped_rows": s["dropped_rows"], "rows_used": s["rows"],
                                  "position_unit": s["unit"], "target_span": s["target_span"],
                                  "static_joints": [JOINTS[j] for j in range(6) if s["target_span"][j] < s["static_span"]]}
        log(f"{tag}: {s['rows']} rows, delimiter {info['delimiter']!r}, {info['header_lines']} header line(s), "
            f"{s['dropped_rows']} dropped, positions in {s['unit']}")
    units = {r["position_unit"] for r in res["recordings"].values()}
    if len(units) != 1:
        save(res, args.out)
        raise SystemExit(f"the recordings disagree on the position unit: {sorted(units)}; stopping")

    cal = recs[CALIBRATION]
    g_main = gains(cal, PCT_MAIN)
    g_alt = {p: gains(cal, p) for p in PCT_ALT}
    res["gains"] = {"P99": g_main, **{f"P{p:g}": g for p, g in g_alt.items()}}
    save(res, args.out)

    res["checks"] = run_checks(recs, [t for t in tags if t != CALIBRATION], g_main, n_check)
    save(res, args.out)
    if not res["checks"]["passed"]:
        res["finished"] = time.strftime("%Y-%m-%d %H:%M:%S %z")
        save(res, args.out)
        raise SystemExit("a required check failed; Phase 1 stops before any exit rate is computed")
    log("required checks passed")

    prim = [recs[t] for t in PRIMARY]
    rows = exit_rates(prim, g_main)
    res["primary"] = {"per_joint": rows, "median": medians(rows),
                      "per_recording": {t: exit_rates([recs[t]], g_main) for t in PRIMARY}}
    res["sensitivity"] = {}
    for p, g in g_alt.items():
        r = exit_rates(prim, g)
        res["sensitivity"][f"{p:g}"] = {"per_joint": r, "median": medians(r)}
    if not args.quick:
        res["secondary_a"] = {}
        for t in OTHERS:
            r = exit_rates([recs[t]], g_main)
            res["secondary_a"][t] = {"per_joint": r, "median": medians(r)}
        res["secondary_b"] = {}
        for cond in CONDITIONS:
            g = gains(recs[f"{cond}_1"], PCT_MAIN)
            r = exit_rates([recs[f"{cond}_2"], recs[f"{cond}_3"]], g)
            res["secondary_b"][cond] = {"gains": g, "per_joint": r, "median": medians(r)}
    res["finished"] = time.strftime("%Y-%m-%d %H:%M:%S %z")
    save(res, args.out)
    log(f"finished; read {os.path.join(args.out, 'phase1_summary.md')}")


if __name__ == "__main__":
    main()
