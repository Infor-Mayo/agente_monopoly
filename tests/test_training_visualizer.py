"""Pruebas del guardado de modelos del visualizador de entrenamiento."""

import pytest

from models.model_store import list_models
from models.monopoly_agent import MonopolyAgent


class _FakeGui:
    root = None


def _trainer(monkeypatch, tmp_path):
    pytest.importorskip("customtkinter")
    import game.training_visualizer as visualizer

    monkeypatch.setattr(visualizer, "ensure_model_dir", lambda: tmp_path)
    trainer = visualizer.TrainingVisualizer(_FakeGui())
    trainer.agents = {
        "Agente_Rojo": {
            "agent": MonopolyAgent(20, 10),
            "color": "red",
            "is_rl": True,
        }
    }
    trainer.episode_count = 5
    return trainer


def test_visualizer_saves_parseable_episode_model(monkeypatch, tmp_path):
    trainer = _trainer(monkeypatch, tmp_path)
    trainer._save_models(episode=5)
    models = list_models(tmp_path)
    assert len(models) == 1
    assert models[0]["color"] == "red"
    assert models[0]["episode"] == 5


def test_visualizer_saves_parseable_final_model(monkeypatch, tmp_path):
    trainer = _trainer(monkeypatch, tmp_path)
    trainer._save_models()
    models = list_models(tmp_path)
    assert len(models) == 1
    assert models[0]["episode_label"] == "final"


def test_create_agents_supports_all_ten_colors(monkeypatch, tmp_path):
    trainer = _trainer(monkeypatch, tmp_path)
    trainer._create_agents(10)
    assert len(trainer.agents) == 10
    assert len({info["color"] for info in trainer.agents.values()}) == 10


def test_stop_training_without_window_does_not_raise(monkeypatch, tmp_path):
    trainer = _trainer(monkeypatch, tmp_path)
    trainer.training_running = True
    trainer.stop_training()
    assert trainer.training_running is False
    assert trainer._stop_event.is_set()
