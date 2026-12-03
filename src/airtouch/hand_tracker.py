"""MediaPipe Tasks wrapper for live webcam hand landmark tracking."""

from __future__ import annotations

from pathlib import Path
import time

import mediapipe as mp

from .config import AirTouchConfig
from .model_manager import ensure_model


class HandTracker:
    """Track one or more hands using MediaPipe's VIDEO mode."""

    def __init__(self, config: AirTouchConfig, model_path: str | Path | None = None) -> None:
        resolved_model = ensure_model(model_path)
        options = mp.tasks.vision.HandLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(model_asset_path=str(resolved_model)),
            running_mode=mp.tasks.vision.RunningMode.VIDEO,
            num_hands=config.max_hands,
            min_hand_detection_confidence=config.hand_detection_confidence,
            min_hand_presence_confidence=config.hand_presence_confidence,
            min_tracking_confidence=config.hand_tracking_confidence,
        )
        self._landmarker = mp.tasks.vision.HandLandmarker.create_from_options(options)
        self._last_timestamp_ms = -1

    def detect(self, rgb_frame):
        """Return the first detected hand as 21 (x, y, z) tuples or None."""
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
        timestamp_ms = max(int(time.monotonic() * 1000), self._last_timestamp_ms + 1)
        self._last_timestamp_ms = timestamp_ms
        result = self._landmarker.detect_for_video(mp_image, timestamp_ms)
        if not result.hand_landmarks:
            return None
        hand = result.hand_landmarks[0]
        return [(float(point.x), float(point.y), float(point.z)) for point in hand]

    def close(self) -> None:
        self._landmarker.close()

    def __enter__(self) -> "HandTracker":
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.close()
