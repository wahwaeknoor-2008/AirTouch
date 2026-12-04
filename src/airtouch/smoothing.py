"""Smoothing filters that stop the cursor from shaking.

Hand tracking is slightly noisy: even a perfectly still fingertip is reported
a pixel or two away from where it was in the previous frame.  If we moved the
cursor straight to every reported position it would jitter.  A smoother mixes
each new measurement with the previous result so the output is steadier.
"""

from __future__ import annotations

import math
from typing import Optional, Tuple


def _check_smoothing(value: float) -> float:
    if not 0.0 <= value <= 0.95:
        raise ValueError(f"smoothing must be between 0.0 and 0.95, got {value}")
    return float(value)


class ExponentialSmoother:
    """Smooths a single number with an exponential moving average.

    ``smoothing`` is how much of the *old* value is kept: 0.0 means no
    smoothing at all, and 0.9 means very smooth (but slower to react).
    """

    def __init__(self, smoothing: float = 0.5) -> None:
        self._smoothing = _check_smoothing(smoothing)
        self._value: Optional[float] = None

    @property
    def smoothing(self) -> float:
        return self._smoothing

    @smoothing.setter
    def smoothing(self, value: float) -> None:
        self._smoothing = _check_smoothing(value)

    def update(self, sample: float) -> float:
        """Feed in a new measurement and get the smoothed value back."""
        if self._value is None:
            self._value = float(sample)
        else:
            self._value += (1.0 - self._smoothing) * (sample - self._value)
        return self._value

    def reset(self) -> None:
        """Forget the history (the next sample is passed through unchanged)."""
        self._value = None


class PointSmoother:
    """Adaptive smoothing for a 2D screen position.

    The idea:
      * When the hand moves **slowly**, smooth heavily - this removes jitter
        exactly when you are trying to aim precisely.
      * When the hand moves **fast**, smooth very little - the cursor keeps
        up with you and does not feel laggy.
      * Tiny movements below ``deadzone`` pixels are ignored completely.

    Args:
        smoothing: 0.0 (off) to 0.95 (very heavy).  Used for slow movement.
        deadzone: Movements smaller than this many pixels are ignored.
        fast_distance: A step at least this many pixels long counts as
            "fast" and is followed almost without smoothing.
    """

    def __init__(
        self,
        smoothing: float = 0.6,
        deadzone: float = 2.0,
        fast_distance: float = 150.0,
    ) -> None:
        if deadzone < 0:
            raise ValueError("deadzone must not be negative")
        if fast_distance <= 0:
            raise ValueError("fast_distance must be greater than zero")
        self._smoothing = _check_smoothing(smoothing)
        self.deadzone = float(deadzone)
        self.fast_distance = float(fast_distance)
        self._last: Optional[Tuple[float, float]] = None

    @property
    def smoothing(self) -> float:
        return self._smoothing

    @smoothing.setter
    def smoothing(self, value: float) -> None:
        self._smoothing = _check_smoothing(value)

    def update(self, x: float, y: float) -> Tuple[float, float]:
        """Feed in a raw position and get the smoothed position back."""
        if self._last is None:
            self._last = (float(x), float(y))
            return self._last

        last_x, last_y = self._last
        dx, dy = x - last_x, y - last_y
        distance = math.hypot(dx, dy)

        # Ignore tiny movements: this is what keeps a resting hand still.
        if distance < self.deadzone:
            return self._last

        # How much of the new measurement to accept this frame (0..1).
        slow_alpha = 1.0 - self._smoothing
        speed = min(distance / self.fast_distance, 1.0)
        alpha = slow_alpha + (1.0 - slow_alpha) * speed

        self._last = (last_x + alpha * dx, last_y + alpha * dy)
        return self._last

    def reset(self) -> None:
        """Forget the history (the next position is passed through unchanged)."""
        self._last = None
