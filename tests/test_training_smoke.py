"""Smoke test del entrenamiento real y del guardado de modelos."""

from models.monopoly_agent import MonopolyAgent
from models.model_store import list_models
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
