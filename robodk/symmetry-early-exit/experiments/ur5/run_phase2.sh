#!/usr/bin/env bash
# Phase 2 of experiments/ur5/PROTOCOL.md on the research instance. Run from bash, with ROOT the copy
# that holds experiments/ and inputs/:
#
#   bash experiments/ur5/run_phase2.sh preflight   machine, load, disk and other timed jobs; changes nothing
#   bash experiments/ur5/run_phase2.sh setup       checks the copied files, builds ROOT/venv, runs the tests and the quick run
#   bash experiments/ur5/run_phase2.sh launch      starts one full run, detached, with its log, PID, marks and exit code
#   bash experiments/ur5/run_phase2.sh status      state of the full run
#
# preflight also runs before the copy exists (bash -s preflight < run_phase2.sh); it then only looks.
# The rules of experiments/follow-ups/README.md hold: one timed job at a time, everything inside ROOT,
# nothing installed system-wide, no service touched.
set -u
MODE=${1:-}
HERE=$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" 2>/dev/null && pwd)
ROOT=$(cd "$HERE/../.." 2>/dev/null && pwd)
PARENT=${RESEARCH_PARENT:-$HOME/rdk-research}

others() {
  # Timed jobs of any copy under PARENT: a held timed.lock, or a running timing script.
  local busy=0
  for f in "$PARENT"/*/timed.lock; do
    [ -e "$f" ] || continue
    if ! flock -n "$f" true 2>/dev/null; then echo "held: $f"; busy=1; fi
  done
  if pgrep -af 'ur5_timing.py|e1_three_variants.py|e2_original_pass|e3_cocentred.py|e4_eeg_replication.py|run_overnight.sh' \
      | grep -v -e pgrep -e run_phase2.sh; then busy=1; fi
  return $busy
}

case "$MODE" in
preflight)
  echo "== host";    hostname; uname -srm; (. /etc/os-release && echo "$PRETTY_NAME")
  echo "== product"; cat /sys/devices/virtual/dmi/id/product_name 2>/dev/null || echo unknown
  echo "== cpu";     nproc; grep -m1 'model name' /proc/cpuinfo | cut -d: -f2-
  echo "== uptime";  uptime
  echo "== load";    cat /proc/loadavg
  echo "== cpu use over 5 s (all CPUs)"
  read -r _ a1 b1 c1 d1 e1 f1 g1 h1 _ < /proc/stat; sleep 5; read -r _ a2 b2 c2 d2 e2 f2 g2 h2 _ < /proc/stat
  busy=$(( (a2+b2+c2+f2+g2+h2) - (a1+b1+c1+f1+g1+h1) )); total=$(( busy + (d2+e2) - (d1+e1) ))
  echo "busy $(( 1000 * busy / (total > 0 ? total : 1) ))/1000, steal $(( 1000 * (h2 - h1) / (total > 0 ? total : 1) ))/1000"
  echo "== memory";  free -m | sed -n 1,2p
  echo "== disk";    df -h "$HOME" | tail -1
  echo "== top processes"; ps -eo pid,user,pcpu,pmem,etime,comm --sort=-pcpu | head -8
  echo "== other timed jobs"; if others; then echo none; fi
  echo "== tools"
  for t in python3.13 python3 uv cc taskset flock setsid sha256sum; do printf '%s: ' "$t"; command -v "$t" || echo missing; done
  ls -d "$PARENT"/*/ 2>/dev/null | sed 's#^#copy: #'
  ;;
setup)
  cd "$ROOT" || exit 2
  echo "== files"; sha256sum --quiet -c BUNDLE.sha256 || { echo "copied files do not match BUNDLE.sha256"; exit 2; }
  echo "all $(wc -l < BUNDLE.sha256) files match"
  echo "== environment"; bash experiments/follow-ups/env_setup.sh || exit 2
  # shellcheck disable=SC1091
  . experiments/follow-ups/env.sh
  export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
  echo "== tests"; python -m pytest -q -p no:cacheprovider experiments/ur5/test_joint_controller.py 2>&1 | tail -3
  [ "${PIPESTATUS[0]}" -eq 0 ] || { echo "tests failed; no quick run"; exit 2; }
  if ! others >/dev/null; then echo "another timed job is running; no quick run"; exit 3; fi
  q=1; while [ -e "out/ur5-phase2-quick-$q" ]; do q=$((q + 1)); done
  echo "== quick run out/ur5-phase2-quick-$q (not a result)"
  python -u experiments/ur5/ur5_timing.py --out "out/ur5-phase2-quick-$q" --quick > "out/ur5-phase2-quick-$q.log" 2>&1
  rc=$?; tail -4 "out/ur5-phase2-quick-$q.log"; echo "quick exit $rc"; exit $rc
  ;;
launch)
  cd "$ROOT" || exit 2
  [ -x venv/bin/python ] || { echo "no venv: run setup first"; exit 2; }
  ls -d out/ur5-phase2-quick-* >/dev/null 2>&1 || { echo "no quick run: run setup first"; exit 2; }
  if ! others; then echo "another timed job is running; nothing started"; exit 3; fi
  for p in out/ur5-phase2-*.run/pid; do
    [ -e "$p" ] && kill -0 "$(cat "$p")" 2>/dev/null && { echo "already running: $p"; exit 3; }
  done
  STAMP=$(date -u +%Y%m%d-%H%M)
  OUT=out/ur5-phase2-$STAMP
  RUN=$OUT.run
  [ -e "$OUT" ] || [ -e "$RUN" ] && { echo "$OUT exists; wait a minute"; exit 3; }
  mkdir -p "$RUN"
  # setsid and nohup detach the run from the SSH session; the marks file records start, end and exit code.
  nohup setsid bash -c '
    . experiments/follow-ups/env.sh
    export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
    echo "start $(date -u +%Y-%m-%dT%H:%M:%SZ) pid $$" >> "$2/marks"
    python -u experiments/ur5/ur5_timing.py --out "$1"
    rc=$?
    echo "end $(date -u +%Y-%m-%dT%H:%M:%SZ) exit $rc" >> "$2/marks"
    echo "$rc" > "$2/exit_code"
  ' run "$OUT" "$RUN" > "$RUN/run.log" 2>&1 < /dev/null &
  echo $! > "$RUN/pid"
  sleep 3
  echo "root $ROOT"; echo "run $OUT"; echo "pid $(cat "$RUN/pid")"; cat "$RUN/marks" 2>/dev/null; tail -3 "$RUN/run.log"
  ;;
status)
  cd "$ROOT" || exit 2
  for r in out/ur5-phase2-*.run; do
    [ -d "$r" ] || continue
    pid=$(cat "$r/pid" 2>/dev/null)
    if kill -0 "$pid" 2>/dev/null; then state=running; else state="stopped, exit $(cat "$r/exit_code" 2>/dev/null || echo unknown)"; fi
    echo "== $r: $state"; cat "$r/marks" 2>/dev/null; tail -3 "$r/run.log"
  done
  cat /proc/loadavg
  ;;
*)
  sed -n 2,12p "$0"; exit 2
  ;;
esac
