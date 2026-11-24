"""W4: validate the cost model on a synthetic sweep of the eligible share p.

Engine: the governor design with core share 0.5 and output terms inside the universe, run either by
the lean engine or by pyfuzzylite (--engine).  Inputs are drawn
uniformly and sorted into eligible and ineligible by the certificate; mixtures with p = 0, 0.1, ..., 1
are timed with and without the early exit.

Two predictions are compared with the measurement:
  conditional  T_exit(p) = p * T_exit|eligible + (1 - p) * T_exit|ineligible     (the model in the paper)
  flat         each eligible inference saves the *mean* plain cost minus the cost of an exit (naive model)
The conditional model should match; the flat one overestimates the saving, because eligible
inferences are the cheap ones for the general path (few active terms).
"""
from __future__ import annotations

import argparse
import json
import os
import statistics
import time

import numpy as np

from lean_engine import eligible_mask, governor

CORE, STYLE = 0.5, "interior"


def draw(n, seed):
    rng = np.random.default_rng(seed)
    elig, inel = [], []
    while len(elig) < n or len(inel) < n:
        x = rng.uniform(-1.0, 1.0, size=(4 * n, 2))
        m = eligible_mask(x[:, 0], x[:, 1], CORE, STYLE)
        elig.extend(map(tuple, x[m].tolist()))
        inel.extend(map(tuple, x[~m].tolist()))
    return elig[:n], inel[:n]


def make_infer(kind):
    """infer(x1, x2, early_exit) for the lean engine or for pyfuzzylite running the same design."""
    if kind == "lean":
        return governor(CORE, STYLE).infer
    import fuzzylite as fl

    from flcommon import REL_TOL, EarlyExitCentroid, axis_of
    from lean_engine import fll_text

    engine = fl.FllImporter().from_string(fll_text(CORE, STYLE))
    ov = engine.output_variables[0]
    plain = fl.Centroid(ov.defuzzifier.resolution)
    fast = EarlyExitCentroid(ov.defuzzifier.resolution, {t.name: axis_of(t, ov.minimum, ov.maximum) for t in ov.terms},
                             REL_TOL * (ov.maximum - ov.minimum))
    in1, in2 = engine.input_variables

    def infer(x1, x2, early_exit):
        ov.defuzzifier = fast if early_exit else plain
        in1.value = x1
        in2.value = x2
        engine.process()
        return ov.value

    return infer


def timeit(infer, xs, early_exit, repeats):
    best = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        for x1, x2 in xs:
            infer(x1, x2, early_exit)
        best.append((time.perf_counter() - t0) / len(xs))
    return statistics.median(best), best


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--engine", choices=("lean", "pyfuzzylite"), default="lean")
    ap.add_argument("--cases", type=int, default=4000, help="inferences per mixture")
    ap.add_argument("--repeats", type=int, default=15)
    ap.add_argument("--seed", type=int, default=20261118)
    ap.add_argument("--out", default="results/w4_sweep.json")
    args = ap.parse_args()
    engine = make_infer(args.engine)
    elig, inel = draw(args.cases, args.seed)
    for x1, x2 in elig[:50] + inel[:50]:                 # warm-up and a correctness check on the way
        a, b = engine(x1, x2, False), engine(x1, x2, True)
        assert abs(a - b) < 1e-9 * 200.0, (x1, x2, a, b)

    t_plain_e, _ = timeit(engine, elig, False, args.repeats)
    t_plain_i, _ = timeit(engine, inel, False, args.repeats)
    t_exit_e, _ = timeit(engine, elig, True, args.repeats)
    t_exit_i, _ = timeit(engine, inel, True, args.repeats)
    parts = {"plain_eligible_us": 1e6 * t_plain_e, "plain_ineligible_us": 1e6 * t_plain_i,
             "exit_eligible_us": 1e6 * t_exit_e, "exit_ineligible_us": 1e6 * t_exit_i}
    print("per-inference time, microseconds:", {k: round(v, 2) for k, v in parts.items()})

    rng = np.random.default_rng(args.seed + 1)
    rows = []
    print(f"{'p':>5s} {'plain':>8s} {'exit':>8s} {'measured x':>11s} {'conditional x':>14s} {'flat x':>8s}")
    for step in range(11):
        p = step / 10
        k = round(p * args.cases)
        mix = elig[:k] + inel[:args.cases - k]
        order = rng.permutation(len(mix))
        mix = [mix[i] for i in order]
        t_plain, rep_plain = timeit(engine, mix, False, args.repeats)
        t_exit, rep_exit = timeit(engine, mix, True, args.repeats)
        cond_plain = p * t_plain_e + (1 - p) * t_plain_i
        cond_exit = p * t_exit_e + (1 - p) * t_exit_i
        # flat model: every eligible inference is assumed to save (mean plain cost - cost of an early exit)
        flat = t_plain / (t_plain - p * (t_plain - t_exit_e))
        row = {"p": p, "plain_us": 1e6 * t_plain, "exit_us": 1e6 * t_exit, "measured_speedup": t_plain / t_exit,
               "conditional_model_speedup": cond_plain / cond_exit, "flat_model_speedup": flat,
               "plain_us_repeats": [1e6 * v for v in rep_plain], "exit_us_repeats": [1e6 * v for v in rep_exit]}
        rows.append(row)
        print(f"{p:5.1f} {row['plain_us']:8.2f} {row['exit_us']:8.2f} {row['measured_speedup']:11.2f} "
              f"{row['conditional_model_speedup']:14.2f} {row['flat_model_speedup']:8.2f}", flush=True)
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w") as fh:
        json.dump({"args": vars(args), "engine": args.engine, "design": {"core_share": CORE, "style": STYLE}, "parts": parts, "rows": rows}, fh, indent=1)


if __name__ == "__main__":
    main()
