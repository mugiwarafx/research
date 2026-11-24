#!/usr/bin/env bash
# E2: the original W1-W4 pass, unchanged, on the EC2 instance.
#
#   QUICK=1 bash experiments/follow-ups/e2_original_pass.sh     smoke run, about 10 minutes, not a result
#   bash experiments/follow-ups/e2_original_pass.sh             the full pass, 3 to 6 hours on one pinned CPU
#
# It runs experiments/reference/run_overnight.sh with the same inputs and parameters as the laptop run
# (SKIP_SETUP=1, ROBODK=0, the BCI Competition IV 2b recordings).  The only differences are the
# machine, the pinning that run_overnight.sh applies by itself on Linux (taskset, CPU 1), the
# shared lock for timed work, and a per-minute record of what else the machine did.
# Start it detached so that it survives the end of the session:
#
#   nohup bash experiments/follow-ups/e2_original_pass.sh > out/e2.nohup 2>&1 &
#
# RESUME=<results folder name under out/> continues an interrupted pass (finished steps are skipped).
set -u
. "$(dirname "$0")/env.sh"
PKG="$ROOT/experiments/reference"
export DATA_DIR="$ROOT/inputs/bci-competition-iv-2b/dataset"

[ -x "$ROOT/venv/bin/python" ] || { echo "no environment: run experiments/follow-ups/env_setup.sh first"; exit 2; }
[ -f "$DATA_DIR/B0101T.gdf" ] || { echo "recordings not found in $DATA_DIR"; exit 2; }
command -v taskset >/dev/null 2>&1 || echo "warning: no taskset, the timed steps will not be pinned"
command -v cc >/dev/null 2>&1 || echo "warning: no C compiler, the cbench step will be reported as FAILED"

# one timed job at a time on this machine (the Python jobs take the same lock); taken before any folder is made
exec 9>>"$ROOT/timed.lock"
if ! flock -n 9; then echo "another timed job holds $ROOT/timed.lock: $(cat "$ROOT/timed.lock")"; exit 3; fi
echo "pid $$ e2_original_pass.sh started $(date '+%Y-%m-%d %H:%M:%S')" > "$ROOT/timed.lock"

if [ -n "${RESUME:-}" ]; then
  export OUT="$ROOT/out/$RESUME"
  [ -d "$OUT" ] || { echo "nothing to resume in $OUT"; exit 2; }
else
  KIND=original; [ "${QUICK:-0}" = "1" ] && KIND=quick
  export OUT="$ROOT/out/e2-$KIND-$(hostname -s)-$(date +%Y%m%d-%H%M)"
  [ -e "$OUT" ] && { echo "$OUT already exists; results are never overwritten"; exit 2; }
  mkdir -p "$OUT"
fi

[ -f "$OUT/machine.json" ] || python "$ROOT/experiments/follow-ups/srv_common.py" machine > "$OUT/machine.json"
# per-minute record of load, busy and steal share per CPU, and the busiest other processes; kept off CPU 1
LOGGER="python $ROOT/experiments/follow-ups/srv_common.py loadlog $OUT/load.jsonl $$"
# (9>&- : the logger must not inherit the lock, or it would hold it for a minute after the pass ends)
if command -v taskset >/dev/null 2>&1; then taskset -c 0 $LOGGER 9>&- & else $LOGGER 9>&- & fi

cd "$PKG" || exit 2
QUICK=${QUICK:-0} SKIP_SETUP=1 ROBODK=0 CORE=${CORE:-1} bash run_overnight.sh
STATUS=$?
echo "run_overnight.sh ended with status $STATUS at $(date '+%Y-%m-%d %H:%M:%S'); results in $OUT"
exit $STATUS
