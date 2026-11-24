"""Pilot: measured effect of the early exit inside a real engine (pyfuzzylite), on published controllers.

The engine's Centroid defuzzifier is replaced by a subclass that returns the shared axis when the
certificate holds and otherwise calls the original midpoint-rule integration.  Same inputs for both.
Also shows the grid effect of claim M4 on SimpleDimmer by changing only the engine's resolution.
"""
import argparse
import json
import math
import os
import random
import statistics
import time

import fuzzylite as fl

from flcommon import load, use


def run(engine, defuzzifiers, inputs):
    use(engine, defuzzifiers)
    outs = []
    t0 = time.perf_counter()
    for row in inputs:
        for iv, x in zip(engine.input_variables, row):
            iv.value = x
        engine.process()
        outs.append([ov.value for ov in engine.output_variables if ov.name in defuzzifiers])
    return (time.perf_counter() - t0) / len(inputs), outs


def compare(path, n_inputs, repeats, seed, resolution=None):
    engine, plain, fast = load(path, resolution)
    rng = random.Random(seed)
    inputs = [[rng.uniform(iv.minimum, iv.maximum) for iv in engine.input_variables] for _ in range(n_inputs)]
    spans = [ov.maximum - ov.minimum for ov in engine.output_variables if ov.name in plain]
    t_plain, t_fast, dev = [], [], 0.0
    for r in range(repeats):
        order = ((plain, t_plain), (fast, t_fast)) if r % 2 == 0 else ((fast, t_fast), (plain, t_plain))
        got = {}
        for defs, sink in order:
            t, outs = run(engine, defs, inputs)
            sink.append(t)
            got[id(defs)] = outs
        for a, b in zip(got[id(plain)], got[id(fast)]):
            for ya, yb, span in zip(a, b, spans):
                if math.isfinite(ya) and math.isfinite(yb):
                    dev = max(dev, abs(ya - yb) / span)
                else:
                    assert math.isnan(ya) == math.isnan(yb)
    calls = sum(d.calls for d in fast.values())
    exits = sum(d.exits for d in fast.values())
    tp, tf = statistics.median(t_plain), statistics.median(t_fast)
    return {"engine": path, "resolution": resolution or "as shipped", "inputs": n_inputs, "repeats": repeats,
            "plain_us": 1e6 * tp, "early_exit_us": 1e6 * tf, "speedup": tp / tf,
            "plain_us_repeats": [1e6 * v for v in t_plain], "early_exit_us_repeats": [1e6 * v for v in t_fast],
            "exit_share_of_defuzz_calls": exits / calls if calls else 0.0, "max_dev_fraction_of_range": dev}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--inputs", type=int, default=1000)
    ap.add_argument("--repeats", type=int, default=7)
    ap.add_argument("--seed", type=int, default=20261118)
    ap.add_argument("--out", default="results/fuzzylite_speedup.json")
    args = ap.parse_args()
    rows = []
    for path in ("matlab/tank2.fll", "SimpleDimmer.fll", "matlab/shower.fll", "octave/mamdani_tip_calculator.fll", "matlab/tipper.fll"):
        row = compare(path, args.inputs, args.repeats, args.seed)
        rows.append(row)
        print(f"{path:36s} {row['plain_us']:8.1f} us -> {row['early_exit_us']:8.1f} us  ({row['speedup']:.2f}x)  "
              f"exits {100 * row['exit_share_of_defuzz_calls']:5.1f}%  max deviation {row['max_dev_fraction_of_range']:.1e} of range", flush=True)
    print("\ngrid effect (claim M4): SimpleDimmer, same engine, only the resolution changes")
    for res in (200, 101, 1001):
        row = compare("SimpleDimmer.fll", args.inputs, 1, args.seed, res)
        rows.append(row)
        print(f"  resolution {res:5d}: max |early exit - engine| = {row['max_dev_fraction_of_range']:.2e} of range", flush=True)
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w") as fh:
        json.dump({"pyfuzzylite": "7.1.1", "args": vars(args), "rows": rows}, fh, indent=1)


if __name__ == "__main__":
    main()
