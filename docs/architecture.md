# Architecture

AirTouch is split into small modules that each do **one job**. This page explains how they fit
together so you can read, change and extend the code with confidence.

## The big picture: what happens in one frame

```mermaid
flowchart LR
    CAM[camera.py<br/>Camera] -->|BGR frame| TRK[hand_tracker.py<br/>HandTracker]
    TRK -->|HandLandmarks<br/>21 points| GR[gesture_recognizer.py<br/>GestureRecognizer]
    TRK -->|index fingertip x,y| MAP[coordinate_mapper.py<br/>CoordinateMapper]
    MAP -->|screen pixels| SM[smoothing.py<br/>PointSmoother]
    GR -->|stable Gesture| CC[cursor_controller.py<br/>CursorController]
    SM -->|smooth pointer| CC
    CC -->|move / click / scroll| MB[mouse_backend.py<br/>MouseBackend]
    MB --> OS[(Your real mouse<br/>via pynput)]
    CC -->|Status| HUD[hud.py<br/>HudState]
    HUD --> OV[overlay.py<br/>OpenCvDisplay]
    CAM -->|frame| OV
    APP{{app.py<br/>AirTouchApp<br/>main loop}} -.runs.-> CAM
    CFG[config.py] -.settings.-> APP
```

`app.py` owns the loop. It asks the camera for a frame, passes it down the pipeline, and shows the result.

## Modules

| Module | Responsibility | Imports OpenCV / MediaPipe? |
|--------|----------------|:---:|
| `camera.py` | Open the webcam, read frames, mirror them, detect a lost camera, reconnect | OpenCV |
| `hand_tracker.py` | Run MediaPipe's **HandLandmarker (Tasks API)** and return `HandLandmarks` | both |
| `landmarks.py` | Names for the 21 landmarks and the `HandLandmarks` container | no |
| `gesture_recognizer.py` | Pose helpers + `GestureRecognizer` (priorities, hysteresis, debouncing) | no |
| `coordinate_mapper.py` | Camera coordinates -> screen pixels (active region + sensitivity) | no |
| `smoothing.py` | Adaptive jitter removal | no |
| `cursor_controller.py` | The state machine that turns gestures into mouse actions | no |
| `mouse_backend.py` | `MouseBackend` interface, real (pynput) and dry-run implementations | no |
| `overlay.py` | The preview window: landmarks, status, FPS, help | OpenCV |
| `hud.py` | `Status` enum and `HudState` data for the overlay | no |
| `config.py` | Settings as dataclasses, JSON loading, validation | no |
| `model_manager.py` | Download the `.task` model file safely | no |
| `platform_utils.py` | Screen size and macOS permission checks | no |
| `fps.py` | Frames-per-second counter | no |
| `errors.py` | Custom exceptions | no |
| `app.py` | Builds everything and runs the loop | no (lazy) |
| `cli.py` | Command-line options and friendly error messages | no |

The "no" column is the secret to easy testing: **almost all the logic can run without a camera**, so the
unit tests feed it made-up landmark coordinates.

## Design decisions worth knowing

**1. Dependency injection.** `AirTouchApp` accepts a camera, tracker, mouse and display as optional arguments.
Normally it builds the real ones; tests pass fakes (`tests/test_app_pipeline.py`). Likewise `CursorController`
talks to a `MouseBackend`, never to pynput directly - which is also how `--dry-run` works.

**2. Lazy imports.** `cv2`, `mediapipe` and `pynput` are imported only when the real component is created.
That keeps the tests light and gives clear "please install X" errors.

**3. Gesture priority.** Rules are checked in a fixed order so two gestures can never fight:

```
no hand  >  fist (PAUSED)  >  pinch (LEFT / RIGHT)  >  scroll pose  >  move
```

**4. Hysteresis and debouncing.** A pinch needs a *closer* distance to start than to stay active, and a new
gesture must last `confirm_frames` frames. Together they stop flicker from becoming repeated clicks.

**5. Size independence.** Every distance is divided by the palm size and corrected for the image's aspect ratio,
so thresholds work at any distance from the camera and any camera shape.

**6. Safety first.** The mouse is released by: leaving a pinch, pausing, losing the hand, losing the camera,
quitting, an exception (`finally` in `AirTouchApp.run`) and an `atexit` hook.

## The cursor state machine

How the **left button** behaves (`cursor_controller.py`):

```mermaid
stateDiagram-v2
    [*] --> IDLE
    IDLE --> PENDING: pinch confirmed<br/>(cursor rewinds, then freezes)
    PENDING --> IDLE: pinch released quickly<br/>= one LEFT CLICK
    PENDING --> DRAGGING: held for drag_hold_seconds<br/>= button pressed
    DRAGGING --> IDLE: pinch released<br/>= button released
    PENDING --> IDLE: pause / hand lost<br/>= click cancelled
    DRAGGING --> IDLE: pause / hand lost<br/>= button released
```

## How to add a new gesture

Say you want a "thumbs up" gesture that presses Play/Pause (a Version 2.0 feature).

1. **Name it** - add `THUMBS_UP = "THUMBS_UP"` to the `Gesture` enum in `gesture_recognizer.py`.
2. **Detect it** - write a pose helper, e.g. `is_thumbs_up(hand)`, next to `is_fist`.
3. **Prioritise it** - add one `if is_thumbs_up(hand): return Gesture.THUMBS_UP, ...` in
   `GestureRecognizer._analyse`, at the right place in the priority list.
4. **Act on it** - handle it in `CursorController._on_enter` (or a new controller class for non-mouse actions).
5. **Show it** - add a `Status` value in `hud.py` and a colour in `overlay.py` if you want an indicator.
6. **Test it** - add a hand to `tests/helpers.py` (or tweak `make_hand`) and assert it is classified correctly.

## Where the roadmap plugs in

| Roadmap item | Where it fits |
|--------------|---------------|
| Two-hand gestures | `HandTracker.detect` returns a list of hands instead of one; `GestureRecognizer` gets one instance per hand or a pair-aware rule. |
| Volume / brightness / media / window switching / shortcuts | New "action backends" next to `mouse_backend.py` (keyboard, system controls) and a gesture-to-action table. |
| Custom gestures and settings dashboard | Replace the hard-coded rules with data-driven rules loaded from config; the dashboard edits `config/airtouch.json`. |
| Windows / Linux | New `platform_utils` branches and, if needed, new `MouseBackend` implementations. |
| HoloRoom / 3D control | Reuse `HandTracker` + `GestureRecognizer`; replace `CursorController` with a 3D-interaction controller. `HandLandmarks` already carries MediaPipe's depth (z) values. |
