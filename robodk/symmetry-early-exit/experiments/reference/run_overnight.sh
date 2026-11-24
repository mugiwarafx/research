#!/usr/bin/env bash
# Runs every experiment unattended and leaves one folder of results with a SUMMARY.md.
#
#   QUICK=1 bash run_overnight.sh     smoke run, about 10 minutes: use it first to check the machine
#   bash run_overnight.sh             full run, 3 to 6 hours on one core (CPU only)
#
# Environment variables (all optional):
#   DATA_DIR   folder with the BCI Competition IV 2b recordings (B0101T.gdf ... B0905E.gdf); W3 is skipped without it
#   OUT        results folder (default: results-<host>-<date>, or results-quick-<host> with QUICK=1)
#   CORE       core to pin the timed steps to; Linux only, ignored where taskset is missing (default 1)
#   ROBODK=1   also time the RoboDK API round trip (RoboDK must already be running; read-only)
#   PYTHON     interpreter used to create the virtual environment (default: newest of python3.13 ... python3)
#   SKIP_SETUP=1  do not create or update the virtual environment (use the active one)
#
# A step that finished is not run again when the script is restarted with the same OUT, so an
# interrupted night can simply be resumed.  A failing step is logged and the run goes on.
set -u
cd "$(dirname "$0")"

HOST=$(hostname -s 2>/dev/null || echo host)
if [ "${QUICK:-0}" = "1" ]; then
  OUT=${OUT:-results-quick-$HOST}
  EX=200; SCAN=200; HI=5; FL_IN=100; FL_REP=3; SK_IN=60; SK_REP=3
  W2_TICKS=1500; W2_REPLAY=200; W2_REP=3
  W3_SUBJECTS="1 4"; W3_CHECK=100; W3_TIME=100; W3_REP=3
  W4_LEAN_CASES=500; W4_LEAN_REP=3; W4_FL_CASES=60; W4_FL_REP=3
else
  OUT=${OUT:-results-$HOST-$(date +%Y%m%d)}
  EX=1500; SCAN=5000; HI=50; FL_IN=1000; FL_REP=30; SK_IN=300; SK_REP=30
  W2_TICKS=20000; W2_REPLAY=1000; W2_REP=30
  W3_SUBJECTS="1 2 3 4 5 6 7 8 9"; W3_CHECK=400; W3_TIME=300; W3_REP=30
  W4_LEAN_CASES=4000; W4_LEAN_REP=30; W4_FL_CASES=300; W4_FL_REP=9
fi
mkdir -p "$OUT/logs"
FAILED=""

# ---- on macOS, keep the machine awake for the duration of this script
if command -v caffeinate >/dev/null 2>&1; then caffeinate -i -w $$ & fi

# ---- Python environment
if [ "${SKIP_SETUP:-0}" != "1" ]; then
  if [ ! -d .venv ]; then
    PY=${PYTHON:-}
    if [ -z "$PY" ]; then
      for cand in python3.13 python3.12 python3.11 python3; do
        if command -v "$cand" >/dev/null 2>&1; then PY=$cand; break; fi
      done
    fi
    echo "creating .venv with $PY ($($PY --version 2>&1))"
    "$PY" -m venv .venv || { echo "could not create the virtual environment"; exit 2; }
  fi
  # shellcheck disable=SC1091
  . .venv/bin/activate
  python -m pip install -q --upgrade pip > "$OUT/logs/setup.log" 2>&1
  python -m pip install -q -r requirements.txt >> "$OUT/logs/setup.log" 2>&1 || { echo "pip install failed, see $OUT/logs/setup.log"; exit 2; }
fi

PIN=""
if command -v taskset >/dev/null 2>&1; then PIN="taskset -c ${CORE:-1}"; fi

# ---- where are the EEG recordings?
if [ -z "${DATA_DIR:-}" ]; then
  for cand in ./dataset ./data ../dataset; do
    if [ -f "$cand/B0101T.gdf" ]; then DATA_DIR=$cand; break; fi
  done
fi

# ---- record the machine
python - "$OUT" "${PIN:-none}" <<'PYEOF'
import json, os, platform, subprocess, sys, time
out, pin = sys.argv[1], sys.argv[2]
def sh(cmd):
    try:
        return subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=20).stdout.strip()
    except Exception as ex:
        return f"unavailable ({ex})"
