"""W3: real decoder outputs from BCI Competition IV data set 2b drive a fuzzy speed governor.

Pipeline per subject (CPU only):
  1. Read the five GDF sessions with MNE (C3, Cz, C4 at 250 Hz).
  2. Decoder, made causal so it can run in a loop:
     band-pass (alpha 8-13 Hz and beta 13-30 Hz, causal Butterworth), log band power over the last
     second, standard scaling, RBF support vector machine with probability output.
     Trained on the labelled sessions; one decision every 0.1 s.
  3. Control signal: the decoder output integrated over the past 2 s (as in the data set's own
     feedback), mapped to confidence c in [-1, 1], and its rate of change per second.
  4. Fuzzy stage: a 5 x 5 PD-like Mamdani governor (confidence, rate) -> robot speed in percent,
     in eight pre-declared designs: input core share 0, 0.25, 0.5, 0.75 (0 = textbook triangles)
     times two output styles (terms inside the universe, or outer terms cut by it).
  5. Report how often the certificate holds on the evaluation sessions, check the vectorised
     certificate against two engines, and time one control tick stage by stage.

The decoder is not the object of study: its accuracy is reported so the reader can judge how
realistic the control signal is.  Designs are fixed here, before any eligibility is computed.
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import os
import statistics
import time
import warnings

import numpy as np
from scipy.signal import butter, sosfilt, sosfilt_zi

from lean_engine import eligible_mask, fll_text, governor

FS = 250                      # sampling rate of the recordings
TICK = 25                     # samples per control tick (0.1 s)
WINDOW = 250                  # samples in the band-power window (1 s)
SMOOTH = 20                   # ticks in the integration window (2 s)
BANDS = ((8.0, 13.0), (13.0, 30.0))
EEG = ("EEG:C3", "EEG:Cz", "EEG:C4")
TRAIN_OFFSETS_S = (1.5, 2.0, 2.5, 3.0, 3.5)   # decision times after cue onset used for training
CORE_SHARES = (0.0, 0.25, 0.5, 0.75)
STYLES = ("interior", "edge")


def read_session(path):
    """EEG in volts (3 x n), cue onsets with labels (0 left, 1 right, -1 unknown), trial starts, rejected starts."""
    import mne

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        raw = mne.io.read_raw_gdf(path, preload=True, verbose="ERROR")
    assert int(round(raw.info["sfreq"])) == FS, raw.info["sfreq"]
    data = raw.get_data(picks=list(EEG))
    cues, starts, rejected = [], [], set()
    for onset, desc in zip(raw.annotations.onset, raw.annotations.description):
        s = int(round(onset * FS))
        if desc in ("769", "770", "783"):
            cues.append((s, {"769": 0, "770": 1, "783": -1}[desc]))
        elif desc == "768":
            starts.append(s)
        elif desc == "1023":
            rejected.add(s)
    return data, cues, starts, rejected


def band_power_features(data):
    """Log band power over the last second at every tick: array (n_ticks, 6); tick k ends at sample (k + 1) * TICK."""
    n_ticks = data.shape[1] // TICK
    feats = []
    for lo, hi in BANDS:
        sos = butter(4, [lo, hi], btype="band", fs=FS, output="sos")
        sq = sosfilt(sos, data, axis=1) ** 2
        csum = np.concatenate([np.zeros((data.shape[0], 1)), np.cumsum(sq, axis=1)], axis=1)
        ends = (np.arange(n_ticks) + 1) * TICK
        begins = np.maximum(ends - WINDOW, 0)
        power = (csum[:, ends] - csum[:, begins]) / np.maximum(ends - begins, 1)
        feats.append(np.log(power + 1e-30).T)
    return np.concatenate(feats, axis=1)


class StreamingDecoder:
    """The same decoder, one tick at a time, for timing a control tick."""

    def __init__(self, model):
        self.model = model
        self.sos = [butter(4, [lo, hi], btype="band", fs=FS, output="sos") for lo, hi in BANDS]
        self.zi = [np.zeros((s.shape[0], len(EEG), 2)) for s in self.sos]
        self.ring = np.zeros((len(BANDS), len(EEG), WINDOW))
        self.pos = 0
        self.filled = 0
        self.history = collections.deque(maxlen=SMOOTH)
        self.prev_c = 0.0

    def tick(self, chunk):
        """chunk: (3, TICK) new samples.  Returns (confidence, rate)."""
        idx = (self.pos + np.arange(TICK)) % WINDOW
        for b, sos in enumerate(self.sos):
            y, self.zi[b] = sosfilt(sos, chunk, axis=1, zi=self.zi[b])
            self.ring[b][:, idx] = y * y
        self.pos = (self.pos + TICK) % WINDOW
        self.filled = min(self.filled + TICK, WINDOW)
        power = self.ring.sum(axis=2) / self.filled
        feat = np.log(power + 1e-30).reshape(1, -1)
        self.history.append(self.model.predict_proba(feat)[0, 1])
        c = 2.0 * (sum(self.history) / len(self.history)) - 1.0
        rate = (c - self.prev_c) / (TICK / FS)
        self.prev_c = c
        return c, max(-1.0, min(1.0, rate))


def training_set(feats, cues, starts, rejected):
    """One row per decision time inside the imagery period of every clean labelled trial."""
    rows, labels, groups = [], [], []
    start_arr = np.array(sorted(starts))
    for n, (cue, label) in enumerate(cues):
        if label < 0:
            continue
        prior = start_arr[start_arr <= cue]
        if prior.size and int(prior[-1]) in rejected:
            continue
        for off in TRAIN_OFFSETS_S:
            k = (cue + int(off * FS)) // TICK - 1
            if 0 <= k < len(feats):
                rows.append(feats[k])
                labels.append(label)
                groups.append(n)
    return np.array(rows), np.array(labels), np.array(groups)


def make_model(seed):
    """Scaling + RBF SVM with sigmoid-calibrated probabilities (what SVC(probability=True) did, written the
    way scikit-learn >= 1.9 asks for; the folds are unshuffled, so the fit is deterministic)."""
    from sklearn.calibration import CalibratedClassifierCV
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.svm import SVC

    return make_pipeline(StandardScaler(), CalibratedClassifierCV(SVC(kernel="rbf"), method="sigmoid", cv=5, ensemble=False))


def control_signal(model, feats):
    """Confidence c in [-1, 1] (2 s integration of the decoder output) and its rate per second, per tick."""
    p = model.predict_proba(feats)[:, 1]
    csum = np.concatenate([[0.0], np.cumsum(p)])
    k = np.arange(1, len(p) + 1)
    begin = np.maximum(k - SMOOTH, 0)
    c = 2.0 * (csum[k] - csum[begin]) / (k - begin) - 1.0
    rate = np.diff(np.concatenate([[0.0], c])) / (TICK / FS)
    return c, np.clip(rate, -1.0, 1.0)


def cross_check(c, rate, seed, n):
    """Vectorised certificate vs the lean engine and pyfuzzylite on random ticks; returns disagreements and gaps."""
    import fuzzylite as fl

    from flcommon import REL_TOL, axis_of, shared_axis

    rng = np.random.default_rng(seed)
    pick = rng.choice(len(c), size=min(n, len(c)), replace=False)
    out = []
    for core in CORE_SHARES:
        for style in STYLES:
            mask = eligible_mask(c[pick], rate[pick], core, style)
            lean = governor(core, style)
            engine = fl.FllImporter().from_string(fll_text(core, style))
            ov = engine.output_variables[0]
            axes = {t.name: axis_of(t, ov.minimum, ov.maximum) for t in ov.terms}
            tol = REL_TOL * (ov.maximum - ov.minimum)
            bad_lean = bad_fl = 0
            gap_lean = gap_fl = 0.0
            for flag, x1, x2 in zip(mask, c[pick], rate[pick]):
                alpha = lean.activations(float(x1), float(x2))
                ax = lean.shared_axis(alpha)
                bad_lean += (ax is not None) != bool(flag)
                if ax is not None:
                    gap_lean = max(gap_lean, abs(ax - lean.centroid(alpha)) / 200.0)
                engine.input_variables[0].value = float(x1)
                engine.input_variables[1].value = float(x2)
                engine.process()
                ax_fl = shared_axis(ov.fuzzy.terms, axes, tol)
                bad_fl += (ax_fl is not None) != bool(flag)
                if ax_fl is not None:
                    gap_fl = max(gap_fl, abs(ax_fl - ov.value) / 200.0)
            out.append({"core_share": core, "style": style, "ticks_checked": int(len(pick)),
                        "disagreements_lean": int(bad_lean), "disagreements_pyfuzzylite": int(bad_fl),
                        "max_gap_lean": gap_lean, "max_gap_pyfuzzylite": gap_fl})
    return out


def time_tick(model, data, c, rate, n_ticks, repeats, seed):
    """Median time of each stage of one control tick, and of the fuzzy stage per engine and design."""
    import fuzzylite as fl

    from flcommon import REL_TOL, EarlyExitCentroid, axis_of

    first = WINDOW // TICK + SMOOTH                       # skip the warm-up of windows and smoothing
    n_ticks = min(n_ticks, len(c) - first)
    decode = []
    for _ in range(repeats):
        dec = StreamingDecoder(model)
        for k in range(first):
            dec.tick(data[:, k * TICK:(k + 1) * TICK])
        t0 = time.perf_counter()
        for k in range(first, first + n_ticks):
            dec.tick(data[:, k * TICK:(k + 1) * TICK])
        decode.append((time.perf_counter() - t0) / n_ticks)
    t_decode = statistics.median(decode)
    xs = list(zip(c[first:first + n_ticks].tolist(), rate[first:first + n_ticks].tolist()))
    rows = []
    for core in CORE_SHARES:
        for style in STYLES:
            share = float(eligible_mask(c[first:first + n_ticks], rate[first:first + n_ticks], core, style).mean())
            lean = governor(core, style)
            engine = fl.FllImporter().from_string(fll_text(core, style))
            ov = engine.output_variables[0]
            plain = fl.Centroid(ov.defuzzifier.resolution)
            fast = EarlyExitCentroid(ov.defuzzifier.resolution, {t.name: axis_of(t, ov.minimum, ov.maximum) for t in ov.terms},
                                     REL_TOL * (ov.maximum - ov.minimum))
            times = {"lean": [], "lean_exit": [], "pyfuzzylite": [], "pyfuzzylite_exit": []}
            for r in range(repeats):
                for name in (("lean", "lean_exit", "pyfuzzylite", "pyfuzzylite_exit") if r % 2 == 0
                             else ("pyfuzzylite_exit", "pyfuzzylite", "lean_exit", "lean")):
                    t0 = time.perf_counter()
                    if name.startswith("lean"):
                        ee = name.endswith("exit")
                        for x1, x2 in xs:
                            lean.infer(x1, x2, ee)
                    else:
                        ov.defuzzifier = fast if name.endswith("exit") else plain
                        for x1, x2 in xs:
                            engine.input_variables[0].value = x1
                            engine.input_variables[1].value = x2
                            engine.process()
                    times[name].append((time.perf_counter() - t0) / len(xs))
            med = {k: statistics.median(v) for k, v in times.items()}
            row = {"core_share": core, "style": style, "timed_ticks": n_ticks, "repeats": repeats,
                   "eligible_share_timed_ticks": share, "decode_us": 1e6 * t_decode,
                   "decode_us_repeats": [1e6 * v for v in decode],
                   "repeats_us": {k: [1e6 * v for v in vals] for k, vals in times.items()}}
            for eng in ("lean", "pyfuzzylite"):
                base, fastt = med[eng], med[eng + "_exit"]
                row[f"{eng}_us"] = 1e6 * base
                row[f"{eng}_exit_us"] = 1e6 * fastt
                row[f"{eng}_fuzzy_share_of_tick"] = base / (base + t_decode)
                row[f"{eng}_tick_saving"] = (base - fastt) / (base + t_decode)
            rows.append(row)
    return rows


def run_subject(data_dir, subject, args):
    sessions = {}
    for tag in ("01T", "02T", "03T", "04E", "05E"):
        path = os.path.join(data_dir, f"B{subject:02d}{tag}.gdf")
        if os.path.exists(path):
            data, cues, starts, rejected = read_session(path)
            sessions[tag] = {"data": data, "feats": band_power_features(data), "cues": cues, "starts": starts, "rejected": rejected}
    train_tags = [t for t in ("01T", "02T", "03T") if t in sessions]
    eval_tags = [t for t in ("04E", "05E") if t in sessions]
    if len(train_tags) < 2 or not eval_tags:
        return None
    sets = {t: training_set(sessions[t]["feats"], sessions[t]["cues"], sessions[t]["starts"], sessions[t]["rejected"]) for t in train_tags}

    # honest accuracy: train on all labelled sessions but the last, test on the last (trial level)
    held = train_tags[-1]
    fit = [t for t in train_tags if t != held]
    model = make_model(args.seed).fit(np.concatenate([sets[t][0] for t in fit]), np.concatenate([sets[t][1] for t in fit]))
    xh, yh, gh = sets[held]
    ph = model.predict_proba(xh)[:, 1]
    trial_hits = [int((ph[gh == g].mean() > 0.5) == bool(yh[gh == g][0])) for g in np.unique(gh)]
    accuracy = float(np.mean(trial_hits))

    # final decoder: all labelled sessions
    model = make_model(args.seed).fit(np.concatenate([sets[t][0] for t in train_tags]), np.concatenate([sets[t][1] for t in train_tags]))

    cs, rates, in_trial, datas = [], [], [], []
    for t in eval_tags:
        s = sessions[t]
        c, rate = control_signal(model, s["feats"])
        k0 = max(0, (min(s["starts"]) - 3 * FS) // TICK)
        k1 = min(len(c), (max(s["starts"]) + 9 * FS) // TICK)
        ticks = np.arange(k0, k1)
        imagery = np.zeros(len(c), dtype=bool)
        for cue, _ in s["cues"]:
            imagery[cue // TICK:(cue + int(4.5 * FS)) // TICK] = True
        cs.append(c[ticks]); rates.append(rate[ticks]); in_trial.append(imagery[ticks])
        datas.append(s["data"][:, k0 * TICK:k1 * TICK])
    c, rate, imagery = np.concatenate(cs), np.concatenate(rates), np.concatenate(in_trial)

    designs = []
    for core in CORE_SHARES:
        for style in STYLES:
            m = eligible_mask(c, rate, core, style)
            designs.append({"core_share": core, "style": style, "eligible_share": float(m.mean()),
                            "eligible_share_imagery": float(m[imagery].mean()), "eligible_share_rest": float(m[~imagery].mean())})
    result = {
        "subject": subject, "train_sessions": train_tags, "eval_sessions": eval_tags,
        "held_out_session": held, "held_out_trial_accuracy": accuracy, "held_out_trials": len(trial_hits),
        "ticks": int(len(c)), "imagery_share": float(imagery.mean()),
        "confidence_quantiles": [float(q) for q in np.quantile(c, [0.05, 0.25, 0.5, 0.75, 0.95])],
        "abs_rate_quantiles": [float(q) for q in np.quantile(np.abs(rate), [0.5, 0.9, 0.99])],
        "designs": designs,
        "cross_check": cross_check(c, rate, args.seed, args.check_ticks) if args.check_ticks else [],
    }
    if args.time_ticks:
        # time on the first evaluation session: streaming decode needs contiguous samples
        c0, r0 = control_signal(model, band_power_features(datas[0]))
        result["timing"] = time_tick(model, datas[0], c0, r0, args.time_ticks, args.repeats, args.seed)
        stream = StreamingDecoder(model)
        got = [stream.tick(datas[0][:, k * TICK:(k + 1) * TICK])[0] for k in range(min(300, len(c0)))]
        result["streaming_vs_batch_max_abs_diff"] = float(np.max(np.abs(np.array(got) - c0[:len(got)])))
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data-dir", required=True, help="folder with B0101T.gdf ... B0905E.gdf")
    ap.add_argument("--subjects", type=int, nargs="+", default=list(range(1, 10)))
    ap.add_argument("--check-ticks", type=int, default=400, help="random ticks for the engine cross-check (0 = skip)")
    ap.add_argument("--time-ticks", type=int, default=1000, help="ticks to time per design (0 = skip timing)")
    ap.add_argument("--repeats", type=int, default=5)
    ap.add_argument("--seed", type=int, default=20261118)
    ap.add_argument("--out", default="results/w3_bci.json")
    args = ap.parse_args()
    results = []
    for subject in args.subjects:
        res = run_subject(args.data_dir, subject, args)
        if res is None:
            print(f"subject {subject}: recordings missing, skipped", flush=True)
            continue
        results.append(res)
        shares = "  ".join(f"{d['core_share']:.2f}/{d['style'][:3]} {100 * d['eligible_share']:5.1f}%" for d in res["designs"])
        bad = sum(x["disagreements_lean"] + x["disagreements_pyfuzzylite"] for x in res["cross_check"])
        print(f"subject {subject}: held-out accuracy {res['held_out_trial_accuracy']:.2f} ({res['held_out_trials']} trials), "
              f"{res['ticks']} ticks | eligible by design (core/style): {shares} | cross-check disagreements {bad}", flush=True)
        for row in res.get("timing", []):
            print(f"    core {row['core_share']:.2f} {row['style']:8s} decode {row['decode_us']:6.0f} us | lean {row['lean_us']:6.1f} -> {row['lean_exit_us']:6.1f} us "
                  f"(fuzzy share {100 * row['lean_fuzzy_share_of_tick']:4.1f}%, tick saving {100 * row['lean_tick_saving']:4.1f}%) | "
                  f"pyfuzzylite {row['pyfuzzylite_us']:6.0f} -> {row['pyfuzzylite_exit_us']:6.0f} us "
                  f"(share {100 * row['pyfuzzylite_fuzzy_share_of_tick']:4.1f}%, tick saving {100 * row['pyfuzzylite_tick_saving']:4.1f}%)", flush=True)
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w") as fh:
        json.dump({"args": vars(args), "fs": FS, "tick_s": TICK / FS, "window_s": WINDOW / FS, "smooth_s": SMOOTH * TICK / FS,
                   "bands_hz": BANDS, "subjects": results}, fh, indent=1)


if __name__ == "__main__":
    main()
