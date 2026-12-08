"""Pruebas de las habilidades avanzadas: subastas, comercio y fondos."""

import torch

from game.engine import MonopolyGame, Player
from game.negotiation import (
    auction_bid_options,
    auction_state,
    build_trade_options,
    cash_reserve,
    resolve_training_auction,
    resolve_training_trade,
    rotate_trade_proposer,
    trade_is_acceptable,
    trade_state,
)
from game.rewards import RewardControllers, calculate_reward
from game.training_env import _resolve_landing, run_training_episode
from models.monopoly_agent import MonopolyAgent
from models.observation import STATE_SIZE


class _FixedAgent:
    """Agente de prueba que siempre elige una opcion concreta."""

    def __init__(self, index):
        self.index = index

    def select_action(self, state, legal_actions=None):
        legal = list(legal_actions or [self.index])
        index = min(max(0, self.index), len(legal) - 1)
        return legal[index], torch.tensor(0.0)


def _game():
    game = MonopolyGame()
    red = Player(name="Agente_Rojo", color="red", is_human=False,
                 is_rl_agent=True)
    blue = Player(name="Agente_Azul", color="blue", is_human=False,
                  is_rl_agent=True)
    game.players = [red, blue]
    game.game_started = True
    controllers = RewardControllers()
    controllers.init_agent(red.name)
    controllers.init_agent(blue.name)
    return game, red, blue, controllers


def test_auction_options_never_spend_the_cash_reserve():
    game, red, _blue, _controllers = _game()
    prop = game.get_property_at_position(1)

    options = auction_bid_options(game, red, prop)

    assert options[0] == 0
    assert options == sorted(options)
    assert max(options) <= red.money - cash_reserve(red)
    assert max(options) > 0


def test_auction_and_trade_states_share_the_rich_base():
    game, red, _blue, _controllers = _game()
    prop = game.get_property_at_position(1)

    state = auction_state(game, red, prop)
    trade = trade_state(game, red, game.players[1], prop)

    assert state.shape == (STATE_SIZE,)
    assert trade.shape == (STATE_SIZE,)
    assert all(value == value for value in state)  # sin NaN
    # El bloque base es comun; solo cambia el contexto de la decision.
    assert (state[:64] == trade[:64]).all()
    assert state[64] == -1.0  # subasta
    assert trade[64] == 0.0   # trato


def test_auction_charges_once_and_records_the_winner():
    game, red, blue, controllers = _game()
    prop = game.get_property_at_position(1)
    agents = {
        red.name: {"agent": _FixedAgent(99), "is_rl": True},
        blue.name: {"agent": _FixedAgent(99), "is_rl": True},
    }
    before = red.money + blue.money

    result = resolve_training_auction(
        game, prop, [red, blue], agents, controllers, [], 0)

    assert result["winner"] in (red, blue)
    assert result["applied"]
    assert prop.owner is result["winner"]
    assert red.money + blue.money == before - result["bid"]
    assert controllers.auctions_won[result["winner"].name] == 1
    assert all(decision["state"].shape == (STATE_SIZE,)
               for decision in result["decisions"])


def test_auction_does_not_inherit_the_main_action_prior():
    game, red, blue, controllers = _game()
    prop = game.get_property_at_position(1)
    red_agent = MonopolyAgent()
    blue_agent = MonopolyAgent()
    red_agent.set_action_prior(buy=1.0, build=1.0)
    blue_agent.set_action_prior(buy=1.0, build=1.0)
    agents = {
        red.name: {"agent": red_agent, "is_rl": True},
        blue.name: {"agent": blue_agent, "is_rl": True},
    }

    result = resolve_training_auction(
        game, prop, [red, blue], agents, controllers, [], 0)

    for decision in result["decisions"]:
        assert (decision["info"]["prior"] == 0).all()


def test_trade_can_complete_a_color_group():
    game, red, blue, controllers = _game()
    assert game.buy_property(red, 1)
    assert game.buy_property(blue, 3)
    options = build_trade_options(game, red, blue)

    assert options
    offer = next(
        option for option in options
        if option.target is not None
        and option.target.position == 3
        and not option.give_props
        and option.money_give >= 72)
    assert trade_is_acceptable(game, blue, offer, red)

    index = options.index(offer)
    agents = {red.name: {"agent": _FixedAgent(index), "is_rl": True}}
    result = resolve_training_trade(
        game, red, blue, agents, controllers, [], 0)

    assert result is not None and result["accepted"]
    assert game.get_property_at_position(3).owner is red
    assert game.owns_color_group(red, "brown")
    assert controllers.monopolies_via_trade[red.name] == 1
    assert controllers.trades_accepted[red.name] == 1
    assert controllers.trades_proposed[red.name] == 1
    assert controllers.trades_accepted[blue.name] == 0
    assert controllers.trades_received[blue.name] == 1


def test_raise_funds_sells_houses_and_mortgages_before_bankruptcy():
    game, red, _blue, _controllers = _game()
    assert game.buy_property(red, 1)
    assert game.buy_property(red, 3)
    prop = game.get_property_at_position(1)
    assert game.build_house(red, prop)
    red.money = 0

    actions = game.raise_funds(red, 80)

    assert red.money >= 80
    assert any(kind == "vender_casa" for kind, _prop in actions)
    assert any(kind == "hipotecar" for kind, _prop in actions)


def test_fund_management_avoids_bankruptcy_by_mortgaging():
    game, red, blue, controllers = _game()
    assert game.buy_property(red, 1)
    assert game.buy_property(blue, 3)
    blue.money = 0
    blue.position = 1

    _resolve_landing(
        game, blue, 7, controllers, [], 0, manage_funds=True)

    assert not blue.bankrupt
    assert blue.money >= 0
    assert game.get_property_at_position(3).mortgaged


