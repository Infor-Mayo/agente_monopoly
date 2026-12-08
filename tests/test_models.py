"""Pruebas de guardado, carga y validación de checkpoints."""

import torch

from models.monopoly_agent import MonopolyAgent
from models.observation import STATE_SIZE


def test_save_and_load_roundtrip(tmp_path):
    path = tmp_path / "agent.pth"
    agent = MonopolyAgent()
    agent.save_model(path, episodes=12, personality="Balanceado",
                     win_rate=0.5)
    loaded = MonopolyAgent()
    assert loaded.load_model(path) is True
    assert loaded.state_size == STATE_SIZE
    for key, value in agent.policy_network.state_dict().items():
        assert torch.equal(value, loaded.policy_network.state_dict()[key])


def test_load_rejects_checkpoint_without_state_dict(tmp_path):
    path = tmp_path / "old.pth"
    torch.save({"network.0.weight": torch.zeros(1)}, path)
    agent = MonopolyAgent()
    assert agent.load_model(path) is False


def test_load_rejects_old_20_feature_architecture(tmp_path):
    path = tmp_path / "v2.pth"
    agent = MonopolyAgent(state_size=20, action_size=10)
    agent.save_model(path)
    checkpoint = torch.load(path, map_location="cpu", weights_only=True)
    checkpoint["architecture"] = "lstm_ppo_v2"
    torch.save(checkpoint, path)

    assert MonopolyAgent().load_model(path) is False


def test_load_rejects_a_checkpoint_without_the_target_head(tmp_path):
    path = tmp_path / "v3.pth"
    agent = MonopolyAgent()
    agent.save_model(path)
    checkpoint = torch.load(path, map_location="cpu", weights_only=True)
    checkpoint["architecture"] = "lstm_ppo_v3"
    for key in list(checkpoint["policy_network_state_dict"]):
        if key.startswith("target_layer."):
            del checkpoint["policy_network_state_dict"][key]
    torch.save(checkpoint, path)

    assert MonopolyAgent().load_model(path) is False


def test_load_rejects_wrong_state_size(tmp_path):
    path = tmp_path / "wrong.pth"
    agent = MonopolyAgent()
    agent.save_model(path)
    other = MonopolyAgent(state_size=20, action_size=10)
    assert other.load_model(path) is False


def test_load_rejects_wrong_action_size(tmp_path):
    path = tmp_path / "wrong_action.pth"
    agent = MonopolyAgent()
    agent.save_model(path)
    other = MonopolyAgent(action_size=6)
    assert other.load_model(path) is False


def test_checkpoint_contains_metadata(tmp_path):
    path = tmp_path / "meta.pth"
    agent = MonopolyAgent()
    agent.save_model(path, episodes=3)
    checkpoint = torch.load(path, map_location="cpu", weights_only=True)
    assert checkpoint["architecture"] == "lstm_ppo_v4"
    assert checkpoint["algorithm"] == "ppo"
    assert checkpoint["ppo"]["clip_ratio"] == 0.2
    assert checkpoint["state_size"] == STATE_SIZE
    assert checkpoint["action_size"] == 10
    assert checkpoint["target_hidden"] == 128
    assert "created_at" in checkpoint
    assert checkpoint["episodes"] == 3


def test_model_store_parses_and_selects_best_model(tmp_path):
    from models.model_store import (
        find_best_model,
        list_models,
        parse_model_filename,
    )

    names = [
        "Agente_Rojo_ep10_Balanceado_20260101_000000.pth",
        "Agente_Rojo_ep200_Balanceado_20260102_000000.pth",
        "Agente_Azul_final_Balanceado_20260103_000000.pth",
    ]
    for name in names:
        MonopolyAgent().save_model(tmp_path / name)
    models = list_models(tmp_path)
    assert len(models) == 3
    parsed = parse_model_filename(names[0])
    assert parsed["color"] == "red"
    assert parsed["episode"] == 10
    best = find_best_model("red", tmp_path)
    assert best["path"].name == names[1]
    assert find_best_model("green", tmp_path) is None


def test_model_store_loads_distinct_agent_per_color(tmp_path):
    from models.model_store import load_agent_for_color

    red = MonopolyAgent()
    blue = MonopolyAgent()
    with torch.no_grad():
        blue.policy_network.input_layer.bias.fill_(1.0)

    red.save_model(
        tmp_path / "Agente_Rojo_ep1_Balanceado_20260101_000000.pth")
    blue.save_model(
        tmp_path / "Agente_Azul_ep1_Balanceado_20260101_000000.pth")

    loaded_red, path_red = load_agent_for_color("red", tmp_path)
    loaded_blue, path_blue = load_agent_for_color("blue", tmp_path)
    assert loaded_red is not None and loaded_blue is not None
    assert path_red.name.startswith("Agente_Rojo")
    assert path_blue.name.startswith("Agente_Azul")
    red_bias = loaded_red.policy_network.input_layer.bias
    blue_bias = loaded_blue.policy_network.input_layer.bias
    assert torch.equal(red_bias, red.policy_network.input_layer.bias)
    assert not torch.equal(red_bias, blue_bias)


