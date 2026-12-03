"""Download and cache the official MediaPipe Hand Landmarker model."""

from __future__ import annotations

import os
import ssl
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

import certifi

MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
    "hand_landmarker/float16/1/hand_landmarker.task"
)


def default_model_path() -> Path:
    """Return a per-user cache path, keeping model binaries out of Git."""
    cache_root = Path.home() / ".cache" / "airtouch" / "models"
    return cache_root / "hand_landmarker.task"


def ensure_model(model_path: str | Path | None = None) -> Path:
    """Ensure the model exists, downloading it atomically if necessary.

    Use certifi's maintained CA bundle explicitly. This avoids relying on
    a python.org macOS install having had its optional certificate setup
    command run, while keeping HTTPS certificate verification enabled.
    """
    destination = Path(model_path) if model_path else default_model_path()
    if destination.is_file() and destination.stat().st_size > 1_000_000:
        return destination

    destination.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(
        MODEL_URL,
        headers={"User-Agent": "AirTouch/1.0 (MediaPipe model downloader)"},
    )
    ssl_context = ssl.create_default_context(cafile=certifi.where())
    temporary_path: Path | None = None
    try:
        with urllib.request.urlopen(request, context=ssl_context, timeout=60) as response:
            with tempfile.NamedTemporaryFile(
                prefix="airtouch-model-", suffix=".download", dir=destination.parent, delete=False
            ) as temporary_file:
                temporary_path = Path(temporary_file.name)
                while chunk := response.read(1024 * 1024):
                    temporary_file.write(chunk)

        if temporary_path.stat().st_size <= 1_000_000:
            raise RuntimeError("The downloaded hand-tracking model is unexpectedly small.")
        os.replace(temporary_path, destination)
        return destination
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise RuntimeError(
            "Could not download the MediaPipe hand model. Check your internet connection "
            f"and try again. Model URL: {MODEL_URL}. Details: {exc}"
        ) from exc
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink(missing_ok=True)
