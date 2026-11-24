"""W2: how often does the certificate hold when a published controller runs a loop?

Controllers: the MATLAB examples tank2, tank and shower as shipped with pyfuzzylite (unchanged).
Plants: two small documented models (a tank with a slewing inlet valve; a two-valve mixer).
Each run follows a fixed set-point schedule with steps and long holds.  The loop is always closed
with the library's own centroid; the certificate is only *recorded* on that reference trajectory.
Afterwards the recorded controller inputs are replayed through the plain and the early-exit
defuzzifier to time both and to compare their outputs.

Sensor models (the measured values feed the controller):
  ideal        float measurements and the true derivative
  adc12        12-bit quantised measurement, set-point on the same grid, derivative by finite difference
  adc12_noise  as adc12 with Gaussian noise of 1 LSB before quantisation
  adc10        10-bit quantisation
An error that is exactly zero can only come from a quantised sensor, which is why the sensor model matters.

Firing threshold.  pyfuzzylite fires a rule only when its activation exceeds lib.abs_tolerance (1e-5
as shipped), so the library itself ignores a rule that is active at 1e-6.  The certificate is read
from the rules the engine fired, which keeps the early exit identical to the engine's own output,
but it also makes a thin band around every single-term point eligible.  --abs-tolerance 0 switches
the library to exact firing (activation > 0), the engine-independent definition used in the paper.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import statistics
import time

import fuzzylite as fl

from flcommon import load, shared_axis, use

DT = 0.1  # control period in seconds


def clamp(x, lo, hi):
    return lo if x < lo else hi if x > hi else x


class Sensor:
    """Quantise (and optionally perturb) a measurement on [lo, hi]; keeps the set-point on the same grid."""

    def __init__(self, kind, lo, hi, rng):
        self.kind, self.lo, self.rng = kind, lo, rng
        bits = {"ideal": 0, "adc12": 12, "adc12_noise": 12, "adc10": 10}[kind]
        self.lsb = (hi - lo) / (2**bits - 1) if bits else 0.0
        self.noise = self.lsb if kind.endswith("_noise") else 0.0

    def grid(self, x):
        return x if not self.lsb else self.lo + round((x - self.lo) / self.lsb) * self.lsb

    def read(self, x):
        if self.noise:
            x += self.rng.gauss(0.0, self.noise)
        return self.grid(x)


# --------------------------------------------------------------------------- tank
class TankLoop:
    """Level h in [0, 2].  The controller output u in [-1, 1] is the slew rate of the inlet valve v in [0, 1]:
    dv/dt = KV * u,   dh/dt = (QIN * v - QOUT * sqrt(h)) / AREA.
    Controller inputs: level error r - h (negative when the level is high) and dh/dt."""

    KV, QIN, QOUT, AREA = 0.5, 0.5, 0.25, 5.0
    SETPOINTS, HOLD_S = (0.6, 1.0, 1.4, 0.8, 1.2), 120.0
    SETTLED = 0.02  # |error| below 2% of the error input's half range

    def __init__(self, sensor_kind, seed):
        self.rng = random.Random(seed)
        self.sensor = Sensor(sensor_kind, 0.0, 2.0, self.rng)
        self.h, self.v, self.prev = 0.3, 0.2, None        # starts below the first set-point

    def setpoint(self, t):
        return self.SETPOINTS[int(t // self.HOLD_S) % len(self.SETPOINTS)]

    def inputs(self, t):
        r = self.sensor.grid(self.setpoint(t))
        dh = (self.QIN * self.v - self.QOUT * math.sqrt(max(self.h, 0.0))) / self.AREA
        if self.sensor.kind == "ideal":
            meas, rate = self.h, dh
        else:
            meas = self.sensor.read(self.h)
            rate = 0.0 if self.prev is None else (meas - self.prev) / DT
            self.prev = meas
        err = r - meas
        return (clamp(err, -1.0, 1.0), rate), abs(self.setpoint(t) - self.h) < self.SETTLED

    def step(self, outputs):
        u = outputs[0]
        self.v = clamp(self.v + self.KV * u * DT, 0.0, 1.0)
        dh = (self.QIN * self.v - self.QOUT * math.sqrt(max(self.h, 0.0))) / self.AREA
        self.h = clamp(self.h + dh * DT, 0.0, 2.0)

    def tracking_error(self, t):
        return abs(self.setpoint(t) - self.h)

    def interval(self, t):
        return int(t // self.HOLD_S)


# --------------------------------------------------------------------------- shower
class ShowerLoop:
    """Two valves c (cold, 10 C) and w (hot, 50 C) in [0, 1], each slewed by one controller output:
    dc/dt = KV * u_cold, dw/dt = KV * u_hot;  flow F = c + w;  temperature T = (10 c + 50 w) / (c + w).
    Controller inputs: T - T_set (negative when cold) and F - F_set (negative when soft)."""

    KV, T_COLD, T_HOT = 0.2, 10.0, 50.0
    T_SET, F_SET, HOLD_S = (25.0, 32.0, 28.0, 36.0, 23.0), (0.8, 1.2, 1.0, 1.4, 0.7), 100.0
    SETTLED_T, SETTLED_F = 0.4, 0.02  # 2% of each error input's half range

    def __init__(self, sensor_kind, seed):
        self.rng = random.Random(seed)
        self.sens_t = Sensor(sensor_kind, 0.0, 60.0, self.rng)
        self.sens_f = Sensor(sensor_kind, 0.0, 2.0, self.rng)
        self.c, self.w = 0.7, 0.2                         # starts cold and off the first set-points

    def setpoints(self, t):
        i = int(t // self.HOLD_S) % len(self.T_SET)
        j = int((t + self.HOLD_S / 2) // self.HOLD_S) % len(self.F_SET)   # flow steps are staggered
        return self.T_SET[i], self.F_SET[j]

    def state(self):
        flow = self.c + self.w
        temp = (self.T_COLD * self.c + self.T_HOT * self.w) / flow if flow > 1e-9 else 0.5 * (self.T_COLD + self.T_HOT)
        return temp, flow

    def inputs(self, t):
        ts, fs = self.setpoints(t)
        temp, flow = self.state()
        e_t = self.sens_t.read(temp) - self.sens_t.grid(ts)
        e_f = self.sens_f.read(flow) - self.sens_f.grid(fs)
        settled = abs(temp - ts) < self.SETTLED_T and abs(flow - fs) < self.SETTLED_F
        return (clamp(e_t, -20.0, 20.0), clamp(e_f, -1.0, 1.0)), settled

    def step(self, outputs):
        u_cold, u_hot = outputs
        self.c = clamp(self.c + self.KV * u_cold * DT, 0.0, 1.0)
        self.w = clamp(self.w + self.KV * u_hot * DT, 0.0, 1.0)

    def tracking_error(self, t):
        ts, fs = self.setpoints(t)
        temp, flow = self.state()
        return abs(temp - ts) / 20.0 + abs(flow - fs)

    def interval(self, t):
        return int(t // (self.HOLD_S / 2))     # a set-point changes every half period (temperature and flow alternate)


CASES = {  # controller file -> (loop class, output variables in the order the plant expects)
    "matlab/tank2.fll": (TankLoop, ("valve",)),
    "matlab/tank.fll": (TankLoop, ("valve",)),
    "matlab/shower.fll": (ShowerLoop, ("cold", "hot")),
}


def simulate(path, sensor_kind, ticks, seed):
    """Run the loop with the library's own centroid and record what the certificate would have said."""
    engine, plain, fast = load(path)
    use(engine, plain)
    loop_cls, out_names = CASES[path]
    loop = loop_cls(sensor_kind, seed)
    outs = {ov.name: ov for ov in engine.output_variables}
    trace, n_settled, no_rule, err_sum = [], 0, 0, 0.0
    stat = {name: {"eligible": 0, "eligible_settled": 0, "valid": 0, "valid_settled": 0, "max_dev": 0.0,
                   "by_interval": {}} for name in out_names}
    for k in range(ticks):
        t = k * DT
        x, settled = loop.inputs(t)
        for iv, value in zip(engine.input_variables, x):
            iv.value = value
        engine.process()
        u = []
        for name in out_names:
            ov, d = outs[name], fast[name]
            y = ov.value
            if not math.isfinite(y):
                u.append(0.0)          # no rule fired: hold the actuator
                continue
            s = stat[name]
            s["valid"] += 1
            s["valid_settled"] += settled
            cell = s["by_interval"].setdefault(loop.interval(t), [0, 0])
            cell[0] += 1
            c = shared_axis(ov.fuzzy.terms, d.axes, d.tol)
            if c is not None:
                cell[1] += 1
                s["eligible"] += 1
                s["eligible_settled"] += settled
                s["max_dev"] = max(s["max_dev"], abs(c - y) / (ov.maximum - ov.minimum))
            u.append(y)
        no_rule += any(not math.isfinite(outs[name].value) for name in out_names)
        n_settled += settled
        err_sum += loop.tracking_error(t)
        trace.append(x)
        loop.step(u)
    rows = []
    for name in out_names:
        s = stat[name]
        unsettled = s["valid"] - s["valid_settled"]
        per_interval = [e / n for _, (n, e) in sorted(s["by_interval"].items()) if n]
        rows.append({
            "controller": path, "output": name, "sensor": sensor_kind, "ticks": ticks,
            "settled_share": n_settled / ticks, "no_rule_share": no_rule / ticks,
            "mean_tracking_error": err_sum / ticks,
            "eligible_share": s["eligible"] / s["valid"] if s["valid"] else None,
            "eligible_share_settled": s["eligible_settled"] / s["valid_settled"] if s["valid_settled"] else None,
            "eligible_share_unsettled": (s["eligible"] - s["eligible_settled"]) / unsettled if unsettled else None,
            "eligible_share_by_interval": per_interval,
            "max_dev_fraction_of_range": s["max_dev"],
        })
    return rows, trace


