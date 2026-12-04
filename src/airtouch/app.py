"""The AirTouch application: wires every module together and runs the main loop.

One pass through the loop ("one frame") looks like this::

    Camera -> HandTracker -> GestureRecognizer ---------------+
                  |                                           v
                  +--> CoordinateMapper -> PointSmoother -> CursorController -> Mouse
                  |                                           |
                  +-------------------------------------------+--> OpenCvDisplay

The app receives its parts (camera, tracker, mouse, display) as optional
arguments.  In normal use it builds the real ones itself.  In tests we pass
in fakes, so the whole pipeline can be checked without a webcam.
"""

from __future__ import annotations

import atexit
import logging
import signal
import time
from typing import Any, Callable, Optional, Tuple

from .config import AirTouchConfig, resolve_path
from .coordinate_mapper import MAX_SENSITIVITY, MIN_SENSITIVITY, CoordinateMapper
from .cursor_controller import CursorController
from .errors import AccessibilityPermissionError, CameraError, TrackerError
from .fps import FpsCounter
from .gesture_recognizer import Gesture, GestureRecognizer, scroll_anchor_y
from .hud import HudState
from .landmarks import HandLandmarks, Landmark
from .smoothing import PointSmoother

logger = logging.getLogger(__name__)

KEY_ESC = 27
_MAX_CONSECUTIVE_TRACKER_ERRORS = 30


