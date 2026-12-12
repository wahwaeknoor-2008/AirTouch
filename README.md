# AirTouch

**Control your computer with the movement of your fingers.**

AirTouch is a gesture-controlled air mouse with two ways to try it: a native desktop app and a browser-based Web interface.
The desktop app processes your camera feed locally and can move, click, drag, right-click and scroll on your Mac.
The Web interface performs hand tracking in your browser; an optional local Python companion lets it control the pointer
on **your own Mac**. Each person runs their own companion - the hosted website does not connect to the project author's computer.

> **Status:** Version 1.0, macOS first. The Web pointer companion currently targets macOS. Windows and Linux support are on the
> [roadmap](#future-development-roadmap).
> Gesture thresholds are tuned from hand geometry and every hand and room is a little different, so expect to spend a few
> minutes tuning them - see [Tuning](#tuning-your-experience).

---

## Table of contents

1. [Features](#features)
2. [How AirTouch works](#how-airtouch-works)
3. [Technology stack](#technology-stack)
4. [Architecture overview](#architecture-overview)
5. [Project structure](#project-structure)
6. [Installation](#installation)
7. [Starting AirTouch](#starting-airtouch)
8. [AirTouch Web companion](#airtouch-web-companion)
9. [Gesture reference](#gesture-reference)
10. [The preview window](#the-preview-window)
11. [macOS permissions](#macos-permissions)
12. [Configuration](#configuration)
13. [Tuning your experience](#tuning-your-experience)
14. [Safety and privacy](#safety-and-privacy)
15. [Running the tests](#running-the-tests)
16. [Troubleshooting](#troubleshooting)
17. [Future development roadmap](#future-development-roadmap)
18. [Contributing and license](#contributing-and-license)

---

## Features

- **Finger cursor** - your index fingertip moves the cursor, with adaptive smoothing against jitter.
- **Pinch to click** - thumb + index finger = left click.
- **Pinch and hold to drag** - hold the pinch and move your hand to drag and drop.
- **Right click** - thumb + middle finger, with clear priority rules so it never fights the left click.
- **Air scrolling** - raise index + middle fingers and move your hand up or down.
- **Fist to pause** - close your hand to freeze everything, open it to resume.
- **Live preview** - camera feed, hand skeleton, tracked fingertip, gesture, status, cursor state and FPS.
- **Adjustable** - sensitivity, smoothing, pinch threshold, scroll speed, camera resolution, mirroring.
- **Safe** - mouse buttons are always released on exit, pause, hand loss, camera loss and crashes.
- **Private** - no video is saved or uploaded; frames are processed in memory only.
- **`--dry-run` mode** - try everything without touching your real mouse.
- **Browser-to-Mac companion** - connect the hosted AirTouch Web interface to your own Mac with a local, token-protected WebSocket companion. See [Connect AirTouch Web to your Mac](docs/web_pointer_bridge.md).
- **Tested** - unit tests that need no webcam, plus a full-pipeline test with fake hardware.

## How AirTouch works

Every camera frame goes through the same pipeline:

```
 Webcam frame
      |
      v
 1. MediaPipe HandLandmarker finds 21 landmarks on your hand
      |
      +--> 2. Index fingertip position --> mapped to screen pixels --> smoothed
      |
      +--> 3. Gesture recognizer looks at the finger shapes and distances
                 (fist? pinch? peace sign?)  and debounces the result
      |
      v
 4. Cursor controller turns "gesture + pointer" into mouse actions
      |
      v
 5. pynput moves the real cursor, clicks and scrolls   (+ the preview shows what happened)
```

A few ideas make it feel natural:

- **Active region.** You do not have to reach the edge of the camera picture to reach the edge of your screen.
  The grey rectangle in the preview is the part of the image that is stretched over your whole screen.
- **Palm-relative distances.** "Fingers touching" is measured relative to the size of your palm, so it works the same
  near or far from the camera.
- **Hysteresis + debouncing.** A pinch is easier to keep than to start, and a new gesture must last a few frames, so a
  single noisy frame never causes a click.
- **Click anchoring.** Squeezing your fingers makes the fingertip wobble, so when a pinch is recognised the cursor
  rewinds a fraction of a second to where you were aiming.

More detail: [docs/architecture.md](docs/architecture.md).

## Technology stack

| Technology | What it does here |
|------------|-------------------|
| **Python 3.10 - 3.12** (3.12 recommended) | Main language |
| **OpenCV** (`opencv-contrib-python`) | Webcam access, frame processing, the preview window |
| **MediaPipe Tasks** (`HandLandmarker`) | Real-time hand landmark detection (the modern Tasks API, not the retired `mp.solutions.hands`) |
| **NumPy** | Landmark arrays and coordinate maths |
| **pynput** | Moves the cursor, presses buttons, scrolls |
| **websockets** | Local WebSocket server used by the optional browser-to-Mac companion |

Pinned dependency set (see `requirements.txt`): `mediapipe 0.10.21`, `numpy 1.26.4`, `opencv-contrib-python 4.11.0.86`,
`pynput >= 1.7.7`, and `websockets >= 14, < 17` for the Web companion. This is the combination that MediaPipe 0.10.21
resolves to on Python 3.12. If you hit an install problem on your machine, please open an issue with your Python version
and the error text.

> **Why `opencv-contrib-python` and not `opencv-python`?** MediaPipe already depends on the contrib build. Both packages
> provide the same `cv2` module, and installing them side by side causes confusing import errors. The contrib build is a
> superset, so everything you would use from `opencv-python` is there.

## Architecture overview

```mermaid
flowchart LR
    CAM[Camera] --> TRK[HandTracker<br/>MediaPipe Tasks]
    TRK --> GR[GestureRecognizer]
    TRK --> MAP[CoordinateMapper] --> SM[PointSmoother]
    GR --> CC[CursorController]
    SM --> CC
    CC --> MB[MouseBackend<br/>pynput / dry-run]
    CC --> OV[Preview overlay]
    CAM --> OV
```

| Responsibility | Module |
|----------------|--------|
| Camera handling | `camera.py` |
| Hand tracking | `hand_tracker.py`, `landmarks.py`, `model_manager.py` |
| Gesture recognition | `gesture_recognizer.py` |
| Cursor control | `cursor_controller.py`, `mouse_backend.py` |
| Coordinate mapping | `coordinate_mapper.py` |
| Cursor smoothing | `smoothing.py` |
| Configuration | `config.py` |
| Preview window | `overlay.py`, `hud.py` |
| Application entry point | `app.py`, `cli.py`, `air_mouse.py` |

## Project structure

```
AirTouch/
|-- README.md                  <- you are here
|-- LICENSE                    MIT
|-- CHANGELOG.md
|-- CONTRIBUTING.md
|-- pyproject.toml             package metadata, pytest settings
|-- requirements.txt           runtime dependencies (pinned, known to work together)
|-- requirements-dev.txt       + pytest
|-- .python-version            3.12
|-- .gitignore
|-- air_mouse.py               start the app:  python air_mouse.py
|
|-- src/airtouch/
|   |-- __init__.py            version number
|   |-- __main__.py            python -m airtouch
|   |-- app.py                 main loop, wires everything together
|   |-- cli.py                 command-line options
|   |-- camera.py              webcam access
|   |-- hand_tracker.py        MediaPipe HandLandmarker
|   |-- landmarks.py           landmark names + HandLandmarks container
|   |-- gesture_recognizer.py  pose helpers + gesture recogniser
|   |-- coordinate_mapper.py   camera -> screen coordinates
|   |-- smoothing.py           jitter removal
|   |-- cursor_controller.py   gestures -> mouse actions (state machine)
|   |-- mouse_backend.py       real (pynput) and dry-run mouse
|   |-- overlay.py             preview window drawing
|   |-- hud.py                 status data for the overlay
|   |-- config.py              settings + JSON loading + validation
|   |-- model_manager.py       model download
|   |-- platform_utils.py      screen size, macOS permission checks
|   |-- fps.py                 FPS counter
|   `-- errors.py              custom exceptions
|
|-- config/
|   `-- default_config.json    every setting with its default value
|
|-- models/
|   `-- .gitkeep               the model is downloaded here (not committed)
|
|-- tests/                     no webcam needed
|   |-- helpers.py             synthetic hands + fake mouse
|   |-- test_gestures.py       gestures, pinch, pause, debouncing
|   |-- test_coordinate_mapping.py
|   |-- test_smoothing.py
|   |-- test_cursor_controller.py   clicks, drag, right click, scroll, safety
|   |-- test_config.py
|   |-- test_model_manager.py
|   |-- test_fps.py
|   `-- test_app_pipeline.py   whole app with fake camera/tracker/mouse
|
|-- scripts/
|   |-- setup.sh               one-command setup
|   |-- web_bridge.py          local companion for the browser edition
|   `-- run.sh                 start the desktop app using the venv
|
|-- docs/
|   |-- installation.md
|   |-- web_pointer_bridge.md  connect the Web app to your own Mac
|   |-- macos_permissions.md
|   |-- configuration.md
|   `-- architecture.md
|
`-- .github/workflows/tests.yml    runs the tests on GitHub
```

## Installation

You need a Mac with a webcam, **Python 3.10, 3.11 or 3.12**, and Git. Check your Python version:

```bash
python3 --version
```

If it is 3.13 or newer, install 3.12 alongside it (it does not replace anything). MediaPipe does not support newer
versions yet:

```bash
brew install python@3.12
```

Then, in the **Terminal**:

```bash
# 1. Get the code (replace YOUR_REPOSITORY_URL with the URL of YOUR GitHub repository)
git clone YOUR_REPOSITORY_URL
cd AirTouch

# 2. Create and activate a virtual environment
python3.12 -m venv venv
source venv/bin/activate

# 3. Install the dependencies
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m pip install -e .       # install the local package for app and bridge scripts

# 4. Download the hand model (about 8 MB, one time)
python air_mouse.py --download-model
```

Or let the helper script do steps 2-4: `bash scripts/setup.sh`.

Full guide with explanations: [docs/installation.md](docs/installation.md).

## Starting AirTouch

Always **try the dry run first** - it shows the camera preview and logs what would happen, without touching your mouse:

```bash
source venv/bin/activate        # once per new Terminal window
python air_mouse.py --dry-run
```

When the hand tracking looks good, run it for real:

```bash
python air_mouse.py
```

Useful options (`python air_mouse.py --help` lists them all):

```bash
python air_mouse.py --sensitivity 1.5      # faster cursor
python air_mouse.py --smoothing 0.75       # steadier cursor
python air_mouse.py --camera 1             # use a different camera
python air_mouse.py --config my.json       # use another config file
python air_mouse.py -v                     # extra debug output
```

**To quit:** click the AirTouch window and press **Q** or **ESC**, or press **Ctrl+C** in the Terminal.

## AirTouch Web companion

Want to try the browser edition and control the pointer on your own Mac? Open the
[AirTouch Web demo](https://air-touch-alpha.vercel.app), then run the small local companion on that same Mac.
Select **Connect** beside **Mac pointer**, then paste the session token printed by the companion.

~~~bash
source venv/bin/activate
python scripts/web_bridge.py --origin "https://air-touch-alpha.vercel.app"
~~~

The companion needs macOS **Accessibility** permission for the Terminal app. The browser separately needs **Camera**
permission and may ask for Local network / Loopback access. It listens on `127.0.0.1` only, checks the exact website
origin, and requires the one-time token. Never share or publish that token.

Follow the complete [step-by-step Web companion guide](docs/web_pointer_bridge.md) before connecting. The Web bridge
currently supports index-finger cursor movement and thumb/index pinch press-and-release, including click-and-drag.
The native desktop app has the broader gesture set documented below.

### Run the website locally

In `web/`, use Node.js 22 or 24 and npm. Run `npm ci` followed by `npm run dev`.
Open the localhost URL printed by Vite. Choose **Start camera** to load the tracker,
then move the orange cursor to **Pinch here** and pinch to test a click.
The cursor test works without Python. Connecting a real Mac pointer requires HTTPS
and the companion setup above.

Run `npm run build` to type-check and build the site into `web/dist/`.
For browser tests, run `npx playwright install chromium` once, then `npm test`.
The tests use simulated camera input and a mock companion, so they never move the system pointer.

## Gesture reference

| Action | Gesture | Preview status | Notes |
|--------|---------|----------------|-------|
| **Move cursor** | Point with your index finger (any relaxed hand pose works) | `ACTIVE` | The cursor follows your index fingertip. |
| **Left click** | Touch **thumb + index** fingertips together, then let go | `LEFT CLICK` | One click per pinch, delivered when you release a *quick* pinch. |
| **Drag and drop** | Pinch **thumb + index** and **keep holding** (about 0.4 s), move your hand, then let go | `DRAGGING` | The button is pressed while you hold and released when you separate your fingers. |
| **Right click** | Touch **thumb + middle** fingertips together | `RIGHT CLICK` | One click per pinch, delivered as soon as the pinch is recognised. |
| **Scroll** | Raise **index + middle** fingers, fold ring + pinky ("peace sign"), then move your hand **up or down** | `SCROLLING` | Hand up scrolls up (flip with `scroll.invert`). The cursor stays still. |
| **Pause** | Close your hand into a **fist** | `PAUSED` | Cursor, clicks and scrolling are off and any held button is released. Open your hand to resume. |
| *(no hand)* | - | `NO HAND DETECTED` | Nothing happens; a drag is released if the hand stays lost. |

**Gesture priority** (when poses overlap, the first matching rule wins):

1. Fist -> pause
2. Thumb + index or thumb + middle pinch (the *closer* one wins; a pinch is not switched unless the other is clearly closer)
3. Peace sign -> scroll
4. Anything else -> move

Tips:

- Hold your hand about an arm's length from the camera with good light on it, palm facing the camera.
- For left clicks keep your middle, ring and pinky fingers relaxed and *open* - a tight fist-like pose is read as PAUSE.
- Move steadily and wait for the `LEFT CLICK` label; the click happens when you release the pinch.
- Reach for the screen corners with the grey rectangle, not the camera edge.

## The preview window

| Element | Meaning |
|---------|---------|
| Big word (top left) | `ACTIVE`, `PAUSED`, `LEFT CLICK`, `RIGHT CLICK`, `DRAGGING`, `SCROLLING` or `NO HAND DETECTED` |
| Gesture / Tracking | What the recogniser sees and whether a hand is tracked |
| Cursor | `FOLLOWING`, `HOLDING` (frozen during a click), `PAUSED` or `OFF`, plus screen coordinates |
| FPS | Frames processed per second |
| Speed / Smooth / Scroll | Current live settings |
| Hand skeleton + ringed fingertip | The tracked hand and the point that drives the cursor |
| Grey rectangle | The active region mapped onto your screen |

Keys (click the preview window first):

| Key | Action |
|-----|--------|
| `Q` / `ESC` | Quit safely |
| `SPACE` | Pause / resume manually |
| `[` `]` | Smoothing down / up |
| `-` `=` | Cursor speed down / up |
| `,` `.` | Scroll speed down / up |
| `D` | Show pinch distances (for tuning) |
| `H` | Show / hide help |

## macOS permissions

For the **native desktop app**, grant Camera and Accessibility permission to the app that starts AirTouch (Terminal,
iTerm, VS Code, etc.).

For the **Web edition**:

- **Camera** - grant permission to the browser for the AirTouch website.
- **Accessibility** - grant permission to the Terminal app running `scripts/web_bridge.py`, so the companion can move
  and click the system pointer.

After changing Accessibility permission, **quit the terminal app completely (Cmd+Q) and reopen it**. Step-by-step help:
[docs/macos_permissions.md](docs/macos_permissions.md). The [Web companion guide](docs/web_pointer_bridge.md) has the
browser-specific connection steps.

## Configuration

AirTouch works out of the box. To change settings, copy the template and edit your copy:

```bash
cp config/default_config.json config/airtouch.json
```

`config/airtouch.json` is loaded automatically and is ignored by git. Example (you only need the lines you change):

```json
{
  "cursor": { "sensitivity": 1.4, "smoothing": 0.7 },
  "scroll": { "sensitivity": 400, "invert": true },
  "camera": { "width": 640, "height": 480 }
}
```

Typos are caught: `Unknown setting 'cursor.smothing'. Did you mean 'smoothing'?`

Every setting is explained in [docs/configuration.md](docs/configuration.md).

## Tuning your experience

Start with the **live keys** in the preview window, then copy values you like into `config/airtouch.json`.

| Problem | Try |
|---------|-----|
| Cursor shakes | Raise smoothing (`]`) or `cursor.deadzone_px` |
| Cursor feels laggy | Lower smoothing (`[`) |
| Cursor too slow / fast | `-` / `=` or `cursor.sensitivity` |
| Clicks trigger by accident | Lower `gestures.pinch_threshold` (e.g. 0.25) |
| Hard to click | Raise `gestures.pinch_threshold` (e.g. 0.35). Press `D` to see your real pinch numbers: touching fingertips should show a value clearly below the threshold. |
| Pointing keeps pausing | Lower `gestures.finger_extended_ratio` (e.g. 1.0) |
| Drag starts too late / early | `gestures.drag_hold_seconds` |
| Scrolling too fast / slow / backwards | `,` `.` or `scroll.sensitivity`, `scroll.invert` |

## Safety and privacy

**Safety**

- Mouse buttons are released when you leave a pinch, pause, lose your hand, lose the camera, quit, press Ctrl+C,
  or when the program crashes with an error.
- Clicks have cooldowns, gestures are debounced, and the cursor can never move more than `max_step_px` per frame
  or leave the screen - no sudden jumps.
- If the camera disconnects AirTouch makes the mouse safe first, then tries to reconnect.
- The one thing no program can catch is being force-killed (`kill -9`, power loss). If that happens mid-drag,
  just click once with your real mouse/trackpad.

**Privacy**

- **Native desktop app:** camera frames are processed locally and held in memory only for the moment they are analysed.
  AirTouch does not save or upload video or images. The hand landmark model is downloaded separately from Google's model storage.
- **Web edition:** hand tracking runs in the browser. After camera access is granted, the browser loads the tracker from the site
  and downloads the hand model from Google. MediaPipe may send limited usage and performance metrics.
  Camera frames stay on the device. Only normalized pointer coordinates and the
  left-button state are sent to the companion over the local WebSocket connection.
- The local companion listens on `127.0.0.1:8765`, checks the configured website origin, and requires a newly generated
  one-time token. Do not share the token or expose the companion port to your network.

## Running the tests

No webcam is needed - the tests use made-up hand coordinates and a fake mouse.

```bash
python -m unittest discover -s tests -v      # built in
pytest                                       # optional: pip install -r requirements-dev.txt
```

What is covered: gesture recognition, pinch detection, pause (fist) detection, debouncing, coordinate mapping,
smoothing, left click / drag / right click / scroll behaviour, the mouse-release safety net, configuration
validation, model download handling, and the whole app loop with fake hardware.

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| `No matching distribution found for mediapipe` or NumPy build errors during install | Your Python is too new. Use 3.10 - 3.12: `brew install python@3.12`, then `python3.12 -m venv venv`. |
| `Could not open camera number 0` / no pictures | Grant **Camera** permission to your terminal app, then Cmd+Q and reopen it. Close FaceTime/Zoom/browsers that use the camera. Try `--camera 1`. See [docs/macos_permissions.md](docs/macos_permissions.md). |
| Preview works but the **cursor does not move** | Grant **Accessibility** permission to your terminal app, then Cmd+Q and reopen it. |
| AirTouch Web cannot connect to the Mac | Follow [Web companion troubleshooting](docs/web_pointer_bridge.md#troubleshooting): check that the bridge is running, the origin matches exactly, and Chrome has Loopback / Local network access. |
| `CERTIFICATE_VERIFY_FAILED` while downloading the model | Python from python.org: run `Install Certificates.command` in `/Applications/Python 3.x/`. Or download the model by hand using the link in the error message and put it in `models/`. |
| `NO HAND DETECTED` even though your hand is visible | Improve the lighting, hold your hand at arm's length facing the camera, or lower `tracking.min_detection_confidence` to 0.5. |
| Cursor moves the wrong way left/right | Make sure `camera.mirror` is `true` (the default). |
| ESC / Q do nothing | The preview window must be focused: click on it first, or press Ctrl+C in the Terminal. |
| Cursor only covers part of a multi-monitor setup | Version 1.0 controls the **main display** only. |
| Screen size detected wrongly | Set `cursor.screen_width` and `cursor.screen_height` in your config. |
| Low FPS / warm laptop | Keep `camera.width/height` at 640x480, close other camera apps, and make sure the Mac is not in Low Power mode. |
| Something else | Run `python air_mouse.py --dry-run -v` and read the messages; then open a GitHub issue with them. |

## Future development roadmap

The architecture is built so these can be added without rewriting what exists (see
[docs/architecture.md](docs/architecture.md#where-the-roadmap-plugs-in)).

- [x] **Version 1.0** - finger cursor, left click, right click, drag and drop, scrolling, pause gesture.
- [ ] **Version 2.0** - two-hand gestures, volume and brightness control, media controls, window switching,
  gesture-based keyboard shortcuts.
- [ ] **Version 3.0** - custom gesture configuration, desktop application and settings dashboard,
  user-defined gestures, Windows and Linux support.
- [ ] **Version 4.0** - integration with the future *HoloRoom* project: control 3D objects with hand gestures,
  navigate virtual environments without a physical mouse, VR / immersive interaction where technically feasible.

Smaller ideas: a global hotkey to stop AirTouch even when the preview window is not focused, multi-monitor support,
a double-click gesture, per-user calibration.

## Contributing and license

Contributions are welcome - read [CONTRIBUTING.md](CONTRIBUTING.md). Changes are listed in [CHANGELOG.md](CHANGELOG.md).

AirTouch is released under the [MIT License](LICENSE). The hand landmark model is Google's MediaPipe model
(Apache-2.0) and is downloaded separately.
