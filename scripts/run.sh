#!/usr/bin/env bash
# Start AirTouch using the virtual environment created by scripts/setup.sh.
#   bash scripts/run.sh            # normal
#   bash scripts/run.sh --dry-run  # any option is passed through to AirTouch
set -euo pipefail
cd "$(dirname "$0")/.."

if [ ! -f venv/bin/activate ]; then
    echo "No virtual environment found. Run:  bash scripts/setup.sh"
    exit 1
fi

# shellcheck disable=SC1091
source venv/bin/activate
exec python air_mouse.py "$@"
