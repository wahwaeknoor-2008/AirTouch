"""Hand landmark definitions and a small container for one detected hand.

MediaPipe describes a hand with 21 numbered points ("landmarks").  This
module gives those numbers readable names and wraps the 21 points in a
``HandLandmarks`` object.

Nothing here imports MediaPipe or OpenCV, so the gesture logic that uses
these classes can be unit-tested with plain numbers (no webcam needed).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import IntEnum
from typing import Tuple

import numpy as np

NUM_LANDMARKS = 21


class Landmark(IntEnum):
    """Names for the 21 MediaPipe hand landmark indices."""

    WRIST = 0
    THUMB_CMC = 1
    THUMB_MCP = 2
    THUMB_IP = 3
    THUMB_TIP = 4
    INDEX_FINGER_MCP = 5
    INDEX_FINGER_PIP = 6
    INDEX_FINGER_DIP = 7
    INDEX_FINGER_TIP = 8
    MIDDLE_FINGER_MCP = 9
    MIDDLE_FINGER_PIP = 10
    MIDDLE_FINGER_DIP = 11
    MIDDLE_FINGER_TIP = 12
    RING_FINGER_MCP = 13
    RING_FINGER_PIP = 14
    RING_FINGER_DIP = 15
    RING_FINGER_TIP = 16
    PINKY_MCP = 17
    PINKY_PIP = 18
    PINKY_DIP = 19
    PINKY_TIP = 20


# Pairs of landmarks that are joined by a "bone" when we draw the hand.
HAND_CONNECTIONS: Tuple[Tuple[int, int], ...] = (
    (0, 1), (1, 2), (2, 3), (3, 4),          # thumb
    (0, 5), (5, 6), (6, 7), (7, 8),          # index finger
    (5, 9), (9, 10), (10, 11), (11, 12),     # middle finger
    (9, 13), (13, 14), (14, 15), (15, 16),   # ring finger
    (13, 17), (17, 18), (18, 19), (19, 20),  # pinky
    (0, 17),                                 # edge of the palm
)


@dataclass(frozen=True, eq=False)
class HandLandmarks:
    """The 21 landmarks of one hand in one camera frame.

    Attributes:
        points: Array of shape (21, 3).  Columns are x, y, z.  x and y are
            *normalised* (0.0 to 1.0 across the image width and height, with
            y growing downwards).  z is MediaPipe's relative depth.
        handedness: "Left", "Right" or "Unknown".
        score: The model's confidence for this hand (0.0 to 1.0).
        aspect_ratio: Image width divided by image height.  Normalised x and
            y units are not the same physical length (unless the image is
            square), so distance calculations use this to correct for it.
    """

    points: np.ndarray
    handedness: str = "Unknown"
    score: float = 1.0
    aspect_ratio: float = 1.0

    def __post_init__(self) -> None:
        pts = np.asarray(self.points, dtype=np.float32)
        if pts.ndim != 2 or pts.shape[0] != NUM_LANDMARKS or pts.shape[1] < 2:
            raise ValueError(
                f"points must have shape ({NUM_LANDMARKS}, 2 or 3), got {pts.shape}"
            )
        if self.aspect_ratio <= 0:
            raise ValueError("aspect_ratio must be greater than zero")
        # The dataclass is frozen, so we have to use object.__setattr__ here.
        object.__setattr__(self, "points", pts)

    def point(self, index: int) -> Tuple[float, float]:
        """Return the normalised (x, y) position of one landmark."""
        x, y = self.points[int(index)][:2]
        return float(x), float(y)

    def distance(self, a: int, b: int) -> float:
        """Distance between two landmarks, corrected for the image shape.

        The result is measured in "image heights" (so a value of 0.1 means a
        tenth of the image height), no matter how wide the image is.
        """
        dx = (float(self.points[int(a)][0]) - float(self.points[int(b)][0])) * self.aspect_ratio
        dy = float(self.points[int(a)][1]) - float(self.points[int(b)][1])
        return math.hypot(dx, dy)
