"""Pruebas del agente PPO, del masking y de la ventaja generalizada."""

import numpy as np
import pytest
import torch

from models.monopoly_agent import MonopolyAgent
from models.observation import CONTEXT_SIZE, STATE_SIZE


def _fill_memory(agent, n=8):
    for i in range(n):
        state = np.zeros(agent.state_size, dtype=np.float32)
        _action, log_prob = agent.select_action(state, [0, 1])
        agent.store_transition(state, log_prob, float(i % 3))


def test_update_policy_loss_is_scalar_and_gradients_finite():
    agent = MonopolyAgent(state_size=20, action_size=10, ppo_epochs=2)
    _fill_memory(agent, 8)
    before = [p.detach().clone() for p in agent.policy_network.parameters()]
    agent.update_policy()
    assert len(agent.loss_history) == 1
    loss = agent.loss_history[0]
    assert isinstance(loss, float)
    assert np.isfinite(loss)
    assert agent.memory == []
    assert len(agent.policy_loss_history) == 1
    assert len(agent.value_loss_history) == 1
    assert len(agent.entropy_history) == 1
    assert len(agent.kl_history) == 1
    for value in (agent.policy_loss_history[0], agent.value_loss_history[0],
                  agent.entropy_history[0], agent.kl_history[0]):
        assert np.isfinite(value)
    changed = any(not torch.equal(old, new.detach())
                  for old, new in zip(before, agent.policy_network.parameters()))
    assert changed
    for param in agent.policy_network.parameters():
        if param.grad is not None:
            assert torch.isfinite(param.grad).all()


def test_select_action_with_info_reports_value_mask_and_hidden():
    agent = MonopolyAgent(20, 10)
    state = np.zeros(20, dtype=np.float32)
    action, log_prob, info = agent.select_action_with_info(
        state, legal_actions=[0, 2])

    assert info["action"] == action
    assert info["mask"].shape == (10,)
    assert info["mask"][0] == 1.0 and info["mask"][2] == 1.0
    assert info["mask"][1] == 0.0
    assert np.isfinite(info["value"])
    assert info["on_policy"] is True
    assert info["hidden"] is None or isinstance(info["hidden"], tuple)
    assert log_prob.shape == (1,)


def test_forced_or_random_actions_are_not_used_for_policy_loss():
    agent = MonopolyAgent(20, 10)
    state = np.zeros(20, dtype=np.float32)
    _action, _log_prob, info = agent.select_action_with_info(
        state, legal_actions=[0, 2], forced_action=2)
    assert info["on_policy"] is False

    _action, _log_prob, info = agent.select_action_with_info(
        state, legal_actions=[0, 2], epsilon=1.0)
    assert info["on_policy"] is False


def test_reward_scale_keeps_values_near_the_critic_range():
    agent = MonopolyAgent(20, 10, reward_scale=0.01)
    state = np.zeros(20, dtype=np.float32)
    _action, log_prob, info = agent.select_action_with_info(
        state, legal_actions=[0, 1])
    agent.store_transition(state, log_prob, 250.0, info=info)
    assert agent.memory[0]["reward"] == 2.5


def test_compute_gae_respects_terminal_transitions():
    agent = MonopolyAgent(20, 10, gamma=0.5, gae_lambda=1.0)
    advantages, returns = agent.compute_gae(
        [1.0, 2.0, 3.0], [0.5, 0.5, 0.5], [0.0, 0.0, 1.0])

    assert torch.allclose(
        advantages, torch.tensor([2.25, 3.0, 2.5]), atol=1e-6)
    assert torch.allclose(
        returns, torch.tensor([2.75, 3.5, 3.0]), atol=1e-6)


def test_compute_returns_constant_and_variable():
    agent = MonopolyAgent(state_size=20, action_size=10)
    constant = agent.compute_returns([1.0, 1.0, 1.0])
    assert constant.shape == (3,)
    assert torch.isfinite(constant).all()
    variable = agent.compute_returns([0.0, 1.0, 5.0])
    assert variable.shape == (3,)
    assert torch.isfinite(variable).all()


def test_select_action_respects_legal_actions():
    agent = MonopolyAgent(state_size=20, action_size=10)
    state = np.zeros(20, dtype=np.float32)
    for _ in range(20):
        action, log_prob = agent.select_action(state, legal_actions=[1])
        assert action == 1
        assert log_prob.shape == (1,)
        assert torch.isfinite(log_prob).all()


def test_select_action_without_mask_returns_valid_range():
    agent = MonopolyAgent(state_size=20, action_size=10)
    state = np.zeros(20, dtype=np.float32)
    for _ in range(10):
        action, _ = agent.select_action(state)
        assert 0 <= action < 10


def test_select_action_supports_epsilon_exploration():
    agent = MonopolyAgent(state_size=20, action_size=10)
    state = np.zeros(20, dtype=np.float32)
    seen = set()
    for _ in range(100):
        action, log_prob = agent.select_action(
            state, legal_actions=[1, 2], epsilon=1.0)
        assert action in (1, 2)
        assert log_prob.shape == (1,)
        assert torch.isfinite(log_prob).all()
        seen.add(action)
    assert seen == {1, 2}


