"""Collect every result file of a run into one SUMMARY.md (and summary.json) that the paper can quote.

Usage: python summarize.py <results-dir>
Speed-ups come with a 95% bootstrap interval when the per-repeat times were saved (ratio of medians,
repeats resampled in pairs).  Sections whose result file is missing are reported as "not run".
"""
from __future__ import annotations

import json
import os
import random
import statistics
import sys


def load(d, name):
    p = os.path.join(d, name)
    if not os.path.exists(p):
        return None
    with open(p) as fh:
        return json.load(fh)


def boot_ratio(a, b, seed=20261118, n=2000):
    """Median ratio a/b with a 95% bootstrap interval; a and b are per-repeat times taken in pairs."""
    if not a or not b or len(a) != len(b):
        return None
    point = statistics.median(a) / statistics.median(b)
    if len(a) < 5:
        return point, None, None
    rng = random.Random(seed)
    k = len(a)
    ratios = []
    for _ in range(n):
        idx = [rng.randrange(k) for _ in range(k)]
        ratios.append(statistics.median([a[i] for i in idx]) / statistics.median([b[i] for i in idx]))
    ratios.sort()
    return point, ratios[int(0.025 * n)], ratios[int(0.975 * n) - 1]


def fmt_ratio(r):
    if r is None:
        return "n/a"
    point, lo, hi = r
    return f"{point:.2f}x" if lo is None else f"{point:.2f}x [{lo:.2f}, {hi:.2f}]"


def pct(x, digits=1):
    return "n/a" if x is None else f"{100 * x:.{digits}f}%"