def test_model_filename_roundtrip_for_all_colors(tmp_path):
    from models.model_store import COLOR_TO_NAME, model_filename, parse_model_filename

    for color, color_name in COLOR_TO_NAME.items():
        filename = model_filename(
            f"Agente_{color_name}", "12", "Balanceado", "20260101_000000")
        parsed = parse_model_filename(filename)
        assert parsed is not None
        assert parsed["color"] == color
        assert parsed["episode"] == 12


def _register_model(directory, filename, win_rate, avg_reward=0.0):
    from models.model_store import register_model

    path = directory / filename
    MonopolyAgent().save_model(path, win_rate=win_rate)
    register_model(
        path,
        {
            "agent": "Agente_Rojo",
            "color": "red",
            "win_rate": win_rate,
            "avg_reward": avg_reward,
        },
        model_dir=directory,
    )
    return path


def test_registry_selects_best_by_win_rate(tmp_path):
    from models.model_store import (
        find_best_model,
        load_agent_for_color,
        load_index,
    )

    cases = [
        ("Agente_Rojo_ep10_Balanceado_20260101_000000.pth", 0.1, 5.0),
        ("Agente_Rojo_ep20_Balanceado_20260102_000000.pth", 0.6, 20.0),
        ("Agente_Rojo_ep30_Balanceado_20260103_000000.pth", 0.2, 10.0),
    ]
    for filename, win_rate, avg_reward in cases:
        _register_model(tmp_path, filename, win_rate, avg_reward)

    best = find_best_model("red", tmp_path)
    assert best["path"].name == cases[1][0]

    loaded, path = load_agent_for_color("red", tmp_path)
    assert loaded is not None
    assert path.name == cases[1][0]

    data = load_index(tmp_path)["agents"]["Agente_Rojo"]
    assert data["best"] == cases[1][0]
    assert data["latest"] == cases[2][0]
    assert len(data["models"]) == 3


def test_load_latest_agent_prefers_last_saved_not_best(tmp_path):
    from models.model_store import (
        find_latest_model,
        load_latest_agent_for_color,
    )

    best = _register_model(
        tmp_path, "Agente_Rojo_ep10_Balanceado_20260101_000000.pth", 0.9)
    latest = _register_model(
        tmp_path, "Agente_Rojo_ep20_Balanceado_20260102_000000.pth", 0.1)

    found = find_latest_model("red", tmp_path)
    assert found["path"].name == latest.name

    loaded, path = load_latest_agent_for_color("red", tmp_path)
    assert loaded is not None
    assert path.name == latest.name
    assert path != best


def test_registry_retains_best_and_latest_only(tmp_path):
    from models.model_store import find_best_model, load_index

    legacy = tmp_path / "Agente_Rojo_ep1_Balanceado_20250101_000000.pth"
    MonopolyAgent().save_model(legacy)

    cases = [
        ("Agente_Rojo_ep10_Balanceado_20260101_000000.pth", 0.9),
        ("Agente_Rojo_ep20_Balanceado_20260102_000000.pth", 0.1),
        ("Agente_Rojo_ep30_Balanceado_20260103_000000.pth", 0.2),
        ("Agente_Rojo_ep40_Balanceado_20260104_000000.pth", 0.3),
        ("Agente_Rojo_ep50_Balanceado_20260105_000000.pth", 0.4),
    ]
    for filename, win_rate in cases:
        _register_model(tmp_path, filename, win_rate)

    remaining = {path.name for path in tmp_path.glob("*.pth")}
    # Se conservan el mejor, el último y el más reciente no incluido,
    # además de los checkpoints antiguos que nunca se registraron.
    assert remaining == {
        cases[0][0], cases[3][0], cases[4][0], legacy.name}

    best = find_best_model("red", tmp_path)
    assert best["path"].name == cases[0][0]
    data = load_index(tmp_path)["agents"]["Agente_Rojo"]
    assert data["latest"] == cases[4][0]
    assert {entry["file"] for entry in data["models"]} == {
        cases[0][0], cases[3][0], cases[4][0]}


def test_relative_model_dir_resolves_against_project_root(tmp_path, monkeypatch):
    from models import model_store

    monkeypatch.setattr(model_store, "project_root", lambda: tmp_path)
    relative = tmp_path / "modelos"
    relative.mkdir()
    MonopolyAgent().save_model(
        relative / "Agente_Rojo_ep1_Balanceado_20260101_000000.pth")

    models = model_store.list_models("modelos")
    assert len(models) == 1
    found = model_store.find_best_model("red", "modelos")
    assert found["path"].parent == relative


def test_registry_falls_back_when_best_file_is_missing(tmp_path):
    from models.model_store import (
        find_best_model,
        load_agent_for_color,
    )

    first = _register_model(
        tmp_path, "Agente_Rojo_ep10_Balanceado_20260101_000000.pth", 0.2)
    best = _register_model(
        tmp_path, "Agente_Rojo_ep20_Balanceado_20260102_000000.pth", 0.8)
    best.unlink()

    found = find_best_model("red", tmp_path)
    assert found["path"].name == first.name
    loaded, path = load_agent_for_color("red", tmp_path)
    assert loaded is not None
    assert path.name == first.name
