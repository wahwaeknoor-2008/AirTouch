"""Turns gestures into mouse actions.

``CursorController`` is a small state machine.  Every frame the app tells it
the current (debounced) gesture, where the fingertip is on the screen, and
(for scrolling) how high the hand is.  The controller decides what the mouse
should do.

How each gesture behaves:

MOVE         The cursor follows the fingertip.
LEFT_PINCH   The cursor freezes.  Release quickly      -> one left CLICK.
             Keep holding for ``drag_hold_seconds``     -> the button is pressed
             and the cursor follows your hand (DRAG); release the pinch to drop.
RIGHT_PINCH  Exactly one right click per pinch (the cursor stays frozen).
SCROLL       Moving the hand up/down scrolls.  The cursor does not move.
PAUSED       Nothing happens and any held button is released.
NO_HAND      Nothing happens and any held button is released.

Safety rules built into this class:
  * A mouse button is never left pressed: leaving the pinch, pausing, losing
    the hand and ``release_all()`` all let go of it.
  * Clicks are rate limited (cooldowns) so flicker cannot spam clicks.
  * The cursor never moves more than ``max_step_px`` per frame, so there are
    no sudden jumps, and it is always clamped to the screen.
"""

from __future__ import annotations

import logging
import math
from collections import deque
from enum import Enum
from typing import Deque, Optional, Tuple

from .config import CursorConfig, GestureConfig, ScrollConfig
from .gesture_recognizer import Gesture
from .hud import Status
from .mouse_backend import MouseBackend, MouseButton
from .smoothing import ExponentialSmoother

logger = logging.getLogger(__name__)

Point = Tuple[float, float]

# How long the "LEFT CLICK" / "RIGHT CLICK" label stays on screen after a click.
_FLASH_SECONDS = 0.4


class _Pinch(Enum):
    """Progress of a left pinch."""

    IDLE = "idle"          # no left pinch in progress
    PENDING = "pending"    # pinching, not yet decided between click and drag
    DRAGGING = "dragging"  # button is held down
    IGNORED = "ignored"    # pinch started too soon after a click (flicker guard)


