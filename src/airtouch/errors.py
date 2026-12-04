"""Custom exceptions used across AirTouch.

Every error that AirTouch raises on purpose inherits from ``AirTouchError``.
That lets the command-line entry point catch them all in one place and show
the user a friendly message instead of a scary Python traceback.
"""


class AirTouchError(Exception):
    """Base class for all expected AirTouch errors."""


class ConfigError(AirTouchError):
    """The configuration file or a command-line option is invalid."""


class CameraError(AirTouchError):
    """The webcam could not be opened, or it stopped working."""


class TrackerError(AirTouchError):
    """The hand-tracking model could not be loaded or failed on a frame."""


class ModelError(AirTouchError):
    """The hand landmark model file is missing or could not be downloaded."""


class AccessibilityPermissionError(AirTouchError):
    """macOS has not given this program permission to control the mouse."""


class PlatformError(AirTouchError):
    """Something about the operating system prevents AirTouch from working."""
