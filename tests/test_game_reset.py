"""Prueba de reinicio completo de partida."""

from game.engine import MonopolyGame, Player


def test_second_game_is_clean_after_reset():
    game = MonopolyGame()
    p1 = Player(name="Ana", color="red")
    p2 = Player(name="Beto", color="blue")
    game.players = [p1, p2]
    game.game_started = True
    game.current_player_index = 1
    game.buy_property(p1, 1)
    game.get_property_at_position(1).houses = 3

    game.reset()
    game.players = [Player(name="Nueva", color="green"),
                    Player(name="Partida", color="yellow")]
    game.game_started = True

    assert game.current_player_index == 0
    assert len(game.players) == 2
    assert all(prop.owner is None for prop in game.properties.values())
    assert all(prop.houses == 0 for prop in game.properties.values())
    assert all(not prop.mortgaged for prop in game.properties.values())
    assert len(game.chance_cards) > 0
    assert len(game.community_chest_cards) > 0
