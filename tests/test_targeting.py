"""Pruebas de las acciones dirigidas a una propiedad concreta."""

import numpy as np
import pytest

from game.actions import (
    ACTION_BUILD,
    ACTION_MORTGAGE,
    ACTION_SELL_HOUSE,
    ACTION_UNMORTGAGE,
    apply_action,
    get_action_targets,
)
from game.engine import MonopolyGame, Player
from game.targeting import (
    build_target_options,
    filter_actions_without_targets,
    select_agent_action,
)
from models.observation import (
    CONTEXT_SIZE,
    ROUTE_TARGET,
    build_target_context,
)


def _game():
    game = MonopolyGame()
    red = Player(name="Agente_Rojo", color="red")
    blue = Player(name="Agente_Azul", color="blue")
    game.players = [red, blue]
    game.game_started = True
    return game, red, blue


def _brown_monopoly(game, red):
    assert game.buy_property(red, 1)
    assert game.buy_property(red, 3)


def test_get_action_targets_lists_every_legal_property_in_position_order():
    game, red, _blue = _game()
    _brown_monopoly(game, red)
    assert game.buy_property(red, 6)

    build = get_action_targets(game, red, ACTION_BUILD)
    assert [prop.position for prop in build] == [1, 3]

    mortgage = get_action_targets(game, red, ACTION_MORTGAGE)
    assert [prop.position for prop in mortgage] == [1, 3, 6]

    assert game.mortgage_property(red, game.get_property_at_position(6))
    unmortgage = get_action_targets(game, red, ACTION_UNMORTGAGE)
    assert [prop.position for prop in unmortgage] == [6]

    assert game.build_house(red, game.get_property_at_position(3))
    assert [prop.position for prop in get_action_targets(
        game, red, ACTION_BUILD)] == [1]
    assert [prop.position for prop in get_action_targets(
        game, red, ACTION_SELL_HOUSE)] == [3]


def test_apply_action_builds_on_the_requested_property():
    game, red, _blue = _game()
    _brown_monopoly(game, red)
    target = game.get_property_at_position(3)

    success, _description = apply_action(
        game, red, ACTION_BUILD, target_property=target)

    assert success
    assert target.houses == 1
    assert game.get_property_at_position(1).houses == 0


def test_apply_action_mortgages_the_requested_property():
    game, red, _blue = _game()
    _brown_monopoly(game, red)
    assert game.buy_property(red, 6)
    target = game.get_property_at_position(6)

    success, _description = apply_action(
        game, red, ACTION_MORTGAGE, target_property=target)

    assert success
    assert target.mortgaged
    assert not game.get_property_at_position(1).mortgaged


def test_apply_action_sells_a_house_on_the_requested_property():
    game, red, _blue = _game()
    _brown_monopoly(game, red)
    assert game.build_house(red, game.get_property_at_position(1))
    assert game.build_house(red, game.get_property_at_position(3))
    target = game.get_property_at_position(3)

    success, _description = apply_action(
        game, red, ACTION_SELL_HOUSE, target_property=target)

    assert success
    assert target.houses == 0
    assert game.get_property_at_position(1).houses == 1


def test_apply_action_rejects_a_target_outside_the_legal_set():
    game, red, _blue = _game()
    _brown_monopoly(game, red)
    illegal = game.get_property_at_position(6)

    success, description = apply_action(
        game, red, ACTION_BUILD, target_property=illegal)

    assert success is False
    assert description == ""
    assert illegal.houses == 0
    assert game.get_property_at_position(1).houses == 0


def test_apply_action_without_target_keeps_the_first_legal_property():
    game, red, _blue = _game()
    _brown_monopoly(game, red)

    success, _description = apply_action(game, red, ACTION_BUILD)

    assert success
    assert game.get_property_at_position(1).houses == 1
    assert game.get_property_at_position(3).houses == 0


def test_min_cash_reserve_filters_build_targets():
    game, red, _blue = _game()
    _brown_monopoly(game, red)

    red.money = 200
    targets = get_action_targets(
        game, red, ACTION_BUILD, min_cash_reserve=120)
    assert [prop.position for prop in targets] == [1, 3]

    red.money = 160
    assert get_action_targets(
        game, red, ACTION_BUILD, min_cash_reserve=120) == []
    contexts, properties = build_target_options(
        game, red, [1, ACTION_BUILD], min_cash_reserve=120)
    assert ACTION_BUILD not in contexts
    assert filter_actions_without_targets(
        [1, ACTION_BUILD], properties) == [1]


