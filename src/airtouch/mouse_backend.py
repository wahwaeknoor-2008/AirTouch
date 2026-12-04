"""The thing that actually moves the mouse.

``CursorController`` does not call pynput directly.  It talks to a small
"mouse backend" interface instead.  That gives us three benefits:

* **Tests** can use a fake backend that just records what happened.
* **--dry-run** mode can use a backend that only prints what *would* happen,
  so you can try AirTouch without it touching your real mouse.
* **Other platforms** can be supported later by writing another backend.
"""

from __future__ import annotations

import logging
from enum import Enum
from typing import Dict, Tuple

try:  # typing.Protocol exists on Python 3.8+
    from typing import Protocol
except ImportError:  # pragma: no cover
    Protocol = object  # type: ignore

from .errors import PlatformError

logger = logging.getLogger(__name__)


class MouseButton(Enum):
    LEFT = "left"
    RIGHT = "right"


class MouseBackend(Protocol):
    """What the cursor controller needs from a mouse."""

    def get_position(self) -> Tuple[int, int]: ...

    def set_position(self, x: int, y: int) -> None: ...

    def press(self, button: MouseButton) -> None: ...

    def release(self, button: MouseButton) -> None: ...

    def click(self, button: MouseButton) -> None: ...

    def scroll(self, dx: int, dy: int) -> None: ...


class PynputMouseBackend:
    """Controls the real mouse using the pynput library."""

    def __init__(self) -> None:
        try:
            from pynput import mouse
        except ImportError as exc:
            raise PlatformError(
                "The 'pynput' package is not installed. Run: pip install -r requirements.txt"
            ) from exc
        except Exception as exc:  # pynput can fail at import time on unusual systems
            raise PlatformError(f"pynput could not start on this system: {exc}") from exc

        self._controller = mouse.Controller()
        self._buttons: Dict[MouseButton, "mouse.Button"] = {
            MouseButton.LEFT: mouse.Button.left,
            MouseButton.RIGHT: mouse.Button.right,
        }

    def get_position(self) -> Tuple[int, int]:
        x, y = self._controller.position
        return int(x), int(y)

    def set_position(self, x: int, y: int) -> None:
        self._controller.position = (int(x), int(y))

    def press(self, button: MouseButton) -> None:
        self._controller.press(self._buttons[button])

    def release(self, button: MouseButton) -> None:
        self._controller.release(self._buttons[button])

    def click(self, button: MouseButton) -> None:
        self._controller.click(self._buttons[button])

    def scroll(self, dx: int, dy: int) -> None:
        # Positive dy scrolls up, negative dy scrolls down.
        self._controller.scroll(int(dx), int(dy))


class DryRunMouseBackend:
    """Pretends to be a mouse and only logs what it would do."""

    def __init__(self, start: Tuple[int, int] = (0, 0)) -> None:
        self._position = start

    def get_position(self) -> Tuple[int, int]:
        return self._position

    def set_position(self, x: int, y: int) -> None:
        self._position = (int(x), int(y))
        logger.debug("[dry-run] move to %s", self._position)

    def press(self, button: MouseButton) -> None:
        logger.info("[dry-run] %s button DOWN at %s", button.value, self._position)

    def release(self, button: MouseButton) -> None:
        logger.info("[dry-run] %s button UP at %s", button.value, self._position)

    def click(self, button: MouseButton) -> None:
        logger.info("[dry-run] %s CLICK at %s", button.value, self._position)

    def scroll(self, dx: int, dy: int) -> None:
        logger.info("[dry-run] scroll dx=%d dy=%d", dx, dy)


def create_mouse_backend(dry_run: bool = False) -> MouseBackend:
    """Return the dry-run backend or the real pynput backend."""
    if dry_run:
        return DryRunMouseBackend()
    return PynputMouseBackend()
