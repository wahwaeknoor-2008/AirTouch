"""Configuration loading for AirTouch."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class AirTouchConfig:
    """User-adjustable application settings."""

    camera_index: int = 0
    camera_width: int = 1280
    camera_height: int = 720
    mirror_view: bool = True
    active_margin_x: float = 0.12
    active_margin_y: float = 0.12
    smoothing: float = 0.28
    pinch_threshold: float = 0.34
    scroll_sensitivity: float = 650.0
    scroll_dead_zone: float = 0.0015
    hand_detection_confidence: float = 0.6
    hand_presence_confidence: float = 0.6
    hand_tracking_confidence: float = 0.6
    max_hands: int = 1
    window_name: str = "AirTouch — Air Mouse"

    @classmethod
    def from_file(cls, path: str | Path) -> "AirTouchConfig":
        """Load settings from JSON, keeping defaults for omitted keys."""
        config_path = Path(path)
        if not config_path.exists():
            return cls()

        try:
            payload: Any = json.loads(config_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ValueError(f"Configuration file is not valid JSON: {config_path}: {exc}") from exc

        if not isinstance(payload, dict):
            raise ValueError("Configuration must be a JSON object.")

        allowed = set(cls.__dataclass_fields__)
        unknown = set(payload) - allowed
        if unknown:
            raise ValueError(f"Unknown configuration setting(s): {', '.join(sorted(unknown))}")

        config = cls(**payload)
        config.validate()
        return config

    def validate(self) -> None:
        """Reject unsafe or nonsensical configuration values."""
        if self.camera_index < 0:
            raise ValueError("camera_index must be zero or greater.")
        if self.camera_width < 320 or self.camera_height < 240:
            raise ValueError("Camera resolution must be at least 320x240.")
        if not 0 <= self.active_margin_x < 0.4:
            raise ValueError("active_margin_x must be between 0 and 0.4.")
        if not 0 <= self.active_margin_y < 0.4:
            raise ValueError("active_margin_y must be between 0 and 0.4.")
        if not 0.01 <= self.smoothing <= 1.0:
            raise ValueError("smoothing must be between 0.01 and 1.0.")
        if not 0.10 <= self.pinch_threshold <= 0.8:
            raise ValueError("pinch_threshold must be between 0.10 and 0.8.")
        if self.scroll_sensitivity <= 0:
            raise ValueError("scroll_sensitivity must be positive.")
        if not 0 <= self.scroll_dead_zone <= 0.05:
            raise ValueError("scroll_dead_zone must be between 0 and 0.05.")
        for name in (
            "hand_detection_confidence",
            "hand_presence_confidence",
            "hand_tracking_confidence",
        ):
            if not 0 <= getattr(self, name) <= 1:
                raise ValueError(f"{name} must be between 0 and 1.")
        if self.max_hands != 1:
            raise ValueError("AirTouch v0.1.0 currently supports one tracked hand (max_hands=1).")
