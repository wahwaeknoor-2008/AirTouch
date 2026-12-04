"""Converts a fingertip position in the camera image into a screen position.

You do not have to reach the very edge of the camera image to reach the edge
of your screen.  We define an *active region* inside the camera image
(the image minus a margin on every side).  The active region is stretched to
fill the whole screen.  ``sensitivity`` shrinks that region around its centre,
so a higher sensitivity means a smaller hand movement is needed.
"""

from __future__ import annotations

from typing import Tuple

MIN_SENSITIVITY = 0.1
MAX_SENSITIVITY = 5.0


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


class CoordinateMapper:
    """Maps normalised camera coordinates (0..1) to screen pixels."""

    def __init__(
        self,
        screen_width: int,
        screen_height: int,
        margin_x: float = 0.15,
        margin_y: float = 0.15,
        sensitivity: float = 1.0,
    ) -> None:
        if screen_width < 2 or screen_height < 2:
            raise ValueError("screen size must be at least 2x2 pixels")
        if not (0.0 <= margin_x < 0.5 and 0.0 <= margin_y < 0.5):
            raise ValueError("margins must be at least 0.0 and less than 0.5")
        self.screen_width = int(screen_width)
        self.screen_height = int(screen_height)
        self.margin_x = float(margin_x)
        self.margin_y = float(margin_y)
        self._sensitivity = 1.0
        self.sensitivity = sensitivity  # goes through the validating setter

    @property
    def sensitivity(self) -> float:
        return self._sensitivity

    @sensitivity.setter
    def sensitivity(self, value: float) -> None:
        if not MIN_SENSITIVITY <= value <= MAX_SENSITIVITY:
            raise ValueError(
                f"sensitivity must be between {MIN_SENSITIVITY} and {MAX_SENSITIVITY}"
            )
        self._sensitivity = float(value)

    def map(self, norm_x: float, norm_y: float) -> Tuple[float, float]:
        """Return the screen position (in pixels) for a camera position.

        Positions outside the active region are clamped to the screen edge,
        so the cursor can never leave the screen.
        """
        # 1. Position inside the active region: 0.0 at its left/top edge, 1.0 at right/bottom.
        u = (norm_x - self.margin_x) / (1.0 - 2.0 * self.margin_x)
        v = (norm_y - self.margin_y) / (1.0 - 2.0 * self.margin_y)

        # 2. Sensitivity scales the movement around the centre of the region.
        u = 0.5 + (u - 0.5) * self._sensitivity
        v = 0.5 + (v - 0.5) * self._sensitivity

        # 3. Keep it on the screen and convert to pixels.
        u = _clamp(u, 0.0, 1.0)
        v = _clamp(v, 0.0, 1.0)
        return u * (self.screen_width - 1), v * (self.screen_height - 1)

    @property
    def active_region(self) -> Tuple[float, float, float, float]:
        """The part of the camera image that currently covers the screen.

        Returned as normalised (left, top, right, bottom) so the preview
        window can draw it as a rectangle.
        """
        half_w = (0.5 - self.margin_x) / self._sensitivity
        half_h = (0.5 - self.margin_y) / self._sensitivity
        return (
            _clamp(0.5 - half_w, 0.0, 1.0),
            _clamp(0.5 - half_h, 0.0, 1.0),
            _clamp(0.5 + half_w, 0.0, 1.0),
            _clamp(0.5 + half_h, 0.0, 1.0),
        )
