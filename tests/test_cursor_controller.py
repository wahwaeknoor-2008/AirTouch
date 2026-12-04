import unittest

import helpers
from helpers import LEFT, RIGHT, RecordingMouse
from airtouch.config import CursorConfig, GestureConfig, ScrollConfig
from airtouch.cursor_controller import CursorController
from airtouch.gesture_recognizer import Gesture
from airtouch.hud import Status

DT = 1 / 30
SCREEN = (1000, 800)


def make_controller(max_step=10_000.0, lookback_ms=0, drag_hold=0.4, click_cd=0.15,
                    right_cd=0.5, scroll=None):
    mouse = RecordingMouse(start=(100, 100))
    controller = CursorController(
        mouse,
        SCREEN,
        CursorConfig(max_step_px=max_step, click_lookback_ms=lookback_ms),
        GestureConfig(drag_hold_seconds=drag_hold, click_cooldown_seconds=click_cd,
                      right_click_cooldown_seconds=right_cd),
        scroll or ScrollConfig(sensitivity=100.0, deadzone=0.0, smoothing=0.0),
    )
    return controller, mouse


class Driver:
    """Feeds frames to a controller while keeping track of the clock."""

    def __init__(self, controller):
        self.c = controller
        self.t = 0.0

    def run(self, gesture, seconds, pointer=(500.0, 400.0), scroll_y=None):
        status = None
        for _ in range(max(1, round(seconds / DT))):
            status = self.c.update(gesture, pointer, scroll_y, self.t)
            self.t += DT
        return status


class MoveTests(unittest.TestCase):
    def test_cursor_follows_the_pointer(self):
        c, mouse = make_controller()
        Driver(c).run(Gesture.MOVE, 0.1, pointer=(640.0, 360.0))
        self.assertEqual(mouse.position, (640, 360))

    def test_position_is_clamped_to_the_screen(self):
        c, mouse = make_controller()
        Driver(c).run(Gesture.MOVE, 0.1, pointer=(-50.0, 5000.0))
        self.assertEqual(mouse.position, (0, SCREEN[1] - 1))

    def test_cursor_never_jumps_further_than_max_step(self):
        c, mouse = make_controller(max_step=50.0)
        c.update(Gesture.MOVE, (900.0, 100.0), None, 0.0)
        self.assertLessEqual(abs(mouse.position[0] - 100), 50)
        # ...but it still gets there after enough frames.
        Driver(c).run(Gesture.MOVE, 1.0, pointer=(900.0, 100.0))
        self.assertEqual(mouse.position, (900, 100))

    def test_no_pointer_means_no_movement(self):
        c, mouse = make_controller()
        c.update(Gesture.MOVE, None, None, 0.0)
        self.assertEqual(mouse.events, [])

    def test_status_is_active_while_moving(self):
        c, _ = make_controller()
        self.assertIs(Driver(c).run(Gesture.MOVE, 0.1), Status.ACTIVE)


class LeftClickTests(unittest.TestCase):
    def test_quick_pinch_is_exactly_one_left_click(self):
        c, mouse = make_controller()
        d = Driver(c)
        d.run(Gesture.MOVE, 0.2)
        d.run(Gesture.LEFT_PINCH, 0.25)
        d.run(Gesture.MOVE, 0.2)
        self.assertEqual(mouse.count("click", LEFT), 1)
        self.assertEqual(mouse.count("press"), 0)

    def test_one_continuous_pinch_never_clicks_twice(self):
        c, mouse = make_controller(drag_hold=100.0)  # never becomes a drag
        d = Driver(c)
        d.run(Gesture.MOVE, 0.2)
        d.run(Gesture.LEFT_PINCH, 3.0)
        d.run(Gesture.MOVE, 0.2)
        self.assertEqual(mouse.count("click", LEFT), 1)

    def test_cursor_is_frozen_during_a_pinch(self):
        c, mouse = make_controller()
        d = Driver(c)
        d.run(Gesture.MOVE, 0.2, pointer=(300.0, 300.0))
        before = mouse.position
        d.run(Gesture.LEFT_PINCH, 0.2, pointer=(380.0, 340.0))  # fingertip wobbles
        self.assertEqual(mouse.position, before)

    def test_status_shows_left_click(self):
        c, _ = make_controller()
        d = Driver(c)
        d.run(Gesture.MOVE, 0.1)
        self.assertIs(d.run(Gesture.LEFT_PINCH, 0.1), Status.LEFT_CLICK)

    def test_pinches_too_close_together_are_rate_limited(self):
        c, mouse = make_controller(click_cd=0.5)
        d = Driver(c)
        d.run(Gesture.MOVE, 0.1)
        d.run(Gesture.LEFT_PINCH, 0.1)
        d.run(Gesture.MOVE, 0.05)       # let go ...
        d.run(Gesture.LEFT_PINCH, 0.1)  # ... and pinch again almost immediately
        d.run(Gesture.MOVE, 0.1)
        self.assertEqual(mouse.count("click", LEFT), 1)

    def test_two_separate_pinches_are_two_clicks(self):
        c, mouse = make_controller()
        d = Driver(c)
        for _ in range(2):
            d.run(Gesture.MOVE, 0.5)
            d.run(Gesture.LEFT_PINCH, 0.2)
        d.run(Gesture.MOVE, 0.2)
        self.assertEqual(mouse.count("click", LEFT), 2)

    def test_pause_cancels_a_pending_click(self):
        c, mouse = make_controller()
        d = Driver(c)
        d.run(Gesture.MOVE, 0.1)
        d.run(Gesture.LEFT_PINCH, 0.2)
        d.run(Gesture.PAUSED, 0.2)
        self.assertEqual(mouse.count("click"), 0)

    def test_losing_the_hand_cancels_a_pending_click(self):
        c, mouse = make_controller()
        d = Driver(c)
        d.run(Gesture.MOVE, 0.1)
        d.run(Gesture.LEFT_PINCH, 0.2)
        c.update(Gesture.NO_HAND, None, None, d.t)
        self.assertEqual(mouse.count("click"), 0)


