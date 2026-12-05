"""Pruebas de la subasta sin doble cobro."""

from game.engine import MonopolyGame, Player


def _game_with_players():
    game = MonopolyGame()
    p1 = Player(name="Ana", color="red")
    p2 = Player(name="Beto", color="blue")
    game.players = [p1, p2]
    prop = game.get_property_at_position(1)
    return game, p1, p2, prop


def test_auction_computes_without_mutating_state():
    game, p1, p2, prop = _game_with_players()
    winner, bid = game.auction_property(prop, bidders=[p1, p2])
    assert prop.owner is None
    assert p1.money == 1500 and p2.money == 1500
    if winner is not None:
        assert bid > 0


def test_apply_auction_result_charges_once():
    game, p1, p2, prop = _game_with_players()
    winner, bid = game.auction_property(prop, bidders=[p1, p2])
    assert winner is not None
    before = winner.money
    assert game.apply_auction_result(prop, winner, bid)
    assert prop.owner is winner
    assert winner.money == before - bid
    assert prop in winner.properties
    # Una segunda aplicación no debe cobrar ni duplicar la propiedad.
    assert not game.apply_auction_result(prop, winner, bid)
    assert winner.money == before - bid
    assert winner.properties.count(prop) == 1


def test_apply_auction_rejects_insufficient_money():
    game, p1, _p2, prop = _game_with_players()
    p1.money = 10
    assert not game.apply_auction_result(prop, p1, 100)
    assert prop.owner is None
    assert p1.money == 10


def test_auction_without_bidders_returns_none():
    game, _p1, _p2, prop = _game_with_players()
    winner, bid = game.auction_property(prop, bidders=[])
    assert winner is None
    assert bid == 0


def test_auction_winner_is_only_among_supplied_bidders():
    game, p1, p2, prop = _game_with_players()
    winner, _bid = game.auction_property(prop, bidders=[p1])
    assert winner is p1
    assert p2.properties == []


def test_auction_runs_multiple_rounds_and_raises_the_bid():
    game, p1, p2, prop = _game_with_players()
    winner, bid = game.auction_property(prop, bidders=[p1, p2])
    assert winner in (p1, p2)
    # La primera oferta es el 50% del precio; las rondas deben subirla.
    assert bid > int(prop.price * 0.5)


def test_auction_bid_limit_respects_cash_and_property_value():
    game, p1, _p2, prop = _game_with_players()
    assert (game.auction_bid_limit(prop, p1)
            == int(prop.price * 1.5))
    p1.money = 25
    assert game.auction_bid_limit(prop, p1) == 25
    p1.money = 1500
    prop.owner = p1
    assert game.auction_bid_limit(prop, p1) == 0
