"""Persistencia del progreso de entrenamiento para reanudar por partes.

El estado se guarda en ``agents/training_state.json`` de forma atómica, igual
que los checkpoints. Así una interrupción (incluida una caída de corriente)
solo pierde, como mucho, los episodios posteriores al último autoguardado.
"""

import json
import os
from datetime import datetime
from pathlib import Path

from models.model_store import (
    FINAL_EPISODE,
    ensure_model_dir,
    list_models,
    parse_model_filename,
)

STATE_FILENAME = "training_state.json"


def state_path(model_dir=None):
    return Path(ensure_model_dir(model_dir)) / STATE_FILENAME


def load_training_state(model_dir=None):
    """Lee el estado guardado; devuelve ``{}`` si no existe o está corrupto."""
    path = state_path(model_dir)
    try:
        with path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def save_training_state(data, model_dir=None):
    """Guarda el estado de la sesión de forma atómica."""
    path = state_path(model_dir)
    payload = dict(data or {})
    payload["version"] = 1
    payload["updated_at"] = datetime.now().isoformat(timespec="seconds")
    temporary = path.with_suffix(".json.tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
    os.replace(temporary, path)
    return path


def latest_training_episode(model_dir=None):
    """Deduce el episodio acumulado a partir de todos los checkpoints.

    Se usa cuando existe un checkpoint pero no el archivo de estado. Los
    checkpoints ``final`` no aportan numeración de sesión y se ignoran.
    """
    episodes = []
    for model in list_models(model_dir):
        episode = int(model.get("episode") or 0)
        if 0 < episode < FINAL_EPISODE:
            episodes.append(episode)
    return max(episodes, default=0)


def checkpoint_episode(path):
    """Episodio de un checkpoint concreto, o ``0`` si no se puede deducir."""
    parsed = parse_model_filename(path)
    if not parsed:
        return 0
    episode = int(parsed.get("episode") or 0)
    return episode if 0 < episode < FINAL_EPISODE else 0
