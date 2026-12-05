"""Pruebas de persistencia de opciones."""

from game.settings import DEFAULTS, Settings


def test_settings_roundtrip(tmp_path):
    path = tmp_path / "settings.json"
    settings = Settings(path)
    settings.set("animate_dice", False)
    settings.set("animation_speed", 123)
    settings.set("last_num_players", 6)
    settings.set("model_dir", "C:/modelos")
    assert settings.save()

    loaded = Settings(path)
    assert loaded.get("animate_dice") is False
    assert loaded.get("animation_speed") == 123
    assert loaded.get("last_num_players") == 6
    assert loaded.get("model_dir") == "C:/modelos"


def test_settings_reset(tmp_path):
    path = tmp_path / "settings.json"
    settings = Settings(path)
    settings.set("animation_speed", 999)
    settings.save()
    settings.reset()
    assert settings.get("animation_speed") == DEFAULTS["animation_speed"]


def test_settings_handles_corrupt_file(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text("esto no es json", encoding="utf-8")
    settings = Settings(path)
    assert settings.get("animation_speed") == DEFAULTS["animation_speed"]
