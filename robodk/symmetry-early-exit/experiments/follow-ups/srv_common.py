"""Shared helpers for the timed scripts (Linux).

One lock for all timed work, CPU pinning, a record of the machine, a record of what else ran during
each timed interval, and the bootstrap used for every interval.  Standard library only.
"""
from __future__ import annotations

import fcntl
import os
import platform
import random
import statistics
import sys
import time

HZ = os.sysconf("SC_CLK_TCK") if hasattr(os, "sysconf") else 100
THREAD_VARS = ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS")
SEED = 20261118


def single_thread_env():
    """One numeric thread.  Call before NumPy is imported."""
    for var in THREAD_VARS:
        os.environ[var] = "1"


def new_output_dir(path):
    """Results always go to a directory that does not exist yet."""
    if os.path.exists(path):
        raise SystemExit(f"{path} already exists; results are never overwritten, choose a new --out")
    os.makedirs(path)
    return path


def take_lock(path):
    """Exclusive lock shared by every timed job (the shell wrappers use flock on the same file)."""
    fh = open(path, "a+")
    try:
        fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        fh.seek(0)
        raise SystemExit(f"another timed job holds {path}: {fh.read().strip() or 'no details'}; not starting")
    fh.seek(0)
    fh.truncate()
    fh.write(f"pid {os.getpid()} {os.path.basename(sys.argv[0])} started {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
    fh.flush()
    return fh  # keep the handle open for the life of the process


def pin(core):
    """Pin this process to one CPU; returns the resulting affinity, or a note when it cannot."""
    if core is None or core < 0 or not hasattr(os, "sched_setaffinity"):
        return "not pinned"
    try:
        os.sched_setaffinity(0, {core})
    except OSError as ex:
        return f"not pinned ({ex})"
    return sorted(os.sched_getaffinity(0))


def _read(path):
    try:
        with open(path) as fh:
            return fh.read().strip()
    except OSError:
        return None


def loadavg():
    text = _read("/proc/loadavg")
    return [float(v) for v in text.split()[:3]] if text else None


def cpu_times():
    """Jiffies per CPU from /proc/stat: user, nice, system, idle, iowait, irq, softirq, steal."""
    out = {}
    text = _read("/proc/stat") or ""
    for line in text.splitlines():
        if line.startswith("cpu"):
            parts = line.split()
            out[parts[0]] = [int(v) for v in parts[1:9]]
    return out


def proc_table():
    """CPU jiffies used so far by every visible process: {pid: (name, utime + stime, start time)}."""
    tab = {}
    try:
        names = os.listdir("/proc")
    except OSError:
        return tab
    for name in names:
        if not name.isdigit():
            continue
        try:
            with open(f"/proc/{name}/stat") as fh:
                s = fh.read()
            right = s.rindex(")")
            fields = s[right + 2:].split()
            tab[int(name)] = (s[s.index("(") + 1:right], int(fields[11]) + int(fields[12]), int(fields[19]))
        except (OSError, ValueError, IndexError):
            continue
    return tab


def machine(core_note):
    cpuinfo = _read("/proc/cpuinfo") or ""
    lines = cpuinfo.splitlines()
    n = os.cpu_count() or 0
    return {
        "host": platform.node(), "platform": platform.platform(), "python": sys.version.split()[0],
        "logical_cpus": n, "pinned_to": core_note, "clk_tck": HZ,
        "time": time.strftime("%Y-%m-%d %H:%M:%S %z"),
        "cpu_model": sorted({ln.split(":", 1)[1].strip() for ln in lines if ln.startswith("model name")}),
        "cpu_mhz": [ln.split(":", 1)[1].strip() for ln in lines if ln.startswith("cpu MHz")],
        "virtualised": any(ln.startswith("flags") and " hypervisor" in ln for ln in lines),
        "dmi_vendor": _read("/sys/devices/virtual/dmi/id/sys_vendor"),
        "dmi_product": _read("/sys/devices/virtual/dmi/id/product_name"),
        "smt_siblings": {f"cpu{k}": _read(f"/sys/devices/system/cpu/cpu{k}/topology/thread_siblings_list") for k in range(n)},
        "cpufreq_governor": _read("/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor"),
        "clocksource": _read("/sys/devices/system/clocksource/clocksource0/current_clocksource"),
        "loadavg": loadavg(),
        "thread_env": {v: os.environ.get(v) for v in THREAD_VARS},
    }


def versions(names):
    from importlib import metadata

    out = {}
    for name in names:
        try:
            out[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            out[name] = None
    return out


def snapshot():
    return {"mono": time.perf_counter(), "own_cpu": time.process_time(), "loadavg": loadavg(),
            "cpu": cpu_times(), "procs": proc_table()}


def interval(a, b, top=5):
    """What the machine did between two snapshots: busy and steal share per CPU, the share of the
    wall time this process was on a CPU, and the other processes that used most CPU time."""
    wall = b["mono"] - a["mono"]
    out = {"seconds": round(wall, 3),
           "own_cpu_share_of_wall": round((b["own_cpu"] - a["own_cpu"]) / wall, 4) if wall > 0 else None,
           "loadavg_start": a["loadavg"], "loadavg_end": b["loadavg"], "cpus": {}}
    for name, after in b["cpu"].items():
        before = a["cpu"].get(name)
        if before is None:
            continue
        d = [y - x for x, y in zip(before, after)]
        total = sum(d)
        if total > 0:
            out["cpus"][name] = {"busy": round(1.0 - (d[3] + d[4]) / total, 4), "steal": round(d[7] / total, 4)}
    me = os.getpid()
    used = []
    for pid, (comm, t1, born) in b["procs"].items():
        if pid == me:
            continue
        prev = a["procs"].get(pid)
        # the same process keeps its start time; kernel workers change their name all the time
        t0 = prev[1] if prev is not None and prev[2] == born else 0
        if t1 > t0:
            used.append(((t1 - t0) / HZ, comm))
    used.sort(reverse=True)
    out["other_processes_cpu_seconds"] = round(sum(u for u, _ in used), 3)
    out["busiest_other_processes"] = [{"name": c, "cpu_seconds": round(u, 3)} for u, c in used[:top]]
    return out


def wait_quiet(limit=0.05, window=5.0, max_wait=600.0):
    """Wait until everything else uses less than `limit` of the machine over `window` seconds.

    This process sleeps while it measures, so the busy share is that of the other processes plus
    steal.  After `max_wait` seconds the job starts anyway and the record says the machine was busy.
    """
    readings = []
    deadline = time.monotonic() + max_wait
    while True:
        a = cpu_times().get("cpu")
        time.sleep(window)
        b = cpu_times().get("cpu")
        if not a or not b:
            return {"limit": limit, "window_s": window, "readings": [], "quiet": None}
        d = [y - x for x, y in zip(a, b)]
        total = sum(d)
        busy = 1.0 - (d[3] + d[4]) / total if total > 0 else 0.0
        readings.append(round(busy, 4))
        if busy < limit or time.monotonic() >= deadline:
            return {"limit": limit, "window_s": window, "readings": readings, "quiet": busy < limit}


# ---------------------------------------------------------------- statistics

def five(xs):
    """Minimum, lower quartile, median, upper quartile, maximum."""
    xs = sorted(xs)
    if len(xs) < 2:
        return [xs[0]] * 5 if xs else []
    q = statistics.quantiles(xs, n=4, method="inclusive")
    return [xs[0], q[0], q[1], q[2], xs[-1]]


def ratio_of_medians(a, b):
    return statistics.median(a) / statistics.median(b)


def saving_of_tick(base, variant, rest):
    """Share of the whole tick (base stage + rest of the tick) removed by using the variant."""
    return (statistics.median(base) - statistics.median(variant)) / (statistics.median(base) + statistics.median(rest))


def boot(stat, columns, seed=SEED, n=10000):
    """stat(*columns) with a 95% percentile interval.  The columns are per-repeat times taken in the
    same repeats, and whole repeats are resampled (the method of the package's summarize.py)."""
    k = len(columns[0])
    if any(len(c) != k for c in columns) or k == 0:
        return None
    point = stat(*columns)
    if k < 5:
        return [point, None, None]
    rng = random.Random(seed)
    vals = []
    for _ in range(n):
        idx = [rng.randrange(k) for _ in range(k)]
        vals.append(stat(*[[col[i] for i in idx] for col in columns]))
    vals.sort()
    return [point, vals[int(0.025 * n)], vals[int(0.975 * n) - 1]]


def fmt(r, unit="x", scale=1.0, digits=2):
    if r is None:
        return "n/a"
    point, lo, hi = r
    if lo is None:
        return f"{scale * point:.{digits}f}{unit}"
    return f"{scale * point:.{digits}f}{unit} [{scale * lo:.{digits}f}, {scale * hi:.{digits}f}]"


if __name__ == "__main__":
    # python srv_common.py machine            print the machine record as JSON
    # python srv_common.py loadlog FILE PID   one JSON line per minute while PID is alive
    import json

    if len(sys.argv) >= 2 and sys.argv[1] == "machine":
        print(json.dumps(machine("see the job's own record"), indent=1))
    elif len(sys.argv) == 4 and sys.argv[1] == "loadlog":
        target = int(sys.argv[3])
        before = snapshot()
        while True:
            time.sleep(60)
            after = snapshot()
            row = interval(before, after)
            row["time"] = time.strftime("%Y-%m-%d %H:%M:%S")
            with open(sys.argv[2], "a") as fh:
                fh.write(json.dumps(row) + "\n")
            before = after
            try:
                os.kill(target, 0)
            except OSError:
                break
    else:
        raise SystemExit("usage: srv_common.py machine | loadlog FILE PID")
