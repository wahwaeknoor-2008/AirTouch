import json
import tempfile
import unittest
from pathlib import Path

import helpers  # noqa: F401
from airtouch.config import AirTouchConfig, load_config, save_config
from airtouch.errors import ConfigError

REPO = Path(__file__).resolve().parents[1]


class ConfigTests(unittest.TestCase):
    def write(self, text):
        folder = tempfile.mkdtemp()
        path = Path(folder) / "config.json"
        path.write_text(text, encoding="utf-8")
        return path

    def test_defaults_are_valid(self):
        AirTouchConfig().validate()

    def test_shipped_default_file_matches_the_code_defaults(self):
        shipped = json.loads((REPO / "config" / "default_config.json").read_text())
        self.assertEqual(shipped, AirTouchConfig().to_dict())

    def test_partial_file_overrides_only_what_it_mentions(self):
        path = self.write('{"cursor": {"smoothing": 0.8}, "camera": {"mirror": false}}')
        config = load_config(path)
        self.assertEqual(config.cursor.smoothing, 0.8)
        self.assertFalse(config.camera.mirror)
        self.assertEqual(config.cursor.sensitivity, 1.0)  # untouched default

    def test_integers_are_accepted_for_float_settings(self):
        config = AirTouchConfig.from_dict({"cursor": {"sensitivity": 2}})
        self.assertEqual(config.cursor.sensitivity, 2.0)
        self.assertIsInstance(config.cursor.sensitivity, float)

    def test_comment_keys_are_ignored(self):
        config = AirTouchConfig.from_dict({"_comment": "hello", "cursor": {"_note": 1}})
        self.assertEqual(config.cursor.sensitivity, 1.0)

    def test_unknown_setting_suggests_the_right_name(self):
        with self.assertRaises(ConfigError) as ctx:
            AirTouchConfig.from_dict({"cursor": {"smothing": 0.5}})
        self.assertIn("smoothing", str(ctx.exception))

    def test_unknown_section(self):
        with self.assertRaises(ConfigError):
            AirTouchConfig.from_dict({"mouse": {}})

    def test_wrong_types_are_rejected(self):
        for bad in (
            {"camera": {"mirror": "yes"}},
            {"camera": {"width": 640.5}},
            {"camera": {"width": True}},
            {"cursor": {"smoothing": "high"}},
            {"display": {"window_name": 5}},
            {"cursor": 5},
        ):
            with self.subTest(bad=bad), self.assertRaises(ConfigError):
                AirTouchConfig.from_dict(bad)

    def test_out_of_range_values_are_rejected(self):
        for bad in (
            {"cursor": {"smoothing": 1.5}},
            {"cursor": {"sensitivity": 0}},
            {"cursor": {"margin_x": 0.6}},
            {"gestures": {"pinch_threshold": 0}},
            {"gestures": {"confirm_frames": 0}},
            {"camera": {"fps": 0}},
            {"scroll": {"sensitivity": -1}},
        ):
            with self.subTest(bad=bad), self.assertRaises(ConfigError):
                AirTouchConfig.from_dict(bad)

    def test_missing_file(self):
        with self.assertRaises(ConfigError):
            load_config(Path(tempfile.gettempdir()) / "definitely-not-here.json")

    def test_invalid_json_reports_the_location(self):
        path = self.write('{"cursor": {"smoothing": 0.5,}}')
        with self.assertRaises(ConfigError) as ctx:
            load_config(path)
        self.assertIn("line 1", str(ctx.exception))

    def test_save_and_load_round_trip(self):
        config = AirTouchConfig.from_dict({"cursor": {"sensitivity": 1.7}})
        path = Path(tempfile.mkdtemp()) / "nested" / "out.json"
        save_config(config, path)
        self.assertEqual(load_config(path).to_dict(), config.to_dict())


if __name__ == "__main__":
    unittest.main()
