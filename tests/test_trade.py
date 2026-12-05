"""Pruebas de intercambios entre jugadores."""

import pytest

from game.engine import MonopolyGame, Player
from game.trading import TradeError, execute_trade, validate_trade


@pytest.fixture
def trade_game():
    game = MonopolyGame()
    p1 = Player(name="Ana", color="red")
    p2 = Player(name="Beto", color="blue")
    game.players = [p1, p2]
    game.game_started = True
    assert game.buy_property(p1, 1)
    assert game.buy_property(p2, 3)
    return game, p1, p2


def test_swap_properties_and_money(trade_game):
    game, p1, p2 = trade_game
    prop1 = game.get_property_at_position(1)
    prop2 = game.get_property_at_position(3)
    money1 = p1.money
    money2 = p2.money

    execute_trade(game, p1, p2, [prop1], [prop2], 100, 50)

    assert prop1.owner is p2
    assert prop2.owner is p1
    assert prop1 in p2.properties and prop1 not in p1.properties
    assert prop2 in p1.properties and prop2 not in p2.properties
    assert p1.money == money1 - 100 + 50
    assert p2.money == money2 - 50 + 100


def test_money_only_trade(trade_game):
    game, p1, p2 = trade_game
    before1, before2 = p1.money, p2.money
    execute_trade(game, p1, p2, [], [], 0, 250)
    assert p1.money == before1 + 250
    assert p2.money == before2 - 250


def test_rejects_trade_with_self(trade_game):
    game, p1, _p2 = trade_game
    with pytest.raises(TradeError):
        validate_trade(game, p1, p1, [], [], 0, 0)


def test_rejects_negative_or_insufficient_money(trade_game):
    game, p1, p2 = trade_game
    prop1 = game.get_property_at_position(1)
    with pytest.raises(TradeError):
        validate_trade(game, p1, p2, [prop1], [], -1, 0)
    with pytest.raises(TradeError):
        validate_trade(game, p1, p2, [prop1], [], p1.money + 1, 0)


def test_rejects_empty_trade(trade_game):
    game, p1, p2 = trade_game
    with pytest.raises(TradeError):
        validate_trade(game, p1, p2, [], [], 0, 0)


def test_rejects_property_not_owned_by_player(trade_game):
    game, p1, p2 = trade_game
    prop2 = game.get_property_at_position(3)
    with pytest.raises(TradeError):
        validate_trade(game, p1, p2, [prop2], [], 0, 0)


def test_rejects_property_with_houses(trade_game):
    game, p1, p2 = trade_game
    extra = game.get_property_at_position(3)
    p2.properties.remove(extra)
    extra.owner = None
    assert game.buy_property(p1, 3)
    prop1 = game.get_property_at_position(1)
    assert game.build_house(p1, prop1)

    with pytest.raises(TradeError):
        validate_trade(game, p1, p2, [prop1], [], 0, 0)


def test_rejects_trading_other_property_from_group_with_houses(trade_game):
    game, p1, p2 = trade_game
    extra = game.get_property_at_position(3)
    p2.properties.remove(extra)
    extra.owner = None
    assert game.buy_property(p1, 3)
    prop1 = game.get_property_at_position(1)
    prop3 = game.get_property_at_position(3)
    assert game.build_house(p1, prop1)

    with pytest.raises(TradeError):
        validate_trade(game, p1, p2, [prop3], [], 0, 0)


def test_failed_validation_does_not_mutate_state(trade_game):
    game, p1, p2 = trade_game
    prop1 = game.get_property_at_position(1)
    prop2 = game.get_property_at_position(3)
    before = (p1.money, p2.money, list(p1.properties), list(p2.properties))

    with pytest.raises(TradeError):
        execute_trade(game, p1, p2, [prop1], [prop2, prop1], 10, 10)

    assert (p1.money, p2.money) == before[:2]
    assert p1.properties == before[2]
    assert p2.properties == before[3]
    assert prop1.owner is p1 and prop2.owner is p2


def test_mortgaged_property_keeps_status_when_traded(trade_game):
    game, p1, p2 = trade_game
    prop1 = game.get_property_at_position(1)
    assert game.mortgage_property(p1, prop1)
    execute_trade(game, p1, p2, [prop1], [], 0, 0)
    assert prop1.owner is p2
    assert prop1.mortgaged


def test_rejects_bankrupt_player(trade_game):
    game, p1, p2 = trade_game
    p2.bankrupt = True
    with pytest.raises(TradeError):
        validate_trade(game, p1, p2, [], [], 0, 0)
