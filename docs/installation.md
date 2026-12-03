# Installation

These instructions target macOS on Apple Silicon (M-series) and Python 3.13.

## Requirements

- macOS 11 or newer on Apple Silicon for the prebuilt MediaPipe wheel used by the current dependency set.
- Python 3.13 (recommended for this setup).
- A built-in or USB webcam.
- A working internet connection for the first launch, which downloads the hand landmark model.

Check your Python version:

```bash
python3.13 --version
```

If you have multiple Python versions installed, use `python3.13` in the commands below.

## Install from a cloned repository

```bash
git clone YOUR_REPOSITORY_URL
cd AirTouch
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

## Run

```bash
python -m airtouch.app
```

The first launch downloads the MediaPipe Hand Landmarker model into `~/.cache/airtouch/models/`. The model is not stored in the Git repository.

## Run tests

```bash
pytest
```

## Permissions

Follow [macOS permissions](macos_permissions.md) if the camera does not open or AirTouch cannot move the cursor.
