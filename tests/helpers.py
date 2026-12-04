"""Shared test helpers: synthetic hands and a fake mouse.

Tests never need a webcam.  Instead we build a hand out of 21 hand-picked
coordinates.  Run any test file directly or use:

    python -m unittest discover -s tests -v      (built in, nothing to install)
    pytest                                       (if you have pytest installed)
"""

import sys
from pathlib import Path

# Make ``import airtouch`` work even when the package is not pip-installed.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np  # noqa: E402

from airtouch.landmarks import HandLandmarks, Landmark  # noqa: E402
from airtouch.mouse_backend import MouseButton  # noqa: E402

PALM = 0.20  # wrist -> middle knuckle distance used by the synthetic hand

# Knuckle (MCP) positions relative to the wrist.  x grows right, y grows DOWN,
# so a negative y means "up the image" - the way a raised hand points.
_MCP = {
    "index": (-0.04, -0.19),
    "middle": (0.00, -0.20),
    "ring": (0.04, -0.19),
    "pinky": (0.075, -0.17),
}
# Lengths of the three finger segments (knuckle->middle joint->upper joint->tip).
_SEGMENTS = {
    "index": (0.09, 0.05, 0.04),
    "middle": (0.10, 0.055, 0.045),
    "ring": (0.09, 0.05, 0.04),
    "pinky": (0.07, 0.04, 0.035),
}
_BASE_INDEX = {
    "index": Landmark.INDEX_FINGER_MCP,
    "middle": Landmark.MIDDLE_FINGER_MCP,
    "ring": Landmark.RING_FINGER_MCP,
    "pinky": Landmark.PINKY_MCP,
}
_TIP_INDEX = {
    "index": Landmark.INDEX_FINGER_TIP,
    "middle": Landmark.MIDDLE_FINGER_TIP,
}
_THUMB_OPEN = [(-0.05, -0.03), (-0.09, -0.08), (-0.12, -0.12), (-0.15, -0.16)]
_THUMB_FOLDED = [(-0.05, -0.03), (-0.03, -0.07), (-0.01, -0.10), (0.00, -0.12)]


def make_hand(
    index=True,
    middle=True,
    ring=True,
    pinky=True,
    *,
    thumb="open",
    pinch=None,
    pinch_distance=0.10,
    scale=1.0,
    wrist=(0.5, 0.8),
    aspect_ratio=1.0,
):
    """Build a synthetic hand.

    Args:
        index, middle, ring, pinky: True = finger straight, False = curled.
        thumb: "open" or "folded".
        pinch: None, "index" or "middle" - puts the thumb tip next to that fingertip.
        pinch_distance: thumb-to-fingertip gap in palm sizes (when pinch is set).
        scale: Resize the hand (simulates moving closer to / further from the camera).
        wrist: Normalised position of the wrist in the image.
        aspect_ratio: Image width / height.
    """
    pts = np.zeros((21, 3), dtype=np.float64)

    thumb_pose = _THUMB_OPEN if thumb == "open" else _THUMB_FOLDED
    for offset, (x, y) in enumerate(thumb_pose):
        pts[Landmark.THUMB_CMC + offset] = (x, y, 0)

    for name, extended in (("index", index), ("middle", middle), ("ring", ring), ("pinky", pinky)):
        mcp = _MCP[name]
        l1, l2, l3 = _SEGMENTS[name]
        if extended:
            pip = (mcp[0], mcp[1] - l1)
            dip = (pip[0], pip[1] - l2)
            tip = (dip[0], dip[1] - l3)
        else:  # curled towards the palm
            pip = (mcp[0], mcp[1] - 0.9 * l1)
            dip = (pip[0], pip[1] + 0.4 * l2)
            tip = (dip[0], dip[1] + 1.0 * l3)
        base = int(_BASE_INDEX[name])
        pts[base] = (*mcp, 0)
        pts[base + 1] = (*pip, 0)
        pts[base + 2] = (*dip, 0)
        pts[base + 3] = (*tip, 0)

    if pinch is not None:
        tip = pts[_TIP_INDEX[pinch]]
        pts[Landmark.THUMB_TIP] = (tip[0] - pinch_distance * PALM, tip[1], 0)

    pts[:, :2] = pts[:, :2] * scale
    pts[:, 0] = pts[:, 0] / aspect_ratio + wrist[0]
    pts[:, 1] = pts[:, 1] + wrist[1]
    return HandLandmarks(points=pts, aspect_ratio=aspect_ratio)


OPEN_HAND = dict()
FIST = dict(index=False, middle=False, ring=False, pinky=False, thumb="folded")
POINTING = dict(middle=False, ring=False, pinky=False, thumb="folded")
PEACE_SIGN = dict(ring=False, pinky=False, thumb="folded")


class RecordingMouse:
    """A fake mouse that remembers everything it was asked to do."""

    def __init__(self, start=(0, 0)):
        self.position = start
        self.events = []

    def get_position(self):
        return self.position

    def set_position(self, x, y):
        self.position = (x, y)
        self.events.append(("move", x, y))

    def press(self, button):
        self.events.append(("press", button))

    def release(self, button):
        self.events.append(("release", button))

    def click(self, button):
        self.events.append(("click", button))

    def scroll(self, dx, dy):
        self.events.append(("scroll", dx, dy))

    # Convenience queries used by the tests ---------------------------------

    def count(self, kind, button=None):
        return sum(
            1 for e in self.events if e[0] == kind and (button is None or e[1] == button)
        )

    def scroll_total(self):
        return sum(e[2] for e in self.events if e[0] == "scroll")

    def without_moves(self):
        return [e for e in self.events if e[0] != "move"]


LEFT = MouseButton.LEFT
RIGHT = MouseButton.RIGHT
