"""Hand tracking with MediaPipe's modern *Tasks* API (HandLandmarker).

This module deliberately does NOT use the retired ``mp.solutions.hands`` API.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional, Union

import cv2
import numpy as np

from .config import TrackingConfig
from .errors import TrackerError
from .landmarks import HandLandmarks

logger = logging.getLogger(__name__)


class HandTracker:
    """Finds a hand in a camera frame and returns its 21 landmarks."""

    def __init__(self, config: TrackingConfig, model_path: Union[str, Path]) -> None:
        try:
            import mediapipe as mp
            from mediapipe.tasks import python as mp_python
            from mediapipe.tasks.python import vision
        except ImportError as exc:
            raise TrackerError(
                "MediaPipe is not installed. Activate your virtual environment and run:\n"
                "    pip install -r requirements.txt"
            ) from exc

        self._mp = mp
        options = vision.HandLandmarkerOptions(
            base_options=mp_python.BaseOptions(model_asset_path=str(model_path)),
            # VIDEO mode tracks the hand from frame to frame, which is faster
            # and steadier than detecting from scratch on every frame.
            running_mode=vision.RunningMode.VIDEO,
            num_hands=config.max_hands,
            min_hand_detection_confidence=config.min_detection_confidence,
            min_hand_presence_confidence=config.min_presence_confidence,
            min_tracking_confidence=config.min_tracking_confidence,
        )
        try:
            self._landmarker = vision.HandLandmarker.create_from_options(options)
        except Exception as exc:
            raise TrackerError(
                f"Could not load the hand model at {model_path}: {exc}\n"
                "Try downloading it again with:  python air_mouse.py --download-model"
            ) from exc

    def detect(self, frame_bgr: np.ndarray, timestamp_ms: int) -> Optional[HandLandmarks]:
        """Look for a hand in one frame.

        Args:
            frame_bgr: The camera frame (OpenCV uses BGR colour order).
            timestamp_ms: A strictly increasing time in milliseconds.

        Returns:
            The most confident hand, or ``None`` if no hand was found.

        Raises:
            TrackerError: if MediaPipe fails on this frame.
        """
        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)  # MediaPipe wants RGB
        mp_image = self._mp.Image(image_format=self._mp.ImageFormat.SRGB, data=rgb)
        try:
            result = self._landmarker.detect_for_video(mp_image, timestamp_ms)
        except Exception as exc:
            raise TrackerError(f"Hand detection failed: {exc}") from exc

        if not result.hand_landmarks:
            return None

        # With max_hands = 1 there is only one entry; otherwise pick the most confident.
        best = 0
        best_score = -1.0
        for i, categories in enumerate(result.handedness):
            if categories and categories[0].score > best_score:
                best, best_score = i, categories[0].score

        landmarks = result.hand_landmarks[best]
        points = np.array([[lm.x, lm.y, lm.z] for lm in landmarks], dtype=np.float32)
        height, width = frame_bgr.shape[:2]
        category = result.handedness[best][0] if result.handedness else None
        return HandLandmarks(
            points=points,
            handedness=category.category_name if category else "Unknown",
            score=float(category.score) if category else 1.0,
            aspect_ratio=width / height,
        )

    def close(self) -> None:
        """Free the model.  Safe to call more than once."""
        landmarker, self._landmarker = getattr(self, "_landmarker", None), None
        if landmarker is not None:
            landmarker.close()

    def __enter__(self) -> "HandTracker":
        return self

    def __exit__(self, *exc_info) -> None:
        self.close()
