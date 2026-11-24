#!/usr/bin/env bash
# Build the Python environment of the follow-up experiments inside ROOT (ROOT/venv).
# It installs nothing system-wide and needs no root.  Run once:
#
#   bash experiments/follow-ups/env_setup.sh
#
# The earlier runs used Python 3.13 with the ten library versions of
# experiments/reference/requirements-reference.txt, so this script asks for the same.
#   PYTHON=/path/to/python3.13   use this interpreter
# Without PYTHON it takes python3.13 from the PATH, or lets uv fetch a private Python 3.13 into
# ROOT/.python when uv is installed.  With neither it stops and says what is missing.
set -u
. "$(dirname "$0")/env.sh"
REQ="$ROOT/experiments/reference/requirements-reference.txt"
mkdir -p "$ROOT/out/env"
LOG="$ROOT/out/env/setup-$(date +%Y%m%d-%H%M%S).log"

{
  echo "== system"
  uname -srm
  (. /etc/os-release 2>/dev/null && echo "$PRETTY_NAME") || true
  echo "== tools"
  for t in python3.13 python3.12 python3.11 python3 uv cc gcc taskset flock; do
    printf '%s: ' "$t"; command -v "$t" || echo missing
  done
  python3 --version 2>&1 || true
  (cc --version 2>&1 | head -1) || true
  echo "== disk"
  df -h "$ROOT" | tail -1
} 2>&1 | tee "$LOG"

if [ ! -f "$REQ" ]; then echo "missing $REQ: copy experiments/reference first" | tee -a "$LOG"; exit 2; fi

if [ ! -x "$ROOT/venv/bin/python" ]; then
  PY=${PYTHON:-}
  if [ -z "$PY" ] && command -v python3.13 >/dev/null 2>&1; then PY=python3.13; fi
  if [ -n "$PY" ]; then
    echo "creating venv with $PY ($($PY --version 2>&1))" | tee -a "$LOG"
    # a half-built venv is removed, so that the next run starts again instead of accepting it
    "$PY" -m venv "$ROOT/venv" >> "$LOG" 2>&1 || { rm -rf "$ROOT/venv"; echo "could not create the venv, see $LOG"; exit 2; }
    "$ROOT/venv/bin/python" -m pip install -q --upgrade pip >> "$LOG" 2>&1
    "$ROOT/venv/bin/python" -m pip install -q -r "$REQ" >> "$LOG" 2>&1 || { rm -rf "$ROOT/venv"; echo "pip install failed, see $LOG"; exit 2; }
  elif command -v uv >/dev/null 2>&1; then
    echo "creating venv with uv and a private Python 3.13" | tee -a "$LOG"
    uv venv --python 3.13 "$ROOT/venv" >> "$LOG" 2>&1 || { rm -rf "$ROOT/venv"; echo "uv could not create the venv, see $LOG"; exit 2; }
    uv pip install --python "$ROOT/venv/bin/python" -r "$REQ" pip >> "$LOG" 2>&1 || { rm -rf "$ROOT/venv"; echo "uv pip install failed, see $LOG"; exit 2; }
  else
    echo "No python3.13 and no uv on this machine. Options, none of which needs root:" | tee -a "$LOG"
    echo "  - put a uv binary on the PATH (it downloads a private Python into $ROOT/.python), or" | tee -a "$LOG"
    echo "  - rerun with PYTHON=/path/to/another/python3 and record the version as a deviation." | tee -a "$LOG"
    exit 2
  fi
fi

"$ROOT/venv/bin/python" -VV 2>&1 | tee -a "$LOG"
"$ROOT/venv/bin/python" -m pip freeze > "$ROOT/out/env/pip_freeze.txt" 2>> "$LOG" \
  || uv pip freeze --python "$ROOT/venv/bin/python" > "$ROOT/out/env/pip_freeze.txt" 2>> "$LOG"
"$ROOT/venv/bin/python" "$ROOT/experiments/follow-ups/srv_common.py" machine > "$ROOT/out/env/machine.json" 2>> "$LOG"
echo "== exact versions asked for" | tee -a "$LOG"
while read -r line; do
  [ -z "$line" ] && continue
  if grep -qix "$line" "$ROOT/out/env/pip_freeze.txt"; then echo "ok      $line"; else echo "DIFFERS $line"; fi
done < "$REQ" | tee -a "$LOG"
echo "environment ready: $ROOT/venv (log $LOG, versions in $ROOT/out/env/pip_freeze.txt)"
