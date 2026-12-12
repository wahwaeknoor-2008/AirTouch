# Changelog

All notable changes to AirTouch are recorded here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Changed
- Redesigned AirTouch Web around the camera preview, illustrated gesture guide, cursor test and optional Mac connection.
- Load hand tracking after camera permission and release held clicks if tracking is interrupted.

## [1.0.0] - 2026-12-03

First release.

### Added
- Index-fingertip cursor control with adaptive smoothing and adjustable sensitivity.
- Thumb + index pinch: left click; pinch and hold: drag and drop.
- Thumb + middle pinch: right click, with clear priority rules against the left-click pinch.
- Air scrolling with the index + middle fingers.
- Fist gesture to pause tracking.
- Live camera preview with hand landmarks, active region, gesture, status, cursor state and FPS.
- Keyboard controls in the preview window (quit, pause, live tuning, help, debug numbers).
- MediaPipe **Tasks** HandLandmarker with automatic model download.
- JSON configuration file, command-line overrides and a `--dry-run` mode.
- macOS Accessibility and Camera permission checks with step-by-step help.
- Safety: mouse buttons are released on exit, crash, pause, hand loss and camera loss.
- Unit tests that run without a webcam, including a full-pipeline test with fake hardware.
