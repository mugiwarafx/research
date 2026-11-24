"""Pilot: where does the time go in scikit-fuzzy's compute(), and what does the early exit save?

The MATLAB "shower" controller (2 inputs, 9 rules, 2 outputs) is rebuilt with scikit-fuzzy's control API.
A wrapper around CrispValueCalculator.defuzz returns the shared axis when the certificate holds and
calls the library's own routine otherwise.  Nothing else in the library is changed.
"""
import argparse
import json
import statistics
import time

import numpy as np
import skfuzzy as fuzz
from skfuzzy import control as ctrl
from skfuzzy.control import controlsystem as cs

REL_TOL = 1e-9


def build(points):
    temp = ctrl.Antecedent(np.linspace(-20, 20, points), "temp")
    flow = ctrl.Antecedent(np.linspace(-1, 1, points), "flow")
    cold = ctrl.Consequent(np.linspace(-1, 1, points), "cold")
    hot = ctrl.Consequent(np.linspace(-1, 1, points), "hot")
    temp["cold"] = fuzz.trapmf(temp.universe, [-30, -30, -15, 0])
    temp["good"] = fuzz.trimf(temp.universe, [-10, 0, 10])
    temp["hot"] = fuzz.trapmf(temp.universe, [0, 15, 30, 30])
    flow["soft"] = fuzz.trapmf(flow.universe, [-3, -3, -0.8, 0])
    flow["good"] = fuzz.trimf(flow.universe, [-0.4, 0, 0.4])
    flow["hard"] = fuzz.trapmf(flow.universe, [0, 0.8, 3, 3])
    params = {"closeFast": [-1, -0.6, -0.3], "closeSlow": [-0.6, -0.3, 0], "steady": [-0.3, 0, 0.3],
              "openSlow": [0, 0.3, 0.6], "openFast": [0.3, 0.6, 1]}
    axes = {}
    for var in (cold, hot):
        lo, hi = var.universe[0], var.universe[-1]
        axes[var.label] = {}
        for name, (a, b, c) in params.items():
            var[name] = fuzz.trimf(var.universe, [a, b, c])
            ok = abs((a + c) / 2 - b) <= REL_TOL * (hi - lo) and lo <= a and c <= hi
            axes[var.label][name] = b if ok else None
    table = [("cold", "soft", "openSlow", "openFast"), ("cold", "good", "closeSlow", "openSlow"),
             ("cold", "hard", "closeFast", "closeSlow"), ("good", "soft", "openSlow", "openSlow"),
             ("good", "good", "steady", "steady"), ("good", "hard", "closeSlow", "closeSlow"),
             ("hot", "soft", "openFast", "openSlow"), ("hot", "good", "openSlow", "closeSlow"),
             ("hot", "hard", "closeSlow", "closeFast")]
    rules = [ctrl.Rule(temp[t] & flow[f], (cold[c], hot[h])) for t, f, c, h in table]
    return ctrl.ControlSystem(rules), axes


ORIGINAL_DEFUZZ = cs.CrispValueCalculator.defuzz
STATS = {"calls": 0, "exits": 0, "seconds": 0.0}
AXES = {}


def timed_defuzz(self):
    t0 = time.perf_counter()
    try:
        return ORIGINAL_DEFUZZ(self)
    finally:
        STATS["calls"] += 1
        STATS["seconds"] += time.perf_counter() - t0


def early_exit_defuzz(self):
    STATS["calls"] += 1
    if not self.sim._array_inputs and self.var.defuzzify_method == "centroid":
        axes = AXES[self.var.label]
        c, certified = None, False
        for label, term in self.var.terms.items():
            cut = term.membership_value[self.sim]
            if cut is None or not cut > 0:
                continue
            ax = axes[label]
            if ax is None or (c is not None and ax != c):
                certified = False
                break
            c, certified = ax, True
        if certified:
            STATS["exits"] += 1
            return c
    return ORIGINAL_DEFUZZ(self)


def run(system, inputs, repeats):
    """Median seconds per compute(). A fresh simulation per repeat, library defaults (cache on):
    every input pair is new to the cache, so every compute() does the full work."""
    per_call, outputs = [], None
    for _ in range(repeats):
        sim = ctrl.ControlSystemSimulation(system)
        outs = []
        t0 = time.perf_counter()
        for t, f in inputs:
            sim.input["temp"] = t
            sim.input["flow"] = f
            sim.compute()
            outs.append((sim.output["cold"], sim.output["hot"]))
        per_call.append((time.perf_counter() - t0) / len(inputs))
        outputs = outs
    return statistics.median(per_call), np.array(outputs), per_call


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--points", type=int, nargs="+", default=[101, 201, 1001])
    ap.add_argument("--inputs", type=int, default=400)
    ap.add_argument("--repeats", type=int, default=5)
    ap.add_argument("--out", default="results/skfuzzy_cycle.json")
    args = ap.parse_args()
    rng = np.random.default_rng(20261118)
    inputs = np.column_stack([rng.uniform(-20, 20, args.inputs), rng.uniform(-1, 1, args.inputs)])
    rows = []
    for points in args.points:
        system, axes = build(points)
        AXES.clear()
        AXES.update(axes)

        cs.CrispValueCalculator.defuzz = timed_defuzz
        STATS.update(calls=0, exits=0, seconds=0.0)
        t_base, y_base, rep_base = run(system, inputs, args.repeats)
        share = STATS["seconds"] / (t_base * len(inputs) * args.repeats)

        cs.CrispValueCalculator.defuzz = early_exit_defuzz
        STATS.update(calls=0, exits=0, seconds=0.0)
        t_exit, y_exit, rep_exit = run(system, inputs, args.repeats)
        exit_share = STATS["exits"] / STATS["calls"]
        cs.CrispValueCalculator.defuzz = ORIGINAL_DEFUZZ

        dev = float(np.max(np.abs(y_exit - y_base)) / 2.0)       # output range is 2
        rows.append({"universe_points": points, "compute_us": 1e6 * t_base, "defuzz_share": share,
                     "compute_with_exit_us": 1e6 * t_exit, "speedup": t_base / t_exit,
                     "compute_us_repeats": [1e6 * v for v in rep_base], "compute_with_exit_us_repeats": [1e6 * v for v in rep_exit],
                     "exit_share_of_defuzz_calls": exit_share, "max_dev_fraction_of_range": dev})
        print(f"points {points:5d}: compute {1e6 * t_base:8.1f} us, defuzz share {100 * share:4.1f}%, "
              f"with exit {1e6 * t_exit:8.1f} us ({t_base / t_exit:.2f}x), exits {100 * exit_share:.1f}% of defuzz calls, "
              f"max deviation {dev:.1e} of range")
    with open(args.out, "w") as fh:
        json.dump({"scikit-fuzzy": fuzz.__version__, "numpy": np.__version__, "args": vars(args), "rows": rows}, fh, indent=1)


if __name__ == "__main__":
    main()
