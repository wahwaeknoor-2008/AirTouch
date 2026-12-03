"""Desktop mouse control with a fail-safe release method."""

from __future__ import annotations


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
        """Read macOS logical desktop dimensions using the standard Tk interface."""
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
        # A fallback is better than a crash; users can set their dimensions here
        # if Tk is unavailable in their Python distribution.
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
