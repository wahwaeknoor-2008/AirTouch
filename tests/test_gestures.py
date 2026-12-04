import unittest

import helpers
from helpers import FIST, PEACE_SIGN, POINTING, make_hand
from airtouch.config import GestureConfig
from airtouch.gesture_recognizer import (
    Finger,
    Gesture,
    GestureRecognizer,
    finger_reach,
    is_finger_extended,
    is_fist,
    is_scroll_pose,
    palm_size,
    pinch_distance,
)


def recognizer(**overrides):
    return GestureRecognizer(GestureConfig(**overrides))


class PoseHelperTests(unittest.TestCase):
    def test_palm_size_matches_the_synthetic_hand(self):
        self.assertAlmostEqual(palm_size(make_hand()), helpers.PALM, places=4)

    def test_extended_and_curled_fingers(self):
        hand = make_hand(index=True, middle=False)
        self.assertTrue(is_finger_extended(hand, Finger.INDEX))
        self.assertFalse(is_finger_extended(hand, Finger.MIDDLE))

    def test_open_hand_is_not_a_fist(self):
        self.assertFalse(is_fist(make_hand()))

    def test_fist_is_detected(self):
        self.assertTrue(is_fist(make_hand(**FIST)))

    def test_pointing_is_not_a_fist(self):
        self.assertFalse(is_fist(make_hand(**POINTING)))

    def test_scroll_pose_needs_two_fingers_up_and_two_down(self):
        self.assertTrue(is_scroll_pose(make_hand(**PEACE_SIGN)))
        self.assertFalse(is_scroll_pose(make_hand()))              # all up
        self.assertFalse(is_scroll_pose(make_hand(**POINTING)))    # only index up

    def test_pinch_distance_is_measured_in_palm_sizes(self):
        hand = make_hand(pinch="index", pinch_distance=0.12)
        self.assertAlmostEqual(pinch_distance(hand, Finger.INDEX), 0.12, places=3)

    def test_finger_reach(self):
        hand = make_hand(index=True, middle=False)
        self.assertGreater(finger_reach(hand, Finger.INDEX), 0.7)
        self.assertLess(finger_reach(hand, Finger.MIDDLE), 0.2)

    def test_pose_helpers_do_not_depend_on_hand_size(self):
        for scale in (0.4, 1.0, 2.0):
            hand = make_hand(pinch="index", pinch_distance=0.1, scale=scale)
            self.assertAlmostEqual(pinch_distance(hand, Finger.INDEX), 0.1, places=3)
            self.assertTrue(is_finger_extended(hand, Finger.INDEX))

    def test_pose_helpers_do_not_depend_on_image_shape(self):
        hand = make_hand(pinch="middle", pinch_distance=0.1, aspect_ratio=16 / 9)
        self.assertAlmostEqual(pinch_distance(hand, Finger.MIDDLE), 0.1, places=3)


