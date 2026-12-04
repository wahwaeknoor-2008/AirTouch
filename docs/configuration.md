# Configuration reference

AirTouch works without any configuration. To change a setting:

```bash
cp config/default_config.json config/airtouch.json
```

Edit `config/airtouch.json` (it is ignored by git, so your personal tuning never ends up on GitHub).
AirTouch loads it automatically. You only need to keep the settings you want to change - everything
you delete falls back to the default. You can also point at another file with `--config path/to/file.json`.

Mistakes are caught with friendly messages, for example `Unknown setting 'cursor.smothing'. Did you mean 'smoothing'?`
Keys starting with an underscore (such as `"_note": "..."`) are ignored, so you can use them for comments.

## Command-line overrides

These win over the config file:

| Option | Overrides |
|--------|-----------|
| `--camera N` | `camera.index` |
| `--width W` / `--height H` | `camera.width` / `camera.height` |
| `--no-mirror` | `camera.mirror = false` |
| `--sensitivity X` | `cursor.sensitivity` |
| `--smoothing X` | `cursor.smoothing` |
| `--scroll-sensitivity X` | `scroll.sensitivity` |

## `camera`

| Setting | Default | Meaning |
|---------|---------|---------|
| `index` | `0` | Which camera. 0 is usually the built-in webcam; try 1 for an external or iPhone camera. |
| `width`, `height` | `640`, `480` | Requested resolution. Smaller = faster. 640x480 is plenty for hand tracking. |
| `fps` | `30` | Requested frames per second. |
| `mirror` | `true` | Flip the image like a mirror so moving your hand right moves the cursor right. Leave on. |
| `max_failed_reads` | `30` | This many failed camera reads in a row means "camera lost". |
| `reconnect_attempts` | `3` | How often AirTouch tries to reopen a lost camera before giving up. |

## `tracking`

| Setting | Default | Meaning |
|---------|---------|---------|
| `model_path` | `models/hand_landmarker.task` | Where the model file lives (relative paths start at the project folder). |
| `model_url` | Google's official URL | Where to download the model from. |
| `max_hands` | `1` | Hands tracked at once. Version 1.0 uses one. |
| `min_detection_confidence` | `0.6` | How sure MediaPipe must be before it reports a new hand (0-1). |
| `min_presence_confidence` | `0.6` | How sure it must be that the hand is still there (0-1). |
| `min_tracking_confidence` | `0.6` | How sure it must be about the tracked landmarks (0-1). |

Raise the confidences if you get "ghost" hands; lower them if your hand is lost too easily (for example in dim light).

## `cursor`

| Setting | Default | Meaning |
|---------|---------|---------|
| `sensitivity` | `1.0` | Cursor speed (0.1-5). At 2.0, half the hand movement crosses the whole screen. |
| `smoothing` | `0.6` | 0 = raw/twitchy, 0.95 = very smooth but laggy. Applies to slow movement; fast flicks stay responsive. |
| `margin_x`, `margin_y` | `0.15` | Unused border of the camera image. You reach the screen edge without reaching the camera edge. |
| `deadzone_px` | `2.0` | Movements smaller than this (in pixels) are ignored - keeps a resting hand still. |
| `fast_distance_px` | `150.0` | Steps at least this long skip most of the smoothing. |
| `max_step_px` | `180.0` | The cursor never travels further than this in one frame (prevents sudden jumps). |
| `click_lookback_ms` | `200` | When you pinch, the cursor rewinds to where it was this long ago, because the pinch itself makes the fingertip wobble. `0` turns it off. |
| `screen_width`, `screen_height` | `0`, `0` | `0` = detect automatically. Set both if detection fails. |

## `gestures`

All distances are measured in **palm sizes** (wrist to middle knuckle), so they do not change when you
move closer to or further from the camera.

| Setting | Default | Meaning |
|---------|---------|---------|
| `pinch_threshold` | `0.30` | Fingertips closer than this start a pinch. **Higher = easier to pinch** (more accidental clicks); lower = you must squeeze harder. |
| `pinch_release_factor` | `1.4` | A pinch only ends when the distance exceeds `pinch_threshold x this`. Prevents flicker. |
| `pinch_min_reach` | `0.35` | A fingertip must be at least this far from its own knuckle to count as a pinch, so a curled finger resting on the thumb is ignored. |
| `finger_extended_ratio` | `1.1` | How straight a finger must be to count as "extended". If a pointing finger keeps triggering PAUSED, lower it a little (e.g. 1.0). |
| `confirm_frames` | `3` | A new gesture must last this many frames to be accepted (about 0.1 s at 30 fps). |
| `hand_lost_frames` | `5` | Frames without a hand before NO HAND (and before a drag is dropped). |
| `drag_hold_seconds` | `0.4` | Holding a pinch longer than this starts a drag instead of a click. |
| `click_cooldown_seconds` | `0.15` | Minimum time between two left clicks. |
| `right_click_cooldown_seconds` | `0.5` | Minimum time between two right clicks. |

## `scroll`

| Setting | Default | Meaning |
|---------|---------|---------|
| `sensitivity` | `250.0` | Scroll steps for a hand movement across the full camera height. Higher = faster scrolling. |
| `deadzone` | `0.002` | Hand movements smaller than this per frame are ignored. |
| `smoothing` | `0.5` | Smooths the scroll speed (0-0.95). |
| `invert` | `false` | `true` = moving the hand up scrolls the page down. |

## `display`

| Setting | Default | Meaning |
|---------|---------|---------|
| `window_name` | `AirTouch` | Title of the preview window. |
| `show_landmarks` | `true` | Draw the hand skeleton. |
| `show_active_region` | `true` | Draw the rectangle of the camera image that maps to your screen. |
| `show_help_on_start` | `true` | Show the key list when AirTouch starts (press `H` to toggle). |

## Live tuning keys

While the preview window is focused:

| Key | Action |
|-----|--------|
| `[` / `]` | Smoothing down / up (steps of 0.05) |
| `-` / `=` | Cursor speed down / up (steps of 0.1) |
| `,` / `.` | Scroll speed down / up (steps of 25) |
| `D` | Show the pinch distances (great for tuning `pinch_threshold`) |
| `SPACE` | Pause / resume manually |
| `H` | Show / hide the help |
| `Q` or `ESC` | Quit |

Live changes are not saved. When you like a value, copy it into `config/airtouch.json`.
