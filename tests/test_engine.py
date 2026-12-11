"""Pruebas del motor: compra, alquileres, cárcel, casas y bancarrota."""

from game.data import BOARD_PROPERTIES
from game.engine import Player, PropertyType


def test_buy_property_deducts_money_and_assigns_owner(two_players):
    game, p1, _p2 = two_players
    prop = game.get_property_at_position(1)
    assert game.can_buy_property(p1, 1)
    assert game.buy_property(p1, 1)
    assert prop.owner is p1
    assert p1.money == 1500 - prop.price
    assert prop in p1.properties


def test_pay_rent_transfers_money(two_players):
    game, p1, p2 = two_players
    prop = game.get_property_at_position(1)
    game.buy_property(p1, 1)
    before = (p1.money, p2.money)
    rent = game.calculate_rent(prop)
    assert game.pay_rent(p2, prop, dice_roll=7)
    assert p2.money == before[1] - rent
    assert p1.money == before[0] + rent


def test_railroad_rent_scales_with_owned_railroads(two_players):
    game, p1, p2 = two_players
    first = game.get_property_at_position(5)
    second = game.get_property_at_position(15)
    for pos in (5, 15):
        game.buy_property(p1, pos)
    assert first.property_type == PropertyType.RAILROAD
    assert game.calculate_rent(first) == first.rent[1]
    assert game.calculate_rent(second) == second.rent[1]
    assert p1.money == 1500 - first.price - second.price


def test_utility_rent_uses_dice(two_players):
    game, p1, p2 = two_players
    prop = game.get_property_at_position(12)
    game.buy_property(p1, 12)
    before = p2.money
    assert game.pay_rent(p2, prop, dice_roll=5)
    assert p2.money == before - 4 * 5


def test_utility_without_dice_does_not_charge_zero(two_players):
    game, p1, p2 = two_players
    prop = game.get_property_at_position(12)
    game.buy_property(p1, 12)
    before = p2.money
    assert game.pay_rent(p2, prop, dice_roll=0)
    assert p2.money < before


def test_jail_doubles_and_fine():
    from game.engine import MonopolyGame
    game = MonopolyGame()
    player = Player(name="Ana", color="red")
    game.send_to_jail(player)
    assert player.in_jail and player.position == 10
    ok, _msg = game.try_leave_jail(player, 2, 2)
    assert ok and not player.in_jail

    game.send_to_jail(player)
    before = player.money
    ok, _msg = game.try_leave_jail(player, 1, 2, pay_fine=True)
    assert ok and not player.in_jail
    assert player.money == before - 50


def test_three_consecutive_doubles_send_to_jail():
    from game.engine import MonopolyGame
    game = MonopolyGame()
    assert game.register_doubles(2, 2) == "double"
    assert game.consecutive_doubles == 1
    assert game.register_doubles(3, 3) == "double"
    assert game.consecutive_doubles == 2
    assert game.register_doubles(4, 4) == "jail"
    assert game.consecutive_doubles == 0


def test_non_double_resets_consecutive_doubles():
    from game.engine import MonopolyGame
    game = MonopolyGame()
    game.register_doubles(2, 2)
    game.register_doubles(5, 5)
    assert game.consecutive_doubles == 2
    assert game.register_doubles(1, 3) == "normal"
    assert game.consecutive_doubles == 0


def test_send_to_jail_resets_double_streak():
    from game.engine import MonopolyGame
    game = MonopolyGame()
    player = Player(name="Ana", color="red")
    game.register_doubles(2, 2)
    game.send_to_jail(player)
    assert game.consecutive_doubles == 0


def test_jail_third_failed_attempt_forces_fine():
    from game.engine import MonopolyGame
    game = MonopolyGame()
    player = Player(name="Ana", color="red")
    game.send_to_jail(player)

    assert game.try_leave_jail(player, 1, 2)[0] is False
    assert player.in_jail and player.jail_turns == 1
    assert game.try_leave_jail(player, 3, 4)[0] is False
    assert player.in_jail and player.jail_turns == 2

    before = player.money
    ok, msg = game.try_leave_jail(player, 5, 6)
    assert ok and "pagaste $50" in msg.lower()
    assert not player.in_jail
    assert player.jail_turns == 0
    assert player.money == before - 50


