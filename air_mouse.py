#!/usr/bin/env python3
"""Start AirTouch:  python air_mouse.py

This small launcher lets you run the project straight from the cloned
repository without installing it first.  It adds the ``src`` folder to
Python's import path and then starts the real program.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from airtouch.cli import main  # noqa: E402  (must come after the path tweak)

if __name__ == "__main__":
    sys.exit(main())
