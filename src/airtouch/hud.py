"""Data describing what the on-screen display should show.

Keeping this in its own tiny module (with no OpenCV import) means the cursor
logic can report its status without depending on the drawing code.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional, Tuple


class Status(Enum):
    """The big status word shown on the camera preview."""

    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    LEFT_CLICK = "LEFT CLICK"
    RIGHT_CLICK = "RIGHT CLICK"
    DRAGGING = "DRAGGING"
    SCROLLING = "SCROLLING"
    NO_HAND = "NO HAND DETECTED"


@dataclass
class HudState:
    """Everything the overlay needs to draw one frame."""

    status: Status = Status.NO_HAND
    gesture_name: str = "NO_HAND"
    tracking: bool = False
    cursor_state: str = "OFF"
    cursor_position: Tuple[int, int] = (0, 0)
    fps: float = 0.0
    sensitivity: float = 1.0
    smoothing: float = 0.6
    scroll_sensitivity: float = 250.0
    active_region: Tuple[float, float, float, float] = (0.15, 0.15, 0.85, 0.85)
    dry_run: bool = False
    show_help: bool = False
    show_debug: bool = False
    pinch_index: Optional[float] = None
    pinch_middle: Optional[float] = None
    notice: str = ""