def main():
    d = sys.argv[1] if len(sys.argv) > 1 else "results"
    out, summary = [], {}
    out.append("# Symmetry early exit: run summary\n")
    env = load(d, "env.json")
    if env:
        out.append("Machine: " + ", ".join(f"{k} = {v}" for k, v in env.items() if k in ("host", "platform", "cpu", "python", "cc", "pinned_core", "started")) + "\n")
        summary["env"] = env

    # ------------------------------------------------------------------ W1
    cs = load(d, "corpus_scan.json")
    csx = load(d, "corpus_scan_exact.json")
    exact1 = {(r["file"], r["output"]): r for r in (csx or {}).get("rows", [])}
    out.append("## W1. Published controllers, uniform inputs\n")
    if cs:
        out.append("| Controller | Output | Certified output terms | Eligible inputs | Eligible inputs, exact firing | Largest gap to the engine (share of range) | Defuzzification share of an inference |")
        out.append("| --- | --- | --- | --- | --- | --- | --- |")
        for r in cs["rows"]:
            x = exact1.get((r["file"], r["output"]))
            out.append(f"| {r['file']} | {r['output']} | {r['certified_output_terms']}/{r['output_term_count']} | {pct(r['eligible_share'])} | "
                       f"{pct(x['eligible_share']) if x else 'not run'} | "
                       f"{r['max_dev_vs_engine']:.1e} | {pct(min(1.0, r['defuzz_share_of_process']), 0)} |")
        out.append(f"\n{cs['args']['samples']} uniform inputs per controller. Eligible inputs: read from the rules the engine fired "
                   f"(pyfuzzylite fires a rule above an activation of {cs.get('firing_threshold', 1e-05):g}). "
                   + (f"Exact firing: the same inputs with the threshold set to {csx.get('firing_threshold', 0):g}.\n" if csx else "Exact firing: not run.\n"))
        summary["w1"] = [{k: r[k] for k in ("file", "output", "eligible_share", "max_dev_vs_engine")} for r in cs["rows"]]
        summary["w1_exact_firing"] = [{k: r[k] for k in ("file", "output", "eligible_share")} for r in (csx or {}).get("rows", [])]
    else:
        out.append("not run\n")

    fs = load(d, "fuzzylite_speedup.json")
    out.append("## Early exit inside pyfuzzylite (uniform inputs)\n")
    if fs:
        out.append("| Controller | Resolution | Without (us) | With (us) | Speed-up [95% interval] | Exits | Largest gap (share of range) |")
        out.append("| --- | --- | --- | --- | --- | --- | --- |")
        for r in fs["rows"]:
            out.append(f"| {r['engine']} | {r['resolution']} | {r['plain_us']:.0f} | {r['early_exit_us']:.0f} | "
                       f"{fmt_ratio(boot_ratio(r.get('plain_us_repeats'), r.get('early_exit_us_repeats')) or (r['speedup'], None, None))} | "
                       f"{pct(r['exit_share_of_defuzz_calls'])} | {r['max_dev_fraction_of_range']:.1e} |")
        out.append("")
        summary["pyfuzzylite"] = fs["rows"]
    else:
        out.append("not run\n")

    sk = load(d, "skfuzzy_cycle.json")
    out.append("## scikit-fuzzy: share of compute() spent in defuzzification (shower)\n")
    if sk:
        out.append("| Universe points | compute() (us) | Defuzzification share | With exit (us) | Speed-up [95% interval] | Exits |")
        out.append("| --- | --- | --- | --- | --- | --- |")
        for r in sk["rows"]:
            out.append(f"| {r['universe_points']} | {r['compute_us']:.0f} | {pct(r['defuzz_share'])} | {r['compute_with_exit_us']:.0f} | "
                       f"{fmt_ratio(boot_ratio(r.get('compute_us_repeats'), r.get('compute_with_exit_us_repeats')) or (r['speedup'], None, None))} | "
                       f"{pct(r['exit_share_of_defuzz_calls'])} |")
        out.append("")
        summary["skfuzzy"] = sk["rows"]
    else:
        out.append("not run\n")

    cb = os.path.join(d, "cbench.txt")
    out.append("## C microbenchmark\n")
    if os.path.exists(cb):
        out.append("```\n" + open(cb).read().strip() + "\n```\n")
    else:
        out.append("not run\n")

    # ------------------------------------------------------------------ W2
    w2 = load(d, "w2_closed_loop.json")
    w2x = load(d, "w2_closed_loop_exact.json")
    exact = {(r["controller"], r["output"], r["sensor"]): r for r in (w2x or {}).get("rows", [])}
    out.append("## W2. Published controllers in closed loop\n")
    if w2:
        out.append("| Controller | Output | Sensor | Eligible ticks | Range over set-point intervals | Settled | Moving | Eligible ticks, exact firing | Time settled | Without (us) | With (us) | Speed-up [95% interval] |")
        out.append("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
        for r in w2["rows"]:
            span = r.get("eligible_share_by_interval") or []
            rng = f"{100 * min(span):.0f}-{100 * max(span):.0f}%" if span else "n/a"
            sp = boot_ratio(r.get("plain_us_repeats"), r.get("early_exit_us_repeats")) or ((r["speedup"], None, None) if "speedup" in r else None)
            x = exact.get((r["controller"], r["output"], r["sensor"]))
            xs = x.get("eligible_share_by_interval") or [] if x else []
            xcell = (f"{pct(x['eligible_share'])} ({100 * min(xs):.0f}-{100 * max(xs):.0f}%)" if xs else pct(x["eligible_share"])) if x else "not run"
            out.append(f"| {r['controller']} | {r['output']} | {r['sensor']} | {pct(r['eligible_share'])} | {rng} | {pct(r['eligible_share_settled'])} | "
                       f"{pct(r['eligible_share_unsettled'])} | {xcell} | {pct(r['settled_share'], 0)} | "
                       f"{r.get('plain_us', float('nan')):.0f} | {r.get('early_exit_us', float('nan')):.0f} | {fmt_ratio(sp)} |")
        out.append(f"\n{w2['args']['ticks']} control ticks of {w2['dt_s']} s per run. "
                   f"Eligible ticks: read from the rules the engine fired, with pyfuzzylite's firing threshold of {w2.get('firing_threshold', 1e-05):g}. "
                   + (f"Exact firing: the same loop with the threshold set to {w2x.get('firing_threshold', 0):g} ({w2x['args']['ticks']} ticks), overall share and range over set-point intervals.\n" if w2x else "Exact firing: not run.\n"))
        summary["w2"] = [{k: r.get(k) for k in ("controller", "output", "sensor", "eligible_share", "eligible_share_settled", "eligible_share_unsettled", "settled_share", "speedup")} for r in w2["rows"]]
        summary["w2_exact_firing"] = [{k: r.get(k) for k in ("controller", "output", "sensor", "eligible_share", "eligible_share_settled", "eligible_share_unsettled", "eligible_share_by_interval", "settled_share")} for r in (w2x or {}).get("rows", [])]
    else:
        out.append("not run\n")

    # ------------------------------------------------------------------ W3
    w3 = load(d, "w3_bci.json")
    out.append("## W3. BCI decoder output driving a fuzzy governor\n")
    if w3 and w3["subjects"]:
        subs = w3["subjects"]
        designs = [(x["core_share"], x["style"]) for x in subs[0]["designs"]]
        out.append("Eligible share of control ticks, by subject and design (input core share / output style):\n")
        out.append("| Subject | Held-out accuracy | " + " | ".join(f"{c:.2f} {s}" for c, s in designs) + " |")
        out.append("| --- | --- | " + " | ".join("---" for _ in designs) + " |")
        for s in subs:
            out.append(f"| {s['subject']} | {s['held_out_trial_accuracy']:.2f} | " + " | ".join(pct(x["eligible_share"]) for x in s["designs"]) + " |")
        med = [statistics.median(s["designs"][i]["eligible_share"] for s in subs) for i in range(len(designs))]
        out.append("| median, all subjects | " + f"{statistics.median(s['held_out_trial_accuracy'] for s in subs):.2f} | " + " | ".join(pct(m) for m in med) + " |")
        # A decoder whose output barely moves sits in one cell all session; the paper reports such subjects apart.
        def spread(s):
            q = s.get("confidence_quantiles") or [0.0, 1.0]
            return max(q) - min(q)
        flat = [s["subject"] for s in subs if spread(s) < 0.05]
        vary = [s for s in subs if spread(s) >= 0.05]
        if flat and vary:
            medv = [statistics.median(s["designs"][i]["eligible_share"] for s in vary) for i in range(len(designs))]
            lo = [min(s["designs"][i]["eligible_share"] for s in vary) for i in range(len(designs))]
            hi = [max(s["designs"][i]["eligible_share"] for s in vary) for i in range(len(designs))]
            out.append("| median, varying output | " + f"{statistics.median(s['held_out_trial_accuracy'] for s in vary):.2f} | " + " | ".join(pct(m) for m in medv) + " |")
            out.append("| range, varying output |  | " + " | ".join(f"{100 * a:.1f}-{100 * b:.1f}%" for a, b in zip(lo, hi)) + " |")
            out.append(f"\n\"Varying output\" leaves out subjects whose decoder confidence stays within 0.05 between its 5th and 95th percentile: {flat}. "
                       "The paper quotes the medians and ranges of the varying-output rows.")
            summary["w3_varying_output"] = {"excluded_subjects": flat, "median": medv, "min": lo, "max": hi, "designs": designs}
        bad = sum(x["disagreements_lean"] + x["disagreements_pyfuzzylite"] for s in subs for x in s.get("cross_check", []))
        checked = sum(x["ticks_checked"] for s in subs for x in s.get("cross_check", []))
        out.append(f"\nCertificate cross-check against two engines: {bad} disagreements in {checked} tick-design checks.\n")
        timed = [s for s in subs if s.get("timing")]
        if timed:
            out.append("One control tick, median over timed subjects (microseconds; tick saving = share of the whole tick removed by the early exit):\n")
            out.append("| Design | Eligible (timed ticks) | Decode | Lean engine | Lean share of tick | Lean tick saving | pyfuzzylite | pyfuzzylite share of tick | pyfuzzylite tick saving |")
            out.append("| --- | --- | --- | --- | --- | --- | --- | --- | --- |")
            for i, (c, st) in enumerate(designs):
                rows = [s["timing"][i] for s in timed]
                m = lambda key: statistics.median(r[key] for r in rows)
                out.append(f"| {c:.2f} {st} | {pct(m('eligible_share_timed_ticks'))} | {m('decode_us'):.0f} | {m('lean_us'):.1f} | {pct(m('lean_fuzzy_share_of_tick'))} | "
                           f"{pct(m('lean_tick_saving'))} | {m('pyfuzzylite_us'):.0f} | {pct(m('pyfuzzylite_fuzzy_share_of_tick'))} | {pct(m('pyfuzzylite_tick_saving'))} |")
            out.append(f"\nTimed subjects: {[s['subject'] for s in timed]}.\n")
        summary["w3"] = [{"subject": s["subject"], "accuracy": s["held_out_trial_accuracy"], "designs": s["designs"]} for s in subs]
    else:
        out.append("not run\n")

    # ------------------------------------------------------------------ W4
    out.append("## W4. Cost model on a synthetic sweep\n")
    any_w4 = False
    for name in ("w4_sweep_lean.json", "w4_sweep_pyfuzzylite.json", "w4_sweep.json"):
        w4 = load(d, name)
        if not w4:
            continue
        any_w4 = True
        out.append(f"Engine: {w4.get('engine', 'lean')}. Parts (us): " + ", ".join(f"{k} {v:.1f}" for k, v in w4["parts"].items()) + "\n")
        out.append("| Eligible share p | Measured speed-up | Conditional model | Flat model |")
        out.append("| --- | --- | --- | --- |")
        for r in w4["rows"]:
            out.append(f"| {r['p']:.1f} | {r['measured_speedup']:.2f}x | {r['conditional_model_speedup']:.2f}x | {r['flat_model_speedup']:.2f}x |")
        out.append("")
    if not any_w4:
        out.append("not run\n")

    rp = load(d, "robodk_probe.json")
    out.append("## RoboDK API round trip\n")
    out.append((json.dumps(rp, indent=1) if rp else "not run") + "\n")

    text = "\n".join(out)
    with open(os.path.join(d, "SUMMARY.md"), "w") as fh:
        fh.write(text)
    with open(os.path.join(d, "summary.json"), "w") as fh:
        json.dump(summary, fh, indent=1)
    print(text)


if __name__ == "__main__":
    main()
