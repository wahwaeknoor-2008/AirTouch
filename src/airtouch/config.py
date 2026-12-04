"""Configuration for AirTouch.

All settings live in small dataclasses with sensible defaults.  Users can
override any of them in a JSON file (see ``config/default_config.json``) and
a few of them from the command line.

Why dataclasses?  They give every setting a name, a type and a default in one
readable place, and they make the rest of the code easy to test.
"""

from __future__ import annotations

import difflib
import json
from dataclasses import asdict, dataclass, field, fields, is_dataclass
from pathlib import Path
from typing import Any, Mapping, Optional, Union

from .errors import ConfigError
from .model_manager import DEFAULT_MODEL_URL

# --------------------------------------------------------------------------
# Where files live
# --------------------------------------------------------------------------


def project_root() -> Optional[Path]:
    """The repository folder, if AirTouch is running from a source checkout."""
    root = Path(__file__).resolve().parents[2]
    return root if (root / "pyproject.toml").is_file() else None


def data_dir() -> Path:
    """Folder that relative paths (like the model path) are resolved against."""
    return project_root() or (Path.home() / ".airtouch")


def resolve_path(raw: Union[str, Path]) -> Path:
    """Turn a path from the config file into an absolute path."""
    path = Path(raw).expanduser()
    return path if path.is_absolute() else data_dir() / path


def default_config_path() -> Optional[Path]:
    """The personal config file used when ``--config`` is not given."""
    root = project_root()
    if root is None:
        return None
    candidate = root / "config" / "airtouch.json"
    return candidate if candidate.is_file() else None


# --------------------------------------------------------------------------
# Settings sections
# --------------------------------------------------------------------------


@dataclass
class CameraConfig:
    index: int = 0                 # which camera (0 = the built-in webcam)
    width: int = 640               # requested capture width in pixels
    height: int = 480              # requested capture height in pixels
    fps: int = 30                  # requested frames per second
    mirror: bool = True            # flip the image like a mirror (recommended)
    max_failed_reads: int = 30     # failed reads in a row before "camera lost"
    reconnect_attempts: int = 3    # how many times to try to reopen the camera


@dataclass
class TrackingConfig:
    model_path: str = "models/hand_landmarker.task"
    model_url: str = DEFAULT_MODEL_URL
    max_hands: int = 1
    min_detection_confidence: float = 0.6
    min_presence_confidence: float = 0.6
    min_tracking_confidence: float = 0.6


@dataclass
class CursorConfig:
    sensitivity: float = 1.0        # >1 = smaller hand movements move the cursor further
    smoothing: float = 0.6          # 0 = off, 0.95 = very smooth
    margin_x: float = 0.15          # unused left/right border of the camera image
    margin_y: float = 0.15          # unused top/bottom border of the camera image
    deadzone_px: float = 2.0        # ignore cursor movements smaller than this
    fast_distance_px: float = 150.0  # movements this big are followed without smoothing
    max_step_px: float = 180.0      # the cursor never moves further than this per frame
    click_lookback_ms: int = 200    # clicks land where the cursor was this long ago
    screen_width: int = 0           # 0 = detect automatically
    screen_height: int = 0          # 0 = detect automatically


@dataclass
class GestureConfig:
    pinch_threshold: float = 0.30       # fingertips closer than this (in palm sizes) = pinch
    pinch_release_factor: float = 1.4   # a pinch ends at threshold * this value
    pinch_min_reach: float = 0.35       # a curled finger resting on the thumb is not a pinch
    finger_extended_ratio: float = 1.1  # how straight a finger must be to count as "extended"
    confirm_frames: int = 3             # frames a new gesture must last to be accepted
    hand_lost_frames: int = 5           # frames without a hand before "no hand"
    drag_hold_seconds: float = 0.4      # holding a pinch this long starts a drag
    click_cooldown_seconds: float = 0.15
    right_click_cooldown_seconds: float = 0.5


