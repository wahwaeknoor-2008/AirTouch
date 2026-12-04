"""End-to-end tests of the whole app loop using fake camera, tracker and display.

No webcam, MediaPipe, OpenCV window or real mouse is involved.
"""

import unittest

import numpy as np

import helpers
from helpers import FIST, LEFT, PEACE_SIGN, RecordingMouse, make_hand
from airtouch.app import AirTouchApp
from airtouch.config import AirTouchConfig
from airtouch.errors import CameraError
from airtouch.hud import Status

SCREEN = (1000, 800)
FRAME = np.zeros((480, 640, 3), dtype=np.uint8)


class FakeClock:
    def __init__(self):
        self.t = 100.0

    def __call__(self):
        self.t += 1 / 30
        return self.t


class FakeCamera:
    def __init__(self, fail_after=None, can_reconnect=False):
        self.reads = 0
        self.fail_after = fail_after
        self.can_reconnect = can_reconnect
        self.released = False
        self.reconnects = 0

    def read(self):
        self.reads += 1
        if self.fail_after is not None and self.reads > self.fail_after:
            raise CameraError("unplugged")
        return FRAME

    def reconnect(self):
        self.reconnects += 1
        if self.can_reconnect:
            self.fail_after = None
            return True
        return False

    def release(self):
        self.released = True


class ScriptedTracker:
    """Returns one scripted hand (or None) per frame; the last one repeats."""

    def __init__(self, script, crash_at=None):
        self.script = script
        self.i = 0
        self.crash_at = crash_at
        self.closed = False

    def detect(self, frame, timestamp_ms):
        if self.crash_at is not None and self.i == self.crash_at:
            raise RuntimeError("unexpected bug")
        hand = self.script[min(self.i, len(self.script) - 1)]
        self.i += 1
        return hand

    def close(self):
        self.closed = True


class FakeDisplay:
    def __init__(self, quit_after, keys=None):
        self.frames = 0
        self.quit_after = quit_after
        self.keys = keys or {}
        self.huds = []
        self.closed = False

    def show(self, frame, hand, hud):
        self.frames += 1
        self.huds.append(hud)
        if self.frames >= self.quit_after:
            return ord("q")
        return self.keys.get(self.frames, -1)

    def close(self):
        self.closed = True


def hands(kwargs, n):
    return [make_hand(**kwargs) for _ in range(n)]


def build(script, frames=60, keys=None, camera=None, crash_at=None, mouse=None):
    mouse = mouse or RecordingMouse(start=(0, 0))
    camera = camera or FakeCamera()
    tracker = ScriptedTracker(script, crash_at)
    display = FakeDisplay(frames, keys)
    app = AirTouchApp(
        AirTouchConfig(),
        camera=camera, tracker=tracker, mouse=mouse, display=display,
        screen_size=SCREEN, clock=FakeClock(), sleep=lambda s: None,
    )
    return app, mouse, camera, tracker, display


