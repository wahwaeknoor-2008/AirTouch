import io
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

import helpers  # noqa: F401
from airtouch import model_manager
from airtouch.errors import ModelError

FAKE_MODEL = b"x" * (model_manager.MIN_MODEL_BYTES + 10)


class FakeResponse(io.BytesIO):
    def __init__(self, data):
        super().__init__(data)
        self.headers = {"Content-Length": str(len(data))}

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


class ModelManagerTests(unittest.TestCase):
    def setUp(self):
        self.path = Path(tempfile.mkdtemp()) / "models" / "hand_landmarker.task"

    def test_downloads_and_saves_the_model(self):
        with mock.patch("urllib.request.urlopen", return_value=FakeResponse(FAKE_MODEL)):
            result = model_manager.download_model(self.path, "http://example.invalid/m", show_progress=False)
        self.assertEqual(result, self.path)
        self.assertEqual(self.path.read_bytes(), FAKE_MODEL)
        self.assertFalse(self.path.with_name(self.path.name + ".part").exists())

    def test_ensure_model_does_not_download_twice(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_bytes(FAKE_MODEL)
        with mock.patch("urllib.request.urlopen", side_effect=AssertionError("must not download")):
            self.assertEqual(model_manager.ensure_model(self.path), self.path)

    def test_force_downloads_again(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_bytes(b"old")
        with mock.patch("urllib.request.urlopen", return_value=FakeResponse(FAKE_MODEL)) as fake:
            model_manager.ensure_model(self.path, force=True)
        fake.assert_called_once()
        self.assertEqual(self.path.read_bytes(), FAKE_MODEL)

    def test_truncated_file_is_treated_as_missing(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_bytes(b"tiny")
        self.assertFalse(model_manager.model_is_present(self.path))

    def test_network_failure_gives_a_helpful_error_and_no_junk_files(self):
        error = urllib.error.URLError("no internet")
        with mock.patch("urllib.request.urlopen", side_effect=error):
            with self.assertRaises(ModelError) as ctx:
                model_manager.download_model(self.path, "http://example.invalid/m")
        self.assertIn("download the model by hand", str(ctx.exception))
        self.assertEqual(list(self.path.parent.iterdir()), [])

    def test_too_small_download_is_rejected(self):
        with mock.patch("urllib.request.urlopen", return_value=FakeResponse(b"<html>error</html>")):
            with self.assertRaises(ModelError):
                model_manager.download_model(self.path, "http://example.invalid/m", show_progress=False)
        self.assertFalse(self.path.exists())
        self.assertEqual(list(self.path.parent.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
