"""E3: does the shared-axis certificate fire with two or more different output terms?

A test construction, ours: the W3 governor (coarse layer) refined the way Cordon, Herrera and Zwir
(2002) build hierarchical rule bases.  Every modal point is kept, one term is added between
neighbours, one coarse rule is replaced by the fine rules of its subspace, and the other 24 coarse
rules stay.  A coarse output term and the fine term with the same centre are then two different
sets on one axis.  Inference is the paper's: minimum implication, maximum aggregation, centroid.

For all 25 single-rule expansions and four input core shares it counts, on uniform inputs and on
the decoder output of data set 2b, how often the certificate exits with one output term and how
often with two or more.  It checks that the exit is exact there, and times one cell.
PROTOCOL.md, section E3, fixes every choice.

    python e3_cocentred.py --out ../out/e3-<stamp>
    python e3_cocentred.py --out ../out/e3-quick --quick        smoke run, not a result
"""
from __future__ import annotations

import argparse
import collections
import gc
import json
import math
import os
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
SEED = sc.SEED
CORE_SHARES = (0.0, 0.25, 0.5, 0.75)
EXPANSIONS = tuple((i, j) for i in range(5) for j in range(5))
SUBJECTS = tuple(range(1, 10))
FLAT_SUBJECTS = (3,)
N_UNIFORM = 200_000
CHECK_PER_KIND = 200
TIMED_INPUTS = 300
REPEATS = 24
LO, HI = -100.0, 100.0
RESOLUTION = 200
REL_TOL = 1e-9
QUICK = {"N_UNIFORM": 5000, "CHECK_PER_KIND": 10, "TIMED_INPUTS": 30, "REPEATS": 3, "SUBJECTS": (1, 4),
         "EXPANSIONS": ((2, 2), (1, 3), (0, 0))}

NAMES = tuple(lean_engine.LABELS) + tuple(f"F{k}" for k in range(9))     # 5 coarse terms, then 9 fine terms
KINDS = ("no_exit", "one_term", "two_or_more_terms")


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


# ---------------------------------------------------------------- the two layers

def fine_partition(core_share):
    """Nine input terms on [-1, 1] that keep the five coarse modal points and halve the spacing."""
    w = 0.125 * core_share
    terms = []
    for k in range(9):
        m = -1.0 + 0.25 * k
        a, b, c, d = m - 0.25 + w, m - w, m + w, m + 0.25 - w
        if k == 0:
            a = b = -2.0
        if k == 8:
            c = d = 2.0
        terms.append(symexit.Trap(a, b, c, d))
    return terms


def input_terms(core_share):
    return list(lean_engine.input_partition(core_share)) + fine_partition(core_share)


def output_terms():
    fine = [symexit.Trap(m - 25.0, m, m, m + 25.0) for m in (-100.0 + 25.0 * k for k in range(9))]
    return list(lean_engine.output_terms("edge")) + fine


def rule_base(expand):
    """Rules (input-1 term, input-2 term, output term) over the 14 names; expand is (i, j) or None."""
    rules = [(i, j, min(4, max(0, i + j - 2))) for i in range(5) for j in range(5) if (i, j) != expand]
    if expand is not None:
        i, j = expand
        for fi in range(max(0, 2 * i - 1), min(8, 2 * i + 1) + 1):
            for fj in range(max(0, 2 * j - 1), min(8, 2 * j + 1) + 1):
                rules.append((5 + fi, 5 + fj, 5 + min(8, max(0, fi + fj - 4))))
    return rules


def fll_hier(core_share, rules):
    """The rule base as FuzzyLite text, in the format of lean_engine.fll_text."""
    def terms(ts):
        return "\n".join(f"  term: {n} Trapezoid {t.a:.6f} {t.b:.6f} {t.c:.6f} {t.d:.6f}" for n, t in zip(NAMES, ts))

    ins = input_terms(core_share)
    lines = "\n".join(f"  rule: if confidence is {NAMES[a]} and rate is {NAMES[b]} then speed is {NAMES[k]}" for a, b, k in rules)
    return f"""Engine: hierarchical_governor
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
  range: {LO:.3f} {HI:.3f}
  lock-range: false
  aggregation: Maximum
  defuzzifier: Centroid {RESOLUTION}
  default: nan
  lock-previous: false
{terms(output_terms())}
RuleBlock: rules
  enabled: true
  conjunction: Minimum
  disjunction: Maximum
  implication: Minimum
  activation: General
{lines}
"""