class DragTests(unittest.TestCase):
    def test_holding_a_pinch_presses_and_releasing_it_releases(self):
        c, mouse = make_controller()
        d = Driver(c)
        d.run(Gesture.MOVE, 0.2)
        d.run(Gesture.LEFT_PINCH, 1.0)
        self.assertEqual(mouse.count("press", LEFT), 1)
        self.assertEqual(mouse.count("release", LEFT), 0)
        self.assertTrue(c.is_dragging)
        d.run(Gesture.MOVE, 0.2)
        self.assertEqual(mouse.count("release", LEFT), 1)
        self.assertFalse(c.is_dragging)
        self.assertEqual(mouse.count("click"), 0)  # a drag is not also a click

    def test_cursor_follows_the_hand_while_dragging(self):
        c, mouse = make_controller()
        d = Driver(c)
        d.run(Gesture.MOVE, 0.2, pointer=(200.0, 200.0))
        d.run(Gesture.LEFT_PINCH, 0.6, pointer=(200.0, 200.0))   # drag has started
        d.run(Gesture.LEFT_PINCH, 0.2, pointer=(700.0, 500.0))   # carry it across the screen
        self.assertEqual(mouse.position, (700, 500))

    def test_status_shows_dragging(self):
        c, _ = make_controller()
        d = Driver(c)
        d.run(Gesture.MOVE, 0.1)
        self.assertIs(d.run(Gesture.LEFT_PINCH, 1.0), Status.DRAGGING)

    def test_pause_while_dragging_releases_the_button_without_clicking(self):
        c, mouse = make_controller()
        d = Driver(c)
        d.run(Gesture.MOVE, 0.1)
        d.run(Gesture.LEFT_PINCH, 1.0)
        d.run(Gesture.PAUSED, 0.1)
        self.assertEqual(mouse.count("release", LEFT), 1)
        self.assertEqual(mouse.count("click"), 0)

    def test_losing_the_hand_while_dragging_releases_the_button(self):
        c, mouse = make_controller()
        d = Driver(c)
        d.run(Gesture.MOVE, 0.1)
        d.run(Gesture.LEFT_PINCH, 1.0)
        c.update(Gesture.NO_HAND, None, None, d.t)
        self.assertEqual(mouse.count("release", LEFT), 1)

    def test_release_all_is_the_safety_net_and_is_idempotent(self):
        c, mouse = make_controller()
        d = Driver(c)
        d.run(Gesture.MOVE, 0.1)
        d.run(Gesture.LEFT_PINCH, 1.0)
        self.assertEqual(mouse.count("release"), 0)
        c.release_all()
        c.release_all()
        self.assertEqual(mouse.count("release", LEFT), 1)
        self.assertFalse(c.is_dragging)

    def test_release_all_survives_a_broken_mouse(self):
        c, mouse = make_controller()
        d = Driver(c)
        d.run(Gesture.MOVE, 0.1)
        d.run(Gesture.LEFT_PINCH, 1.0)

        def boom(button):
            raise RuntimeError("mouse unplugged")

        mouse.release = boom
        c.release_all()  # must not raise
        self.assertFalse(c.is_dragging)


class RightClickTests(unittest.TestCase):
    def test_one_right_click_per_pinch(self):
        c, mouse = make_controller()
        d = Driver(c)
        d.run(Gesture.MOVE, 0.2)
        d.run(Gesture.RIGHT_PINCH, 2.0)
        d.run(Gesture.MOVE, 0.2)
        self.assertEqual(mouse.count("click", RIGHT), 1)
        self.assertEqual(mouse.count("click", LEFT), 0)

    def test_right_click_cooldown_blocks_flicker(self):
        c, mouse = make_controller(right_cd=0.5)
        d = Driver(c)
        d.run(Gesture.MOVE, 0.1)
        d.run(Gesture.RIGHT_PINCH, 0.1)
        d.run(Gesture.MOVE, 0.1)
        d.run(Gesture.RIGHT_PINCH, 0.1)   # only ~0.2 s after the first
        self.assertEqual(mouse.count("click", RIGHT), 1)
        d.run(Gesture.MOVE, 0.6)
        d.run(Gesture.RIGHT_PINCH, 0.1)   # long enough later
        self.assertEqual(mouse.count("click", RIGHT), 2)

    def test_status_shows_right_click(self):
        c, _ = make_controller()
        d = Driver(c)
        d.run(Gesture.MOVE, 0.1)
        self.assertIs(d.run(Gesture.RIGHT_PINCH, 0.1), Status.RIGHT_CLICK)


