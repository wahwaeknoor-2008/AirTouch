import unittest

import helpers  # noqa: F401  (sets up the import path)
from airtouch.smoothing import ExponentialSmoother, PointSmoother


class PointSmootherTests(unittest.TestCase):
    def test_first_sample_passes_through(self):
        s = PointSmoother(smoothing=0.8)
        self.assertEqual(s.update(100.0, 200.0), (100.0, 200.0))

    def test_zero_smoothing_follows_input_exactly(self):
        s = PointSmoother(smoothing=0.0, deadzone=0.0)
        s.update(0, 0)
        self.assertEqual(s.update(50, 80), (50, 80))

    def test_converges_to_a_steady_target(self):
        s = PointSmoother(smoothing=0.7, deadzone=1.0)
        s.update(0, 0)
        x = y = 0.0
        for _ in range(200):
            x, y = s.update(300, 400)
        self.assertAlmostEqual(x, 300, delta=1.5)
        self.assertAlmostEqual(y, 400, delta=1.5)

    def test_deadzone_ignores_tiny_movements(self):
        s = PointSmoother(smoothing=0.5, deadzone=5.0)
        s.update(100, 100)
        self.assertEqual(s.update(102, 101), (100, 100))

    def test_slow_movement_is_smoothed_more_than_fast_movement(self):
        slow = PointSmoother(smoothing=0.8, deadzone=0.0, fast_distance=150)
        fast = PointSmoother(smoothing=0.8, deadzone=0.0, fast_distance=150)
        slow.update(0, 0)
        fast.update(0, 0)
        slow_x, _ = slow.update(10, 0)    # a 10 px step
        fast_x, _ = fast.update(150, 0)   # a 150 px step
        self.assertLess(slow_x / 10, fast_x / 150)   # smaller fraction of the step taken
        self.assertAlmostEqual(fast_x, 150)          # fast moves are not delayed

    def test_smoothing_reduces_jitter(self):
        import random

        rng = random.Random(1)
        noisy = [(500 + rng.uniform(-6, 6), 400 + rng.uniform(-6, 6)) for _ in range(300)]

        def spread(smoother):
            outputs = [smoother.update(x, y)[0] for x, y in noisy]
            tail = outputs[50:]
            return max(tail) - min(tail)

        raw = max(x for x, _ in noisy[50:]) - min(x for x, _ in noisy[50:])
        smoothed = spread(PointSmoother(smoothing=0.8, deadzone=2.0))
        self.assertLess(smoothed, raw)

    def test_reset_forgets_history(self):
        s = PointSmoother()
        s.update(10, 10)
        s.reset()
        self.assertEqual(s.update(500, 500), (500, 500))

    def test_smoothing_can_be_changed_while_running(self):
        s = PointSmoother(smoothing=0.2)
        s.smoothing = 0.9
        self.assertEqual(s.smoothing, 0.9)

    def test_rejects_invalid_arguments(self):
        with self.assertRaises(ValueError):
            PointSmoother(smoothing=1.0)
        with self.assertRaises(ValueError):
            PointSmoother(smoothing=-0.1)
        with self.assertRaises(ValueError):
            PointSmoother(deadzone=-1)
        with self.assertRaises(ValueError):
            PointSmoother(fast_distance=0)
        s = PointSmoother()
        with self.assertRaises(ValueError):
            s.smoothing = 5


class ExponentialSmootherTests(unittest.TestCase):
    def test_first_sample_and_blend(self):
        s = ExponentialSmoother(0.5)
        self.assertEqual(s.update(10.0), 10.0)
        self.assertEqual(s.update(20.0), 15.0)

    def test_reset(self):
        s = ExponentialSmoother(0.5)
        s.update(10.0)
        s.reset()
        self.assertEqual(s.update(99.0), 99.0)


if __name__ == "__main__":
    unittest.main()
