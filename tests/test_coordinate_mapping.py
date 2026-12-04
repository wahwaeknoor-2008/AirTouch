import unittest

import helpers  # noqa: F401
from airtouch.coordinate_mapper import CoordinateMapper
from airtouch.landmarks import HandLandmarks


class CoordinateMapperTests(unittest.TestCase):
    def setUp(self):
        self.mapper = CoordinateMapper(1000, 800, margin_x=0.1, margin_y=0.1, sensitivity=1.0)

    def test_centre_of_camera_is_centre_of_screen(self):
        x, y = self.mapper.map(0.5, 0.5)
        self.assertAlmostEqual(x, 999 / 2)
        self.assertAlmostEqual(y, 799 / 2)

    def test_active_region_corners_reach_screen_corners(self):
        self.assertEqual(self.mapper.map(0.1, 0.1), (0.0, 0.0))
        x, y = self.mapper.map(0.9, 0.9)
        self.assertAlmostEqual(x, 999)
        self.assertAlmostEqual(y, 799)

    def test_moving_right_increases_x_and_moving_down_increases_y(self):
        x1, y1 = self.mapper.map(0.4, 0.4)
        x2, y2 = self.mapper.map(0.6, 0.6)
        self.assertGreater(x2, x1)
        self.assertGreater(y2, y1)

    def test_positions_outside_the_region_are_clamped(self):
        self.assertEqual(self.mapper.map(-1.0, -1.0), (0.0, 0.0))
        x, y = self.mapper.map(2.0, 2.0)
        self.assertEqual((x, y), (999.0, 799.0))

    def test_higher_sensitivity_moves_the_cursor_further(self):
        low = self.mapper.map(0.6, 0.5)[0]
        self.mapper.sensitivity = 2.0
        high = self.mapper.map(0.6, 0.5)[0]
        self.assertGreater(high, low)

    def test_sensitivity_never_moves_the_centre(self):
        self.mapper.sensitivity = 3.0
        x, _ = self.mapper.map(0.5, 0.5)
        self.assertAlmostEqual(x, 999 / 2)

    def test_active_region_shrinks_with_sensitivity(self):
        left, top, right, bottom = self.mapper.active_region
        self.assertAlmostEqual(left, 0.1)
        self.assertAlmostEqual(right, 0.9)
        self.mapper.sensitivity = 2.0
        left2, _, right2, _ = self.mapper.active_region
        self.assertGreater(left2, left)
        self.assertLess(right2, right)

    def test_invalid_arguments(self):
        with self.assertRaises(ValueError):
            CoordinateMapper(1000, 800, margin_x=0.5)
        with self.assertRaises(ValueError):
            CoordinateMapper(1, 800)
        with self.assertRaises(ValueError):
            self.mapper.sensitivity = 0
        with self.assertRaises(ValueError):
            self.mapper.sensitivity = 50


class LandmarkGeometryTests(unittest.TestCase):
    def test_distance_corrects_for_wide_images(self):
        # Two points 0.09 apart horizontally in a 16:9 image are 0.16 image-heights apart.
        import numpy as np

        pts = np.zeros((21, 3))
        pts[1] = (0.09, 0.0, 0.0)
        hand = HandLandmarks(pts, aspect_ratio=16 / 9)
        self.assertAlmostEqual(hand.distance(0, 1), 0.16, places=6)

    def test_wrong_shape_is_rejected(self):
        import numpy as np

        with self.assertRaises(ValueError):
            HandLandmarks(np.zeros((5, 3)))


if __name__ == "__main__":
    unittest.main()