class CursorController:
    """Applies gestures to a mouse backend."""

    def __init__(
        self,
        mouse: MouseBackend,
        screen_size: Tuple[int, int],
        cursor_config: Optional[CursorConfig] = None,
        gesture_config: Optional[GestureConfig] = None,
        scroll_config: Optional[ScrollConfig] = None,
    ) -> None:
        self._mouse = mouse
        self._screen_w, self._screen_h = screen_size
        self._cursor_cfg = cursor_config or CursorConfig()
        self._gesture_cfg = gesture_config or GestureConfig()
        self._scroll_cfg = scroll_config or ScrollConfig()

        start_x, start_y = mouse.get_position()
        self._pos: Point = self._clamp((float(start_x), float(start_y)))

        self._gesture = Gesture.NO_HAND
        self._pinch = _Pinch.IDLE
        self._pinch_started = 0.0
        self._left_down = False

        self._last_left_click = -math.inf
        self._last_right_click = -math.inf
        self._flash_status: Optional[Status] = None
        self._flash_until = 0.0

        # Recent cursor positions, used to put a click where you were aiming.
        self._history: Deque[Tuple[float, Point]] = deque()

        self._scroll_sensitivity = self._scroll_cfg.sensitivity
        self._scroll_filter = ExponentialSmoother(self._scroll_cfg.smoothing)
        self._scroll_last_y: Optional[float] = None
        self._scroll_accum = 0.0

    # ------------------------------------------------------------ properties

    @property
    def position(self) -> Tuple[int, int]:
        """Where the controller believes the cursor is (screen pixels)."""
        return int(round(self._pos[0])), int(round(self._pos[1]))

    @property
    def is_dragging(self) -> bool:
        return self._left_down

    @property
    def scroll_sensitivity(self) -> float:
        return self._scroll_sensitivity

    @scroll_sensitivity.setter
    def scroll_sensitivity(self, value: float) -> None:
        if value <= 0:
            raise ValueError("scroll sensitivity must be greater than zero")
        self._scroll_sensitivity = float(value)

    # ------------------------------------------------------------------ main

    def update(
        self,
        gesture: Gesture,
        pointer: Optional[Point],
        scroll_y: Optional[float],
        now: float,
    ) -> Status:
        """Process one frame.

        Args:
            gesture: The stable (debounced) gesture.
            pointer: Smoothed fingertip position in screen pixels, or ``None``
                if no hand is visible this frame.
            scroll_y: Vertical hand position (0..1) for scrolling, or ``None``.
            now: Current time in seconds (``time.monotonic()``).

        Returns:
            The status to show on screen.
        """
        if gesture is not self._gesture:
            previous = self._gesture
            self._on_exit(previous, gesture, now)
            self._gesture = gesture
            self._on_enter(gesture, now)

        if gesture is Gesture.MOVE:
            self._follow(pointer, now, remember=True)
        elif gesture is Gesture.LEFT_PINCH:
            self._tick_left_pinch(pointer, now)
        elif gesture is Gesture.SCROLL:
            self._tick_scroll(scroll_y)

        return self._status(now)

    def release_all(self) -> None:
        """Let go of every mouse button.  Safe to call any number of times."""
        self._pinch = _Pinch.IDLE
        if self._left_down:
            try:
                self._mouse.release(MouseButton.LEFT)
            except Exception:  # never let cleanup crash the program
                logger.exception("Failed to release the left mouse button")
            finally:
                self._left_down = False

    # ------------------------------------------------------ gesture changes

    def _on_exit(self, old: Gesture, new: Gesture, now: float) -> None:
        if old is Gesture.LEFT_PINCH:
            # Pausing or losing the hand must never produce a click.
            cancel = new in (Gesture.PAUSED, Gesture.NO_HAND)
            self._finish_left_pinch(cancel, now)
        elif old is Gesture.SCROLL:
            self._reset_scroll()

    def _on_enter(self, new: Gesture, now: float) -> None:
        if new in (Gesture.PAUSED, Gesture.NO_HAND):
            self.release_all()
            self._history.clear()
        elif new is Gesture.LEFT_PINCH:
            self._begin_left_pinch(now)
        elif new is Gesture.RIGHT_PINCH:
            self._right_click(now)
        elif new is Gesture.SCROLL:
            self._reset_scroll()

    # ------------------------------------------------------- cursor movement

    def _clamp(self, point: Point) -> Point:
        x = max(0.0, min(float(self._screen_w - 1), point[0]))
        y = max(0.0, min(float(self._screen_h - 1), point[1]))
        return x, y

    def _set_position(self, point: Point) -> None:
        """Jump straight to a point (used for click anchoring)."""
        point = self._clamp(point)
        if (round(point[0]), round(point[1])) != self.position:
            self._mouse.set_position(int(round(point[0])), int(round(point[1])))
        self._pos = point

    def _follow(self, pointer: Optional[Point], now: float, remember: bool = False) -> None:
        """Move the cursor towards ``pointer``, never further than max_step_px."""
        if pointer is None:
            return
        target = self._clamp(pointer)
        dx, dy = target[0] - self._pos[0], target[1] - self._pos[1]
        distance = math.hypot(dx, dy)
        max_step = self._cursor_cfg.max_step_px
        if distance > max_step:
            scale = max_step / distance
            dx, dy = dx * scale, dy * scale
        self._set_position((self._pos[0] + dx, self._pos[1] + dy))

        if remember:
            self._history.append((now, self._pos))
            while self._history and now - self._history[0][0] > 1.0:
                self._history.popleft()

    def _snap_back(self, now: float) -> None:
        """Move the cursor back to where it was just before the pinch began.

        Closing your fingers makes the fingertip wobble, and recognising the
        pinch takes a few frames, so by then the cursor has drifted off its
        target.  We rewind to a position from ``click_lookback_ms`` ago.
        """
        lookback = self._cursor_cfg.click_lookback_ms / 1000.0
        if lookback <= 0 or not self._history:
            return
        cutoff = now - lookback
        target = self._history[0][1]  # fall back to the oldest position we have
        for timestamp, position in self._history:
            if timestamp <= cutoff:
                target = position
            else:
                break
        self._set_position(target)
        self._history.clear()

    # ----------------------------------------------------------- left button

    def _begin_left_pinch(self, now: float) -> None:
        if now - self._last_left_click < self._gesture_cfg.click_cooldown_seconds:
            self._pinch = _Pinch.IGNORED
            return
        self._snap_back(now)
        self._pinch = _Pinch.PENDING
        self._pinch_started = now

    def _tick_left_pinch(self, pointer: Optional[Point], now: float) -> None:
        if (
            self._pinch is _Pinch.PENDING
            and now - self._pinch_started >= self._gesture_cfg.drag_hold_seconds
        ):
            self._left_down = True  # set first, so release_all() always sees it
            self._mouse.press(MouseButton.LEFT)
            self._pinch = _Pinch.DRAGGING
            logger.debug("Drag started")
        if self._pinch is _Pinch.DRAGGING:
            self._follow(pointer, now)

    def _finish_left_pinch(self, cancel: bool, now: float) -> None:
        state = self._pinch
        self._pinch = _Pinch.IDLE
        if state is _Pinch.DRAGGING:
            self.release_all()
            self._last_left_click = now
        elif state is _Pinch.PENDING and not cancel:
            self._mouse.click(MouseButton.LEFT)
            self._last_left_click = now
            self._flash(Status.LEFT_CLICK, now)

    # ---------------------------------------------------------- right button

    def _right_click(self, now: float) -> None:
        if now - self._last_right_click < self._gesture_cfg.right_click_cooldown_seconds:
            return
        self._snap_back(now)
        self._mouse.click(MouseButton.RIGHT)
        self._last_right_click = now
        self._flash(Status.RIGHT_CLICK, now)

    # --------------------------------------------------------------- scrolling

    def _reset_scroll(self) -> None:
        self._scroll_last_y = None
        self._scroll_accum = 0.0
        self._scroll_filter.reset()

    def _tick_scroll(self, scroll_y: Optional[float]) -> None:
        if scroll_y is None:
            return
        if self._scroll_last_y is None:
            self._scroll_last_y = scroll_y  # first frame: just remember the height
            return

        dy = scroll_y - self._scroll_last_y
        self._scroll_last_y = scroll_y
        if abs(dy) < self._scroll_cfg.deadzone:
            dy = 0.0
        dy = self._scroll_filter.update(dy)

        # In the image, "up" means a smaller y.  Moving the hand up scrolls up
        # (a positive wheel value) unless the user chose to invert it.
        sign = 1.0 if self._scroll_cfg.invert else -1.0
        self._scroll_accum += sign * dy * self._scroll_sensitivity

        steps = int(self._scroll_accum)  # whole steps only; keep the remainder
        if steps:
            self._scroll_accum -= steps
            self._mouse.scroll(0, steps)

    # ------------------------------------------------------------------ status

    def _flash(self, status: Status, now: float) -> None:
        self._flash_status = status
        self._flash_until = now + _FLASH_SECONDS

    def _status(self, now: float) -> Status:
        gesture = self._gesture
        if gesture is Gesture.PAUSED:
            return Status.PAUSED
        if gesture is Gesture.NO_HAND:
            return Status.NO_HAND
        if self._pinch is _Pinch.DRAGGING:
            return Status.DRAGGING
        if gesture is Gesture.LEFT_PINCH:
            return Status.LEFT_CLICK
        if gesture is Gesture.RIGHT_PINCH:
            return Status.RIGHT_CLICK
        if self._flash_status is not None and now < self._flash_until:
            return self._flash_status
        if gesture is Gesture.SCROLL:
            return Status.SCROLLING
        return Status.ACTIVE
