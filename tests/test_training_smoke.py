"""Smoke test del entrenamiento real y del guardado de modelos."""

import pytest

from models.monopoly_agent import MonopolyAgent
from models.model_store import list_models, load_index, register_model
from game.training_env import run_training_episode


def test_training_smoke_and_model_save(tmp_path):
    agents = {
        "Agente_Rojo": {
            "agent": MonopolyAgent(),
            "color": "red",
            "is_rl": True,
        },
        "Agente_Azul": {
            "agent": MonopolyAgent(),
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


def test_parse_skills_accepts_aliases_and_none():
    from train_agents_visual import parse_skills

    assert parse_skills("todas") == {
        "auctions": True, "trading": True, "fund_management": True}
    assert parse_skills("subastas,comercio") == {
        "auctions": True, "trading": True, "fund_management": False}
    assert parse_skills("ninguna") == {
        "auctions": False, "trading": False, "fund_management": False}
    with pytest.raises(ValueError):
        parse_skills("inventada")


def test_parse_personalities_positional_and_named():
    from train_agents_visual import parse_personalities

    positional = parse_personalities("Agresivo,Conservador", 2)
    assert positional == {
        "Agente_Rojo": "Agresivo",
        "Agente_Azul": "Conservador",
    }

    named = parse_personalities(
        "Agente_Rojo=Monopolista,Agente_Azul=Especulador", 2)
    assert named == {
        "Agente_Rojo": "Monopolista",
        "Agente_Azul": "Especulador",
    }

    mixed = parse_personalities("Agente_Rojo=Agresivo,Conservador", 2)
    assert mixed == {
        "Agente_Rojo": "Agresivo",
        "Agente_Azul": "Conservador",
    }

    with pytest.raises(ValueError):
        parse_personalities("Inexistente", 2)


def test_console_trainer_saves_each_agent_personality(monkeypatch, tmp_path):
    import train_agents_visual as trainer_module

    monkeypatch.setattr(trainer_module, "ensure_model_dir", lambda: tmp_path)
    trainer = trainer_module.VisualTrainingEnvironment()
    trainer.personality = "Balanceado"
    trainer.agents = {
        "Agente_Rojo": {
            "agent": MonopolyAgent(),
            "color": "red",
            "is_rl": True,
            "personality": "Monopolista",
        },
        "Agente_Azul": {
            "agent": MonopolyAgent(),
            "color": "blue",
            "is_rl": True,
            "personality": "Especulador",
        },
    }
    trainer.episode_count = 2
    trainer.training_stats = {
        "wins": {"Agente_Rojo": 1, "Agente_Azul": 1},
        "total_rewards": 10.0,
        "reward_steps": 5,
        "losses": [],
    }

    trainer.save_trained_models()

    index = load_index(tmp_path)
    red = index["agents"]["Agente_Rojo"]
    blue = index["agents"]["Agente_Azul"]
    assert red["models"][0]["personality"] == "Monopolista"
    assert blue["models"][0]["personality"] == "Especulador"
    assert red["latest"].endswith(".pth")


def test_training_checkpoint_roundtrip_and_latest(tmp_path):
    from game.training_checkpoint import (
        latest_training_episode,
        load_training_state,
        save_training_state,
    )

    assert load_training_state(tmp_path) == {}
    save_training_state({"episode": 7, "wins": {"Agente_Rojo": 3}},
                        model_dir=tmp_path)
    state = load_training_state(tmp_path)
    assert state["episode"] == 7
    assert state["version"] == 1

    first = tmp_path / "Agente_Rojo_ep5_Balanceado_20260101_000000.pth"
    second = tmp_path / "Agente_Rojo_ep12_Balanceado_20260102_000000.pth"
    for path, episode in ((first, 5), (second, 12)):
        agent = MonopolyAgent()
        agent.save_model(path, episodes=episode)
        register_model(path, {"agent": "Agente_Rojo", "color": "red",
                              "episodes": episode}, model_dir=tmp_path)

    assert latest_training_episode(tmp_path) == 12


def test_console_trainer_resumes_from_latest_state(monkeypatch, tmp_path):
    import train_agents_visual as trainer_module

    state = {
        "episode": 5,
        "num_agents": 2,
        "wins": {"Agente_Rojo": 3, "Agente_Azul": 2},
        "agent_rewards": {"Agente_Rojo": 7.5, "Agente_Azul": 2.5},
        "total_rewards": 10.0,
        "reward_steps": 5,
        "personalities": {
            "Agente_Rojo": "Monopolista",
            "Agente_Azul": "Constructor",
        },
        "termination_mode": "total_minus_one",
    }
    seeds = []
    saved_states = []

    def fake_episode(agents, **kwargs):
        seeds.append(kwargs["seed"])
        return {
            "winner": "Agente_Rojo",
            "rewards": [1.0, 0.5],
            "losses": [0.1],
            "agent_rewards": {"Agente_Rojo": 1.0, "Agente_Azul": 0.5},
            "net_worths": {"Agente_Rojo": 1600, "Agente_Azul": 1400},
            "strategies": {"Agente_Rojo": "expansion"},
            "action_counts": {"Agente_Rojo": {"comprar": 1}},
            "termination_reason": "victoria",
        }

    monkeypatch.setattr(trainer_module, "run_training_episode", fake_episode)
    monkeypatch.setattr(trainer_module, "ensure_model_dir", lambda: tmp_path)
    monkeypatch.setattr(
        trainer_module, "load_training_state", lambda *a, **k: dict(state))
    # Aunque haya checkpoints viejos con numeros mas altos, el estado de la
    # sesion (episodio 5) es el que decide donde continuar.
    monkeypatch.setattr(
        trainer_module, "latest_training_episode", lambda *a, **k: 450)
    resumed_path = tmp_path / "Agente_Rojo_ep5_Monopolista_20260101_000000.pth"
    monkeypatch.setattr(
        trainer_module, "load_latest_agent_for_color",
        lambda *a, **k: (MonopolyAgent(), resumed_path))
    monkeypatch.setattr(
        trainer_module, "save_training_state",
        lambda data, *a, **k: saved_states.append(dict(data)))

    trainer = trainer_module.VisualTrainingEnvironment()
    trainer.run_training_session(
        episodes=1, num_agents=2, max_turns=10,
        resume=True, save_every=0)

    assert seeds == [5]
    assert trainer.episode_offset == 5
    assert trainer._total_episodes() == 6
    assert trainer.training_stats["wins"]["Agente_Rojo"] == 4
    assert trainer.training_stats["wins"]["Agente_Azul"] == 2
    assert trainer.agents["Agente_Rojo"]["personality"] == "Monopolista"
    assert saved_states[-1]["episode"] == 6
    assert saved_states[-1]["num_agents"] == 2
    index = load_index(tmp_path)
    assert index["agents"]["Agente_Rojo"]["latest"].startswith(
        "Agente_Rojo_ep6_")


def test_console_trainer_passes_build_exploration(monkeypatch, tmp_path):
    import train_agents_visual as trainer_module

    captured = {}
    saved_states = []

    def fake_episode(agents, **kwargs):
        captured.update(kwargs)
        return {
            "winner": "Agente_Rojo",
            "rewards": [1.0, 0.5],
            "losses": [],
            "agent_rewards": {"Agente_Rojo": 1.0, "Agente_Azul": 0.5},
            "net_worths": {"Agente_Rojo": 1600, "Agente_Azul": 1400},
            "strategies": {"Agente_Rojo": "expansion"},
            "action_counts": {"Agente_Rojo": {"construir": 1}},
            "termination_reason": "victoria",
        }

    monkeypatch.setattr(trainer_module, "run_training_episode", fake_episode)
    monkeypatch.setattr(trainer_module, "ensure_model_dir", lambda: tmp_path)
    monkeypatch.setattr(
        trainer_module, "load_training_state", lambda *a, **k: {})
    monkeypatch.setattr(
        trainer_module, "load_latest_agent_for_color",
        lambda *a, **k: (MonopolyAgent(), tmp_path / "fake.pth"))
    monkeypatch.setattr(
        trainer_module, "save_training_state",
        lambda data, *a, **k: saved_states.append(dict(data)))

    trainer = trainer_module.VisualTrainingEnvironment()
    monkeypatch.setattr(trainer, "save_trained_models", lambda *a, **k: [])
    trainer.run_training_session(
        episodes=1, num_agents=2, max_turns=10,
        resume=True, save_every=0, build_exploration=0.3)

    assert captured["build_exploration"] == pytest.approx(0.3)
    assert saved_states[-1]["build_exploration"] == pytest.approx(0.3)


def test_console_trainer_restarts_without_rich_checkpoints(
        monkeypatch, tmp_path):
    import train_agents_visual as trainer_module

    state = {
        "episode": 520,
        "num_agents": 2,
        "wins": {"Agente_Rojo": 300, "Agente_Azul": 220},
        "agent_rewards": {"Agente_Rojo": 7.5, "Agente_Azul": 2.5},
        "total_rewards": 10.0,
        "reward_steps": 5,
        "personalities": {},
        "termination_mode": "total_minus_one",
    }
    seeds = []
    saved_states = []

    def fake_episode(agents, **kwargs):
        seeds.append(kwargs["seed"])
        return {
            "winner": "Agente_Rojo",
            "rewards": [1.0, 0.5],
            "losses": [0.1],
            "agent_rewards": {"Agente_Rojo": 1.0, "Agente_Azul": 0.5},
            "net_worths": {"Agente_Rojo": 1600, "Agente_Azul": 1400},
            "strategies": {"Agente_Rojo": "expansion"},
            "action_counts": {"Agente_Rojo": {"comprar": 1}},
            "termination_reason": "victoria",
        }

    monkeypatch.setattr(trainer_module, "run_training_episode", fake_episode)
    monkeypatch.setattr(trainer_module, "ensure_model_dir", lambda: tmp_path)
    monkeypatch.setattr(
        trainer_module, "load_training_state", lambda *a, **k: dict(state))
    monkeypatch.setattr(
        trainer_module, "load_latest_agent_for_color",
        lambda *a, **k: (None, None))
    monkeypatch.setattr(
        trainer_module, "save_training_state",
        lambda data, *a, **k: saved_states.append(dict(data)))

    trainer = trainer_module.VisualTrainingEnvironment()
    trainer.run_training_session(
        episodes=1, num_agents=2, max_turns=10,
        resume=True, save_every=0)

    assert trainer.episode_offset == 0
    assert seeds == [0]
    assert trainer.training_stats["wins"]["Agente_Rojo"] == 1
    assert saved_states[-1]["episode"] == 1


def test_console_trainer_registers_best_and_latest(monkeypatch, tmp_path):
    import train_agents_visual as trainer_module

    monkeypatch.setattr(trainer_module, "ensure_model_dir", lambda: tmp_path)
    trainer = trainer_module.VisualTrainingEnvironment()
    trainer.agents = {
        "Agente_Rojo": {
            "agent": MonopolyAgent(),
            "color": "red",
            "is_rl": True,
        },
        "Agente_Azul": {
            "agent": MonopolyAgent(),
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