# ---------------------------------------------------------------- vectorised inference and certificate

def trap_mu(t, y):
    """symexit.membership for an array of points (activation 1)."""
    out = np.ones_like(y)
    if t.b > t.a:
        out = np.where(y < t.b, (y - t.a) / (t.b - t.a), out)
    if t.d > t.c:
        out = np.where(y > t.c, (t.d - y) / (t.d - t.c), out)
    return np.where((y <= t.a) | (y >= t.d), 0.0, out)


def memberships(terms, x):
    return np.stack([trap_mu(t, x) for t in terms], axis=1)


def heights(rules, mu1, mu2):
    """Firing height of each of the 14 output terms: maximum over its rules of the minimum of the two inputs."""
    alpha = np.zeros((mu1.shape[0], len(NAMES)))
    for a, b, k in rules:
        np.maximum(alpha[:, k], np.minimum(mu1[:, a], mu2[:, b]), out=alpha[:, k])
    return alpha


def classify(alpha, axes, tol):
    """Per input: 0 no exit, 1 exit with one active output term, 2 exit with two or more different terms."""
    active = alpha > 0.0
    certified = np.array([ax is not None for ax in axes])
    ax = np.array([0.0 if a is None else a for a in axes])
    blocked = active[:, ~certified].any(axis=1)
    lowest = np.where(active, ax[None, :], np.inf).min(axis=1)
    highest = np.where(active, ax[None, :], -np.inf).max(axis=1)
    eligible = active.any(axis=1) & ~blocked & (highest - lowest <= tol)
    return np.where(eligible, np.where(active.sum(axis=1) >= 2, 2, 1), 0), active


def shares(kind, mask=None):
    k = kind if mask is None else kind[mask]
    n = int(k.size)
    return {"inputs": n, **{name: (float((k == v).mean()) if n else None) for v, name in enumerate(KINDS)}}


def term_sets(active, kind, top=5):
    """Which sets of output terms the multi-term exits involve."""
    rows = active[kind == 2]
    if not rows.size:
        return []
    codes = (rows * (1 << np.arange(rows.shape[1]))).sum(axis=1)
    values, counts = np.unique(codes, return_counts=True)
    order = np.argsort(-counts)[:top]
    return [{"terms": "+".join(NAMES[b] for b in range(len(NAMES)) if int(values[o]) >> b & 1), "inputs": int(counts[o])} for o in order]


# ---------------------------------------------------------------- inputs

