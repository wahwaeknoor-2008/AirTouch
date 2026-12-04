import unittest

import helpers  # noqa: F401
from airtouch.fps import FpsCounter


class FpsCounterTests(unittest.TestCase):
    def test_steady_30_fps(self):
        counter = FpsCounter()
        for i in range(100):
            counter.tick(i / 30)
        self.assertAlmostEqual(counter.fps, 30.0, delta=0.5)

    def test_first_tick_reports_zero(self):
        self.assertEqual(FpsCounter().tick(1.0), 0.0)

    def test_invalid_smoothing(self):
        with self.assertRaises(ValueError):
            FpsCounter(smoothing=1.0)


if __name__ == "__main__":
    unittest.main()
