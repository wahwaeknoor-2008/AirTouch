"""The live camera window: draws the hand, the status and the help text.

This is the only module (besides camera and hand_tracker) that needs OpenCV's
GUI functions.
"""

from __future__ import annotations

from typing import Optional, Tuple

import cv2
import numpy as np

from .config import DisplayConfig
from .hud import HudState, Status
from .landmarks import HAND_CONNECTIONS, HandLandmarks, Landmark

FONT = cv2.FONT_HERSHEY_SIMPLEX

# Colours are (Blue, Green, Red) because OpenCV uses BGR.
_STATUS_COLORS = {
    Status.ACTIVE: (80, 200, 80),
    Status.PAUSED: (0, 165, 255),
    Status.LEFT_CLICK: (255, 140, 30),
    Status.RIGHT_CLICK: (220, 60, 220),
    Status.DRAGGING: (0, 215, 255),
    Status.SCROLLING: (255, 220, 0),
    Status.NO_HAND: (90, 90, 255),
}
_WHITE = (255, 255, 255)
_BLACK = (0, 0, 0)

HELP_LINES = (
    "ESC / Q   quit",
    "SPACE     pause / resume",
    "[ ]       smoothing - / +",
    "- =       cursor speed - / +",
    ", .       scroll speed - / +",
    "D         debug numbers",
    "H         hide this help",
)


class OpenCvDisplay:
    """Shows the annotated camera preview in an OpenCV window."""

    def __init__(self, config: DisplayConfig) -> None:
        self.config = config
        self._window_created = False

    def show(self, frame: np.ndarray, hand: Optional[HandLandmarks], hud: HudState) -> int:
        """Draw everything on ``frame``, show it, and return the key pressed (-1 if none)."""
        height, width = frame.shape[:2]
        color = _STATUS_COLORS.get(hud.status, _WHITE)

        if self.config.show_active_region:
            self._draw_active_region(frame, hud.active_region, width, height)
        if hand is not None and self.config.show_landmarks:
            self._draw_hand(frame, hand, width, height, color)
        self._draw_panel(frame, hud, color)
        if hud.status is Status.PAUSED:
            self._draw_center_banner(frame, "PAUSED", color)
        if hud.notice:
            self._text(frame, hud.notice, (10, height - 40), 0.6, _WHITE, 1)
        footer = "ESC/Q quit   SPACE pause   H help" + ("   [DRY RUN]" if hud.dry_run else "")
        self._text(frame, footer, (10, height - 12), 0.5, _WHITE, 1)

        cv2.imshow(self.config.window_name, frame)
        self._window_created = True
        return cv2.waitKey(1)

    def close(self) -> None:
        if self._window_created:
            cv2.destroyAllWindows()
            cv2.waitKey(1)  # lets macOS actually close the window
            self._window_created = False

    # ------------------------------------------------------------ drawing

    @staticmethod
    def _text(img, text: str, origin: Tuple[int, int], scale: float, color, thickness: int) -> None:
        # Draw a dark outline first so the text is readable on any background.
        cv2.putText(img, text, origin, FONT, scale, _BLACK, thickness + 2, cv2.LINE_AA)
        cv2.putText(img, text, origin, FONT, scale, color, thickness, cv2.LINE_AA)

    @staticmethod
    def _draw_active_region(img, region, width: int, height: int) -> None:
        left, top, right, bottom = region
        p1 = (int(left * width), int(top * height))
        p2 = (int(right * width), int(bottom * height))
        cv2.rectangle(img, p1, p2, (200, 200, 200), 1, cv2.LINE_AA)

    @staticmethod
    def _draw_hand(img, hand: HandLandmarks, width: int, height: int, color) -> None:
        pts = [(int(x * width), int(y * height)) for x, y, *_ in hand.points]
        for a, b in HAND_CONNECTIONS:
            cv2.line(img, pts[a], pts[b], (230, 230, 230), 2, cv2.LINE_AA)
        for p in pts:
            cv2.circle(img, p, 3, (60, 60, 60), -1, cv2.LINE_AA)
        # The index fingertip is the "pointer": make it stand out.
        tip = pts[Landmark.INDEX_FINGER_TIP]
        cv2.circle(img, tip, 10, color, 2, cv2.LINE_AA)
        cv2.circle(img, tip, 4, color, -1, cv2.LINE_AA)

    def _draw_panel(self, img, hud: HudState, color) -> None:
        lines = [
            f"Gesture: {hud.gesture_name}",
            f"Tracking: {'HAND' if hud.tracking else 'NO HAND'}",
            f"Cursor: {hud.cursor_state}  ({hud.cursor_position[0]}, {hud.cursor_position[1]})",
            f"FPS: {hud.fps:4.1f}",
            f"Speed {hud.sensitivity:.1f}  Smooth {hud.smoothing:.2f}  Scroll {hud.scroll_sensitivity:.0f}",
        ]
        if hud.show_debug and hud.pinch_index is not None and hud.pinch_middle is not None:
            lines.append(f"Pinch  L {hud.pinch_index:.2f}   R {hud.pinch_middle:.2f}")
        if hud.show_help:
            lines.extend([""] + list(HELP_LINES))

        panel_h = 44 + 22 * len(lines)
        panel_w = 360
        # Semi-transparent dark background.
        roi = img[0:panel_h, 0:panel_w]
        dark = np.zeros_like(roi)
        cv2.addWeighted(dark, 0.55, roi, 0.45, 0, roi)

        self._text(img, hud.status.value, (10, 32), 0.95, color, 2)
        y = 58
        for line in lines:
            if line:
                self._text(img, line, (10, y), 0.5, _WHITE, 1)
            y += 22

    def _draw_center_banner(self, img, text: str, color) -> None:
        height, width = img.shape[:2]
        scale, thickness = 2.0, 4
        (text_w, text_h), _ = cv2.getTextSize(text, FONT, scale, thickness)
        origin = ((width - text_w) // 2, (height + text_h) // 2)
        self._text(img, text, origin, scale, color, thickness)
