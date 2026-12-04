"""Operating-system specific helpers (screen size and macOS permissions)."""

from __future__ import annotations

import logging
import sys
from typing import Optional, Tuple

from .errors import PlatformError

logger = logging.getLogger(__name__)

ACCESSIBILITY_HELP = """\
AirTouch needs the macOS *Accessibility* permission to move your mouse.

Fix it in 3 steps:
  1. Open  System Settings > Privacy & Security > Accessibility.
  2. Switch ON the app you started AirTouch from (Terminal, iTerm, VS Code, ...).
     If it is not in the list, click "+" and add it.
  3. Quit that app completely (Cmd+Q), open it again, and restart AirTouch.

Details and screenshots-free walkthrough: docs/macos_permissions.md
(Want to try AirTouch without any permission? Use:  python air_mouse.py --dry-run)"""

CAMERA_HELP = """\
AirTouch could not read from the camera.

Things to check:
  * macOS: open System Settings > Privacy & Security > Camera and switch ON
    the app you started AirTouch from (Terminal, iTerm, VS Code, ...).
    Then quit that app completely (Cmd+Q) and start it again.
  * Close other apps that use the camera (FaceTime, Zoom, Photo Booth, browsers).
  * Try another camera number:  python air_mouse.py --camera 1

Details: docs/macos_permissions.md"""


def is_macos() -> bool:
    return sys.platform == "darwin"


def check_accessibility_permission(prompt: bool = False) -> Optional[bool]:
    """Ask macOS whether this program may control the mouse.

    Returns:
        True / False on macOS, or None when it does not apply (other
        operating systems) or cannot be determined.

    Args:
        prompt: If True and permission is missing, macOS shows its own
            "would like to control this computer" dialog.
    """
    if not is_macos():
        return None
    try:
        from ApplicationServices import (  # type: ignore[import-not-found]
            AXIsProcessTrusted,
            AXIsProcessTrustedWithOptions,
            kAXTrustedCheckOptionPrompt,
        )
    except ImportError:
        logger.debug("pyobjc ApplicationServices not available; cannot check Accessibility")
        return None
    try:
        if prompt:
            return bool(AXIsProcessTrustedWithOptions({kAXTrustedCheckOptionPrompt: True}))
        return bool(AXIsProcessTrusted())
    except Exception as exc:  # pragma: no cover - defensive
        logger.debug("Accessibility check failed: %s", exc)
        return None


def get_screen_size() -> Tuple[int, int]:
    """Size of the main display in the same units pynput uses for the cursor.

    On a Retina MacBook this is the size in *points* (for example 1440x900),
    not the physical pixel count.

    Raises:
        PlatformError: if the size cannot be detected.  The user can set
            ``cursor.screen_width`` / ``cursor.screen_height`` in the config.
    """
    # macOS: ask Quartz directly (installed together with pynput on macOS).
    if is_macos():
        try:
            import Quartz  # type: ignore[import-not-found]

            bounds = Quartz.CGDisplayBounds(Quartz.CGMainDisplayID())
            width, height = int(bounds.size.width), int(bounds.size.height)
            if width > 0 and height > 0:
                return width, height
        except Exception as exc:
            logger.debug("Quartz screen size lookup failed: %s", exc)

    # Fallback for other systems: tkinter ships with most Python installs.
    try:
        import tkinter

        root = tkinter.Tk()
        root.withdraw()
        width, height = root.winfo_screenwidth(), root.winfo_screenheight()
        root.destroy()
        if width > 0 and height > 0:
            return int(width), int(height)
    except Exception as exc:
        logger.debug("tkinter screen size lookup failed: %s", exc)

    raise PlatformError(
        "Could not detect your screen size. Set 'cursor.screen_width' and "
        "'cursor.screen_height' in your config file (see docs/configuration.md)."
    )
