#!/usr/bin/env bash
# E4 and then E3 on the laptop (macOS), with the same scripts as on the EC2 instance.
# PROTOCOL.md, "Deviations and notes", says what these runs are and how they are reported.
#
#   bash experiments/follow-ups/laptop_e3_e4.sh     start both, detached; the command returns at once
#
# Each experiment runs --quick first and goes on to its full run only when the quick run ends with
# exit 0.  A failure of one experiment does not stop the other.  E4 goes first because nothing in it
# is timed; the timed cell of E3 is the last thing to run.  Results, logs and exit codes go to
# experiments/follow-ups/results/laptop-i9-16cpu-32gb/, with the start time in every name.  Nothing is
# overwritten.
set -u
ROOT=$(cd "$(dirname "$0")/../.." && pwd)   # the folder that holds experiments/
SELF=$ROOT/experiments/follow-ups/laptop_e3_e4.sh
PY=$ROOT/experiments/reference/.venv/bin/python
OUT=$ROOT/experiments/follow-ups/results/laptop-i9-16cpu-32gb

cd "$ROOT" || { echo "folder not found: $ROOT"; exit 1; }

if [ "${1:-}" != "--inner" ]; then
  [ -x "$PY" ] || { echo "virtual environment missing: $PY"; exit 1; }
  [ -f inputs/bci-competition-iv-2b/dataset/B0101T.gdf ] || { echo "2b recordings not found"; exit 1; }
  [ -f inputs/replication/graz-2a/BCICIV_2a_gdf.zip ] || { echo "2a archive not found"; exit 1; }
  mkdir -p "$OUT" "$ROOT/.cache/matplotlib"
  if [ -f "$OUT/.run_pid" ] && kill -0 "$(cat "$OUT/.run_pid")" 2>/dev/null; then
    echo "a run is already in progress (PID $(cat "$OUT/.run_pid")); not starting another one"
    exit 1
  fi
  STAMP=$(date +%Y%m%d-%H%M)
  # caffeinate keeps the machine awake while the run lasts (it cannot help if the lid is closed)
  if command -v caffeinate >/dev/null 2>&1; then KEEP="caffeinate -is"; else KEEP=""; fi
  nohup $KEEP bash "$SELF" --inner "$STAMP" >> "$OUT/run-$STAMP.log" 2>&1 &
  echo "$!" > "$OUT/.run_pid"
  echo "started (PID $!)"
  echo "  results: $OUT"
  echo "  log:     tail -f $OUT/run-$STAMP.log     (Ctrl-C stops the tail, not the run)"
  exit 0
fi

STAMP=$2
export MPLCONFIGDIR=$ROOT/.cache/matplotlib
export MNE_DONTWRITE_HOME=true

now() { date '+%Y-%m-%d %H:%M:%S'; }

# What the Python scripts cannot record on macOS: the machine, and how busy it was.
echo "$(now) start on $(hostname)"
echo "macOS $(sw_vers -productVersion 2>/dev/null), CPU $(sysctl -n machdep.cpu.brand_string 2>/dev/null), $(sysctl -n hw.ncpu 2>/dev/null) logical CPUs"
echo "power: $(pmset -g batt 2>/dev/null | head -1)"
"$PY" --version
shasum -a 256 experiments/follow-ups/e3_cocentred.py experiments/follow-ups/e4_eeg_replication.py experiments/follow-ups/srv_common.py
"$PY" -m pip freeze > "$OUT/pip_freeze-$STAMP.txt" 2>&1

(
  n=0
  while :; do
    echo "$(now) load $(uptime | sed 's/.*load averages*: *//')"
    if [ $((n % 3)) -eq 0 ]; then
      ps -A -c -o pcpu,comm -r 2>/dev/null | sed -n '2,6p' | sed 's/^/    /'
    fi
    n=$((n + 1))
    sleep 20
  done
) >> "$OUT/load-$STAMP.log" 2>&1 &
LOGGER=$!

one() {   # one <name> <script>: the quick run, then the full run if the quick run ended with exit 0
  name=$1
  script=$2
  for kind in quick full; do
    if [ "$kind" = quick ]; then
      dir=$OUT/$name-quick-$STAMP
      flag=--quick
    else
      dir=$OUT/$name-$STAMP
      flag=
    fi
    echo "$(now) $name $kind: start"
    "$PY" "experiments/follow-ups/$script" --out "$dir" $flag > "${dir}.log" 2>&1
    code=$?
    echo "$code" > "${dir}.exit"
    echo "$(now) $name $kind: exit $code"
    [ "$code" -eq 0 ] || return "$code"
  done
}

one e4 e4_eeg_replication.py
E4=$?
one e3 e3_cocentred.py
E3=$?

kill "$LOGGER" 2>/dev/null
echo "$(now) ended: E4 exit $E4, E3 exit $E3"
touch "$OUT/.run_ended-$STAMP"