def test_target_context_describes_the_candidate_property():
    game, red, _blue = _game()
    _brown_monopoly(game, red)
    prop = game.get_property_at_position(1)

    context = build_target_context(game, red, prop)

    assert context.shape == (CONTEXT_SIZE,)
    assert context[0] == ROUTE_TARGET
    assert context[1] == pytest.approx(60 / 1000)
    assert context[2] == 1.0   # calle
    assert context[5] == 1.0   # es del jugador
    assert context[9] == 1.0   # el grupo esta completo
    assert context[10] == pytest.approx(2 / 1000)
    assert context[11] == pytest.approx(10 / 1000)  # siguiente nivel
    assert context[12] == pytest.approx(50 / 1000)
    assert context[13] > 0.0
    assert context[14] > context[13]  # deshipotecar paga un 10 % extra
    assert context[15] == pytest.approx(1 / 40)

    assert game.mortgage_property(red, prop)
    context = build_target_context(game, red, prop)
    assert context[4] == 1.0
    assert context[10] == 0.0  # hipotecada no produce alquiler


def test_build_target_options_returns_contexts_and_properties():
    game, red, _blue = _game()
    _brown_monopoly(game, red)
    assert game.buy_property(red, 6)

    contexts, properties = build_target_options(
        game, red, [ACTION_BUILD, ACTION_MORTGAGE])

    assert set(contexts) == {ACTION_BUILD, ACTION_MORTGAGE}
    assert set(properties) == set(contexts)
    for action, context in contexts.items():
        assert context.shape == (len(properties[action]), CONTEXT_SIZE)
        assert np.isfinite(context).all()
        assert (context[:, 0] == ROUTE_TARGET).all()
    assert [prop.position for prop in properties[ACTION_BUILD]] == [1, 3]

    filtered, _properties = build_target_options(
        game, red, [ACTION_MORTGAGE])
    assert set(filtered) == {ACTION_MORTGAGE}


def test_filter_actions_without_targets_removes_only_empty_target_actions():
    legal = [0, 1, 2, 3, 4, 5]
    targets = {2: [object()], 3: [object()]}

    assert filter_actions_without_targets(legal, targets) == [0, 1, 2, 3]


def test_select_agent_action_passes_target_options_when_supported():
    class Agent:
        def __init__(self):
            self.seen = None

        def select_action_with_info(self, state, legal_actions=None,
                                    epsilon=0.0, forced_action=None,
                                    action_prior=None, target_options=None):
            self.seen = target_options
            return 2, 0.1, {"target_index": 1}

    agent = Agent()
    options = {ACTION_BUILD: np.zeros((2, CONTEXT_SIZE), dtype=np.float32)}

    action, _log_prob, info = select_agent_action(
        agent, None, [1, ACTION_BUILD], target_options=options)

    assert action == ACTION_BUILD
    assert agent.seen is options
    assert info["target_index"] == 1


def test_select_agent_action_falls_back_for_an_old_select_action():
    class OldAgent:
        def __init__(self):
            self.called = False

        def select_action(self, state, legal_actions=None, epsilon=0.0,
                          forced_action=None, action_prior=None):
            self.called = True
            return 1, 0.0

    agent = OldAgent()

    action, _log_prob, info = select_agent_action(
        agent, None, [1], target_options={
            ACTION_BUILD: np.zeros((1, CONTEXT_SIZE), dtype=np.float32)})

    assert action == 1
    assert info is None
    assert agent.called


def test_select_agent_action_falls_back_for_an_old_info_selector():
    class OldInfoAgent:
        def __init__(self):
            self.called = False

        def select_action_with_info(self, state, legal_actions=None,
                                    epsilon=0.0, forced_action=None,
                                    action_prior=None):
            self.called = True
            return 1, 0.0, {"action": 1}

    agent = OldInfoAgent()

    action, _log_prob, info = select_agent_action(
        agent, None, [1], target_options={
            ACTION_BUILD: np.zeros((1, CONTEXT_SIZE), dtype=np.float32)})

    assert action == 1
    assert info == {"action": 1}
    assert agent.called