def test_negotiator_reward_values_auction_wins():
    game, red, _blue, controllers = _game()
    before = calculate_reward(game, red, controllers, "Negociador")

    controllers.record_auction(red.name, True, bid=60, price=60)
    after = calculate_reward(game, red, controllers, "Negociador")

    assert after > before


def test_negotiator_reward_values_building_in_a_monopoly():
    game, red, _blue, controllers = _game()
    assert game.buy_property(red, 1)
    assert game.buy_property(red, 3)
    before = calculate_reward(game, red, controllers, "Negociador")

    assert game.build_house(red, game.get_property_at_position(1))
    after = calculate_reward(game, red, controllers, "Negociador")

    assert after > before


def test_every_personality_rewards_building():
    from game.rewards import PERSONALITIES

    for personality in PERSONALITIES:
        game, red, _blue, controllers = _game()
        assert game.buy_property(red, 1)
        assert game.buy_property(red, 3)
        before = calculate_reward(game, red, controllers, personality)

        assert game.build_house(red, game.get_property_at_position(1))
        after = calculate_reward(game, red, controllers, personality)

        assert after > before, personality


def test_every_personality_rewards_buying_a_property():
    from game.rewards import PERSONALITIES

    for personality in PERSONALITIES:
        game, red, _blue, controllers = _game()
        before = calculate_reward(game, red, controllers, personality)

        assert game.buy_property(red, 1)
        after = calculate_reward(game, red, controllers, personality)

        assert after > before, personality


def test_every_personality_rewards_completing_a_color_group():
    from game.rewards import PERSONALITIES

    for personality in PERSONALITIES:
        game, red, _blue, controllers = _game()
        assert game.buy_property(red, 1)
        before = calculate_reward(game, red, controllers, personality)

        assert game.buy_property(red, 3)
        after = calculate_reward(game, red, controllers, personality)

        assert after > before, personality


def test_every_personality_rewards_building_an_expensive_house():
    from game.rewards import PERSONALITIES

    for personality in PERSONALITIES:
        game, red, _blue, controllers = _game()
        assert game.buy_property(red, 37)
        assert game.buy_property(red, 39)
        before = calculate_reward(game, red, controllers, personality)

        assert game.build_house(red, game.get_property_at_position(37))
        after = calculate_reward(game, red, controllers, personality)

        assert after > before, personality


def test_conservative_penalizes_selling_houses():
    game, red, _blue, controllers = _game()
    before = calculate_reward(game, red, controllers, "Conservador")

    controllers.record_sell_house(red.name)
    after = calculate_reward(game, red, controllers, "Conservador")

    assert after == before - 75


def test_conservative_values_collecting_rent():
    game, red, _blue, controllers = _game()
    before = calculate_reward(game, red, controllers, "Conservador")

    controllers.record_rent_collected(red.name, 200)
    after = calculate_reward(game, red, controllers, "Conservador")

    assert after == before + 30


def test_speculator_does_not_get_free_reward_for_mortgaging():
    game, red, _blue, controllers = _game()
    assert game.buy_property(red, 1)
    before = calculate_reward(game, red, controllers, "Especulador")

    prop = game.get_property_at_position(1)
    assert game.mortgage_property(red, prop)
    controllers.record_mortgage(red.name)
    after = calculate_reward(game, red, controllers, "Especulador")

    assert after == before - 10  # pierde el bonus por mantenerla activa


def test_trade_proposer_rotates_by_round_not_by_turn_count():
    game, red, blue, _controllers = _game()

    assert rotate_trade_proposer([red, blue], 0) is red
    assert rotate_trade_proposer([red, blue], 1) is blue
    assert rotate_trade_proposer([red, blue], 2) is red
    assert rotate_trade_proposer([], 0) is None


def test_trade_rounds_rotate_proposer_with_even_frequency(
        monkeypatch):
    agents = {
        "Agente_Rojo": {
            "agent": MonopolyAgent(),
            "color": "red",
            "is_rl": True,
            "personality": "Negociador",
        },
        "Agente_Azul": {
            "agent": MonopolyAgent(),
            "color": "blue",
            "is_rl": True,
            "personality": "Negociador",
        },
    }
    proposers = []

    def fake_trade(game, proposer, partner, agents, controllers,
                   action_log, turn_count):
        proposers.append(proposer.name)
        return None

    monkeypatch.setattr(
        "game.training_env.resolve_training_trade", fake_trade)
    run_training_episode(
        agents, max_turns=10, seed=11, trade_every=2,
        skills={"auctions": False, "trading": True,
                "fund_management": False})

    assert "Agente_Rojo" in proposers
    assert "Agente_Azul" in proposers


def test_training_episode_reports_skill_metrics():
    agents = {
        "Agente_Rojo": {
            "agent": MonopolyAgent(),
            "color": "red",
            "is_rl": True,
            "personality": "Negociador",
        },
        "Agente_Azul": {
            "agent": MonopolyAgent(),
            "color": "blue",
            "is_rl": True,
            "personality": "Negociador",
        },
    }
    result = run_training_episode(
        agents, max_turns=120, seed=42, trade_every=10,
        skills={"auctions": True, "trading": True,
                "fund_management": True})

    assert result["skills"] == {
        "auctions": True, "trading": True, "fund_management": True}
    for name in agents:
        metrics = result["skill_metrics"][name]
        for key in ("auctions_entered", "auctions_won",
                    "trades_proposed", "trades_accepted",
                    "trades_received", "monopolies_via_trade",
                    "funds_raised"):
            assert key in metrics
