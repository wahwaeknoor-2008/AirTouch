"""Small, dependency-free cursor smoothing utilities."""

from __future__ import annotations


class ExponentialSmoother:
    """Smooth a 2D point with an exponential moving average.

    An alpha of 1.0 applies no smoothing. Smaller values are steadier but
    introduce more lag.
    """

    def __init__(self, alpha: float = 0.28) -> None:
        if not 0 < alpha <= 1:
            raise ValueError("alpha must be greater than 0 and at most 1.")
        self.alpha = alpha
        self._value: tuple[float, float] | None = None

    def reset(self) -> None:
        self._value = None

    def update(self, point: tuple[float, float]) -> tuple[float, float]:
        x, y = float(point[0]), float(point[1])
        if self._value is None:
            self._value = (x, y)
        else:
            old_x, old_y = self._value
            self._value = (
                old_x + self.alpha * (x - old_x),
                old_y + self.alpha * (y - old_y),
            )
        return self._value
