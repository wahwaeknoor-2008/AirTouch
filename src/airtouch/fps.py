"""A tiny frames-per-second counter for the on-screen display."""

from __future__ import annotations

import time
from typing import Optional


class FpsCounter:
    """Measures how many frames per second the main loop is running at.

    Call ``tick()`` once per frame.  The value is smoothed so the number on
    screen does not flicker.
    """

    def __init__(self, smoothing: float = 0.9) -> None:
        if not 0.0 <= smoothing < 1.0:
            raise ValueError("smoothing must be in the range [0, 1)")
        self._smoothing = smoothing
        self._last_time: Optional[float] = None
        self._fps = 0.0

    @property
    def fps(self) -> float:
        """The current smoothed frames-per-second value."""
        return self._fps

    def tick(self, now: Optional[float] = None) -> float:
        """Record that a frame was just processed and return the new FPS."""
        if now is None:
            now = time.monotonic()
        if self._last_time is not None:
            elapsed = now - self._last_time
            if elapsed > 0:
                instant = 1.0 / elapsed
                if self._fps == 0.0:
                    self._fps = instant
                else:
                    self._fps = self._smoothing * self._fps + (1.0 - self._smoothing) * instant
        self._last_time = now
        return self._fps