@dataclass
class ScrollConfig:
    sensitivity: float = 250.0   # scroll steps per full camera-height of hand movement
    deadzone: float = 0.002      # ignore hand movement smaller than this per frame
    smoothing: float = 0.5       # 0 = off, 0.95 = very smooth
    invert: bool = False         # True = hand up scrolls down ("natural" feel)


@dataclass
class DisplayConfig:
    window_name: str = "AirTouch"
    show_landmarks: bool = True
    show_active_region: bool = True
    show_help_on_start: bool = True


@dataclass
class AirTouchConfig:
    camera: CameraConfig = field(default_factory=CameraConfig)
    tracking: TrackingConfig = field(default_factory=TrackingConfig)
    cursor: CursorConfig = field(default_factory=CursorConfig)
    gestures: GestureConfig = field(default_factory=GestureConfig)
    scroll: ScrollConfig = field(default_factory=ScrollConfig)
    display: DisplayConfig = field(default_factory=DisplayConfig)

    # ----------------------------------------------------------------- API

    def to_dict(self) -> dict:
        """The whole configuration as plain nested dictionaries."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "AirTouchConfig":
        """Build a validated configuration from a (possibly partial) dictionary."""
        config = cls()
        _apply(config, data, "")
        config.validate()
        return config

    def validate(self) -> None:
        """Raise ``ConfigError`` if any value is out of range."""
        c, t, u = self.camera, self.tracking, self.cursor
        g, s = self.gestures, self.scroll

        _check(c.index >= 0, "camera.index must be 0 or higher")
        _check(c.width >= 160 and c.height >= 120, "camera.width/height must be at least 160x120")
        _check(1 <= c.fps <= 120, "camera.fps must be between 1 and 120")
        _check(c.max_failed_reads >= 1, "camera.max_failed_reads must be at least 1")
        _check(c.reconnect_attempts >= 0, "camera.reconnect_attempts must be 0 or higher")

        _check(bool(t.model_path.strip()), "tracking.model_path must not be empty")
        _check(bool(t.model_url.strip()), "tracking.model_url must not be empty")
        _check(t.max_hands >= 1, "tracking.max_hands must be at least 1")
        for name in ("min_detection_confidence", "min_presence_confidence", "min_tracking_confidence"):
            _check(0.0 <= getattr(t, name) <= 1.0, f"tracking.{name} must be between 0 and 1")

        _check(0.1 <= u.sensitivity <= 5.0, "cursor.sensitivity must be between 0.1 and 5.0")
        _check(0.0 <= u.smoothing <= 0.95, "cursor.smoothing must be between 0.0 and 0.95")
        _check(0.0 <= u.margin_x < 0.5, "cursor.margin_x must be at least 0.0 and less than 0.5")
        _check(0.0 <= u.margin_y < 0.5, "cursor.margin_y must be at least 0.0 and less than 0.5")
        _check(u.deadzone_px >= 0, "cursor.deadzone_px must not be negative")
        _check(u.fast_distance_px > 0, "cursor.fast_distance_px must be greater than 0")
        _check(u.max_step_px > 0, "cursor.max_step_px must be greater than 0")
        _check(u.click_lookback_ms >= 0, "cursor.click_lookback_ms must not be negative")
        _check(u.screen_width >= 0 and u.screen_height >= 0, "cursor.screen_width/height must not be negative")

        _check(0.0 < g.pinch_threshold < 1.0, "gestures.pinch_threshold must be between 0 and 1")
        _check(g.pinch_release_factor >= 1.0, "gestures.pinch_release_factor must be at least 1.0")
        _check(g.pinch_min_reach >= 0.0, "gestures.pinch_min_reach must not be negative")
        _check(0.5 <= g.finger_extended_ratio <= 2.5, "gestures.finger_extended_ratio must be between 0.5 and 2.5")
        _check(g.confirm_frames >= 1, "gestures.confirm_frames must be at least 1")
        _check(g.hand_lost_frames >= 1, "gestures.hand_lost_frames must be at least 1")
        _check(g.drag_hold_seconds >= 0, "gestures.drag_hold_seconds must not be negative")
        _check(g.click_cooldown_seconds >= 0, "gestures.click_cooldown_seconds must not be negative")
        _check(g.right_click_cooldown_seconds >= 0, "gestures.right_click_cooldown_seconds must not be negative")

        _check(0.0 < s.sensitivity <= 5000.0, "scroll.sensitivity must be greater than 0 and at most 5000")
        _check(s.deadzone >= 0, "scroll.deadzone must not be negative")
        _check(0.0 <= s.smoothing <= 0.95, "scroll.smoothing must be between 0.0 and 0.95")

        _check(bool(self.display.window_name.strip()), "display.window_name must not be empty")


# --------------------------------------------------------------------------
# Loading and saving
# --------------------------------------------------------------------------


def load_config(path: Union[str, Path, None] = None) -> AirTouchConfig:
    """Load the configuration.

    Args:
        path: A JSON file.  If ``None``, ``config/airtouch.json`` is used when
            it exists, otherwise the built-in defaults are returned.

    Raises:
        ConfigError: if the file is missing, is not valid JSON, or contains
            unknown or invalid settings.
    """
    if path is None:
        path = default_config_path()
        if path is None:
            return AirTouchConfig.from_dict({})
    path = Path(path).expanduser()
    if not path.is_file():
        raise ConfigError(f"Config file not found: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ConfigError(
            f"{path} is not valid JSON (line {exc.lineno}, column {exc.colno}): {exc.msg}"
        ) from exc
    except OSError as exc:
        raise ConfigError(f"Could not read {path}: {exc}") from exc
    try:
        return AirTouchConfig.from_dict(data)
    except ConfigError as exc:
        raise ConfigError(f"{path}: {exc}") from exc


def save_config(config: AirTouchConfig, path: Union[str, Path]) -> Path:
    """Write a configuration to a JSON file."""
    path = Path(path).expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(config.to_dict(), indent=2) + "\n", encoding="utf-8")
    return path


# --------------------------------------------------------------------------
# Internal helpers
# --------------------------------------------------------------------------


def _check(condition: bool, message: str) -> None:
    if not condition:
        raise ConfigError(message)


def _apply(section: Any, data: Any, path: str) -> None:
    """Copy values from ``data`` into the dataclass ``section``, checking types."""
    if not isinstance(data, Mapping):
        where = f"'{path}'" if path else "the top level"
        raise ConfigError(f"{where} must be a JSON object ({{...}})")

    valid = [f.name for f in fields(section)]
    for key, value in data.items():
        if key.startswith("_"):
            continue  # keys starting with "_" are treated as comments
        full_name = f"{path}.{key}" if path else key
        if key not in valid:
            close = difflib.get_close_matches(key, valid, n=1)
            hint = f" Did you mean '{close[0]}'?" if close else ""
            raise ConfigError(f"Unknown setting '{full_name}'.{hint}")
        current = getattr(section, key)
        if is_dataclass(current):
            _apply(current, value, full_name)
        else:
            setattr(section, key, _coerce(value, current, full_name))


def _coerce(value: Any, current: Any, name: str) -> Any:
    """Check that ``value`` has the same type as the default ``current``."""
    expected = type(current)
    if expected is bool:
        if not isinstance(value, bool):
            raise ConfigError(f"'{name}' must be true or false")
        return value
    if expected is int:
        if isinstance(value, bool) or not isinstance(value, int):
            raise ConfigError(f"'{name}' must be a whole number")
        return value
    if expected is float:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ConfigError(f"'{name}' must be a number")
        return float(value)
    if expected is str:
        if not isinstance(value, str):
            raise ConfigError(f"'{name}' must be text")
        return value
    raise ConfigError(f"'{name}' has an unsupported type")  # pragma: no cover
