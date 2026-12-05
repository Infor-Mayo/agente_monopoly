"""Persistencia sencilla de opciones del juego."""

import json
from pathlib import Path

DEFAULTS = {
    "animate_dice": True,
    "animation_speed": 200,
    "last_num_players": 2,
    "model_dir": "agents",
}


class Settings:
    def __init__(self, path=None):
        self.path = Path(path) if path else (
            Path.home() / ".monipoliagent" / "settings.json")
        self.data = dict(DEFAULTS)
        self.load()

    def load(self):
        try:
            if self.path.is_file():
                with self.path.open("r", encoding="utf-8") as handle:
                    stored = json.load(handle)
                if isinstance(stored, dict):
                    for key in DEFAULTS:
                        if key in stored:
                            self.data[key] = stored[key]
        except (OSError, ValueError):
            self.data = dict(DEFAULTS)
        return self.data

    def save(self):
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("w", encoding="utf-8") as handle:
                json.dump(self.data, handle, indent=2, ensure_ascii=False)
            return True
        except OSError:
            return False

    def get(self, key, default=None):
        return self.data.get(key, default)

    def set(self, key, value):
        self.data[key] = value

    def reset(self):
        self.data = dict(DEFAULTS)
        self.save()
