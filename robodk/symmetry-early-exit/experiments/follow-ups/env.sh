# Sourced by every wrapper of the follow-up experiments.  Keeps every cache and configuration file
# inside ROOT, so nothing is written elsewhere on a shared machine.
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
# In a shell that is not bash, BASH_SOURCE is empty and ROOT would point somewhere else: stop before writing.
[ -f "$ROOT/experiments/follow-ups/env.sh" ] || { echo "source experiments/follow-ups/env.sh from bash"; return 1 2>/dev/null || exit 1; }
export ROOT
export PIP_CACHE_DIR="$ROOT/.cache/pip"
export UV_CACHE_DIR="$ROOT/.cache/uv"
export UV_PYTHON_INSTALL_DIR="$ROOT/.python"
export MPLCONFIGDIR="$ROOT/.cache/matplotlib"
export MNE_DONTWRITE_HOME=true
mkdir -p "$ROOT/.cache" "$ROOT/out"
if [ -f "$ROOT/venv/bin/activate" ]; then
  # shellcheck disable=SC1091
  . "$ROOT/venv/bin/activate"
fi
