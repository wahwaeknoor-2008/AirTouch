"""Recognize simple AirTouch gestures from 21 normalized hand landmarks."""

from __future__ import annotations

from dataclasses import dataclass
from math import hypot
from typing import Sequence

Landmark = tuple[float, float, float]


@dataclass(frozen=True)
class GestureResult:
    name: str
    cursor_point: tuple[float, float] | None = None
    left_down: bool = False
    right_click: bool = False
    scroll_y: int = 0
    paused: bool = False


def _distance(a: Landmark, b: Landmark) -> float:
    return hypot(a[0] - b[0], a[1] - b[1])


class GestureRecognizer:
    """Convert hand landmarks into a small set of mouse-control gestures.

    Gestures:
      * Index + thumb pinch: hold left mouse button; release to click.
      * Middle + thumb pinch (with index extended): right click once.
      * Index + middle extended, ring + pinky folded: scroll.
      * Four fingers folded: pause cursor control.
      * Otherwise: move cursor with the index fingertip.

    Landmark indices follow the MediaPipe Hand Landmarker 21-point convention.
    """

    FINGER_TRIPLETS = (
        (5, 6, 8),    # index MCP, PIP, tip
        (9, 10, 12),  # middle
        (13, 14, 16), # ring
        (17, 18, 20), # pinky
    )

    def __init__(
        self,
        pinch_threshold: float = 0.34,
        scroll_sensitivity: float = 650.0,
        scroll_dead_zone: float = 0.0015,
    ) -> None:
        if pinch_threshold <= 0:
            raise ValueError("pinch_threshold must be positive.")
        if scroll_sensitivity <= 0:
            raise ValueError("scroll_sensitivity must be positive.")
        self.pinch_threshold = pinch_threshold
        self.scroll_sensitivity = scroll_sensitivity
        self.scroll_dead_zone = scroll_dead_zone
        self._right_was_active = False
        self._last_scroll_y: float | None = None
        self._scroll_accumulator = 0.0

    @staticmethod
    def _finger_extended(landmarks: Sequence[Landmark], mcp: int, pip: int, tip: int) -> bool:
        base_to_tip = _distance(landmarks[mcp], landmarks[tip])
        base_to_pip = _distance(landmarks[mcp], landmarks[pip])
        return base_to_tip > base_to_pip * 1.12

    def _extended_fingers(self, landmarks: Sequence[Landmark]) -> list[bool]:
        return [self._finger_extended(landmarks, *triple) for triple in self.FINGER_TRIPLETS]

    def process(self, landmarks: Sequence[Landmark] | None) -> GestureResult:
        """Recognize one frame. Returns ``no_hand`` when no hand was detected."""
        if landmarks is None:
            self._right_was_active = False
            self._last_scroll_y = None
            self._scroll_accumulator = 0.0
            return GestureResult(name="NO HAND")
        if len(landmarks) != 21:
            raise ValueError("Expected exactly 21 hand landmarks.")

        index_tip = landmarks[8]
        thumb_tip = landmarks[4]
        middle_tip = landmarks[12]
        palm_width = max(_distance(landmarks[5], landmarks[17]), 1e-6)
        index_pinch = _distance(thumb_tip, index_tip) / palm_width
        middle_pinch = _distance(thumb_tip, middle_tip) / palm_width
        extended = self._extended_fingers(landmarks)
        index_extended, middle_extended, ring_extended, pinky_extended = extended

        # Fist: all four non-thumb fingers are folded. Release any held drag.
        if not any(extended):
            self._right_was_active = False
            self._last_scroll_y = None
            self._scroll_accumulator = 0.0
            return GestureResult(name="PAUSED", paused=True)

        # Right-click is a thumb/middle pinch while the index remains extended.
        right_active = (
            middle_pinch < self.pinch_threshold
            and index_pinch >= self.pinch_threshold
            and index_extended
        )
        if right_active:
            click_now = not self._right_was_active
            self._right_was_active = True
            self._last_scroll_y = None
            return GestureResult(
                name="RIGHT CLICK",
                cursor_point=(index_tip[0], index_tip[1]),
                right_click=click_now,
            )
        self._right_was_active = False

        # Left pinch is held as a mouse-down; separating the fingers releases it.
        if index_pinch < self.pinch_threshold:
            self._last_scroll_y = None
            return GestureResult(
                name="LEFT CLICK / DRAG",
                cursor_point=(index_tip[0], index_tip[1]),
                left_down=True,
            )

        # Two-finger scroll: index and middle extended; ring and pinky folded.
        if index_extended and middle_extended and not ring_extended and not pinky_extended:
            current_y = (index_tip[1] + middle_tip[1]) / 2.0
            scroll_amount = 0
            if self._last_scroll_y is not None:
                delta = self._last_scroll_y - current_y
                if abs(delta) >= self.scroll_dead_zone:
                    self._scroll_accumulator += delta * self.scroll_sensitivity
                    scroll_amount = int(self._scroll_accumulator)
                    self._scroll_accumulator -= scroll_amount
            self._last_scroll_y = current_y
            return GestureResult(name="SCROLL", scroll_y=scroll_amount)

        self._last_scroll_y = None
        return GestureResult(name="MOVE", cursor_point=(index_tip[0], index_tip[1]))
