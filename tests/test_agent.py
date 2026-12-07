"""Pruebas del agente REINFORCE y del masking de acciones."""

import numpy as np
import torch

from models.monopoly_agent import MonopolyAgent


def _fill_memory(agent, n=8):
    for i in range(n):
        state = np.zeros(agent.state_size, dtype=np.float32)
        _action, log_prob = agent.select_action(state, [0, 1])
        agent.store_transition(state, log_prob, float(i % 3))


def test_update_policy_loss_is_scalar_and_gradients_finite():
    agent = MonopolyAgent(state_size=20, action_size=10)
    _fill_memory(agent, 8)
    before = [p.detach().clone() for p in agent.policy_network.parameters()]
    agent.update_policy()
    assert len(agent.loss_history) == 1
    loss = agent.loss_history[0]
    assert isinstance(loss, float)
    assert np.isfinite(loss)
    assert agent.memory == []
    changed = any(not torch.equal(old, new.detach())
                  for old, new in zip(before, agent.policy_network.parameters()))
    assert changed
    for param in agent.policy_network.parameters():
        if param.grad is not None:
            assert torch.isfinite(param.grad).all()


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


def test_get_state_representation_has_expected_size(two_players):
    game, p1, _p2 = two_players
    agent = MonopolyAgent(state_size=20, action_size=10)
    state = agent.get_state_representation(game, p1)
    assert state.shape == (20,)
    assert np.isfinite(state).all()
