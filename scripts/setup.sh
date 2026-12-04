#!/usr/bin/env bash
# One-command setup for AirTouch on macOS / Linux.
#
#   bash scripts/setup.sh
#
# It will:
#   1. find a supported Python (3.12, 3.11 or 3.10),
#   2. create a virtual environment in ./venv,
#   3. install the dependencies from requirements.txt,
#   4. install AirTouch in editable mode so local scripts can import it,
#   5. download the hand model.
set -euo pipefail

# Always work from the repository root, wherever the script is started from.
cd "$(dirname "$0")/.."

echo "==> Looking for a supported Python (3.10 - 3.12)..."
PYTHON_BIN=""
for candidate in python3.12 python3.11 python3.10 python3; do
    if command -v "$candidate" >/dev/null 2>&1; then
        # Ask the interpreter itself whether its version is supported.
        if "$candidate" -c 'import sys; sys.exit(0 if (3, 10) <= sys.version_info[:2] <= (3, 12) else 1)'; then
            PYTHON_BIN="$candidate"
            break
        fi
    fi
done

if [ -z "$PYTHON_BIN" ]; then
    echo
    echo "ERROR: No supported Python found. AirTouch needs Python 3.10, 3.11 or 3.12"
    echo "       (MediaPipe does not support newer versions yet)."
    echo
    echo "On macOS with Homebrew, install one with:"
    echo "    brew install python@3.12"
    echo "Then run this script again."
    exit 1
fi
echo "    using $("$PYTHON_BIN" --version) ($(command -v "$PYTHON_BIN"))"

if [ ! -d venv ]; then
    echo "==> Creating virtual environment in ./venv ..."
    "$PYTHON_BIN" -m venv venv
else
    echo "==> Virtual environment ./venv already exists - reusing it."
fi

# shellcheck disable=SC1091
source venv/bin/activate

echo "==> Installing dependencies (this can take a few minutes the first time)..."
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -e .

echo "==> Downloading the hand tracking model..."
python air_mouse.py --download-model

cat <<'MSG'

Setup complete!

Next steps:
  1. Activate the environment in every new terminal:   source venv/bin/activate
  2. Try it safely first (does not touch your mouse):  python air_mouse.py --dry-run
  3. Run it for real:                                  python air_mouse.py
  4. Connect the Web app to this Mac:                  see docs/web_pointer_bridge.md

The desktop app needs Camera and Accessibility permissions. The Web companion needs
Accessibility for Terminal and Camera permission for your browser.
See docs/macos_permissions.md and docs/web_pointer_bridge.md.
MSG
