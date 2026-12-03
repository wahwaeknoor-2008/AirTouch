# AirTouch

**Control your computer with the movement of your fingers.**

AirTouch is an experimental webcam-based air mouse. It uses MediaPipe hand landmarks to track your index finger and translate a small set of hand gestures into desktop mouse actions. The first release is aimed at macOS and is designed to be extended over time.

> **Project status:** early prototype (v0.1.0). The gesture thresholds and camera placement may need adjustment for your lighting, hand size, camera angle, and display.

## Features in v0.1.0

| Gesture | Action |
| --- | --- |
| Move your index fingertip | Move the cursor |
| Pinch thumb + index finger | Left click; keep pinched to drag |
| Pinch thumb + middle finger while index is extended | Right click once |
| Extend index + middle fingers while folding ring + pinky | Scroll vertically |
| Close all four fingers into a fist | Pause cursor control |
| Press `Space` in the preview | Toggle pause/resume |
| Press `Q` or `Esc` in the preview | Quit |

**Click and drag behavior:** AirTouch presses the left mouse button while the thumb/index pinch is held. Releasing the pinch releases the button. A short pinch therefore behaves like a click; moving while holding the pinch behaves like drag-and-drop.

## How it works

1. OpenCV reads frames from the webcam.
2. AirTouch mirrors the camera preview (by default) so movement feels natural.
3. MediaPipe Tasks Hand Landmarker detects 21 hand landmarks locally on the computer.
4. The gesture recognizer classifies the current hand pose.
5. The coordinate mapper maps the index fingertip to the desktop display.
6. A smoothing filter reduces cursor jitter.
7. `pynput` sends mouse movement, click, drag, and scroll events to macOS.

The MediaPipe model is downloaded the first time the application starts and stored in `~/.cache/airtouch/models/`. It is not committed to Git. Camera frames are processed locally by AirTouch and are not saved by this application.

## Requirements

- macOS on Apple Silicon (M-series recommended for this initial release).
- Python 3.13 recommended for the macOS setup below. The package metadata allows Python 3.11–3.13.
- A built-in or USB webcam.
- An internet connection on first launch to download the hand landmark model.
- Camera and Accessibility permissions for the terminal/editor that launches Python.

MediaPipe's current Python setup guide lists Apple Silicon macOS and Python 3.9–3.14 as supported for Tasks. AirTouch's project configuration is intentionally narrower and targets Python 3.11–3.13 for a reproducible first release.

## Installation on macOS

### 1. Get the repository

Clone the AirTouch repository:

```bash
git clone https://github.com/wahwaeknoor-2008/AirTouch.git
cd AirTouch
```

Replace `YOUR_REPOSITORY_URL` with your actual GitHub clone URL.

### 2. Create a virtual environment and install dependencies

Recommended Python 3.13 commands:

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

You can also use the setup script:

```bash
./scripts/setup.sh
```

If your Python 3.13 executable has a different name, run the script with `PYTHON_BIN=/path/to/python`.

### 3. Grant macOS permissions

Follow [`docs/macos_permissions.md`](docs/macos_permissions.md). The terminal or editor used to run AirTouch may need Camera and Accessibility permissions.

### 4. Launch AirTouch

```bash
source .venv/bin/activate
python -m airtouch.app
```

Or:

```bash
./scripts/run.sh
```

The first launch downloads the MediaPipe hand model automatically. You may also download it ahead of time:

```bash
python scripts/download_model.py
```

## First-time usage tips

- Place the camera at roughly eye level, about an arm's length away.
- Keep your hand and fingers visible inside the camera frame.
- Use even lighting and avoid a bright window directly behind your hand.
- Start with your palm facing the camera.
- Move slowly at first; cursor smoothing is enabled by default.
- The grey rectangle in the preview is the active movement region. Move your fingertip within it to cover the desktop.
- To drag, pinch thumb and index finger, move the hand, then separate the fingers to release.

## Configuration

Edit `config.json` to tune the experience. Changes take effect the next time AirTouch starts.

| Setting | Default | Purpose |
| --- | ---: | --- |
| `camera_index` | `0` | Camera device index |
| `camera_width` / `camera_height` | `1280` / `720` | Requested camera resolution |
| `mirror_view` | `true` | Mirror the preview and tracking coordinates |
| `active_margin_x` / `active_margin_y` | `0.12` | Ignore the outer camera-frame edges |
| `smoothing` | `0.28` | Cursor smoothing; higher is faster, lower is steadier |
| `pinch_threshold` | `0.34` | Thumb/finger distance threshold relative to palm width |
| `scroll_sensitivity` | `650.0` | Vertical scrolling response |
| `scroll_dead_zone` | `0.0015` | Ignore tiny hand movements while scrolling |
| `hand_detection_confidence` | `0.6` | Minimum initial detection confidence |
| `hand_presence_confidence` | `0.6` | Minimum hand-presence confidence |
| `hand_tracking_confidence` | `0.6` | Minimum tracking confidence |
| `max_hands` | `1` | One tracked hand is supported in v0.1.0 |

