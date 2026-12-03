"""Webcam capture helper."""

from __future__ import annotations

import platform

import cv2

from .config import AirTouchConfig


class Camera:
    """Open and read frames from a local webcam."""

    def __init__(self, config: AirTouchConfig) -> None:
        backend = cv2.CAP_AVFOUNDATION if platform.system() == "Darwin" else cv2.CAP_ANY
        self._capture = cv2.VideoCapture(config.camera_index, backend)
        self._capture.set(cv2.CAP_PROP_FRAME_WIDTH, config.camera_width)
        self._capture.set(cv2.CAP_PROP_FRAME_HEIGHT, config.camera_height)
        self._capture.set(cv2.CAP_PROP_FPS, 30)
        if not self._capture.isOpened():
            self._capture.release()
            raise RuntimeError(
                "Could not open the webcam. On macOS, allow Camera access for the app "
                "running Python (for example Terminal or VS Code) in System Settings > "
                "Privacy & Security > Camera. Also check camera_index in config.json."
            )

    def read(self):
        success, frame = self._capture.read()
        if not success or frame is None:
            raise RuntimeError("The webcam stopped returning frames.")
        return frame

    def close(self) -> None:
        self._capture.release()

    def __enter__(self) -> "Camera":
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.close()
