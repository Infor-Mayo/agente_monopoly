"""Smoke test del entrenamiento real y del guardado de modelos."""

from models.monopoly_agent import MonopolyAgent
from models.model_store import list_models, load_index
from game.training_env import run_training_episode


def test_training_smoke_and_model_save(tmp_path):
    agents = {
        "Agente_Rojo": {
            "agent": MonopolyAgent(20, 10),
            "color": "red",
            "is_rl": True,
        },
        "Agente_Azul": {
            "agent": MonopolyAgent(20, 10),
            "color": "blue",
            "is_rl": True,
        },
    }
    result = run_training_episode(agents, max_turns=40, seed=3)
    assert result["turns"] > 0
    assert result["winner"]

    for name, info in agents.items():
        info["agent"].save_model(
            tmp_path / f"{name}_ep40_Balanceado_20260101_000000.pth",
            episodes=40,
        )
    models = list_models(tmp_path)
    assert len(models) == 2
    assert {m["color"] for m in models} == {"red", "blue"}


def test_console_trainer_registers_best_and_latest(monkeypatch, tmp_path):
    import train_agents_visual as trainer_module

    monkeypatch.setattr(trainer_module, "ensure_model_dir", lambda: tmp_path)
    trainer = trainer_module.VisualTrainingEnvironment()
    trainer.agents = {
        "Agente_Rojo": {
            "agent": MonopolyAgent(20, 10),
            "color": "red",
            "is_rl": True,
        },
        "Agente_Azul": {
            "agent": MonopolyAgent(20, 10),
            "color": "blue",
            "is_rl": True,
        },
    }
    trainer.episode_count = 2
    trainer.personality = "Balanceado"
    trainer.training_stats = {
        "wins": {"Agente_Rojo": 1, "Agente_Azul": 1},
        "total_rewards": 10.0,
        "reward_steps": 5,
        "losses": [],
    }

    saved = trainer.save_trained_models()
    assert len(saved) == 2
    index = load_index(tmp_path)
    for name in ("Agente_Rojo", "Agente_Azul"):
        data = index["agents"][name]
        assert data["best"] == data["latest"]
        assert data["best"].endswith(".pth")
    assert load_index(tmp_path)["updated_at"]
