"""Webcam access using OpenCV.

Privacy note: frames are only ever held in memory for the moment they are
processed.  AirTouch never writes camera images to disk and never sends them
anywhere.
"""

from __future__ import annotations

import logging
import sys
from typing import Optional

import cv2
import numpy as np

from .config import CameraConfig
from .errors import CameraError
from .platform_utils import CAMERA_HELP

logger = logging.getLogger(__name__)

# How many reads we try when opening the camera, to wait for the first frame.
_WARMUP_READS = 30


class Camera:
    """A thin, friendlier wrapper around ``cv2.VideoCapture``."""

    def __init__(self, config: CameraConfig) -> None:
        self.config = config
        self._cap: Optional[cv2.VideoCapture] = None
        self._failed_reads = 0
        self.width = config.width
        self.height = config.height

    @property
    def is_open(self) -> bool:
        return self._cap is not None and self._cap.isOpened()

    def open(self) -> None:
        """Open the camera and wait for the first frame.

        Raises:
            CameraError: if the camera cannot be opened or gives no frames.
        """
        self.release()
        cap = self._open_capture()
        if cap is None:
            raise CameraError(
                f"Could not open camera number {self.config.index}.\n\n{CAMERA_HELP}"
            )

        cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.config.width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.config.height)
        cap.set(cv2.CAP_PROP_FPS, self.config.fps)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # keep latency low (ignored by some backends)

        frame = None
        for _ in range(_WARMUP_READS):
            ok, frame = cap.read()
            if ok and frame is not None:
                break
        else:
            cap.release()
            raise CameraError(
                f"The camera opened but did not deliver any pictures.\n\n{CAMERA_HELP}"
            )

        self._cap = cap
        self._failed_reads = 0
        self.height, self.width = frame.shape[:2]
        logger.info("Camera %d opened at %dx%d", self.config.index, self.width, self.height)

    def _open_capture(self) -> Optional[cv2.VideoCapture]:
        backends = []
        if sys.platform == "darwin":
            backends.append(cv2.CAP_AVFOUNDATION)  # the native macOS camera API
        backends.append(cv2.CAP_ANY)
        for backend in backends:
            cap = cv2.VideoCapture(self.config.index, backend)
            if cap.isOpened():
                return cap
            cap.release()
        return None

    def read(self) -> Optional[np.ndarray]:
        """Grab one frame.

        Returns:
            The frame (mirrored if configured), or ``None`` if this single
            read failed.

        Raises:
            CameraError: if too many reads in a row fail (camera unplugged,
                taken over by another app, ...).
        """
        if self._cap is None:
            raise CameraError("The camera is not open.")
        ok, frame = self._cap.read()
        if not ok or frame is None:
            self._failed_reads += 1
            if self._failed_reads >= self.config.max_failed_reads:
                raise CameraError(
                    "Lost the connection to the camera "
                    f"({self._failed_reads} failed reads in a row)."
                )
            return None
        self._failed_reads = 0
        if self.config.mirror:
            frame = cv2.flip(frame, 1)  # 1 = flip left-right, like a mirror
        return frame

    def reconnect(self) -> bool:
        """Try to open the camera again.  Returns True on success."""
        try:
            self.open()
            return True
        except CameraError as exc:
            logger.warning("Reconnect failed: %s", str(exc).splitlines()[0])
            return False

    def release(self) -> None:
        """Close the camera.  Safe to call more than once."""
        if self._cap is not None:
            self._cap.release()
            self._cap = None

    def __enter__(self) -> "Camera":
        self.open()
        return self

    def __exit__(self, *exc_info) -> None:
        self.release()
