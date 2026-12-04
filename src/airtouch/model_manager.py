"""Downloads the MediaPipe hand landmark model.

MediaPipe's Hand Landmarker needs a model file (``hand_landmarker.task``,
about 8 MB).  It is not bundled with the ``mediapipe`` pip package, so
AirTouch downloads it once from Google's official model storage and keeps it
in the ``models/`` folder.

This is the only thing in AirTouch that uses the internet.  No camera data is
ever sent anywhere.
"""

from __future__ import annotations

import logging
import os
import sys
import urllib.request
from pathlib import Path
from typing import Union

from .errors import ModelError

logger = logging.getLogger(__name__)

DEFAULT_MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/"
    "hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
)

# A real model is several megabytes.  Anything smaller than this is almost
# certainly an error page or a cut-off download.
MIN_MODEL_BYTES = 1_000_000

_CHUNK_SIZE = 64 * 1024


def _manual_instructions(path: Path, url: str) -> str:
    return (
        "You can also download the model by hand:\n"
        f"  1. Open this link in your browser: {url}\n"
        f"  2. Save the file as: {path}"
    )


def model_is_present(path: Union[str, Path]) -> bool:
    """True if the model file exists and looks complete."""
    path = Path(path)
    return path.is_file() and path.stat().st_size >= MIN_MODEL_BYTES


def download_model(
    path: Union[str, Path],
    url: str = DEFAULT_MODEL_URL,
    *,
    timeout: float = 30.0,
    show_progress: bool = True,
) -> Path:
    """Download the model to ``path``.

    The file is first written to ``<path>.part`` and only renamed once the
    download is complete, so an interrupted download never leaves a broken
    model file behind.

    Raises:
        ModelError: if the download fails for any reason.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(path.name + ".part")

    logger.info("Downloading hand model from %s", url)
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            total = int(response.headers.get("Content-Length") or 0)
            downloaded = 0
            with open(partial, "wb") as out_file:
                while True:
                    chunk = response.read(_CHUNK_SIZE)
                    if not chunk:
                        break
                    out_file.write(chunk)
                    downloaded += len(chunk)
                    if show_progress and total and sys.stdout.isatty():
                        percent = min(100, downloaded * 100 // total)
                        print(f"\r  downloading model... {percent}%", end="", flush=True)
            if show_progress and total and sys.stdout.isatty():
                print()

        if downloaded < MIN_MODEL_BYTES:
            raise ModelError(
                f"The downloaded file is only {downloaded} bytes, which is too small "
                "to be the hand model.\n" + _manual_instructions(path, url)
            )
        os.replace(partial, path)
    except ModelError:
        raise
    except OSError as exc:
        # URLError, timeouts, SSL problems and disk errors are all OSErrors.
        hint = ""
        if "CERTIFICATE_VERIFY_FAILED" in str(exc):
            hint = (
                "\nThis is a known macOS + python.org Python issue. Run "
                "'Install Certificates.command' from /Applications/Python 3.x/, "
                "or install Python with Homebrew instead."
            )
        raise ModelError(
            f"Could not download the hand model: {exc}{hint}\n"
            + _manual_instructions(path, url)
        ) from exc
    finally:
        try:
            partial.unlink()
        except FileNotFoundError:
            pass

    logger.info("Model saved to %s", path)
    return path


def ensure_model(
    path: Union[str, Path],
    url: str = DEFAULT_MODEL_URL,
    *,
    force: bool = False,
) -> Path:
    """Return the model path, downloading the model first if it is missing."""
    path = Path(path)
    if not force and model_is_present(path):
        return path
    return download_model(path, url)
