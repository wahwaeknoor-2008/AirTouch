"""Map normalized webcam coordinates to desktop coordinates."""

from __future__ import annotations


class CoordinateMapper:
    """Map MediaPipe's normalized (0..1) coordinates to screen pixels."""

    def __init__(
        self,
        screen_width: int,
        screen_height: int,
        margin_x: float = 0.12,
        margin_y: float = 0.12,
    ) -> None:
        if screen_width <= 0 or screen_height <= 0:
            raise ValueError("Screen dimensions must be positive.")
        if not 0 <= margin_x < 0.5 or not 0 <= margin_y < 0.5:
            raise ValueError("Margins must be between 0 and 0.5.")
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.margin_x = margin_x
        self.margin_y = margin_y

    def map_point(self, x: float, y: float) -> tuple[int, int]:
        """Map a normalized point to the desktop, clamping to the active area."""
        x_min, x_max = self.margin_x, 1.0 - self.margin_x
        y_min, y_max = self.margin_y, 1.0 - self.margin_y

        x_clamped = min(max(float(x), x_min), x_max)
        y_clamped = min(max(float(y), y_min), y_max)

        x_ratio = (x_clamped - x_min) / (x_max - x_min)
        y_ratio = (y_clamped - y_min) / (y_max - y_min)

        # pynput uses the desktop's top-left as its origin on macOS.
        screen_x = round(x_ratio * (self.screen_width - 1))
        screen_y = round(y_ratio * (self.screen_height - 1))
        return int(screen_x), int(screen_y)
