import json

import pytest

from airtouch.config import AirTouchConfig


def test_defaults_are_valid():
    config = AirTouchConfig()
    config.validate()
    assert config.camera_index == 0
    assert config.max_hands == 1


def test_load_config_uses_defaults_for_omitted_values(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"smoothing": 0.4}), encoding="utf-8")
    config = AirTouchConfig.from_file(path)
    assert config.smoothing == 0.4
    assert config.camera_index == 0


def test_rejects_unknown_config_keys(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"typo_setting": True}), encoding="utf-8")
    with pytest.raises(ValueError, match="Unknown configuration"):
        AirTouchConfig.from_file(path)


def test_rejects_two_hands_until_supported():
    with pytest.raises(ValueError, match="currently supports one tracked hand"):
        AirTouchConfig(max_hands=2).validate()