If your cursor feels jittery, lower `smoothing` a little (for example, `0.20`). If it feels too slow to catch up, raise it (for example, `0.40`). If pinches are not detected consistently, adjust `pinch_threshold` in small increments.

## Tests

The unit tests do not open a webcam or control the real mouse. Run them with:

```bash
source .venv/bin/activate
pytest
```

## Repository structure

```text
AirTouch/
├── .github/workflows/tests.yml
├── docs/
│   ├── installation.md
│   └── macos_permissions.md
├── scripts/
│   ├── test_cameras.py
│   ├── download_model.py
│   ├── run.sh
│   └── setup.sh
├── src/airtouch/
│   ├── app.py
│   ├── camera.py
│   ├── config.py
│   ├── coordinate_mapper.py
│   ├── cursor_controller.py
│   ├── gesture_recognizer.py
│   ├── hand_tracker.py
│   ├── model_manager.py
│   ├── overlay.py
│   └── smoothing.py
├── tests/
├── config.json
├── LICENSE
├── pyproject.toml
└── requirements.txt
```

## Troubleshooting

### The webcam stops returning frames or AirTouch selects the iPhone

macOS may expose an iPhone using Continuity Camera as a camera device. To identify the MacBook's built-in camera:

1. Close apps that may be using the camera (such as FaceTime, Photo Booth, Zoom, or browser video-call tabs).
2. Run `python scripts/test_cameras.py`.
3. Look at each preview. Press `N` or `Space` to test the next camera; press `Q` when you have identified the MacBook's built-in camera.
4. Open `config.json` and change `"camera_index": 0` to the index you identified.
5. Save the file and launch AirTouch again.

If you do not want to use the iPhone as a webcam, turn off **Continuity Camera** on the iPhone under **Settings → General → AirPlay & Continuity → Continuity Camera**.

### The webcam does not open

- Check **System Settings → Privacy & Security → Camera**.
- Allow Camera access for Terminal, iTerm, VS Code, or whichever app runs Python.
- Check `camera_index` in `config.json` if you have multiple cameras.
- Quit and reopen the app after changing macOS permissions.

### The cursor does not move

- Follow the Accessibility steps in [`docs/macos_permissions.md`](docs/macos_permissions.md).
- Confirm you launched AirTouch from the terminal/editor that received permission.
- Try opening and closing the app after enabling permission.

### The model cannot download

- Check your internet connection and try again.
- The model is cached at `~/.cache/airtouch/models/hand_landmarker.task`.
- You can remove a partial download and restart; AirTouch downloads to a temporary file and then moves it into place.

### Cursor movement is inverted or feels unnatural

- `mirror_view` defaults to `true`, which usually feels natural for a selfie-style webcam.
- If you change it to `false`, the camera view and cursor direction may feel different. The mapper follows the displayed frame coordinates.

### Camera is very slow

- Reduce `camera_width` and `camera_height` to `960` and `540`.
- Close other applications using the webcam.
- Ensure the computer is not in Low Power Mode if performance is poor.

## Safety and privacy

- AirTouch is experimental. Keep a physical mouse or trackpad available.
- Use the fist gesture, `Space`, or `Q`/`Esc` to pause or stop.
- The application releases a held left mouse button on normal exit and common error paths.
- Do not use the first prototype for safety-critical or high-stakes actions.
- Webcam frames are not recorded or uploaded by AirTouch. MediaPipe processes the input locally; consult Google's MediaPipe privacy documentation for information about MediaPipe Tasks metrics.

## Roadmap

### v0.1.0 — Initial prototype
- [x] Index-finger cursor movement
- [x] Cursor smoothing and active-area mapping
- [x] Thumb/index pinch click and drag
- [x] Thumb/middle pinch right-click
- [x] Two-finger scrolling
- [x] Fist and keyboard pause
- [x] Webcam overlay and FPS display
- [x] Unit tests for core gesture and mapping logic

### v0.2.0 — Usability improvements
- [ ] Calibration wizard
- [ ] On-screen settings panel
- [ ] Better gesture calibration across hand orientations
- [ ] Configurable gesture bindings
- [ ] Improved scroll inertia and tuning

### v0.3.0 — Desktop experience
- [ ] Menu-bar application
- [ ] Start/stop hotkey outside the preview window
- [ ] Per-user profiles
- [ ] Windows and Linux support

### Future — HoloRoom integration
- [ ] Gesture-based manipulation of 3D objects
- [ ] Navigate reconstructed spaces with hand gestures
- [ ] VR and immersive interaction experiments

## License

AirTouch is released under the MIT License. See [`LICENSE`](LICENSE).
