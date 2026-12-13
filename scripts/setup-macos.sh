#!/usr/bin/env bash
# Create the Python 3.12 interpreter PyCharm should use on macOS.
# An existing .venv is reused when its interpreter is already 3.12.
# This script does not delete a virtual environment.
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
cd "$root"

python_is_312() {
  local bin="$1"
  [[ -x "$bin" ]] || return 1
  "$bin" - <<'PY'
import sys
raise SystemExit(0 if sys.version_info[:2] == (3, 12) else 1)
PY
}

python_version() {
  "$1" -c 'import sys; print(sys.version.split()[0])' 2>/dev/null || echo "unknown"
}

find_python312() {
  local candidate resolved
  for candidate in \
    python3.12 \
    /opt/homebrew/bin/python3.12 \
    /usr/local/bin/python3.12 \
    /Library/Frameworks/Python.framework/Versions/3.12/bin/python3.12
  do
    if [[ "$candidate" == /* ]]; then
      resolved="$candidate"
    elif command -v "$candidate" >/dev/null 2>&1; then
      resolved="$(command -v "$candidate")"
    else
      continue
    fi
    if python_is_312 "$resolved"; then
      printf '%s\n' "$resolved"
      return 0
    fi
  done
  if command -v python3 >/dev/null 2>&1; then
    resolved="$(command -v python3)"
    if python_is_312 "$resolved"; then
      printf '%s\n' "$resolved"
      return 0
    fi
  fi
  return 1
}

print_python_help() {
  local found=""
  echo "Python 3.12 is required for this setup. No virtual environment was created." >&2
  if command -v python3 >/dev/null 2>&1; then
    found="$(python_version "$(command -v python3)")"
    echo "python3 on PATH is ${found}." >&2
  fi
  cat >&2 <<'EOF'
On macOS:
  brew install python@3.12
  export PATH="/opt/homebrew/opt/python@3.12/bin:$PATH"
Then run: bash scripts/setup-macos.sh

PyCharm should use the interpreter this script prints. Do not point it at
/usr/bin/python3 from the macOS system framework.
EOF
}

if [[ -x .venv/bin/python ]]; then
  if ! python_is_312 .venv/bin/python; then
    echo "Existing .venv uses Python $(python_version .venv/bin/python)." >&2
    echo "This setup expects Python 3.12. The existing environment was not modified and was not deleted." >&2
    echo "Install Python 3.12 with: brew install python@3.12" >&2
    echo "Move .venv aside yourself before creating a new one. This script will not remove it." >&2
    exit 1
  fi
  echo "Reusing existing Python 3.12 virtual environment: $root/.venv"
elif [[ -e .venv ]]; then
  echo ".venv exists but .venv/bin/python is missing. It was not deleted." >&2
  echo "Move .venv aside yourself, then run this script again." >&2
  exit 1
else
  base=""
  if ! base="$(find_python312)"; then
    print_python_help
    exit 1
  fi
  echo "Creating .venv with $base"
  "$base" -m venv .venv
fi

py="$root/.venv/bin/python"
"$py" -m pip install -r requirements.txt -r gateway/requirements.txt
"$py" -m pip check

if "$py" -m pip show docx >/dev/null 2>&1; then
  echo "The PyPI project 'docx' is installed and conflicts with python-docx (from docx import Document)." >&2
  echo "It was not installed by requirements.txt. Remove it yourself if this environment should be repaired." >&2
  exit 1
fi

"$py" - <<'PY'
import fastapi
import numpy
import pandas
import streamlit
from docx import Document

print(
    "root imports ok",
    f"numpy={numpy.__version__}",
    f"pandas={pandas.__version__}",
    f"fastapi={fastapi.__version__}",
)
PY

(
  cd "$root/gateway"
  "$py" -c 'import app.main; print("gateway import ok", app.main.app.title)'
)

echo "PyCharm interpreter: $py"
echo "Working directory for run.py, app.py, and unittest: $root"
echo "Working directory for gateway pytest and uvicorn: $root/gateway"
echo "Copy .env.example to .env before using API keys. Do not commit .env."
