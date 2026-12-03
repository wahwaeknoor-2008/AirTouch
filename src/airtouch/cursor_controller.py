"""Desktop mouse control with a fail-safe release method."""

from __future__ import annotations

import platform


class CursorController:
    """Control the desktop pointer using pynput."""

    def __init__(self) -> None:
        try:
            from pynput.mouse import Button, Controller
        except Exception as exc:  # Import can fail on unsupported/headless hosts.
            raise RuntimeError(
                "Could not initialize pynput mouse control. On macOS, install dependencies "
                "inside the project virtual environment and grant Accessibility permission "
                "to the app running Python."
            ) from exc

        self._Button = Button
        try:
            self._mouse = Controller()
        except Exception as exc:
            raise RuntimeError(
                "Could not initialize desktop mouse control. On macOS, grant Accessibility "
                "permission to the terminal or editor running Python; see "
                "docs/macos_permissions.md."
            ) from exc
        self._left_is_down = False
        self.screen_width, self.screen_height = self._read_screen_size()

    @staticmethod
    def _read_screen_size() -> tuple[int, int]:
        """Read screen dimensions without starting a Tk window on macOS.

        Creating and destroying a Tk root just to read screen dimensions can
        leave Tcl/Tk state behind and conflict with another GUI event loop.
        Quartz provides the display bounds directly.
        """
        if platform.system() == "Darwin":
            try:
                import Quartz

                bounds = Quartz.CGDisplayBounds(Quartz.CGMainDisplayID())
                width = int(bounds.size.width)
                height = int(bounds.size.height)
                if width > 0 and height > 0:
                    return width, height
            except Exception:
                # Keep a safe fallback if Quartz cannot query the display.
                pass

        # Use Tk only as a fallback on non-macOS platforms. The macOS path
        # deliberately avoids creating a Tcl interpreter.
        if platform.system() != "Darwin":
            try:
                import tkinter as tk

                root = tk.Tk()
                root.withdraw()
                width = int(root.winfo_screenwidth())
                height = int(root.winfo_screenheight())
                root.destroy()
                if width > 0 and height > 0:
                    return width, height
            except Exception:
                pass

        return 1440, 900

    def move_to(self, position: tuple[int, int]) -> None:
        self._mouse.position = (int(position[0]), int(position[1]))

    def set_left_button(self, is_down: bool) -> None:
        if is_down and not self._left_is_down:
            self._mouse.press(self._Button.left)
            self._left_is_down = True
        elif not is_down and self._left_is_down:
            self._mouse.release(self._Button.left)
            self._left_is_down = False

    def right_click(self) -> None:
        self._mouse.click(self._Button.right, 1)

    def scroll(self, vertical_amount: int) -> None:
        if vertical_amount:
            self._mouse.scroll(0, int(vertical_amount))

    def release_all(self) -> None:
        """Release any held mouse button; safe to call more than once."""
        if self._left_is_down:
            try:
                self._mouse.release(self._Button.left)
            finally:
                self._left_is_down = False