class ClickAnchorTests(unittest.TestCase):
    def test_click_lands_where_you_were_aiming_not_where_the_fingertip_wobbled(self):
        c, mouse = make_controller(lookback_ms=200)
        d = Driver(c)
        for i in range(30):                       # move steadily to the right for 1 s
            c.update(Gesture.MOVE, (100.0 + 10 * i, 300.0), None, d.t)
            d.t += DT
        c.update(Gesture.LEFT_PINCH, (500.0, 300.0), None, d.t)  # wobble: far off target
        x, _ = mouse.position
        # The cursor was snapped back to where it was about 200 ms earlier.
        self.assertTrue(330 <= x <= 360, x)


class PauseTests(unittest.TestCase):
    def test_paused_does_nothing(self):
        c, mouse = make_controller()
        d = Driver(c)
        d.run(Gesture.MOVE, 0.1, pointer=(400.0, 400.0))
        mouse.events.clear()
        status = d.run(Gesture.PAUSED, 1.0, pointer=(900.0, 700.0), scroll_y=0.3)
        self.assertEqual(mouse.events, [])
        self.assertIs(status, Status.PAUSED)

    def test_no_hand_status(self):
        c, mouse = make_controller()
        status = c.update(Gesture.NO_HAND, None, None, 0.0)
        self.assertIs(status, Status.NO_HAND)
        self.assertEqual(mouse.events, [])


class ScrollTests(unittest.TestCase):
    def scroll_with(self, c, ys, t0=0.0):
        t = t0
        for y in ys:
            c.update(Gesture.SCROLL, (500.0, 400.0), y, t)
            t += DT
        return t

    def test_moving_the_hand_up_scrolls_up(self):
        c, mouse = make_controller()
        self.scroll_with(c, [0.5 - 0.01 * i for i in range(11)])   # up by 0.1
        self.assertGreaterEqual(mouse.scroll_total(), 8)
        self.assertLessEqual(mouse.scroll_total(), 10)

    def test_moving_the_hand_down_scrolls_down(self):
        c, mouse = make_controller()
        self.scroll_with(c, [0.3 + 0.01 * i for i in range(11)])
        self.assertLessEqual(mouse.scroll_total(), -8)

    def test_invert_flips_the_direction(self):
        c, mouse = make_controller(
            scroll=ScrollConfig(sensitivity=100.0, deadzone=0.0, smoothing=0.0, invert=True)
        )
        self.scroll_with(c, [0.5 - 0.01 * i for i in range(11)])
        self.assertLessEqual(mouse.scroll_total(), -8)

    def test_scroll_sensitivity_changes_the_amount(self):
        c1, m1 = make_controller()
        c2, m2 = make_controller()
        c2.scroll_sensitivity = 200.0
        ys = [0.5 - 0.01 * i for i in range(11)]
        self.scroll_with(c1, ys)
        self.scroll_with(c2, ys)
        self.assertGreater(m2.scroll_total(), m1.scroll_total())

    def test_tiny_jitter_is_ignored_by_the_deadzone(self):
        c, mouse = make_controller(
            scroll=ScrollConfig(sensitivity=1000.0, deadzone=0.003, smoothing=0.0)
        )
        self.scroll_with(c, [0.5, 0.501, 0.5, 0.501, 0.5, 0.501])
        self.assertEqual(mouse.scroll_total(), 0)

    def test_scrolling_does_not_move_the_cursor(self):
        c, mouse = make_controller()
        self.scroll_with(c, [0.5 - 0.01 * i for i in range(11)])
        self.assertEqual(mouse.count("move"), 0)

    def test_entering_scroll_mode_never_causes_a_jump(self):
        c, mouse = make_controller()
        d = Driver(c)
        d.run(Gesture.MOVE, 0.1)
        # The very first scroll frame, with the hand at any height, scrolls nothing.
        c.update(Gesture.SCROLL, (500.0, 400.0), 0.9, d.t)
        self.assertEqual(mouse.scroll_total(), 0)
        # Leave and re-enter at a very different height: still nothing.
        d.run(Gesture.MOVE, 0.1)
        c.update(Gesture.SCROLL, (500.0, 400.0), 0.1, d.t + 1)
        self.assertEqual(mouse.scroll_total(), 0)

    def test_status_shows_scrolling(self):
        c, _ = make_controller()
        status = c.update(Gesture.SCROLL, None, 0.5, 0.0)
        self.assertIs(status, Status.SCROLLING)

    def test_invalid_scroll_sensitivity(self):
        c, _ = make_controller()
        with self.assertRaises(ValueError):
            c.scroll_sensitivity = 0


if __name__ == "__main__":
    unittest.main()
