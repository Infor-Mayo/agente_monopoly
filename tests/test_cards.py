"""Pruebas de cartas que mueven jugadores, cobran y declaran bancarrota."""

from game.engine import MonopolyGame, Player


def _game():
    game = MonopolyGame()
    p1 = Player(name="Ana", color="red")
    p2 = Player(name="Beto", color="blue")
    game.players = [p1, p2]
    game.game_started = True
    return game, p1, p2


def test_advance_to_go_collects_salary_once():
    game, player, _other = _game()
    player.position = 36
    player.money = 100

    game.process_card_action(
        player, {"text": "Avanza a la Salida", "action": "move_to",
                 "position": 0})

    assert player.position == 0
    assert player.money == 300


def test_advance_to_nearest_railroad_and_utility():
    game, player, _other = _game()
    player.position = 22
    game.process_card_action(
        player, {"text": "Ferrocarril", "action": "move_to_nearest",
                 "type": "railroad"})
    assert player.position == 25

    player.position = 36
    player.money = 100
    game.process_card_action(
        player, {"text": "Servicios", "action": "move_to_nearest",
                 "type": "utility"})
    assert player.position == 12
    assert player.money == 300


def test_collect_from_all_bankrupts_payer_to_collector():
    game, collector, poor = _game()
    poor.money = 100
    assert game.buy_property(poor, 1)
    poor.money = 10
    collector.money = 100
    prop = game.get_property_at_position(1)

    game.process_card_action(
        collector, {"text": "Cobra", "action": "collect_from_all",
                    "amount": 50})

    assert poor.bankrupt is True
    assert poor.money == 0
    assert poor.properties == []
    assert prop.owner is collector
    assert prop in collector.properties
    assert collector.money == 110


def test_pay_all_players_bankrupts_to_creditor():
    game, poor, rich = _game()
    poor.money = 100
    assert game.buy_property(poor, 1)
    poor.money = 10
    rich.money = 100
    prop = game.get_property_at_position(1)

    game.process_card_action(
        poor, {"text": "Paga", "action": "pay_all_players", "amount": 50})

    assert poor.bankrupt is True
    assert poor.money == 0
    assert poor.properties == []
    assert prop.owner is rich
    assert rich.money == 110
