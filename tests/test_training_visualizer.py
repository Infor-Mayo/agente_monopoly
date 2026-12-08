"""Pruebas del guardado de modelos del visualizador de entrenamiento."""

import pytest

from models.model_store import list_models, load_index
from models.monopoly_agent import MonopolyAgent


class _FakeGui:
    root = None

    def __init__(self):
        self.restored = False
        self.controls_removed = False

    def _restore_game_controls(self, after_training=False):
        self.restored = after_training

    def _remove_training_controls(self):
        self.controls_removed = True


def _trainer(monkeypatch, tmp_path):
    pytest.importorskip("customtkinter")
    import game.training_visualizer as visualizer

    monkeypatch.setattr(
        visualizer, "ensure_model_dir", lambda *args, **kwargs: tmp_path)
    trainer = visualizer.TrainingVisualizer(_FakeGui())
    trainer.agents = {
        "Agente_Rojo": {
            "agent": MonopolyAgent(),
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
    assert models[0]["registered"] is True
    data = load_index(tmp_path)["agents"]["Agente_Rojo"]
    assert data["best"] == data["latest"]
    assert data["best"].startswith("Agente_Rojo_ep5_")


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


def test_episode_forwards_exploration(monkeypatch, tmp_path):
    import game.training_visualizer as visualizer

    trainer = _trainer(monkeypatch, tmp_path)
    trainer.exploration = 0.05
    captured = {}

    def fake_run(agents, **kwargs):
        captured.update(kwargs)
        return {}

    monkeypatch.setattr(visualizer, "run_training_episode", fake_run)
    assert trainer._run_episode() == {}
    assert captured["exploration"] == 0.05


def test_episode_forwards_build_exploration(monkeypatch, tmp_path):
    import game.training_visualizer as visualizer

    trainer = _trainer(monkeypatch, tmp_path)
    trainer.build_exploration = 0.25
    captured = {}

    def fake_run(agents, **kwargs):
        captured.update(kwargs)
        return {}

    monkeypatch.setattr(visualizer, "run_training_episode", fake_run)
    assert trainer._run_episode() == {}
    assert captured["build_exploration"] == pytest.approx(0.25)


def test_saved_state_includes_build_exploration(monkeypatch, tmp_path):
    import game.training_visualizer as visualizer

    trainer = _trainer(monkeypatch, tmp_path)
    trainer.build_exploration = 0.3
    captured = {}
    monkeypatch.setattr(
        visualizer, "save_training_state",
        lambda data, *args, **kwargs: captured.update(data))

    trainer._save_state()
    assert captured["build_exploration"] == pytest.approx(0.3)


def test_stop_training_without_window_does_not_raise(monkeypatch, tmp_path):
    trainer = _trainer(monkeypatch, tmp_path)
    trainer.training_running = True
    trainer.stop_training()
    assert trainer.training_running is False
    assert trainer._stop_event.is_set()
    assert trainer.parent_gui.controls_removed is True


def test_finish_restores_and_removes_controls(monkeypatch, tmp_path):
    trainer = _trainer(monkeypatch, tmp_path)
    trainer._post_ui = lambda callback: callback()
    trainer._finish()
    assert trainer.parent_gui.restored is True
    assert trainer.parent_gui.controls_removed is True
