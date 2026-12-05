"""Pruebas de guardado, carga y validación de checkpoints."""

import torch

from models.monopoly_agent import MonopolyAgent


def test_save_and_load_roundtrip(tmp_path):
    path = tmp_path / "agent.pth"
    agent = MonopolyAgent(state_size=20, action_size=10)
    agent.save_model(path, episodes=12, personality="Balanceado",
                     win_rate=0.5)
    loaded = MonopolyAgent(state_size=20, action_size=10)
    assert loaded.load_model(path) is True
    for key, value in agent.policy_network.state_dict().items():
        assert torch.equal(value, loaded.policy_network.state_dict()[key])


def test_load_rejects_old_architecture(tmp_path):
    path = tmp_path / "old.pth"
    torch.save({"network.0.weight": torch.zeros(1)}, path)
    agent = MonopolyAgent(state_size=20, action_size=10)
    assert agent.load_model(path) is False


def test_load_rejects_wrong_state_size(tmp_path):
    path = tmp_path / "wrong.pth"
    agent = MonopolyAgent(state_size=20, action_size=10)
    agent.save_model(path)
    other = MonopolyAgent(state_size=8, action_size=10)
    assert other.load_model(path) is False


def test_load_rejects_wrong_action_size(tmp_path):
    path = tmp_path / "wrong_action.pth"
    agent = MonopolyAgent(state_size=20, action_size=10)
    agent.save_model(path)
    other = MonopolyAgent(state_size=20, action_size=6)
    assert other.load_model(path) is False


def test_checkpoint_contains_metadata(tmp_path):
    path = tmp_path / "meta.pth"
    agent = MonopolyAgent(state_size=20, action_size=10)
    agent.save_model(path, episodes=3)
    checkpoint = torch.load(path, map_location="cpu", weights_only=True)
    assert checkpoint["architecture"] == "lstm_v1"
    assert checkpoint["state_size"] == 20
    assert checkpoint["action_size"] == 10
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
        MonopolyAgent(20, 10).save_model(tmp_path / name)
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

    red = MonopolyAgent(20, 10)
    blue = MonopolyAgent(20, 10)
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