cpu = sh("sysctl -n machdep.cpu.brand_string") if platform.system() == "Darwin" else sh("grep -m1 'model name' /proc/cpuinfo | cut -d: -f2")
env = {"host": platform.node(), "platform": platform.platform(), "cpu": cpu.strip() or platform.processor(),
       "logical_cpus": os.cpu_count(), "python": sys.version.split()[0], "cc": sh("cc --version | head -1"),
       "pinned_core": pin, "started": time.strftime("%Y-%m-%d %H:%M:%S %z"),
       "load_average": sh("uptime"), "power": sh("pmset -g batt | head -2") if platform.system() == "Darwin" else "n/a"}
json.dump(env, open(os.path.join(out, "env.json"), "w"), indent=1)
open(os.path.join(out, "pip_freeze.txt"), "w").write(sh(f"{sys.executable} -m pip freeze"))
print(json.dumps(env, indent=1))
PYEOF

run_step() {   # run_step <name> <command line>
  local name="$1"; shift
  if [ -f "$OUT/.done_$name" ]; then echo "[skip ] $name (already done)"; return 0; fi
  echo "[$(date '+%H:%M:%S')] start  $name" | tee -a "$OUT/run.log"
  if bash -c "$*" > "$OUT/logs/$name.log" 2>&1; then
    touch "$OUT/.done_$name"
    echo "[$(date '+%H:%M:%S')] done   $name" | tee -a "$OUT/run.log"
  else
    echo "[$(date '+%H:%M:%S')] FAILED $name (see $OUT/logs/$name.log)" | tee -a "$OUT/run.log"
    FAILED="$FAILED $name"
  fi
}

run_step tests        "SYMEXIT_EXAMPLES=$EX python -m pytest -q test_symexit.py"
run_step note_cases   "python check_note_cases.py | tee '$OUT/note_cases.txt'"
run_step grid_bias    "python grid_bias.py | tee '$OUT/grid_bias.txt'"
run_step cbench       "\${CC:-cc} -O2 -Wall -Wextra -o cbench/bench cbench/bench.c -lm && ./cbench/bench --verify > cbench/verify.txt && python cbench/crosscheck.py && $PIN ./cbench/bench | tee '$OUT/cbench.txt'"
run_step w1_corpus    "$PIN python corpus_scan.py --samples $SCAN --hires-checks $HI --out '$OUT/corpus_scan.json'"
run_step w1_corpus_exact "python corpus_scan.py --samples $SCAN --hires-checks 0 --abs-tolerance 0 --out '$OUT/corpus_scan_exact.json'"
run_step pyfuzzylite  "$PIN python fuzzylite_speedup.py --inputs $FL_IN --repeats $FL_REP --out '$OUT/fuzzylite_speedup.json'"
run_step skfuzzy      "$PIN python skfuzzy_cycle.py --inputs $SK_IN --repeats $SK_REP --out '$OUT/skfuzzy_cycle.json'"
run_step w2_loop      "$PIN python w2_closed_loop.py --ticks $W2_TICKS --replay-ticks $W2_REPLAY --repeats $W2_REP --out '$OUT/w2_closed_loop.json'"
run_step w2_loop_exact "python w2_closed_loop.py --ticks $W2_TICKS --repeats 0 --abs-tolerance 0 --out '$OUT/w2_closed_loop_exact.json'"
if [ -n "${DATA_DIR:-}" ] && [ -f "$DATA_DIR/B0101T.gdf" ]; then
  run_step w3_bci     "$PIN python w3_bci.py --data-dir '$DATA_DIR' --subjects $W3_SUBJECTS --check-ticks $W3_CHECK --time-ticks $W3_TIME --repeats $W3_REP --out '$OUT/w3_bci.json'"
else
  echo "[skip ] w3_bci: no recordings found; set DATA_DIR to the folder with B0101T.gdf" | tee -a "$OUT/run.log"
fi
run_step w4_lean      "$PIN python w4_sweep.py --engine lean --cases $W4_LEAN_CASES --repeats $W4_LEAN_REP --out '$OUT/w4_sweep_lean.json'"
run_step w4_fuzzylite "$PIN python w4_sweep.py --engine pyfuzzylite --cases $W4_FL_CASES --repeats $W4_FL_REP --out '$OUT/w4_sweep_pyfuzzylite.json'"
if [ "${ROBODK:-0}" = "1" ]; then
  run_step robodk     "python -m pip install -q robodk; python robodk_probe.py --out '$OUT/robodk_probe.json'"
fi

python summarize.py "$OUT" > "$OUT/logs/summarize.log" 2>&1 || FAILED="$FAILED summarize"
echo "[$(date '+%H:%M:%S')] finished; results in $OUT/ (start with $OUT/SUMMARY.md)" | tee -a "$OUT/run.log"
if [ -n "$FAILED" ]; then
  echo "FAILED steps:$FAILED" | tee -a "$OUT/run.log"
  exit 1
fi
