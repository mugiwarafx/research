"""Pilot for RQ2: how often does the symmetry certificate hold on published Mamdani controllers?

Corpus: the Mamdani example engines shipped with pyfuzzylite (FuzzyLite, MATLAB and Octave examples).
Inputs are drawn uniformly over each engine's declared input ranges (a static coverage figure,
not a closed-loop workload).  For every centroid-defuzzified output we record
  - how often the exact certificate holds (all fired rules share one certified axis; pyfuzzylite
    fires a rule only above lib.abs_tolerance = 1e-5, and --abs-tolerance 0 gives exact firing),
  - how far the shortcut value is from the engine's own sampled centroid,
  - the same for a tolerant variant that ignores activations <= eps (NOT exact; exploratory),
  - the share of engine.process() time spent in defuzzification.
"""
from __future__ import annotations

import argparse
import glob
import json
import math
import os
import random
import time

import fuzzylite as fl

from flcommon import EXAMPLES, REL_TOL, axis_of, shared_axis


def scan(path, samples, seed, eps, hires, hires_checks):
    engine = fl.FllImporter().from_file(path)
    rng = random.Random(seed)
    outs = []
    for ov in engine.output_variables:
        if type(ov.defuzzifier).__name__ != "Centroid":
            continue
        lo, hi = ov.minimum, ov.maximum
        axes = {t.name: axis_of(t, lo, hi) for t in ov.terms}
        outs.append({
            "ov": ov, "lo": lo, "hi": hi, "axes": axes, "tol": REL_TOL * (hi - lo),
            "eligible": 0, "eligible_eps": 0, "valid": 0, "max_dev": 0.0, "max_dev_eps": 0.0,
            "max_dev_hires": 0.0, "hires_left": hires_checks, "t_defuzz": 0.0,
        })
    if not outs:
        return None
    reference = fl.Centroid(hires)
    t_process = 0.0
    for _ in range(samples):
        for iv in engine.input_variables:
            iv.value = rng.uniform(iv.minimum, iv.maximum)
        t0 = time.perf_counter()
        engine.process()
        t_process += time.perf_counter() - t0
        for o in outs:
            ov, lo, hi = o["ov"], o["lo"], o["hi"]
            y = ov.value
            if not math.isfinite(y):
                continue
            o["valid"] += 1
            span = hi - lo
            t0 = time.perf_counter()
            ov.defuzzifier.defuzzify(ov.fuzzy, lo, hi)      # the part the shortcut can skip
            o["t_defuzz"] += time.perf_counter() - t0
            c = shared_axis(ov.fuzzy.terms, o["axes"], o["tol"])
            if c is not None:
                o["eligible"] += 1
                o["max_dev"] = max(o["max_dev"], abs(c - y) / span)
                if o["hires_left"] > 0:
                    o["hires_left"] -= 1
                    yref = reference.defuzzify(ov.fuzzy, lo, hi)
                    o["max_dev_hires"] = max(o["max_dev_hires"], abs(c - yref) / span)
            ce = shared_axis(ov.fuzzy.terms, o["axes"], o["tol"], eps)
            if ce is not None:
                o["eligible_eps"] += 1
                o["max_dev_eps"] = max(o["max_dev_eps"], abs(ce - y) / span)
    rows = []
    for o in outs:
        ov = o["ov"]
        rows.append({
            "engine": engine.name, "output": ov.name,
            "inputs": len(engine.input_variables),
            "rules": sum(len(rb.rules) for rb in engine.rule_blocks),
            "input_terms": sorted({type(t).__name__ for iv in engine.input_variables for t in iv.terms}),
            "output_terms": sorted({type(t).__name__ for t in ov.terms}),
            "certified_output_terms": sum(a is not None for a in o["axes"].values()),
            "output_term_count": len(ov.terms),
            "resolution": ov.defuzzifier.resolution,
            "samples": samples, "valid": o["valid"],
            "eligible_share": o["eligible"] / o["valid"] if o["valid"] else None,
            "max_dev_vs_engine": o["max_dev"],
            "max_dev_vs_hires": o["max_dev_hires"],
            "eligible_share_eps": o["eligible_eps"] / o["valid"] if o["valid"] else None,
            "max_dev_eps_vs_engine": o["max_dev_eps"],
            "defuzz_share_of_process": o["t_defuzz"] / t_process if t_process else None,
            "process_us": 1e6 * t_process / samples,
        })
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--samples", type=int, default=20000)
    ap.add_argument("--seed", type=int, default=20261118)
    ap.add_argument("--eps", type=float, default=0.01)
    ap.add_argument("--hires", type=int, default=20000)
    ap.add_argument("--hires-checks", type=int, default=100)
    ap.add_argument("--abs-tolerance", type=float, default=None,
                    help="rule firing threshold of pyfuzzylite (library default 1e-5); 0 = exact firing")
    ap.add_argument("--out", default="results/corpus_scan.json")
    args = ap.parse_args()
    if args.abs_tolerance is not None:
        fl.lib.abs_tolerance = args.abs_tolerance
    print(f"rule firing threshold (fuzzylite lib.abs_tolerance): {fl.lib.abs_tolerance:g}", flush=True)
    base = EXAMPLES
    rows = []
    for path in sorted(glob.glob(os.path.join(base, "**", "*.fll"), recursive=True)):
        got = scan(path, args.samples, args.seed, args.eps, args.hires, args.hires_checks)
        for row in got or []:
            row["file"] = os.path.relpath(path, base)
            rows.append(row)
            print(f"{row['file']:38s} {row['output']:20s} eligible {100 * row['eligible_share']:6.2f}%  "
                  f"dev {row['max_dev_vs_engine']:.1e} (hi-res {row['max_dev_vs_hires']:.1e})  "
                  f"eps-variant {100 * row['eligible_share_eps']:6.2f}% dev {row['max_dev_eps_vs_engine']:.1e}  "
                  f"defuzz share {100 * row['defuzz_share_of_process']:.0f}%", flush=True)
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w") as fh:
        json.dump({"pyfuzzylite": "7.1.1", "args": vars(args), "firing_threshold": fl.lib.abs_tolerance, "rows": rows}, fh, indent=1)


if __name__ == "__main__":
    main()