def w3_eval_signal(data_dir, subject):
    """Confidence and rate for every evaluation tick of one subject, as w3_bci.run_subject builds them."""
    fs, tick = w3_bci.FS, w3_bci.TICK
    sessions = {}
    for tag in ("01T", "02T", "03T", "04E", "05E"):
        path = os.path.join(data_dir, f"B{subject:02d}{tag}.gdf")
        if os.path.exists(path):
            data, cues, starts, rejected = w3_bci.read_session(path)
            sessions[tag] = {"feats": w3_bci.band_power_features(data), "cues": cues, "starts": starts, "rejected": rejected}
    train = [t for t in ("01T", "02T", "03T") if t in sessions]
    evals = [t for t in ("04E", "05E") if t in sessions]
    if len(train) < 2 or not evals:
        return None
    sets = [w3_bci.training_set(sessions[t]["feats"], sessions[t]["cues"], sessions[t]["starts"], sessions[t]["rejected"]) for t in train]
    model = w3_bci.make_model(SEED).fit(np.concatenate([s[0] for s in sets]), np.concatenate([s[1] for s in sets]))
    cs, rs = [], []
    for t in evals:
        s = sessions[t]
        c, rate = w3_bci.control_signal(model, s["feats"])
        k0 = max(0, (min(s["starts"]) - 3 * fs) // tick)
        k1 = min(len(c), (max(s["starts"]) + 9 * fs) // tick)
        cs.append(c[k0:k1])
        rs.append(rate[k0:k1])
    return np.concatenate(cs), np.concatenate(rs)


# ---------------------------------------------------------------- exactness on single inputs

def make_engine(core, rules):
    engine = fl.FllImporter().from_string(fll_hier(core, rules))
    ov = engine.output_variables[0]
    axes = {t.name: flcommon.axis_of(t, ov.minimum, ov.maximum) for t in ov.terms}
    defs = {"sampled": fl.Centroid(RESOLUTION),
            "exit": flcommon.EarlyExitCentroid(RESOLUTION, axes, flcommon.REL_TOL * (HI - LO))}
    return engine, ov, defs


def exactness(core, rules, x, alpha, kind, per_kind, rng):
    """On a sample of inputs of each kind: the certificate in three implementations, and the gaps."""
    outs = output_terms()
    tol = REL_TOL * (HI - LO)
    engine, ov, defs = make_engine(core, rules)
    in1, in2 = engine.input_variables
    res = {"checked": {}, "certificate_disagreements_reference": 0, "certificate_disagreements_pyfuzzylite": 0,
           "max_gap_axis_vs_exact_centroid": 0.0, "max_gap_axis_vs_sampled_engine": 0.0, "max_gap_exit_vs_sampled_engine": 0.0,
           "max_gap_sampled_engine_vs_exact_no_exit": 0.0, "finite_mismatch": 0}
    for k, name in enumerate(KINDS):
        candidates = np.flatnonzero(kind == k)
        picked = rng.choice(candidates, size=min(per_kind, len(candidates)), replace=False) if len(candidates) else []
        res["checked"][name] = int(len(picked))
        for n in picked:
            active = [(outs[t], float(alpha[n, t])) for t in range(len(NAMES)) if alpha[n, t] > 0.0]
            axis = symexit.shared_axis(active, LO, HI, tol)
            res["certificate_disagreements_reference"] += int((axis is not None) != (k > 0))
            exact = symexit.centroid_exact(active, LO, HI, "min", "max")
            in1.value, in2.value = float(x[n, 0]), float(x[n, 1])
            ov.defuzzifier = defs["sampled"]
            engine.process()
            y = float(ov.value)
            before = defs["exit"].exits
            ov.defuzzifier = defs["exit"]
            engine.process()
            y_exit = float(ov.value)
            res["certificate_disagreements_pyfuzzylite"] += int((defs["exit"].exits > before) != (k > 0))
            if not (math.isfinite(y) and math.isfinite(y_exit) and exact is not None):
                res["finite_mismatch"] += 1
                continue
            res["max_gap_exit_vs_sampled_engine"] = max(res["max_gap_exit_vs_sampled_engine"], abs(y_exit - y))
            if k > 0 and axis is not None:
                res["max_gap_axis_vs_exact_centroid"] = max(res["max_gap_axis_vs_exact_centroid"], abs(axis - exact))
                res["max_gap_axis_vs_sampled_engine"] = max(res["max_gap_axis_vs_sampled_engine"], abs(axis - y))
            elif k == 0:
                res["max_gap_sampled_engine_vs_exact_no_exit"] = max(res["max_gap_sampled_engine_vs_exact_no_exit"], abs(y - exact))
    res["passed"] = bool(res["certificate_disagreements_reference"] == 0 and res["certificate_disagreements_pyfuzzylite"] == 0
                         and res["finite_mismatch"] == 0 and res["max_gap_axis_vs_exact_centroid"] <= tol
                         and res["max_gap_axis_vs_sampled_engine"] <= tol and res["max_gap_exit_vs_sampled_engine"] <= tol)
    return res


# ---------------------------------------------------------------- the timed cell

def time_fl(engine, ov, defuzz, rows):
    ov.defuzzifier = defuzz
    in1, in2 = engine.input_variables
    gc.collect()
    w0, c0 = time.perf_counter(), time.process_time()
    for x1, x2 in rows:
        in1.value = x1
        in2.value = x2
        engine.process()
    return time.perf_counter() - w0, time.process_time() - c0


def timed_cell(core, expand, x, kind, cfg):
    rules = rule_base(expand)
    engine, ov, defs = make_engine(core, rules)
    in1, in2 = engine.input_variables
    sets = {}
    for k, name in enumerate(KINDS):
        idx = np.flatnonzero(kind == k)[:cfg["TIMED_INPUTS"]]        # the uniform sample is already in random order
        if len(idx):
            sets[name] = [(float(a), float(b)) for a, b in x[idx]]
    result = {"core_share": core, "expand": list(expand), "inputs": {n: len(r) for n, r in sets.items()}, "sets": {}}
    worst = 0.0
    for name, rows in sets.items():
        for x1, x2 in rows:
            in1.value, in2.value = x1, x2
            ov.defuzzifier = defs["sampled"]
            engine.process()
            y = float(ov.value)
            ov.defuzzifier = defs["exit"]
            engine.process()
            worst = max(worst, abs(float(ov.value) - y))
    result["max_gap_exit_vs_sampled"] = worst
    result["equivalent"] = bool(worst <= REL_TOL * (HI - LO))

    names = list(sets)
    times = {n: {v: {"wall": [], "cpu": []} for v in ("sampled", "exit")} for n in names}
    machine = []
    for r in range(cfg["REPEATS"]):
        k = r % len(names)
        order = names[k:] + names[:k]
        variants = ("sampled", "exit") if (r // len(names)) % 2 == 0 else ("exit", "sampled")
        snap = sc.snapshot()
        for name in order:
            for v in variants:
                w, c = time_fl(engine, ov, defs[v], sets[name])
                times[name][v]["wall"].append(w / len(sets[name]))
                times[name][v]["cpu"].append(c / len(sets[name]))
        machine.append(sc.interval(snap, sc.snapshot()))
    for name in names:
        t = times[name]
        result["sets"][name] = {
            "times": t,
            "us": {v: [1e6 * q for q in sc.five(t[v]["wall"])] for v in t},
            "speedup": sc.boot(sc.ratio_of_medians, [t["sampled"]["wall"], t["exit"]["wall"]]),
            "blocks_off_cpu": sum(1 for v in t for w, c in zip(t[v]["wall"], t[v]["cpu"]) if c < 0.98 * w)}
    result["machine_by_repeat"] = machine
    return result


def cost_model(cell, p):
    """Predicted speed-up over the sampled engine on uniform inputs, from the conditional costs of the timed cell."""
    med = {n: {v: statistics.median(s["times"][v]["wall"]) for v in ("sampled", "exit")} for n, s in cell["sets"].items()}
    if "no_exit" not in med:
        return None
    overhead = med["no_exit"]["exit"] / med["no_exit"]["sampled"]         # cost of a failed check, as a factor

    def mix(cost):
        return sum(p[n] * cost(n) for n in KINDS if p[n])

    if any(p[n] and n not in med for n in KINDS):
        return None
    plain = mix(lambda n: med[n]["sampled"])
    general = mix(lambda n: med[n]["exit"])
    single_only = mix(lambda n: med[n]["sampled"] * overhead if n == "two_or_more_terms" else med[n]["exit"])
    return {"failed_check_factor": overhead, "shared_axis_certificate": plain / general, "single_term_rule_only": plain / single_only}


# ---------------------------------------------------------------- summary

def spread(rows, pick):
    vals = [pick(r) for r in rows]
    vals = [v for v in vals if v is not None]
    if not vals:
        return "n/a"
    return f"{100 * statistics.median(vals):.3f}% [{100 * min(vals):.3f}, {100 * max(vals):.3f}]"


def summarize(result):
    out = ["# E3: exits with two or more different output terms" + (" (QUICK smoke run, not a result)" if result["quick"] else ""), ""]
    m = result["machine"]
    out.append(f"Machine: {m['host']}, {', '.join(m['cpu_model']) or 'unknown CPU'}, {m['dmi_vendor']} {m['dmi_product']}, Python {m['python']}. "
               f"Started {m['time']}. Libraries: {result['versions']}.")
    out.append(f"Parameters: {result['parameters']}.")
    out.append("")
    out.append("A test construction, not a published controller: the W3 governor with one coarse rule replaced by the fine rules "
               "of its subspace, for each of the 25 rules. Core share 0 is the published method's own setting; the other core "
               "shares are our extension. Rules fire above an activation of zero.")
    out.append("")
    base = result.get("baseline", [])
    rows = result.get("rows", [])
    for key, title in (("uniform", f"Uniform inputs ({result['parameters']['N_UNIFORM']:,} per rule base)"),
                       ("decoder_all", "Decoder output of data set 2b, all evaluation ticks of the subjects run"),
                       ("decoder_varying", f"Decoder output, without subject(s) {list(FLAT_SUBJECTS)}")):
        if not any(r.get(key) for r in rows):
            continue
        out.append(f"## {title}")
        out.append("")
        out.append("Share of inputs, median over the expansions with the lowest and highest expansion in brackets.")
        out.append("")
        out.append("| Input core share | W3 governor, no expansion: exits | Exit with one output term | Exit with two or more different terms | "
                   "Expansions with a multi-term exit | Largest multi-term share and its expansion |")
        out.append("| --- | --- | --- | --- | --- | --- |")
        for core in CORE_SHARES:
            sel = [r for r in rows if r["core_share"] == core and r.get(key)]
            if not sel:
                continue
            b = next((x for x in base if x["core_share"] == core), None)
            bcell = "n/a" if not b or not b.get(key) else f"{100 * (b[key]['one_term'] + b[key]['two_or_more_terms']):.3f}%"
            best = max(sel, key=lambda r: r[key]["two_or_more_terms"])
            out.append(f"| {core:.2f} | {bcell} | {spread(sel, lambda r: r[key]['one_term'])} | {spread(sel, lambda r: r[key]['two_or_more_terms'])} | "
                       f"{sum(1 for r in sel if r[key]['two_or_more_terms'] > 0)} of {len(sel)} | "
                       f"{100 * best[key]['two_or_more_terms']:.3f}% at rule {tuple(best['expand'])} |")
        out.append("")
    if rows:
        out.append("## Which terms fire together in the multi-term exits (uniform inputs)")
        out.append("")
        for core in CORE_SHARES:
            total = collections.Counter()
            for r in rows:
                if r["core_share"] == core:
                    for s in r.get("multi_term_sets", []):
                        total[s["terms"]] += s["inputs"]
            out.append(f"- Core share {core:.2f}: " + (", ".join(f"{t} ({n:,})" for t, n in total.most_common(6)) or "none") + ".")
        out.append("")
        out.append("## Checks")
        out.append("")
        chk = [r["exactness"] for r in rows if "exactness" in r]
        if chk:
            n = sum(sum(c["checked"].values()) for c in chk)
            out.append(f"- {n:,} inputs checked one by one in {len(chk)} rule bases; rule bases that pass every required check: "
                       f"{sum(1 for c in chk if c['passed'])} of {len(chk)}.")
            out.append(f"- Certificate disagreements: {sum(c['certificate_disagreements_reference'] for c in chk)} against `symexit.shared_axis`, "
                       f"{sum(c['certificate_disagreements_pyfuzzylite'] for c in chk)} against the early exit inside pyfuzzylite.")
            out.append(f"- Largest gap of the axis to the exact continuous centroid: {max(c['max_gap_axis_vs_exact_centroid'] for c in chk) / (HI - LO):.1e} of the range; "
                       f"to pyfuzzylite's sampled output: {max(c['max_gap_axis_vs_sampled_engine'] for c in chk) / (HI - LO):.1e}; "
                       f"early exit against sampled inside pyfuzzylite: {max(c['max_gap_exit_vs_sampled_engine'] for c in chk) / (HI - LO):.1e}.")
            out.append(f"- Where there is no exit, pyfuzzylite's sampled output is within {max(c['max_gap_sampled_engine_vs_exact_no_exit'] for c in chk) / (HI - LO):.1e} "
                       f"of the range of the exact continuous centroid (its own discretisation error).")
        out.append(f"- The vectorised certificate against `lean_engine.eligible_mask` on the governor without expansion: "
                   f"{sum(b.get('disagreements_with_eligible_mask', 0) for b in base)} disagreements; multi-term exits there: "
                   f"{sum((b['uniform']['two_or_more_terms'] or 0) > 0 for b in base)} core shares (expected 0).")
        out.append("")
    out.append("## Timed cell")
    out.append("")
    cell = result.get("timed_cell")
    if not cell:
        out.append(result.get("timed_cell_note", "not run"))
    else:
        out.append(f"Rule {tuple(cell['expand'])} expanded, core share {cell['core_share']:.2f}, pyfuzzylite, {result['parameters']['REPEATS']} repeats. "
                   f"Early exit against sampled on the timed inputs: largest gap {cell['max_gap_exit_vs_sampled'] / (HI - LO):.1e} of the range "
                   f"(required check passed: {cell['equivalent']}).")
        out.append("")
        if cell["equivalent"]:
            out.append("| Inputs | Number | Sampled (us): median [quartiles] | Early exit (us): median [quartiles] | Speed-up [95% interval] | Blocks preempted inside the guest |")
            out.append("| --- | --- | --- | --- | --- | --- |")
            for name, s in cell["sets"].items():
                a, b = s["us"]["sampled"], s["us"]["exit"]
                out.append(f"| {name} | {cell['inputs'][name]} | {a[2]:.1f} [{a[1]:.1f}, {a[3]:.1f}] | {b[2]:.1f} [{b[1]:.1f}, {b[3]:.1f}] | "
                           f"{sc.fmt(s['speedup'])} | {s['blocks_off_cpu']} |")
        else:
            out.append("The timed cell failed its required output check, so its times are left out of this summary.")
        out.append("")
        cm = cell.get("cost_model") if cell["equivalent"] else None
        if cm:
            out.append(f"Conditional cost model on uniform inputs for this rule base: the shared-axis certificate gives {cm['shared_axis_certificate']:.4f}x "
                       f"over the sampled engine, and a rule that exits only with one output term gives {cm['single_term_rule_only']:.4f}x. "
                       f"A failed check costs a factor of {cm['failed_check_factor']:.4f}.")
        own = [x["own_cpu_share_of_wall"] for x in cell["machine_by_repeat"] if x["own_cpu_share_of_wall"] is not None]
        pinned = result["machine"]["pinned_to"]
        core = f"cpu{pinned[0]}" if isinstance(pinned, list) and pinned else "cpu"
        steal = [x["cpus"][core]["steal"] for x in cell["machine_by_repeat"] if core in x["cpus"]]
        if own and steal:
            out.append(f"Machine during the repeats: the guest gave the process a CPU for {100 * statistics.median(own):.1f}% of the wall time "
                       f"(lowest repeat {100 * min(own):.1f}%). Steal on {core}: median {100 * statistics.median(steal):.2f}%, highest "
                       f"{100 * max(steal):.2f}%, above 2% in {sum(1 for v in steal if v > 0.02)} of {len(steal)} repeats. Time stolen by the host "
                       f"counts as CPU time of the process, so the preempted-block column cannot show it. Quiet check: {result.get('quiet_wait')}.")
    out.append("")
    return "\n".join(out)


def save(result, out_dir):
    with open(os.path.join(out_dir, "e3.json"), "w") as fh:
        json.dump(result, fh, indent=1)
    with open(os.path.join(out_dir, "e3_summary.md"), "w") as fh:
        fh.write(summarize(result))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, help="new results directory (must not exist)")
    ap.add_argument("--data-dir", default=os.path.join(ROOT, "inputs", "bci-competition-iv-2b", "dataset"))
    ap.add_argument("--lock", default=os.path.join(ROOT, "timed.lock"))
    ap.add_argument("--core", type=int, default=1, help="CPU to pin to (-1: do not pin)")
    ap.add_argument("--quick", action="store_true", help="smoke run with small sizes; its numbers are not results")
    args = ap.parse_args()

    cfg = {"N_UNIFORM": N_UNIFORM, "CHECK_PER_KIND": CHECK_PER_KIND, "TIMED_INPUTS": TIMED_INPUTS, "REPEATS": REPEATS,
           "SUBJECTS": SUBJECTS, "EXPANSIONS": EXPANSIONS}
    if args.quick:
        cfg.update(QUICK)
    lock = sc.take_lock(args.lock)
    sc.new_output_dir(args.out)
    pinned = sc.pin(args.core)
    fl.lib.abs_tolerance = 0.0                   # a rule fires above an activation of zero, as the paper defines it
    tol = REL_TOL * (HI - LO)

    result = {"experiment": "E3", "quick": bool(args.quick), "machine": sc.machine(pinned),
              "versions": sc.versions(["pyfuzzylite", "numpy", "scipy", "scikit-learn", "mne"]),
              "parameters": {"SEED": SEED, "CORE_SHARES": list(CORE_SHARES), "N_UNIFORM": cfg["N_UNIFORM"],
                             "CHECK_PER_KIND": cfg["CHECK_PER_KIND"], "TIMED_INPUTS": cfg["TIMED_INPUTS"], "REPEATS": cfg["REPEATS"],
                             "SUBJECTS": list(cfg["SUBJECTS"]), "EXPANSIONS": [list(e) for e in cfg["EXPANSIONS"]],
                             "RESOLUTION": RESOLUTION, "REL_TOL": REL_TOL, "firing_threshold": 0.0},
              "baseline": [], "rows": []}
    log(f"E3 {'QUICK ' if args.quick else ''}on {result['machine']['host']}, pinned to {pinned}")

    rng = np.random.default_rng(SEED)
    xu = rng.uniform(-1.0, 1.0, size=(cfg["N_UNIFORM"], 2))
    decoder, varying = None, None
    if os.path.exists(os.path.join(args.data_dir, "B0101T.gdf")):
        parts, who = [], []
        for subject in cfg["SUBJECTS"]:
            sig = w3_eval_signal(args.data_dir, subject)
            if sig is None:
                log(f"subject {subject}: recordings missing, skipped")
                continue
            parts.append(np.column_stack(sig))
            who.append(np.full(len(sig[0]), subject))
            log(f"subject {subject}: {len(sig[0])} evaluation ticks")
        if parts:
            decoder = np.concatenate(parts)
            varying = ~np.isin(np.concatenate(who), FLAT_SUBJECTS)
            result["decoder_ticks"] = int(len(decoder))
    else:
        log(f"no recordings in {args.data_dir}: decoder inputs are skipped")

    outs = output_terms()
    axes = [t.axis(LO, HI, tol) for t in outs]
    result["output_axes"] = {n: a for n, a in zip(NAMES, axes)}
    check_rng = np.random.default_rng(SEED + 1)
    best = None                                   # (share, core, expand) of the largest multi-term share under uniform inputs
    for core in CORE_SHARES:
        ins = input_terms(core)
        mu_u = (memberships(ins, xu[:, 0]), memberships(ins, xu[:, 1]))
        mu_d = (memberships(ins, decoder[:, 0]), memberships(ins, decoder[:, 1])) if decoder is not None else None

        kind0, _ = classify(heights(rule_base(None), *mu_u), axes, tol)
        row0 = {"core_share": core, "uniform": shares(kind0),
                "disagreements_with_eligible_mask": int(((kind0 > 0) != lean_engine.eligible_mask(xu[:, 0], xu[:, 1], core, "edge")).sum())}
        if mu_d is not None:
            kd0, _ = classify(heights(rule_base(None), *mu_d), axes, tol)
            row0["decoder_all"], row0["decoder_varying"] = shares(kd0), shares(kd0, varying)
            row0["disagreements_with_eligible_mask"] += int(((kd0 > 0) != lean_engine.eligible_mask(decoder[:, 0], decoder[:, 1], core, "edge")).sum())
        result["baseline"].append(row0)

        for expand in cfg["EXPANSIONS"]:
            rules = rule_base(expand)
            alpha = heights(rules, *mu_u)
            kind, active = classify(alpha, axes, tol)
            row = {"core_share": core, "expand": list(expand), "rules": len(rules), "uniform": shares(kind),
                   "multi_term_sets": term_sets(active, kind),
                   "exactness": exactness(core, rules, xu, alpha, kind, cfg["CHECK_PER_KIND"], check_rng)}
            if mu_d is not None:
                kd, _ = classify(heights(rules, *mu_d), axes, tol)
                row["decoder_all"], row["decoder_varying"] = shares(kd), shares(kd, varying)
            result["rows"].append(row)
            share = row["uniform"]["two_or_more_terms"]
            if share > 0 and (best is None or share > best[0]):   # ties keep the earlier one: lowest core share, then lowest rule
                best = (share, core, expand)
        done = [r for r in result["rows"] if r["core_share"] == core]
        log(f"core share {core:.2f}: {len(done)} rule bases; multi-term exit share up to "
            f"{100 * max(r['uniform']['two_or_more_terms'] for r in done):.3f}% of uniform inputs; "
            f"checks passed in {sum(1 for r in done if r['exactness']['passed'])} of {len(done)}")
        save(result, args.out)

    if best is None:
        result["timed_cell_note"] = "No rule base has a multi-term exit under uniform inputs, so nothing was timed."
    else:
        _, core, expand = best
        ins = input_terms(core)
        kind, _ = classify(heights(rule_base(expand), memberships(ins, xu[:, 0]), memberships(ins, xu[:, 1])), axes, tol)
        log(f"timed cell: rule {expand}, core share {core:.2f}; waiting for a quiet machine")
        result["quiet_wait"] = sc.wait_quiet()
        cell = timed_cell(core, expand, xu, kind, cfg)
        cell["cost_model"] = cost_model(cell, shares(kind))
        result["timed_cell"] = cell
    result["finished"] = time.strftime("%Y-%m-%d %H:%M:%S %z")
    save(result, args.out)
    lock.close()
    log(f"finished; read {os.path.join(args.out, 'e3_summary.md')}")


if __name__ == "__main__":
    main()
