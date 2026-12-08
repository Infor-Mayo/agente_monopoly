"""Pruebas del codificador de estado rico de 80 features."""

import numpy as np
import pytest

from game.engine import MonopolyGame, Player
from models.observation import (
    STATE_SIZE,
    build_auction_state,
    build_base_state,
    build_main_state,
    build_trade_state,
)

BROWN_START = 32
LIGHTBLUE_START = 36


def _game():
    game = MonopolyGame()
    red = Player(name="Agente_Rojo", color="red")
    blue = Player(name="Agente_Azul", color="blue")
    game.players = [red, blue]
    game.game_started = True
    return game, red, blue


def test_rich_state_has_a_stable_size_and_route_context():
    game, red, blue = _game()
    prop = game.get_property_at_position(1)

    main = build_main_state(game, red)
    auction = build_auction_state(game, red, prop)
    trade = build_trade_state(game, red, blue, prop)

    assert main.shape == (STATE_SIZE,)
    assert auction.shape == (STATE_SIZE,)
    assert trade.shape == (STATE_SIZE,)
    assert np.isfinite(main).all()
    assert np.isfinite(auction).all()
    assert np.isfinite(trade).all()

    # Las tres rutas comparten el bloque base y cambian solo el contexto.
    assert np.array_equal(main[:64], auction[:64])
    assert np.array_equal(main[:64], trade[:64])
    assert main[64] == 1.0   # accion principal
    assert auction[64] == -1.0  # subasta
    assert trade[64] == 0.0  # trato


def test_group_features_describe_ownership_houses_and_rival_pressure():
    game, red, blue = _game()
    assert game.buy_property(red, 1)
    assert game.buy_property(red, 3)
    for position in (6, 8, 9):
        assert game.buy_property(blue, position)
    for position in (6, 8, 9):
        assert game.build_house(
            blue, game.get_property_at_position(position))

    state = build_base_state(game, red)

    assert state[BROWN_START] == 1.0       # rojo tiene todo el grupo
    assert state[BROWN_START + 1] == 0.0
    assert state[BROWN_START + 2] == 0.0   # sin casas propias
    assert state[BROWN_START + 3] == 0.0

    assert state[LIGHTBLUE_START] == 0.0
    assert state[LIGHTBLUE_START + 1] == 1.0  # azul tiene todo el grupo
    assert state[LIGHTBLUE_START + 3] == pytest.approx(3 / 15)  # casas rivales

    assert state[13] == pytest.approx(1 / 8)   # monopolios propios
    assert state[27] == pytest.approx(1 / 8)   # maximo rival
    assert state[28] == pytest.approx(3 / 110)  # casas del rival


def test_main_context_reports_completion_and_safe_building():
    game, red, _blue = _game()
    assert game.buy_property(red, 3)
    red.position = 1  # Avenida Mediterraneo, la otra mitad del marron

    state = build_main_state(game, red)
    context = state[64:]
    assert context[5] == 1.0   # la casilla esta libre
    assert context[8] == 1.0   # comprarla completaria el grupo
    assert context[15] == 0.0  # aun no puede construir

    assert game.buy_property(red, 1)
    state = build_main_state(game, red)
    context = state[64:]
    assert context[6] == 1.0   # ya es del jugador
    assert context[15] == 1.0  # puede construir de forma segura


def test_auction_context_reports_the_bid_limit_and_group_completion():
    game, red, _blue = _game()
    assert game.buy_property(red, 3)
    prop = game.get_property_at_position(1)

    state = build_auction_state(game, red, prop, turn_count=10)
    context = state[64:]

    assert context[0] == -1.0
    assert context[2] > 0.0         # hay margen de puja
    assert context[3] > 0.0
    assert context[7] == pytest.approx(0.5)  # una de las dos marrones
    assert context[8] == 1.0        # la subasta completaria el grupo


def test_trade_context_reports_the_partner_and_the_missing_group():
    game, red, blue = _game()
    assert game.buy_property(red, 6)
    assert game.buy_property(red, 8)
    target = game.get_property_at_position(9)
    assert game.buy_property(blue, 9)
    blue.money = 1200

    state = build_trade_state(game, red, blue, target, turn_count=3)
    context = state[64:]

    assert context[0] == 0.0
    assert context[5] == pytest.approx(2 / 3)  # rojo ya tiene su parte
    assert context[6] == pytest.approx(1 / 3)  # el socio tiene la que falta
    assert context[7] == 1.0  # el trato completaria el grupo
    assert context[8] == pytest.approx(1200 / 2000)


def test_state_builders_do_not_mutate_the_game():
    game, red, blue = _game()
    game.buy_property(red, 1)
    game.buy_property(red, 3)
    game.build_house(red, game.get_property_at_position(1))
    game.build_house(red, game.get_property_at_position(3))
    before = {
        "money": (red.money, blue.money),
        "positions": (red.position, blue.position),
        "owners": {pos: prop.owner for pos, prop in game.properties.items()},
        "houses": {pos: prop.houses for pos, prop in game.properties.items()},
    }

    build_main_state(game, red)
    build_auction_state(game, red, game.get_property_at_position(6))
    build_trade_state(game, red, blue, game.get_property_at_position(6))

    assert (red.money, blue.money) == before["money"]
    assert (red.position, blue.position) == before["positions"]
    assert {pos: prop.owner for pos, prop in game.properties.items()} == \
        before["owners"]
    assert {pos: prop.houses for pos, prop in game.properties.items()} == \
        before["houses"]
