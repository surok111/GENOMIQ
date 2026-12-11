#!/usr/bin/env bash
# Create the interpreter PyCharm should use on macOS and Linux.
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
cd "$root"

python3 - << 'PY'
import sys
if sys.version_info < (3, 11):
    raise SystemExit(
        "Python 3.11 or newer is required "
        f"(this interpreter is {sys.version.split()[0]}). "
        "Install Python 3.12 and select .venv/bin/python in PyCharm."
    )
PY

python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt -r gateway/requirements.txt

echo "PyCharm interpreter: $root/.venv/bin/python"
echo "Working directory for run.py and unittest: $root"
echo "Working directory for gateway pytest: $root/gateway"
