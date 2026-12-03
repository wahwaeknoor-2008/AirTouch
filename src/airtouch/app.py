"""AirTouch application entry point."""

from __future__ import annotations

import argparse
import sys
import time
from collections import deque
from pathlib import Path

import cv2

from .camera import Camera
from .config import AirTouchConfig
from .coordinate_mapper import CoordinateMapper
from .cursor_controller import CursorController
from .gesture_recognizer import GestureRecognizer
from .hand_tracker import HandTracker
from .overlay import draw_hand, draw_status
from .smoothing import ExponentialSmoother


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Control your computer with hand gestures.")
    parser.add_argument(
        "--config", type=Path, default=Path("config.json"),
        help="Path to a JSON configuration file (default: ./config.json).",
    )
    parser.add_argument(
        "--model", type=Path, default=None,
        help="Optional path to a local MediaPipe hand_landmarker.task model.",
    )
    return parser.parse_args()


def run(config: AirTouchConfig, model_path: Path | None = None) -> None:
    cursor = CursorController()
    mapper = CoordinateMapper(
        cursor.screen_width,
        cursor.screen_height,
        config.active_margin_x,
        config.active_margin_y,
    )
    smoother = ExponentialSmoother(config.smoothing)
    recognizer = GestureRecognizer(
        pinch_threshold=config.pinch_threshold,
        scroll_sensitivity=config.scroll_sensitivity,
        scroll_dead_zone=config.scroll_dead_zone,
    )

    fps_samples: deque[float] = deque(maxlen=30)
    paused_by_key = False
    last_hand_seen = 0.0
    window_created = False

    try:
        with Camera(config) as camera, HandTracker(config, model_path) as tracker:
            cv2.namedWindow(config.window_name, cv2.WINDOW_NORMAL)
            window_created = True
            print("AirTouch is running. Press Q or ESC in the preview to quit.")
            print("Move your index finger to move the cursor. Pinch thumb + index to click/drag.")

            while True:
                started = time.perf_counter()
                frame = camera.read()
                if config.mirror_view:
                    frame = cv2.flip(frame, 1)

                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                landmarks = tracker.detect(rgb_frame)
                status = "NO HAND"

                if landmarks is not None:
                    last_hand_seen = time.monotonic()
                    result = recognizer.process(landmarks)
                    status = result.name

                    if paused_by_key or result.paused:
                        cursor.set_left_button(False)
                        smoother.reset()
                        status = "PAUSED"
                    elif result.name == "LEFT CLICK / DRAG":
                        cursor.set_left_button(True)
                        if result.cursor_point is not None:
                            screen_point = mapper.map_point(*result.cursor_point)
                            smoothed_point = smoother.update(screen_point)
                            cursor.move_to((round(smoothed_point[0]), round(smoothed_point[1])))
                    elif result.name == "RIGHT CLICK":
                        cursor.set_left_button(False)
                        if result.cursor_point is not None:
                            screen_point = mapper.map_point(*result.cursor_point)
                            smoothed_point = smoother.update(screen_point)
                            cursor.move_to((round(smoothed_point[0]), round(smoothed_point[1])))
                        if result.right_click:
                            cursor.right_click()
                    elif result.name == "SCROLL":
                        cursor.set_left_button(False)
                        cursor.scroll(result.scroll_y)
                        smoother.reset()
                    elif result.cursor_point is not None:
                        cursor.set_left_button(False)
                        screen_point = mapper.map_point(*result.cursor_point)
                        smoothed_point = smoother.update(screen_point)
                        cursor.move_to((round(smoothed_point[0]), round(smoothed_point[1])))
                else:
                    recognizer.process(None)
                    # If the hand disappears during a drag, release the button shortly
                    # afterward so a mouse button cannot remain held indefinitely.
                    if time.monotonic() - last_hand_seen > 0.18:
                        cursor.set_left_button(False)
                        smoother.reset()

                draw_hand(frame, landmarks)
                elapsed = time.perf_counter() - started
                if elapsed > 0:
                    fps_samples.append(1.0 / elapsed)
                fps = sum(fps_samples) / len(fps_samples) if fps_samples else 0.0
                draw_status(frame, status, fps, config.mirror_view,
                            config.active_margin_x, config.active_margin_y)
                cv2.imshow(config.window_name, frame)

                key = cv2.waitKey(1) & 0xFF
                if key in (27, ord("q"), ord("Q")):
                    break
                if key == ord(" "):
                    paused_by_key = not paused_by_key
                    if paused_by_key:
                        cursor.set_left_button(False)
                        smoother.reset()
    finally:
        try:
            cursor.release_all()
        finally:
            if window_created:
                cv2.destroyAllWindows()


def main() -> int:
    args = parse_args()
    try:
        config = AirTouchConfig.from_file(args.config)
        run(config, args.model)
        return 0
    except KeyboardInterrupt:
        print("\nAirTouch stopped.")
        return 0
    except Exception as exc:
        print(f"\nAirTouch could not start: {exc}", file=sys.stderr)
        if "Accessibility" in str(exc) or "pynput" in str(exc):
            print("See docs/macos_permissions.md for macOS permissions.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