def replay(path, trace, repeats, max_ticks):
    """Time the plain and the early-exit defuzzifier on the recorded controller inputs (same order, same values)."""
    engine, plain, fast = load(path)
    stride = max(1, len(trace) // max_ticks)
    sample = trace[::stride][:max_ticks]
    names = [ov.name for ov in engine.output_variables if ov.name in plain]
    spans = [ov.maximum - ov.minimum for ov in engine.output_variables if ov.name in plain]
    t_plain, t_fast, dev = [], [], 0.0
    for r in range(repeats):
        order = ((plain, t_plain), (fast, t_fast)) if r % 2 == 0 else ((fast, t_fast), (plain, t_plain))
        got = {}
        for defs, sink in order:
            use(engine, defs)
            outs = []
            t0 = time.perf_counter()
            for x in sample:
                for iv, value in zip(engine.input_variables, x):
                    iv.value = value
                engine.process()
                outs.append([ov.value for ov in engine.output_variables if ov.name in defs])
            sink.append((time.perf_counter() - t0) / len(sample))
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
    return {"replayed_ticks": len(sample), "repeats": repeats, "outputs": names,
            "plain_us": 1e6 * tp, "early_exit_us": 1e6 * tf, "speedup": tp / tf,
            "plain_us_repeats": [1e6 * v for v in t_plain], "early_exit_us_repeats": [1e6 * v for v in t_fast],
            "exit_share_of_defuzz_calls": exits / calls if calls else 0.0,
            "max_dev_plain_vs_exit_fraction_of_range": dev}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ticks", type=int, default=20000, help="control ticks per run (0.1 s each)")
    ap.add_argument("--sensors", nargs="+", default=["ideal", "adc12", "adc12_noise", "adc10"])
    ap.add_argument("--controllers", nargs="+", default=list(CASES))
    ap.add_argument("--replay-ticks", type=int, default=3000)
    ap.add_argument("--repeats", type=int, default=7)
    ap.add_argument("--seed", type=int, default=20261118)
    ap.add_argument("--abs-tolerance", type=float, default=None,
                    help="rule firing threshold of pyfuzzylite (library default 1e-5); 0 = exact firing")
    ap.add_argument("--out", default="results/w2_closed_loop.json")
    args = ap.parse_args()
    if args.abs_tolerance is not None:
        fl.lib.abs_tolerance = args.abs_tolerance
    print(f"rule firing threshold (fuzzylite lib.abs_tolerance): {fl.lib.abs_tolerance:g}", flush=True)
    rows = []
    for path in args.controllers:
        for sensor in args.sensors:
            sim_rows, trace = simulate(path, sensor, args.ticks, args.seed)
            timing = replay(path, trace, args.repeats, args.replay_ticks) if args.repeats > 0 else {}
            for row in sim_rows:
                row.update(timing)
                rows.append(row)
                es, eu = row["eligible_share_settled"], row["eligible_share_unsettled"]
                span = row["eligible_share_by_interval"]
                print(f"{path:18s} {row['output']:6s} {sensor:12s} eligible {100 * row['eligible_share']:5.1f}%  "
                      f"[per set-point interval {100 * min(span):3.0f}-{100 * max(span):3.0f}%]  "
                      f"(settled {'  n/a' if es is None else f'{100 * es:5.1f}'}%, moving {'  n/a' if eu is None else f'{100 * eu:5.1f}'}%)  "
                      f"settled time {100 * row['settled_share']:4.1f}%  no-rule {100 * row['no_rule_share']:4.1f}%  "
                      + (f"{row['plain_us']:7.0f} -> {row['early_exit_us']:7.0f} us ({row['speedup']:.2f}x)" if timing else ""), flush=True)
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w") as fh:
        json.dump({"args": vars(args), "dt_s": DT, "firing_threshold": fl.lib.abs_tolerance, "rows": rows}, fh, indent=1)


if __name__ == "__main__":
    main()