class ClassificationTests(unittest.TestCase):
    """Single-frame classification (no debouncing)."""

    def test_no_hand(self):
        self.assertIs(recognizer().classify(None), Gesture.NO_HAND)

    def test_open_hand_moves_the_cursor(self):
        self.assertIs(recognizer().classify(make_hand()), Gesture.MOVE)

    def test_pointing_moves_the_cursor(self):
        self.assertIs(recognizer().classify(make_hand(**POINTING)), Gesture.MOVE)

    def test_fist_pauses(self):
        self.assertIs(recognizer().classify(make_hand(**FIST)), Gesture.PAUSED)

    def test_thumb_and_index_pinch_is_left_click(self):
        hand = make_hand(pinch="index", pinch_distance=0.10)
        self.assertIs(recognizer().classify(hand), Gesture.LEFT_PINCH)

    def test_thumb_and_middle_pinch_is_right_click(self):
        hand = make_hand(pinch="middle", pinch_distance=0.10)
        self.assertIs(recognizer().classify(hand), Gesture.RIGHT_PINCH)

    def test_fingers_far_apart_are_not_a_pinch(self):
        hand = make_hand(pinch="index", pinch_distance=0.90)
        self.assertIs(recognizer().classify(hand), Gesture.MOVE)

    def test_peace_sign_scrolls(self):
        self.assertIs(recognizer().classify(make_hand(**PEACE_SIGN)), Gesture.SCROLL)

    def test_fist_has_priority_over_pinch(self):
        # A fist with the thumb tip tucked right against the index fingertip.
        hand = make_hand(**FIST)
        index_tip = hand.point(8)
        pts = hand.points.copy()
        pts[4, 0] = index_tip[0] - 0.01
        pts[4, 1] = index_tip[1]
        tucked = type(hand)(pts)
        self.assertIs(recognizer().classify(tucked), Gesture.PAUSED)

    def test_pinch_has_priority_over_scroll(self):
        # Peace-sign hand whose thumb touches the middle fingertip.
        hand = make_hand(ring=False, pinky=False, pinch="middle", pinch_distance=0.08)
        self.assertIs(recognizer().classify(hand), Gesture.RIGHT_PINCH)

    def test_closest_pinch_wins_when_both_are_close(self):
        hand = make_hand(pinch="index", pinch_distance=0.05)
        pts = hand.points.copy()
        # Put the thumb between the two fingertips, nearer to the index finger.
        idx, mid = hand.point(8), hand.point(12)
        pts[4, 0] = idx[0] + 0.25 * (mid[0] - idx[0])
        pts[4, 1] = idx[1] + 0.25 * (mid[1] - idx[1])
        between = type(hand)(pts)
        self.assertLess(pinch_distance(between, Finger.INDEX), pinch_distance(between, Finger.MIDDLE))
        self.assertIs(recognizer().classify(between), Gesture.LEFT_PINCH)

    def test_curled_finger_resting_on_the_thumb_is_not_a_pinch(self):
        # Pointing pose, but the thumb touches the tightly curled middle finger.
        hand = make_hand(**POINTING)
        pts = hand.points.copy()
        pts[4, :2] = pts[12, :2] + [-0.005, 0.0]
        resting = type(hand)(pts)
        self.assertLess(pinch_distance(resting, Finger.MIDDLE), 0.30)  # close...
        self.assertIs(recognizer().classify(resting), Gesture.MOVE)    # ...but not a click

    def test_pinch_hysteresis_keeps_a_pinch_slightly_open(self):
        rec = recognizer(pinch_threshold=0.30, pinch_release_factor=1.4)  # keep until 0.42
        between = make_hand(pinch="index", pinch_distance=0.36)
        # Never pinched before: 0.36 is too far to START a pinch ...
        self.assertIs(rec.classify(between), Gesture.MOVE)
        # ... but once pinching, 0.36 is still close enough to KEEP it.
        self.assertIs(rec.classify(make_hand(pinch="index", pinch_distance=0.10)), Gesture.LEFT_PINCH)
        self.assertIs(rec.classify(between), Gesture.LEFT_PINCH)
        # A wide-open hand finally releases it.
        self.assertIs(rec.classify(make_hand(pinch="index", pinch_distance=0.60)), Gesture.MOVE)

    def test_pinch_threshold_is_configurable(self):
        hand = make_hand(pinch="index", pinch_distance=0.40)
        self.assertIs(recognizer(pinch_threshold=0.30).classify(hand), Gesture.MOVE)
        self.assertIs(recognizer(pinch_threshold=0.50).classify(hand), Gesture.LEFT_PINCH)

    def test_classification_works_at_any_hand_size_and_image_shape(self):
        for scale in (0.5, 1.0, 1.8):
            for aspect in (1.0, 4 / 3, 16 / 9):
                kw = dict(scale=scale, aspect_ratio=aspect)
                rec = recognizer()
                self.assertIs(rec.classify(make_hand(**kw)), Gesture.MOVE)
                self.assertIs(rec.classify(make_hand(**FIST, **kw)), Gesture.PAUSED)
                self.assertIs(rec.classify(make_hand(pinch="index", **kw)), Gesture.LEFT_PINCH)
                self.assertIs(rec.classify(make_hand(pinch="middle", **kw)), Gesture.RIGHT_PINCH)
                self.assertIs(rec.classify(make_hand(**PEACE_SIGN, **kw)), Gesture.SCROLL)


class DebounceTests(unittest.TestCase):
    def test_new_gesture_needs_several_frames(self):
        rec = recognizer(confirm_frames=3)
        hand = make_hand()
        self.assertIs(rec.update(hand).gesture, Gesture.NO_HAND)
        self.assertIs(rec.update(hand).gesture, Gesture.NO_HAND)
        self.assertIs(rec.update(hand).gesture, Gesture.MOVE)

    def test_single_frame_flicker_is_ignored(self):
        rec = recognizer(confirm_frames=3)
        for _ in range(3):
            rec.update(make_hand())
        # one bad frame that looks like a fist
        self.assertIs(rec.update(make_hand(**FIST)).gesture, Gesture.MOVE)
        self.assertIs(rec.update(make_hand()).gesture, Gesture.MOVE)

    def test_pause_gesture_is_accepted_when_held(self):
        rec = recognizer(confirm_frames=3)
        for _ in range(3):
            rec.update(make_hand())
        results = [rec.update(make_hand(**FIST)).gesture for _ in range(3)]
        self.assertEqual(results[-1], Gesture.PAUSED)
        # and releasing the fist resumes tracking
        results = [rec.update(make_hand()).gesture for _ in range(3)]
        self.assertEqual(results[-1], Gesture.MOVE)

    def test_short_hand_loss_is_tolerated(self):
        rec = recognizer(confirm_frames=2, hand_lost_frames=5)
        for _ in range(2):
            rec.update(make_hand())
        for _ in range(4):
            self.assertIs(rec.update(None).gesture, Gesture.MOVE)
        self.assertIs(rec.update(None).gesture, Gesture.NO_HAND)

    def test_result_exposes_raw_gesture_and_pinch_distances(self):
        rec = recognizer(confirm_frames=3)
        result = rec.update(make_hand(pinch="index", pinch_distance=0.1))
        self.assertIs(result.raw_gesture, Gesture.LEFT_PINCH)
        self.assertIs(result.gesture, Gesture.NO_HAND)  # not confirmed yet
        self.assertAlmostEqual(result.pinch_index, 0.1, places=3)

    def test_reset(self):
        rec = recognizer(confirm_frames=1)
        rec.update(make_hand())
        self.assertIs(rec.stable_gesture, Gesture.MOVE)
        rec.reset()
        self.assertIs(rec.stable_gesture, Gesture.NO_HAND)


if __name__ == "__main__":
    unittest.main()