def test_select_action_can_force_build_when_legal():
    agent = MonopolyAgent(state_size=20, action_size=10)
    state = np.zeros(20, dtype=np.float32)
    for _ in range(10):
        action, log_prob = agent.select_action(
            state, legal_actions=[0, 2], forced_action=2)
        assert action == 2
        assert log_prob.shape == (1,)
        assert torch.isfinite(log_prob).all()

    action, _ = agent.select_action(
        state, legal_actions=[0, 1], forced_action=2)
    assert action in (0, 1)


def test_action_prior_can_favour_build():
    agent = MonopolyAgent(20, 10)
    prior = np.zeros(10, dtype=np.float32)
    prior[2] = 30.0
    state = np.zeros(20, dtype=np.float32)
    for _ in range(10):
        action, _ = agent.select_action(
            state, [0, 1, 2], action_prior=prior)
        assert action == 2


def test_action_prior_is_saved_and_loaded(tmp_path):
    agent = MonopolyAgent(20, 10)
    agent.action_prior[2] = 8.0
    path = tmp_path / "prior.pth"
    agent.save_model(path)

    loaded = MonopolyAgent(20, 10)
    assert loaded.load_model(path)
    assert loaded.action_prior[2] == 8.0


def test_ppo_configuration_is_saved_and_loaded(tmp_path):
    agent = MonopolyAgent(
        20, 10, ppo_epochs=7, ppo_batch_size=32, clip_ratio=0.15)
    path = tmp_path / "ppo.pth"
    agent.save_model(path)

    loaded = MonopolyAgent(20, 10)
    assert loaded.load_model(path)
    assert loaded.ppo_epochs == 7
    assert loaded.ppo_batch_size == 32
    assert loaded.clip_ratio == 0.15


def test_get_state_representation_has_expected_size(two_players):
    game, p1, _p2 = two_players
    agent = MonopolyAgent()
    state = agent.get_state_representation(game, p1)
    assert state.shape == (STATE_SIZE,)
    assert np.isfinite(state).all()


def test_agent_rejects_a_state_with_the_wrong_size(two_players):
    game, p1, _p2 = two_players
    agent = MonopolyAgent(state_size=20, action_size=10)
    with pytest.raises(ValueError, match="estado rico"):
        agent.get_state_representation(game, p1)
    with pytest.raises(ValueError, match="valores"):
        agent.select_action(np.zeros(STATE_SIZE, dtype=np.float32), [0, 1])


def _target_contexts(count=2):
    contexts = np.zeros((count, CONTEXT_SIZE), dtype=np.float32)
    contexts[:, 0] = 2.0
    contexts[:, 15] = np.linspace(0.0, 1.0, count)
    return contexts


def test_target_selection_adds_a_joint_policy_factor():
    torch.manual_seed(0)
    agent = MonopolyAgent()
    state = np.zeros(STATE_SIZE, dtype=np.float32)
    prior = np.zeros(10, dtype=np.float32)
    prior[2] = 50.0
    contexts = _target_contexts(3)

    action, log_prob, info = agent.select_action_with_info(
        state, legal_actions=[0, 2], action_prior=prior,
        target_options={2: contexts})

    assert action == 2
    assert info["target_index"] in (0, 1, 2)
    assert info["target_contexts"].shape == (3, CONTEXT_SIZE)
    assert info["target_log_prob"] <= 0.0
    assert info["log_prob"] == pytest.approx(
        info["action_log_prob"] + info["target_log_prob"], abs=1e-6)
    assert log_prob.shape == (1,)
    assert torch.isfinite(log_prob).all()


def test_single_target_does_not_add_a_policy_factor():
    agent = MonopolyAgent()
    state = np.zeros(STATE_SIZE, dtype=np.float32)
    contexts = _target_contexts(1)

    action, _log_prob, info = agent.select_action_with_info(
        state, legal_actions=[0, 2], forced_action=2,
        target_options={2: contexts})

    assert action == 2
    assert info["target_index"] == -1
    assert info["target_contexts"] is None
    assert info["target_log_prob"] == 0.0
    assert info["log_prob"] == pytest.approx(info["action_log_prob"])


def test_ppo_update_trains_the_target_head():
    torch.manual_seed(0)
    agent = MonopolyAgent(ppo_epochs=2, ppo_batch_size=8)
    state = np.zeros(STATE_SIZE, dtype=np.float32)
    prior = np.zeros(10, dtype=np.float32)
    prior[2] = 50.0
    contexts = _target_contexts(3)
    for _ in range(8):
        action, log_prob, info = agent.select_action_with_info(
            state, legal_actions=[0, 2], action_prior=prior,
            target_options={2: contexts})
        assert action == 2
        agent.store_transition(state, log_prob, 1.0, info=info)

    before = [parameter.detach().clone()
              for parameter in agent.policy_network.target_layer.parameters()]
    agent.update_policy()
    after = list(agent.policy_network.target_layer.parameters())

    assert np.isfinite(agent.loss_history[-1])
    assert any(not torch.equal(old, new.detach())
               for old, new in zip(before, after))