def test_jail_exit_with_card_consumes_it():
    from game.engine import MonopolyGame
    game = MonopolyGame()
    player = Player(name="Ana", color="red")
    player.get_out_of_jail_cards = 1
    game.send_to_jail(player)

    ok, _msg = game.try_leave_jail(player, 1, 2, use_card=True)
    assert ok and not player.in_jail
    assert player.get_out_of_jail_cards == 0


def test_houses_require_monopoly_and_block_mortgage(two_players):
    game, p1, _p2 = two_players
    for pos in (1, 3):
        game.buy_property(p1, pos)
    prop = game.get_property_at_position(1)
    assert game.can_build_house(p1, prop)
    assert game.build_house(p1, prop)
    assert prop.houses == 1
    assert not game.mortgage_property(p1, prop)
    assert game.sell_house(p1, prop)
    assert prop.houses == 0
    assert game.mortgage_property(p1, prop)
    assert prop.mortgaged


def test_bankrupt_transfers_properties_to_creditor(two_players):
    game, p1, p2 = two_players
    game.buy_property(p1, 1)
    prop = game.get_property_at_position(1)
    game.bankrupt_player(p1, p2)
    assert p1.bankrupt and p1.money == 0
    assert prop.owner is p2
    assert prop in p2.properties
    assert prop not in p1.properties


def test_bankrupt_cleans_state_even_if_already_flagged(two_players):
    game, p1, _p2 = two_players
    game.buy_property(p1, 1)
    prop = game.get_property_at_position(1)
    p1.bankrupt = True
    game.bankrupt_player(p1, None)
    assert prop.owner is None
    assert p1.properties == []


def test_roll_for_first_player_rerolls_only_tied_players():
    from game.engine import roll_for_first_player

    p1 = Player(name="Ana", color="red")
    p2 = Player(name="Beto", color="blue")
    p3 = Player(name="Carla", color="green")
    values = iter([
        4, 4, 1, 1, 3, 5,  # Primera ronda: Ana y Carla empatan a 8.
        2, 3, 5, 5,        # Desempate: solo tiran Ana y Carla.
    ])

    winner, rounds = roll_for_first_player(
        [p1, p2, p3], roll_die=lambda: next(values))

    assert winner is p3
    assert len(rounds) == 2
    assert [player for player, _d1, _d2 in rounds[0]] == [p1, p2, p3]
    assert [player for player, _d1, _d2 in rounds[1]] == [p1, p3]


def test_reset_clears_players_properties_and_cards(two_players):
    game, p1, _p2 = two_players
    game.buy_property(p1, 1)
    game.get_property_at_position(1).houses = 2
    game.reset()
    assert game.players == []
    assert game.current_player_index == 0
    assert game.game_started is False
    assert all(p.owner is None and p.houses == 0 and not p.mortgaged
               for p in game.properties.values())
    assert game.chance_cards and game.community_chest_cards


def test_net_worth_includes_properties_and_mortgages(two_players):
    game, p1, _p2 = two_players
    game.buy_property(p1, 1)
    prop = game.get_property_at_position(1)
    worth_before = game.get_net_worth(p1)
    game.mortgage_property(p1, prop)
    interest = (game.unmortgage_cost(prop)
                - game.mortgage_value(prop))
    assert game.get_net_worth(p1) == worth_before

    game.unmortgage_property(p1, prop)
    assert game.get_net_worth(p1) == worth_before - interest


def test_unmortgage_charges_mortgage_value_plus_ten_percent(two_players):
    game, p1, _p2 = two_players
    game.buy_property(p1, 1)
    prop = game.get_property_at_position(1)
    before = p1.money

    assert game.mortgage_property(p1, prop)
    value = game.mortgage_value(prop)
    assert value == prop.price // 2
    assert p1.money == before + value

    cost = game.unmortgage_cost(prop)
    assert cost == value + int(value * 0.10)
    assert game.unmortgage_property(p1, prop)
    assert not prop.mortgaged
    assert p1.money == before + value - cost


def test_board_positions_are_consistent():
    assert BOARD_PROPERTIES[0]["type"] == "special"
    assert "SALIDA" in BOARD_PROPERTIES[0]["name"].upper()
    assert BOARD_PROPERTIES[10]["type"] == "special"
    assert BOARD_PROPERTIES[30]["type"] == "special"
    assert "CÁRCEL" in BOARD_PROPERTIES[30]["name"].upper()