class PipelineTests(unittest.TestCase):
    def test_finger_in_the_middle_puts_the_cursor_in_the_middle(self):
        hand = make_hand(wrist=(0.5, 0.8))
        tip = hand.point(8)  # where the index fingertip is in the image
        app, mouse, *_ = build([hand])
        app.run()
        # The cursor ends up exactly where the mapper says the fingertip belongs.
        expected_x = (tip[0] - 0.15) / 0.7 * (SCREEN[0] - 1)
        expected_y = (tip[1] - 0.15) / 0.7 * (SCREEN[1] - 1)
        self.assertAlmostEqual(mouse.position[0], max(0, expected_x), delta=3)
        self.assertAlmostEqual(mouse.position[1], max(0, expected_y), delta=3)

    def test_moving_the_hand_right_moves_the_cursor_right(self):
        left_hand = make_hand(wrist=(0.40, 0.7))
        right_hand = make_hand(wrist=(0.60, 0.7))
        app1, mouse1, *_ = build([left_hand])
        app1.run()
        app2, mouse2, *_ = build([right_hand])
        app2.run()
        self.assertGreater(mouse2.position[0], mouse1.position[0])

    def test_fist_pauses_everything_and_shows_paused(self):
        script = hands({}, 20) + hands(FIST, 40)
        app, mouse, _, _, display = build(script, frames=60)
        app.run()
        self.assertIs(display.huds[-1].status, Status.PAUSED)
        position_when_paused = [e for e in mouse.events if e[0] == "move"][-1]
        moves_after = [e for e in mouse.events[mouse.events.index(position_when_paused) + 1:]
                       if e[0] == "move"]
        self.assertEqual(moves_after, [])

    def test_no_hand_status(self):
        app, mouse, _, _, display = build([None], frames=15)
        app.run()
        self.assertIs(display.huds[-1].status, Status.NO_HAND)
        self.assertEqual(mouse.events, [])

    def test_quick_pinch_clicks_once(self):
        script = (
            hands({}, 20)
            + hands(dict(pinch="index"), 8)
            + hands({}, 20)
        )
        app, mouse, *_ = build(script, frames=len(script))
        app.run()
        self.assertEqual(mouse.count("click", LEFT), 1)

    def test_scroll_gesture_scrolls(self):
        script = hands(PEACE_SIGN, 10)
        for i in range(30):
            script.append(make_hand(**PEACE_SIGN, wrist=(0.5, 0.8 - 0.004 * i)))
        app, mouse, *_ = build(script, frames=len(script))
        app.run()
        self.assertGreater(mouse.scroll_total(), 0)

    def test_keyboard_controls(self):
        keys = {5: ord(" "), 10: ord(" "), 12: ord("]"), 14: ord("="), 16: ord("."), 18: ord("d")}
        app, _, _, _, display = build([make_hand()], frames=25, keys=keys)
        smoothing_before = app.config.cursor.smoothing
        app.run()
        huds = display.huds
        self.assertIs(huds[6].status, Status.PAUSED)             # SPACE paused
        self.assertIsNot(huds[14].status, Status.PAUSED)         # SPACE resumed
        self.assertAlmostEqual(huds[-1].smoothing, smoothing_before + 0.05)
        self.assertAlmostEqual(huds[-1].sensitivity, 1.1)
        self.assertAlmostEqual(huds[-1].scroll_sensitivity, 275.0)
        self.assertTrue(huds[-1].show_debug)

    def test_escape_quits(self):
        app, _, _, _, display = build([make_hand()], frames=1000, keys={3: 27})
        app.run()
        self.assertEqual(display.frames, 3)


class SafetyTests(unittest.TestCase):
    def dragging_script(self):
        return hands({}, 20) + hands(dict(pinch="index"), 60)

    def test_button_is_released_when_the_user_quits_mid_drag(self):
        script = self.dragging_script()
        app, mouse, camera, tracker, display = build(script, frames=len(script))
        app.run()
        self.assertEqual(mouse.count("press", LEFT), 1)
        self.assertEqual(mouse.count("release", LEFT), 1)
        self.assertTrue(camera.released and tracker.closed and display.closed)

    def test_button_is_released_when_the_program_crashes_mid_drag(self):
        script = self.dragging_script()
        app, mouse, camera, tracker, display = build(script, frames=500, crash_at=70)
        with self.assertRaises(RuntimeError):
            app.run()
        self.assertEqual(mouse.count("press", LEFT), 1)
        self.assertEqual(mouse.count("release", LEFT), 1)
        self.assertTrue(camera.released and tracker.closed and display.closed)

    def test_camera_unplugged_mid_drag_releases_the_button_and_reports_the_error(self):
        script = self.dragging_script()
        camera = FakeCamera(fail_after=70, can_reconnect=False)
        app, mouse, *_ = build(script, frames=500, camera=camera)
        with self.assertRaises(CameraError):
            app.run()
        self.assertEqual(camera.reconnects, app.config.camera.reconnect_attempts)
        self.assertEqual(mouse.count("release", LEFT), 1)

    def test_camera_that_comes_back_lets_the_app_continue(self):
        camera = FakeCamera(fail_after=20, can_reconnect=True)
        app, mouse, _, _, display = build([make_hand()], frames=50, camera=camera)
        app.run()
        self.assertEqual(camera.reconnects, 1)
        self.assertEqual(display.frames, 50)


if __name__ == "__main__":
    unittest.main()
