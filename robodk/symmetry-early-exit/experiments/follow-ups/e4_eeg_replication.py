"""E4: does the W3 eligibility replicate on decoder output from other recordings?

The governor designs, the certificate and the decoder ingredients are those of w3_bci.py.  Only the
recordings change, so only the input distribution changes.  Nothing is timed.

    step 0      the pipeline below, written with the sampling rate as a parameter, must reproduce the
                eligible shares of w3_bci.py on data set 2b before anything else is computed
    primary     Graz data set 2a, nine participants: fit on session T, replay session E
    secondary   PhysioNet EEG Motor Movement/Imagery, S001 to S003: fit on runs 4 and 8, replay run 12

PROTOCOL.md, section E4, fixes every choice.

    python e4_eeg_replication.py --out ../out/e4-<stamp>
    python e4_eeg_replication.py --out ../out/e4-quick --quick        smoke run, not a result
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import statistics
import sys
import time
import warnings
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
PKG = os.environ.get("SYMEXIT_PKG", os.path.join(ROOT, "experiments", "reference"))
sys.path.insert(0, HERE)
sys.path.insert(0, PKG)

import srv_common as sc  # noqa: E402

sc.single_thread_env()

import fuzzylite as fl  # noqa: E402
import numpy as np  # noqa: E402
from scipy.signal import butter, sosfilt  # noqa: E402

import lean_engine  # noqa: E402
import w3_bci  # noqa: E402

# ---------------------------------------------------------------- frozen parameters
SEED = sc.SEED
BANDS = w3_bci.BANDS                          # 8-13 Hz and 13-30 Hz
TRAIN_OFFSETS_S = w3_bci.TRAIN_OFFSETS_S      # 1.5 to 3.5 s after the cue
SMOOTH = w3_bci.SMOOTH                        # 20 ticks, 2 s
CORE_SHARES = w3_bci.CORE_SHARES
STYLES = w3_bci.STYLES
CHECK_SUBJECTS_2B = (1, 4)
GRAZ_SUBJECTS = tuple(range(1, 10))
GRAZ_CHANNELS = ("EEG-C3", "EEG-Cz", "EEG-C4")
GRAZ_POSITIONS = (7, 9, 11)                   # the same three channels by position, if the names differ
GRAZ_IMAGERY_S = 4.0
PHYSIONET_SUBJECTS = (1, 2, 3)
PHYSIONET_TRAIN_RUNS, PHYSIONET_TEST_RUN = (4, 8), 12
PHYSIONET_IMAGERY_S = 4.1
GUARD_S = 3                                   # a tick is left out when a replaced sample lies in the 3 s before it
CHECK_TICKS = 400
FLAT_SPREAD = 0.05                            # the rule of summarize.py for "varying output"
QUICK = {"CHECK_SUBJECTS_2B": (1,), "GRAZ_SUBJECTS": (1,), "PHYSIONET_SUBJECTS": (1,), "CHECK_TICKS": 40}

# experiments/reference/REPORT.md, section 3: median and range over the eight varying subjects, in percent, in the
# order of the designs (core share 0, 0.25, 0.5, 0.75; interior then edge for each).
ORIGINAL_MEDIAN = (0.1, 0.0, 8.7, 7.3, 29.8, 27.0, 60.5, 55.8)
ORIGINAL_RANGE = ((0.0, 4.1), (0.0, 0.0), (5.6, 11.9), (4.0, 10.2), (23.2, 38.2), (16.2, 38.2), (54.9, 71.6), (35.6, 71.6))
DESIGNS = tuple((core, style) for core in CORE_SHARES for style in STYLES)


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


# ---------------------------------------------------------------- the pipeline, sampling rate as a parameter

def spec(fs):
    return {"fs": int(fs), "tick": int(round(0.1 * fs)), "window": int(round(1.0 * fs))}


def clean(data):
    """Set samples that are not finite to zero; return the data and the mask of replaced samples."""
    bad = ~np.isfinite(data).all(axis=0)
    if bad.any():
        data = data.copy()
        data[:, bad] = 0.0
    return data, bad


def features(data, sp):
    """w3_bci.band_power_features with the sampling rate as a parameter."""
    tick, window = sp["tick"], sp["window"]
    n_ticks = data.shape[1] // tick
    feats = []
    for lo, hi in BANDS:
        sos = butter(4, [lo, hi], btype="band", fs=sp["fs"], output="sos")
        sq = sosfilt(sos, data, axis=1) ** 2
        csum = np.concatenate([np.zeros((data.shape[0], 1)), np.cumsum(sq, axis=1)], axis=1)
        ends = (np.arange(n_ticks) + 1) * tick
        begins = np.maximum(ends - window, 0)
        power = (csum[:, ends] - csum[:, begins]) / np.maximum(ends - begins, 1)
        feats.append(np.log(power + 1e-30).T)
    return np.concatenate(feats, axis=1)


def tick_valid(bad, sp, n_ticks):
    csum = np.concatenate([[0], np.cumsum(bad)])
    ends = (np.arange(n_ticks) + 1) * sp["tick"]
    begins = np.maximum(ends - GUARD_S * sp["fs"], 0)
    return (csum[ends] - csum[begins]) == 0


def training_rows(feats, valid, cues, starts, rejected, sp):
    """w3_bci.training_set: one row per decision time inside the imagery of every clean left or right trial."""
    rows, labels, groups = [], [], []
    start_arr = np.array(sorted(starts))
    for n, (cue, label) in enumerate(cues):
        if label not in (0, 1):
            continue
        prior = start_arr[start_arr <= cue]
        if prior.size and int(prior[-1]) in rejected:
            continue
        for off in TRAIN_OFFSETS_S:
            k = (cue + int(off * sp["fs"])) // sp["tick"] - 1
            if 0 <= k < len(feats) and valid[k]:
                rows.append(feats[k])
                labels.append(label)
                groups.append(n)
    return np.array(rows), np.array(labels), np.array(groups)


def control(model, feats, sp):
    """w3_bci.control_signal: confidence from the last 2 s of decoder output, and its rate per second."""
    p = model.predict_proba(feats)[:, 1]
    csum = np.concatenate([[0.0], np.cumsum(p)])
    k = np.arange(1, len(p) + 1)
    begin = np.maximum(k - SMOOTH, 0)
    c = 2.0 * (csum[k] - csum[begin]) / (k - begin) - 1.0
    rate = np.diff(np.concatenate([[0.0], c])) / (sp["tick"] / sp["fs"])
    return c, np.clip(rate, -1.0, 1.0)


def trial_accuracy(model, feats, valid, cues, starts, rejected, sp):
    x, y, g = training_rows(feats, valid, cues, starts, rejected, sp)
    if len(x) == 0:
        return None, 0
    p = model.predict_proba(x)[:, 1]
    hits = [int((p[g == t].mean() > 0.5) == bool(y[g == t][0])) for t in np.unique(g)]
    return float(np.mean(hits)), len(hits)


def evaluate(c, rate, keep, imagery, check_ticks):
    """Eligible shares of the eight fixed designs on the ticks kept, and the engine cross-check."""
    c, rate, imagery = c[keep], rate[keep], imagery[keep]
    designs = []
    for core, style in DESIGNS:
        m = lean_engine.eligible_mask(c, rate, core, style)
        designs.append({"core_share": core, "style": style, "eligible_share": float(m.mean()),
                        "eligible_share_imagery": float(m[imagery].mean()) if imagery.any() else None,
                        "eligible_share_other": float(m[~imagery].mean()) if (~imagery).any() else None})
    return {"ticks": int(len(c)), "imagery_share": float(imagery.mean()),
            "confidence_quantiles": [float(q) for q in np.quantile(c, [0.05, 0.25, 0.5, 0.75, 0.95])],
            "abs_rate_quantiles": [float(q) for q in np.quantile(np.abs(rate), [0.5, 0.9, 0.99])],
            "designs": designs,
            "cross_check": w3_bci.cross_check(c, rate, SEED, check_ticks) if check_ticks else []}


# ---------------------------------------------------------------- step 0: the pipeline against w3_bci.py

def step0(data_dir, subjects):
    sp = spec(w3_bci.FS)
    ns = argparse.Namespace(seed=SEED, check_ticks=0, time_ticks=0, repeats=0)
    rows = []
    for subject in subjects:
        ref = w3_bci.run_subject(data_dir, subject, ns)
        if ref is None:
            rows.append({"subject": subject, "error": "recordings missing"})
            continue
        sessions = {}
        for tag in ("01T", "02T", "03T", "04E", "05E"):
            path = os.path.join(data_dir, f"B{subject:02d}{tag}.gdf")
            if os.path.exists(path):
                data, cues, starts, rejected = w3_bci.read_session(path)
                data, bad = clean(data)
                feats = features(data, sp)
                sessions[tag] = {"feats": feats, "valid": tick_valid(bad, sp, len(feats)), "cues": cues, "starts": starts,
                                 "rejected": rejected, "replaced": int(bad.sum())}
        train = [t for t in ("01T", "02T", "03T") if t in sessions]
        evals = [t for t in ("04E", "05E") if t in sessions]
        sets = [training_rows(sessions[t]["feats"], sessions[t]["valid"], sessions[t]["cues"], sessions[t]["starts"],
                              sessions[t]["rejected"], sp) for t in train]
        model = w3_bci.make_model(SEED).fit(np.concatenate([s[0] for s in sets]), np.concatenate([s[1] for s in sets]))
        cs, rs = [], []
        for t in evals:
            s = sessions[t]
            c, rate = control(model, s["feats"], sp)
            k0 = max(0, (min(s["starts"]) - 3 * sp["fs"]) // sp["tick"])
            k1 = min(len(c), (max(s["starts"]) + 9 * sp["fs"]) // sp["tick"])
            cs.append(c[k0:k1])
            rs.append(rate[k0:k1])
        c, rate = np.concatenate(cs), np.concatenate(rs)
        mine = [float(lean_engine.eligible_mask(c, rate, core, style).mean()) for core, style in DESIGNS]
        theirs = [d["eligible_share"] for d in ref["designs"]]
        rows.append({"subject": subject, "ticks": int(len(c)), "ticks_w3_bci": int(ref["ticks"]),
                     "replaced_samples": sum(s["replaced"] for s in sessions.values()),
                     "max_abs_difference": max(abs(a - b) for a, b in zip(mine, theirs))})
        log(f"step 0, data set 2b subject {subject}: largest difference to w3_bci.py {rows[-1]['max_abs_difference']:.1e}")
    ok = bool(rows) and all("error" not in r and r["ticks"] == r["ticks_w3_bci"] and r["max_abs_difference"] <= 1e-9 for r in rows)
    return {"subjects": rows, "passed": ok}


# ---------------------------------------------------------------- Graz 2a

def unzip_flat(zip_path, suffix, target):
    """Extract the files with the given suffix into one folder; returns {lower-case name: path}."""
    os.makedirs(target, exist_ok=True)
    with zipfile.ZipFile(zip_path) as zf:
        for info in zf.infolist():
            base = os.path.basename(info.filename)
            if base.lower().endswith(suffix) and not base.startswith(".") and not os.path.exists(os.path.join(target, base)):
                part = os.path.join(target, "." + base + ".part")      # an interrupted unpack must not leave a short file
                with zf.open(info) as src, open(part, "wb") as dst:
                    shutil.copyfileobj(src, dst)
                os.replace(part, os.path.join(target, base))
    return {name.lower(): os.path.join(target, name) for name in os.listdir(target)
            if name.lower().endswith(suffix) and not name.startswith(".")}


def load_2a(path, sp):
    import mne

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        raw = mne.io.read_raw_gdf(path, preload=True, verbose="ERROR")
    if int(round(raw.info["sfreq"])) != sp["fs"]:
        raise ValueError(f"{path}: sampling rate {raw.info['sfreq']}")
    names = list(raw.ch_names)
    if all(n in names for n in GRAZ_CHANNELS):
        picks, how = [names.index(n) for n in GRAZ_CHANNELS], "by name"
    else:
        picks, how = list(GRAZ_POSITIONS), f"by position; names seen there: {[names[i] for i in GRAZ_POSITIONS]}"
    data, bad = clean(raw.get_data(picks=picks))
    cues, starts, rejected = [], [], set()
    for onset, desc in zip(raw.annotations.onset, raw.annotations.description):
        s = int(round(onset * sp["fs"]))
        if desc in ("769", "770", "771", "772", "783"):
            cues.append((s, int(desc)))
        elif desc == "768":
            starts.append(s)
        elif desc == "1023":
            rejected.add(s)
    feats = features(data, sp)
    return {"feats": feats, "valid": tick_valid(bad, sp, len(feats)), "cues": cues, "starts": starts, "rejected": rejected,
            "replaced": int(bad.sum()), "channels": how, "samples": int(data.shape[1])}


def run_2a(gdf, labels, subject, check_ticks):
    from scipy.io import loadmat

    sp = spec(250)
    tick, fs = sp["tick"], sp["fs"]
    names = {s: f"a{subject:02d}{s}".lower() for s in ("t", "e")}
    if names["t"] + ".gdf" not in gdf or names["e"] + ".gdf" not in gdf:
        return {"participant": f"A{subject:02d}", "error": "recordings missing"}
    t = load_2a(gdf[names["t"] + ".gdf"], sp)
    e = load_2a(gdf[names["e"] + ".gdf"], sp)
    cues_t = [(s, {769: 0, 770: 1}.get(code, -1)) for s, code in t["cues"]]
    x, y, _ = training_rows(t["feats"], t["valid"], cues_t, t["starts"], t["rejected"], sp)
    if len(x) < 20 or len(set(y.tolist())) < 2:
        return {"participant": f"A{subject:02d}", "error": f"only {len(x)} training rows"}
    model = w3_bci.make_model(SEED).fit(x, y)

    true, note = None, "organisers' labels"
    path = labels.get(names["e"] + ".mat")
    if path is not None:
        true = loadmat(path)["classlabel"].ravel()
    if true is not None and len(true) == len(e["cues"]):
        cues_e = [(s, {1: 0, 2: 1}.get(int(lab), -1)) for (s, _), lab in zip(e["cues"], true)]
    else:
        cues_e = [(s, {769: 0, 770: 1}.get(code, -1)) for s, code in e["cues"]]
        note = f"labels not matched ({'no file' if true is None else len(true)} labels, {len(e['cues'])} cues): accuracy from the events in the recording"
    acc, n_trials = trial_accuracy(model, e["feats"], e["valid"], cues_e, e["starts"], e["rejected"], sp)

    c, rate = control(model, e["feats"], sp)
    if not e["starts"]:
        return {"participant": f"A{subject:02d}", "error": "no trial starts in session E"}
    k0 = max(0, (min(e["starts"]) - 3 * fs) // tick)
    k1 = min(len(c), (max(e["starts"]) + 9 * fs) // tick)
    keep = np.zeros(len(c), dtype=bool)
    keep[k0:k1] = True
    in_window = int(keep.sum())
    keep &= e["valid"]
    imagery = np.zeros(len(c), dtype=bool)
    for s, lab in cues_e:
        if lab in (0, 1):
            imagery[s // tick:(s + int(GRAZ_IMAGERY_S * fs)) // tick] = True
    res = evaluate(c, rate, keep, imagery, check_ticks)
    res.update(participant=f"A{subject:02d}", train="session T", test="session E", train_rows=int(len(x)),
               held_out_trial_accuracy=acc, held_out_trials=n_trials, accuracy_labels=note, channels=e["channels"],
               replaced_samples={"T": t["replaced"], "E": e["replaced"]}, ticks_left_out=in_window - int(keep.sum()))
    return res


# ---------------------------------------------------------------- PhysioNet

def find_files(folder, suffix):
    found = {}
    for base, _, files in os.walk(folder):
        for name in files:
            if name.lower().endswith(suffix):
                found[name.lower()] = os.path.join(base, name)
    return found


def load_physionet(path, sp):
    import mne

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        raw = mne.io.read_raw_edf(path, preload=True, verbose="ERROR")
    if int(round(raw.info["sfreq"])) != sp["fs"]:
        raise ValueError(f"{path}: sampling rate {raw.info['sfreq']}")
    names = [n.strip(". ").upper() for n in raw.ch_names]
    data, bad = clean(raw.get_data(picks=[names.index(n) for n in ("C3", "CZ", "C4")]))
    cues = []
    for onset, desc in zip(raw.annotations.onset, raw.annotations.description):
        if desc in ("T1", "T2"):
            cues.append((int(round(onset * sp["fs"])), 0 if desc == "T1" else 1))
    feats = features(data, sp)
    return {"feats": feats, "valid": tick_valid(bad, sp, len(feats)), "cues": cues, "replaced": int(bad.sum())}


def run_physionet(files, subject, check_ticks):
    sp = spec(160)
    tick, fs = sp["tick"], sp["fs"]
    who = f"S{subject:03d}"
    wanted = {r: f"{who}r{r:02d}.edf".lower() for r in PHYSIONET_TRAIN_RUNS + (PHYSIONET_TEST_RUN,)}
    if any(name not in files for name in wanted.values()):
        return {"participant": who, "error": "recordings missing"}
    runs = {r: load_physionet(files[name], sp) for r, name in wanted.items()}
    sets = [training_rows(runs[r]["feats"], runs[r]["valid"], runs[r]["cues"], [], set(), sp) for r in PHYSIONET_TRAIN_RUNS]
    x, y = np.concatenate([s[0] for s in sets]), np.concatenate([s[1] for s in sets])
    if len(x) < 20 or len(set(y.tolist())) < 2:
        return {"participant": who, "error": f"only {len(x)} training rows"}
    model = w3_bci.make_model(SEED).fit(x, y)
    test = runs[PHYSIONET_TEST_RUN]
    acc, n_trials = trial_accuracy(model, test["feats"], test["valid"], test["cues"], [], set(), sp)
    c, rate = control(model, test["feats"], sp)
    keep = np.zeros(len(c), dtype=bool)
    keep[sp["window"] // tick + SMOOTH:] = True            # after the warm-up of the window and of the smoothing
    in_window = int(keep.sum())
    keep &= test["valid"]
    imagery = np.zeros(len(c), dtype=bool)
    for s, _ in test["cues"]:
        imagery[s // tick:(s + int(PHYSIONET_IMAGERY_S * fs)) // tick] = True
    res = evaluate(c, rate, keep, imagery, check_ticks)
    res.update(participant=who, train=f"runs {list(PHYSIONET_TRAIN_RUNS)}", test=f"run {PHYSIONET_TEST_RUN}", train_rows=int(len(x)),
               held_out_trial_accuracy=acc, held_out_trials=n_trials, channels="C3, Cz, C4 by name",
               replaced_samples={str(r): runs[r]["replaced"] for r in runs}, ticks_left_out=in_window - int(keep.sum()))
    return res


# ---------------------------------------------------------------- summary

def pct(x, digits=1):
    return "n/a" if x is None else f"{100 * x:.{digits}f}%"


def dataset_summary(rows):
    """Medians, ranges and the replication verdicts of one data set."""
    good = [r for r in rows if "error" not in r]
    if not good:
        return None
    vary = [r for r in good if r["confidence_quantiles"][-1] - r["confidence_quantiles"][0] >= FLAT_SPREAD]
    out = {"participants": len(good), "flat": [r["participant"] for r in good if r not in vary],
           "median_all": [statistics.median(r["designs"][i]["eligible_share"] for r in good) for i in range(len(DESIGNS))]}
    if vary:
        out["median_varying"] = [statistics.median(r["designs"][i]["eligible_share"] for r in vary) for i in range(len(DESIGNS))]
        out["min_varying"] = [min(r["designs"][i]["eligible_share"] for r in vary) for i in range(len(DESIGNS))]
        out["max_varying"] = [max(r["designs"][i]["eligible_share"] for r in vary) for i in range(len(DESIGNS))]
        out["replicates"] = [bool(lo - 0.05 <= round(100 * m, 1) <= hi + 0.05) for m, (lo, hi) in zip(out["median_varying"], ORIGINAL_RANGE)]
    out["cross_check_disagreements"] = sum(x["disagreements_lean"] + x["disagreements_pyfuzzylite"] for r in good for x in r["cross_check"])
    out["cross_checks"] = sum(x["ticks_checked"] for r in good for x in r["cross_check"])
    return out


def dataset_table(title, rows, summary):
    out = [f"## {title}", ""]
    for r in rows:
        if "error" in r:
            out.append(f"- {r['participant']}: not evaluated ({r['error']}).")
    if summary is None:
        out.extend(["No participant could be evaluated.", ""])
        return out
    head = " | ".join(f"{c:.2f} {s}" for c, s in DESIGNS)
    out.append("Eligible share of the replayed ticks, by participant and design (input core share and output layout):")
    out.append("")
    out.append(f"| Participant | Held-out accuracy (trials) | Ticks | {head} |")
    out.append("| --- | --- | --- | " + " | ".join("---" for _ in DESIGNS) + " |")
    for r in rows:
        if "error" in r:
            continue
        acc = "n/a" if r["held_out_trial_accuracy"] is None else f"{r['held_out_trial_accuracy']:.2f} ({r['held_out_trials']})"
        out.append(f"| {r['participant']} | {acc} | {r['ticks']:,} | " + " | ".join(pct(d["eligible_share"]) for d in r["designs"]) + " |")
    out.append("| median, all participants |  |  | " + " | ".join(pct(m) for m in summary["median_all"]) + " |")
    if "median_varying" in summary:
        out.append("| **median, varying output** |  |  | " + " | ".join(pct(m) for m in summary["median_varying"]) + " |")
        out.append("| **range, varying output** |  |  | " + " | ".join(f"{100 * a:.1f}–{100 * b:.1f}%" for a, b in zip(summary["min_varying"], summary["max_varying"])) + " |")
        out.append("| original W3: median, varying output |  |  | " + " | ".join(f"{m:.1f}%" for m in ORIGINAL_MEDIAN) + " |")
        out.append("| original W3: range, varying output |  |  | " + " | ".join(f"{a:.1f}–{b:.1f}%" for a, b in ORIGINAL_RANGE) + " |")
        out.append("| median inside the original range? |  |  | " + " | ".join("yes" if v else "no" for v in summary["replicates"]) + " |")
    out.append("")
    out.append(f"Participants whose confidence stays within {FLAT_SPREAD} between its 5th and 95th percentile, left out of the "
               f"varying-output rows: {summary['flat'] or 'none'}.")
    out.append(f"Certificate cross-check against the two engines: {summary['cross_check_disagreements']} disagreements in "
               f"{summary['cross_checks']:,} tick-design checks.")
    good = [r for r in rows if "error" not in r]
    out.append("")
    out.append("During left or right imagery and outside it, median over participants:")
    out.append("")
    out.append("| Ticks | " + head + " |")
    out.append("| --- | " + " | ".join("---" for _ in DESIGNS) + " |")
    for key, label in (("eligible_share_imagery", "left or right imagery"), ("eligible_share_other", "all other ticks")):
        cells = []
        for i in range(len(DESIGNS)):
            vals = [r["designs"][i][key] for r in good if r["designs"][i][key] is not None]
            cells.append(pct(statistics.median(vals)) if vals else "n/a")
        out.append(f"| {label} | " + " | ".join(cells) + " |")
    out.append("")
    out.append("Per participant: " + "; ".join(
        f"{r['participant']} {r['train_rows']} training rows, {r['ticks_left_out']} ticks left out, replaced samples {r['replaced_samples']}, channels {r['channels']}"
        for r in good) + ".")
    out.append("")
    return out


def summarize(result):
    out = ["# E4: EEG replication of the W3 eligibility" + (" (QUICK smoke run, not a result)" if result["quick"] else ""), ""]
    m = result["machine"]
    out.append(f"Machine: {m['host']}, Python {m['python']}. Started {m['time']}. Libraries: {result['versions']}. Nothing is timed.")
    out.append(f"Parameters: {result['parameters']}.")
    out.append("")
    s0 = result.get("step0")
    out.append("## Step 0: the pipeline against w3_bci.py on data set 2b")
    out.append("")
    if not s0:
        out.append("not run")
    else:
        out.append(f"Passed: {s0['passed']}. " + "; ".join(
            f"subject {r['subject']}: " + (r["error"] if "error" in r else f"{r['ticks']:,} ticks ({r['ticks_w3_bci']:,} in w3_bci.py), largest difference {r['max_abs_difference']:.1e}")
            for r in s0["subjects"]) + ".")
    out.append("")
    for key, title in (("graz_2a", "Primary: Graz data set 2a (fit on session T, replay session E)"),
                       ("physionet", "Secondary: PhysioNet EEG Motor Movement/Imagery (fit on runs 4 and 8, replay run 12)")):
        if key in result:
            out.extend(dataset_table(title, result[key]["participants"], result[key].get("summary")))
        elif result.get("notes", {}).get(key):
            out.extend([f"## {title}", "", result["notes"][key], ""])
    return "\n".join(out)


def save(result, out_dir):
    with open(os.path.join(out_dir, "e4.json"), "w") as fh:
        json.dump(result, fh, indent=1)
    with open(os.path.join(out_dir, "e4_summary.md"), "w") as fh:
        fh.write(summarize(result))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, help="new results directory (must not exist)")
    ap.add_argument("--data-dir", default=os.path.join(ROOT, "inputs", "bci-competition-iv-2b", "dataset"))
    ap.add_argument("--replication-dir", default=os.path.join(ROOT, "inputs", "replication"))
    ap.add_argument("--work-dir", default=os.path.join(ROOT, ".cache", "graz-2a"), help="where the 2a archives are unpacked")
    ap.add_argument("--lock", default=os.path.join(ROOT, "timed.lock"))
    ap.add_argument("--core", type=int, default=1, help="CPU to pin to (-1: do not pin)")
    ap.add_argument("--quick", action="store_true", help="smoke run with one participant per data set; not a result")
    args = ap.parse_args()

    cfg = {"CHECK_SUBJECTS_2B": CHECK_SUBJECTS_2B, "GRAZ_SUBJECTS": GRAZ_SUBJECTS, "PHYSIONET_SUBJECTS": PHYSIONET_SUBJECTS,
           "CHECK_TICKS": CHECK_TICKS}
    if args.quick:
        cfg.update(QUICK)
    lock = sc.take_lock(args.lock)                 # not timed, but it must not run next to a timed job
    sc.new_output_dir(args.out)
    pinned = sc.pin(args.core)
    result = {"experiment": "E4", "quick": bool(args.quick), "machine": sc.machine(pinned),
              "versions": sc.versions(["pyfuzzylite", "numpy", "scipy", "scikit-learn", "mne"]),
              "parameters": {"SEED": SEED, "BANDS": [list(b) for b in BANDS], "TRAIN_OFFSETS_S": list(TRAIN_OFFSETS_S), "SMOOTH_TICKS": SMOOTH,
                             "GRAZ_IMAGERY_S": GRAZ_IMAGERY_S, "PHYSIONET_IMAGERY_S": PHYSIONET_IMAGERY_S, "GUARD_S": GUARD_S,
                             "FLAT_SPREAD": FLAT_SPREAD, **{k: (list(v) if isinstance(v, tuple) else v) for k, v in cfg.items()}},
              "notes": {}}
    log(f"E4 {'QUICK ' if args.quick else ''}on {result['machine']['host']}")

    result["step0"] = step0(args.data_dir, cfg["CHECK_SUBJECTS_2B"])
    save(result, args.out)
    if not result["step0"]["passed"]:
        result["notes"]["graz_2a"] = result["notes"]["physionet"] = "Not run: step 0 did not pass."
        save(result, args.out)
        lock.close()
        raise SystemExit("step 0 did not pass: the parameterised pipeline does not reproduce w3_bci.py; E4 stops here")
    # The cross-check compares pyfuzzylite with a certificate that counts a rule as active above zero.
    # Its shipped threshold of 1e-5 could produce a disagreement that is not a certificate error.
    fl.lib.abs_tolerance = 0.0
    result["parameters"]["cross_check_firing_threshold"] = 0.0

    graz = os.path.join(args.replication_dir, "graz-2a")
    gdf_zip, lab_zip = os.path.join(graz, "BCICIV_2a_gdf.zip"), os.path.join(graz, "true_labels_2a.zip")
    if os.path.exists(gdf_zip):
        gdf = unzip_flat(gdf_zip, ".gdf", args.work_dir)
        labels = unzip_flat(lab_zip, ".mat", args.work_dir) if os.path.exists(lab_zip) else {}
        rows = []
        for subject in cfg["GRAZ_SUBJECTS"]:
            try:
                rows.append(run_2a(gdf, labels, subject, cfg["CHECK_TICKS"]))
            except Exception as ex:                     # one unreadable recording must not stop the others
                rows.append({"participant": f"A{subject:02d}", "error": f"{type(ex).__name__}: {ex}"})
            r = rows[-1]
            log(f"2a {r['participant']}: " + (r["error"] if "error" in r else
                f"accuracy {r['held_out_trial_accuracy']}, {r['ticks']} ticks, eligible " + " ".join(pct(d['eligible_share']) for d in r['designs'])))
            result["graz_2a"] = {"participants": rows, "summary": dataset_summary(rows)}
            save(result, args.out)
    else:
        result["notes"]["graz_2a"] = f"Not run: {gdf_zip} not found."

    files = find_files(os.path.join(args.replication_dir, "physionet-eegmmidb"), ".edf")
    if files:
        rows = []
        for subject in cfg["PHYSIONET_SUBJECTS"]:
            try:
                rows.append(run_physionet(files, subject, cfg["CHECK_TICKS"]))
            except Exception as ex:
                rows.append({"participant": f"S{subject:03d}", "error": f"{type(ex).__name__}: {ex}"})
            r = rows[-1]
            log(f"PhysioNet {r['participant']}: " + (r["error"] if "error" in r else
                f"accuracy {r['held_out_trial_accuracy']}, {r['ticks']} ticks, eligible " + " ".join(pct(d['eligible_share']) for d in r['designs'])))
            result["physionet"] = {"participants": rows, "summary": dataset_summary(rows)}
            save(result, args.out)
    else:
        result["notes"]["physionet"] = "Not run: no EDF recordings found."
    result["finished"] = time.strftime("%Y-%m-%d %H:%M:%S %z")
    save(result, args.out)
    lock.close()
    log(f"finished; read {os.path.join(args.out, 'e4_summary.md')}")


if __name__ == "__main__":
    main()