class AirTouchApp:
    """Runs AirTouch until the user quits."""

    def __init__(
        self,
        config: AirTouchConfig,
        *,
        dry_run: bool = False,
        skip_permission_check: bool = False,
        camera: Any = None,
        tracker: Any = None,
        mouse: Any = None,
        display: Any = None,
        screen_size: Optional[Tuple[int, int]] = None,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.config = config
        self.dry_run = dry_run
        self._skip_permission_check = skip_permission_check
        self._camera = camera
        self._tracker = tracker
        self._mouse = mouse
        self._display = display
        self._screen_size = screen_size
        self._clock = clock
        self._sleep = sleep

        self._mapper: Optional[CoordinateMapper] = None
        self._smoother: Optional[PointSmoother] = None
        self._recognizer: Optional[GestureRecognizer] = None
        self._controller: Optional[CursorController] = None
        self._fps = FpsCounter()

        self._running = False
        self._manual_pause = False
        self._show_help = config.display.show_help_on_start
        self._show_debug = False
        self._notice = ""
        self._notice_until = 0.0
        self._last_timestamp_ms = -1
        self._tracker_errors = 0

    # ------------------------------------------------------------------ run

    def run(self) -> int:
        """Run until the user quits.  Always releases the mouse and camera."""
        self._running = True
        previous_handlers = self._install_signal_handlers()
        try:
            self._setup()
            self._main_loop()
        except KeyboardInterrupt:
            logger.info("Interrupted - shutting down")
        finally:
            self._shutdown()
            self._restore_signal_handlers(previous_handlers)
        return 0

    def stop(self) -> None:
        """Ask the main loop to finish after the current frame."""
        self._running = False

    # ---------------------------------------------------------------- setup

    def _setup(self) -> None:
        cfg = self.config

        # 1. Check we are allowed to control the mouse (macOS Accessibility).
        if self._mouse is None and not self.dry_run and not self._skip_permission_check:
            self._ensure_accessibility()

        # 2. Screen size and the helper objects that depend on it.
        screen = self._screen_size or self._detect_screen_size()
        self._mapper = CoordinateMapper(
            screen[0], screen[1], cfg.cursor.margin_x, cfg.cursor.margin_y, cfg.cursor.sensitivity
        )
        self._smoother = PointSmoother(
            cfg.cursor.smoothing, cfg.cursor.deadzone_px, cfg.cursor.fast_distance_px
        )
        self._recognizer = GestureRecognizer(cfg.gestures)

        # 3. The mouse.  The controller is created *before* the camera so that
        #    release_all() is available from the very start of the program.
        if self._mouse is None:
            from .mouse_backend import create_mouse_backend

            self._mouse = create_mouse_backend(self.dry_run)
        self._controller = CursorController(
            self._mouse, screen, cfg.cursor, cfg.gestures, cfg.scroll
        )
        atexit.register(self._controller.release_all)  # last line of defence

        # 4. Hand model, camera and window.
        if self._tracker is None:
            from .hand_tracker import HandTracker
            from .model_manager import ensure_model

            model_path = ensure_model(resolve_path(cfg.tracking.model_path), cfg.tracking.model_url)
            self._tracker = HandTracker(cfg.tracking, model_path)
        if self._camera is None:
            from .camera import Camera

            self._camera = Camera(cfg.camera)
            self._camera.open()
        if self._display is None:
            from .overlay import OpenCvDisplay

            self._display = OpenCvDisplay(cfg.display)

        logger.info("AirTouch is running. Press ESC or Q in the preview window to quit.")

    def _ensure_accessibility(self) -> None:
        from .platform_utils import ACCESSIBILITY_HELP, check_accessibility_permission

        if check_accessibility_permission(prompt=False) is False:
            check_accessibility_permission(prompt=True)  # makes macOS show its own dialog
            raise AccessibilityPermissionError(ACCESSIBILITY_HELP)

    def _detect_screen_size(self) -> Tuple[int, int]:
        cursor = self.config.cursor
        if cursor.screen_width > 0 and cursor.screen_height > 0:
            return cursor.screen_width, cursor.screen_height
        from .platform_utils import get_screen_size

        return get_screen_size()

    # ------------------------------------------------------------ main loop

    def _main_loop(self) -> None:
        assert self._controller and self._recognizer and self._mapper and self._smoother

        while self._running:
            frame = self._grab_frame()
            if frame is None:
                self._sleep(0.005)  # a single failed read; try again shortly
                continue

            now = self._clock()
            hand = self._detect(frame, now)
            result = self._recognizer.update(hand)
            gesture = Gesture.PAUSED if self._manual_pause else result.gesture

            pointer = None
            scroll_y = None
            if hand is not None:
                tip_x, tip_y = hand.point(Landmark.INDEX_FINGER_TIP)
                pointer = self._smoother.update(*self._mapper.map(tip_x, tip_y))
                scroll_y = scroll_anchor_y(hand)

            status = self._controller.update(gesture, pointer, scroll_y, now)
            self._fps.tick(now)

            hud = self._build_hud(status, gesture, hand, result, now)
            key = self._display.show(frame, hand, hud)
            if self._handle_key(key, now):
                self._running = False

    def _grab_frame(self):
        try:
            return self._camera.read()
        except CameraError as exc:
            if self._recover_camera(exc):
                return None
            raise

    def _recover_camera(self, error: CameraError) -> bool:
        """The camera stopped.  Make the mouse safe, then try to reconnect."""
        assert self._controller and self._recognizer
        self._controller.release_all()  # never hold a button while the camera is gone
        attempts = self.config.camera.reconnect_attempts
        for attempt in range(1, attempts + 1):
            logger.warning("%s Reconnecting (%d/%d)...", error, attempt, attempts)
            self._sleep(1.0)
            if self._camera.reconnect():
                self._recognizer.reset()
                logger.info("Camera reconnected")
                return True
        return False

    def _detect(self, frame, now: float) -> Optional[HandLandmarks]:
        # MediaPipe needs timestamps that strictly increase.
        timestamp_ms = max(int(now * 1000), self._last_timestamp_ms + 1)
        self._last_timestamp_ms = timestamp_ms
        try:
            hand = self._tracker.detect(frame, timestamp_ms)
            self._tracker_errors = 0
            return hand
        except TrackerError as exc:
            self._tracker_errors += 1
            if self._tracker_errors >= _MAX_CONSECUTIVE_TRACKER_ERRORS:
                raise
            logger.warning("%s", exc)
            return None

    # ------------------------------------------------------------ interface

    def _build_hud(self, status, gesture: Gesture, hand, result, now: float) -> HudState:
        assert self._controller and self._mapper and self._smoother
        if gesture is Gesture.PAUSED:
            cursor_state = "PAUSED"
        elif gesture is Gesture.NO_HAND:
            cursor_state = "OFF"
        elif gesture is Gesture.MOVE or self._controller.is_dragging:
            cursor_state = "FOLLOWING"
        else:
            cursor_state = "HOLDING"
        return HudState(
            status=status,
            gesture_name=gesture.value,
            tracking=hand is not None,
            cursor_state=cursor_state,
            cursor_position=self._controller.position,
            fps=self._fps.fps,
            sensitivity=self._mapper.sensitivity,
            smoothing=self._smoother.smoothing,
            scroll_sensitivity=self._controller.scroll_sensitivity,
            active_region=self._mapper.active_region,
            dry_run=self.dry_run,
            show_help=self._show_help,
            show_debug=self._show_debug,
            pinch_index=result.pinch_index,
            pinch_middle=result.pinch_middle,
            notice=self._notice if now < self._notice_until else "",
        )

    def _handle_key(self, key: int, now: float) -> bool:
        """React to a key press.  Returns True if the app should quit."""
        if key is None or key < 0:
            return False
        key &= 0xFF
        if key in (KEY_ESC, ord("q"), ord("Q")):
            return True
        if key == ord(" "):
            self._manual_pause = not self._manual_pause
            self._set_notice("Paused (SPACE to resume)" if self._manual_pause else "Resumed", now)
        elif key == ord("["):
            self._adjust_smoothing(-0.05, now)
        elif key == ord("]"):
            self._adjust_smoothing(+0.05, now)
        elif key in (ord("-"), ord("_")):
            self._adjust_sensitivity(-0.1, now)
        elif key in (ord("="), ord("+")):
            self._adjust_sensitivity(+0.1, now)
        elif key == ord(","):
            self._adjust_scroll(-25.0, now)
        elif key == ord("."):
            self._adjust_scroll(+25.0, now)
        elif key in (ord("h"), ord("H")):
            self._show_help = not self._show_help
        elif key in (ord("d"), ord("D")):
            self._show_debug = not self._show_debug
        return False

    def _adjust_smoothing(self, delta: float, now: float) -> None:
        value = round(min(0.95, max(0.0, self._smoother.smoothing + delta)), 2)
        self._smoother.smoothing = value
        self._set_notice(f"Smoothing {value:.2f}", now)

    def _adjust_sensitivity(self, delta: float, now: float) -> None:
        value = round(min(MAX_SENSITIVITY, max(MIN_SENSITIVITY, self._mapper.sensitivity + delta)), 2)
        self._mapper.sensitivity = value
        self._set_notice(f"Cursor speed {value:.1f}", now)

    def _adjust_scroll(self, delta: float, now: float) -> None:
        value = min(5000.0, max(10.0, self._controller.scroll_sensitivity + delta))
        self._controller.scroll_sensitivity = value
        self._set_notice(f"Scroll speed {value:.0f}", now)

    def _set_notice(self, text: str, now: float) -> None:
        self._notice = text
        self._notice_until = now + 2.0

    # ------------------------------------------------------------- shutdown

    def _shutdown(self) -> None:
        """Release everything.  The mouse comes first because it matters most."""
        if self._controller is not None:
            self._controller.release_all()
            try:
                atexit.unregister(self._controller.release_all)
            except Exception:  # pragma: no cover - defensive
                pass
        for name in ("_camera", "_tracker", "_display"):
            part = getattr(self, name)
            if part is None:
                continue
            closer = getattr(part, "release", None) or getattr(part, "close", None)
            if closer is not None:
                try:
                    closer()
                except Exception:
                    logger.exception("Error while closing %s", name.lstrip("_"))

    # -------------------------------------------------------------- signals

    def _install_signal_handlers(self):
        previous = {}

        def handler(signum, frame):  # pragma: no cover - needs a real signal
            logger.info("Received signal %s - stopping", signum)
            self._running = False

        try:
            previous[signal.SIGTERM] = signal.signal(signal.SIGTERM, handler)
        except ValueError:
            pass  # not the main thread (for example in some test runners)
        return previous

    @staticmethod
    def _restore_signal_handlers(previous) -> None:
        for signum, old in previous.items():
            try:
                signal.signal(signum, old)
            except (ValueError, TypeError):  # pragma: no cover
                pass
