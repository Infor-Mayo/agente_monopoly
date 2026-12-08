"""Codificacion del estado rico de Monopoly para la red PPO.

El vector tiene 80 features y un orden estable:

    Bloque    Tamano  Contenido
    Jugador     20    efectivo, patrimonio, posicion, carcel y cartera
    Tablero     12    rivales, propiedades libres, distancias y quiebras
    Grupos      32    8 grupos x (mio, rival, casas propias, casas rivales)
    Contexto    16    detalle de la decision (accion, subasta o trato)

Las rutas de decision (accion principal, subasta y trato) comparten los
primeros 64 valores; solo cambia el bloque de contexto. El primer valor del
contexto identifica la ruta: ``+1`` accion principal, ``-1`` subasta y ``0``
trato. Asi la misma red y el mismo checkpoint sirven para todas las
decisiones.

La fase 1 añade una cuarta ruta, ``+2``, que no forma parte del vector de 80
features: describe una propiedad candidata para las acciones con objetivo
(construir, hipotecar, deshipotecar y vender casa). La cabeza de objetivos
puntua cada candidata con la representacion LSTM y su contexto de 16 valores.
"""

import numpy as np

COLOR_GROUPS = (
    "brown",
    "lightblue",
    "pink",
    "orange",
    "red",
    "yellow",
    "green",
    "darkblue",
)

RAILROAD_POSITIONS = (5, 15, 25, 35)
UTILITY_POSITIONS = (12, 28)
MAX_PLAYERS = 8

CORE_SIZE = 20
BOARD_SIZE = 12
GROUP_FEATURES = 4
BASE_SIZE = CORE_SIZE + BOARD_SIZE + len(COLOR_GROUPS) * GROUP_FEATURES
CONTEXT_SIZE = 16
STATE_SIZE = BASE_SIZE + CONTEXT_SIZE

# Rutas de decision en el primer valor del contexto.
ROUTE_MAIN = 1.0
ROUTE_AUCTION = -1.0
ROUTE_TRADE = 0.0
ROUTE_TARGET = 2.0


def cash_reserve(player):
    """Colchon de efectivo que el agente intenta conservar.

    Replica la regla de ``game.negotiation.cash_reserve`` para que el
    codificador no dependa del paquete ``game`` (evita un ciclo de imports).
    """
    money = int(getattr(player, "money", 0))
    if money <= 0:
        return 0
    return min(money, max(120, int(money * 0.20)))


def _active_players(game):
    return [player for player in getattr(game, "players", [])
            if not getattr(player, "bankrupt", False)]


def _is_type(prop, type_name):
    prop_type = getattr(prop, "property_type", None)
    return getattr(prop_type, "value", prop_type) == type_name


def _group_properties(game, color_group):
    return [prop for prop in getattr(game, "properties", {}).values()
            if getattr(prop, "color_group", None) == color_group]


def _group_stats(game, player, color_group):
    group = _group_properties(game, color_group)
    total = len(group)
    mine = sum(1 for prop in group
               if getattr(prop, "owner", None) is player)
    rival = sum(1 for prop in group
                if getattr(prop, "owner", None) is not None
                and getattr(prop, "owner", None) is not player)
    return total, mine, rival


def _net_worth(game, player):
    getter = getattr(game, "get_net_worth", None)
    if getter is not None:
        return int(getter(player))
    total = int(getattr(player, "money", 0))
    for prop in getattr(player, "properties", []):
        total += int(getattr(prop, "price", 0))
    return total


def _count_monopolies(game, player):
    groups = set()
    for prop in getattr(player, "properties", []):
        group = getattr(prop, "color_group", None)
        if group in (None, "none", "railroad", "utility"):
            continue
        total, mine, _rival = _group_stats(game, player, group)
        if total and mine == total:
            groups.add(group)
    return len(groups)


def _developed_monopolies(game, player):
    count = 0
    for group in COLOR_GROUPS:
        total, mine, _rival = _group_stats(game, player, group)
        if not total or mine != total:
            continue
        if any(getattr(prop, "houses", 0) > 0
               for prop in _group_properties(game, group)):
            count += 1
    return count


def _rent_at(prop):
    rent = getattr(prop, "rent", None) or [0]
    houses = int(getattr(prop, "houses", 0))
    return int(rent[min(max(0, houses), len(rent) - 1)])


def _rent_value(game, prop):
    """Alquiler real cuando el motor puede calcularlo (monopolios, etc.)."""
    calculator = getattr(game, "calculate_rent", None)
    if calculator is not None:
        try:
            return int(calculator(prop))
        except (TypeError, ValueError):
            pass
    return _rent_at(prop)


def _type_code(prop):
    """Codigo compacto del tipo de propiedad para el contexto."""
    if _is_type(prop, "street"):
        return 1.0
    if _is_type(prop, "railroad"):
        return 0.5
    if _is_type(prop, "utility"):
        return 0.0
    return -0.5


def _mortgage_capacity(game, player):
    total = 0
    mortgage_value = getattr(game, "mortgage_value", None)
    for prop in getattr(player, "properties", []):
        if getattr(prop, "mortgaged", False):
            continue
        if mortgage_value is not None:
            total += int(mortgage_value(prop))
        else:
            total += int(getattr(prop, "price", 0)) // 2
    return total


def build_base_state(game, player):
    """Features 0-63: jugador, tablero y los ocho grupos de color."""
    properties = list(getattr(player, "properties", []))
    active = _active_players(game)
    others = [other for other in active if other is not player]

    money = int(getattr(player, "money", 0))
    net_worth = _net_worth(game, player)
    net_worths = {id(other): _net_worth(game, other) for other in active}
    rank = 1 + sum(1 for other in active
                   if net_worths[id(other)] > net_worth)

    props_value = sum(int(getattr(prop, "price", 0))
                      for prop in properties)
    houses = sum(int(getattr(prop, "houses", 0)) for prop in properties)
    hotels = sum(1 for prop in properties
                 if int(getattr(prop, "houses", 0)) >= 5)
    mortgaged = sum(1 for prop in properties
                    if getattr(prop, "mortgaged", False))
    railroads = sum(1 for prop in properties
                    if _is_type(prop, "railroad"))
    utilities = sum(1 for prop in properties
                    if _is_type(prop, "utility"))
    monopolies = _count_monopolies(game, player)
    developed = _developed_monopolies(game, player)
    rent_potential = sum(_rent_value(game, prop) for prop in properties)
    reserve = cash_reserve(player)
    liquid = max(0, money - reserve)
    mortgage_capacity = _mortgage_capacity(game, player)
    position = int(getattr(player, "position", 0))

    other_props = sum(len(getattr(other, "properties", []))
                      for other in others)
    other_money = [int(getattr(other, "money", 0))
                   for other in others]
    other_net_worths = [net_worths[id(other)] for other in others]
    max_other_net_worth = (max(other_net_worths)
                           if other_net_worths else net_worth)
    net_gap = (net_worth - max_other_net_worth) / 20000.0
    net_gap = max(-1.0, min(1.0, net_gap))
    max_other_monopolies = max(
        (_count_monopolies(game, other) for other in others), default=0)
    max_other_houses = max(
        (sum(int(getattr(prop, "houses", 0))
             for prop in getattr(other, "properties", []))
         for other in others), default=0)
    bankrupt_players = sum(1 for other in getattr(game, "players", [])
                           if getattr(other, "bankrupt", False))
    unowned = sum(1 for prop in getattr(game, "properties", {}).values()
                  if getattr(prop, "owner", None) is None)
    dist_railroad = min((pos - position) % 40
                        for pos in RAILROAD_POSITIONS)
    dist_utility = min((pos - position) % 40
                       for pos in UTILITY_POSITIONS)

    state = np.zeros(BASE_SIZE, dtype=np.float32)

    # 0-19: jugador.
    state[0] = money / 2000.0
    state[1] = net_worth / 20000.0
    state[2] = position / 40.0
    state[3] = 1.0 if getattr(player, "in_jail", False) else 0.0
    state[4] = int(getattr(player, "jail_turns", 0)) / 3.0
    state[5] = int(getattr(player, "get_out_of_jail_cards", 0)) / 2.0
    state[6] = len(properties) / 28.0
    state[7] = props_value / 20000.0
    state[8] = houses / 110.0
    state[9] = hotels / 22.0
    state[10] = mortgaged / 28.0
    state[11] = railroads / 4.0
    state[12] = utilities / 2.0
    state[13] = monopolies / 8.0
    state[14] = developed / 8.0
    state[15] = liquid / 2000.0
    state[16] = mortgage_capacity / 10000.0
    state[17] = rent_potential / 20000.0
    state[18] = 1.0 if getattr(player, "bankrupt", False) else 0.0
    state[19] = rank / MAX_PLAYERS

    # 20-31: tablero y rivales.
    state[20] = len(active) / MAX_PLAYERS
    state[21] = unowned / 28.0
    state[22] = other_props / 28.0
    state[23] = ((sum(other_money) / len(other_money)) / 2000.0
                 if other_money else 0.0)
    state[24] = (max(other_money) / 2000.0) if other_money else 0.0
    state[25] = max_other_net_worth / 20000.0
    state[26] = net_gap
    state[27] = max_other_monopolies / 8.0
    state[28] = max_other_houses / 110.0
    state[29] = bankrupt_players / MAX_PLAYERS
    state[30] = dist_railroad / 40.0
    state[31] = dist_utility / 40.0

    # 32-63: ocho grupos de color, cuatro features por grupo. El monopolio
    # se deduce de ``mio == total``; la cuarta feature mide la presion rival
    # con casas en ese color.
    for index, group in enumerate(COLOR_GROUPS):
        total, mine, rival = _group_stats(game, player, group)
        group_props = _group_properties(game, group)
        own_houses = sum(
            int(getattr(prop, "houses", 0)) for prop in group_props
            if getattr(prop, "owner", None) is player)
        rival_houses = sum(
            int(getattr(prop, "houses", 0)) for prop in group_props
            if getattr(prop, "owner", None) is not None
            and getattr(prop, "owner", None) is not player)
        start = CORE_SIZE + BOARD_SIZE + index * GROUP_FEATURES
        if total:
            state[start] = mine / total
            state[start + 1] = rival / total
        state[start + 2] = own_houses / 15.0
        state[start + 3] = rival_houses / 15.0

    return state


def _landing_property(game, player):
    position = int(getattr(player, "position", 0))
    return getattr(game, "properties", {}).get(position)


def build_main_context(game, player):
    """Features 64-79 para la accion principal: la casilla actual."""
    state = np.zeros(CONTEXT_SIZE, dtype=np.float32)
    state[0] = ROUTE_MAIN
    landing = _landing_property(game, player)
    if landing is None:
        return state

    owner = getattr(landing, "owner", None)
    is_street = _is_type(landing, "street")
    total, mine, rival = _group_stats(
        game, player, getattr(landing, "color_group", None))
    completes = 0.0
    if owner is None and is_street and total > 1 and mine == total - 1:
        completes = 1.0

    can_build = 0.0
    checker = getattr(game, "can_build_house", None)
    if checker is not None:
        try:
            can_build = 1.0 if checker(player, landing) else 0.0
        except (TypeError, ValueError):
            can_build = 0.0

    state[1] = int(getattr(landing, "price", 0)) / 1000.0
    state[2] = 1.0 if is_street else 0.0
    state[3] = 1.0 if _is_type(landing, "railroad") else 0.0
    state[4] = 1.0 if _is_type(landing, "utility") else 0.0
    state[5] = 1.0 if owner is None else 0.0
    state[6] = 1.0 if owner is player else 0.0
    state[7] = 1.0 if owner is not None and owner is not player else 0.0
    state[8] = completes
    state[9] = total / 10.0
    state[10] = (mine / total) if total else 0.0
    state[11] = (rival / total) if total else 0.0
    state[12] = int(getattr(landing, "houses", 0)) / 5.0
    state[13] = 1.0 if getattr(landing, "mortgaged", False) else 0.0
    state[14] = _rent_value(game, landing) / 1000.0
    state[15] = can_build
    return state


def build_auction_context(game, player, property_obj, turn_count=0):
    """Features 64-79 propias de una subasta."""
    state = np.zeros(CONTEXT_SIZE, dtype=np.float32)
    state[0] = ROUTE_AUCTION
    if property_obj is None:
        return state

    active = _active_players(game)
    others = [other for other in active if other is not player]
    reserve = cash_reserve(player)
    price = max(1, int(getattr(property_obj, "price", 0)))
    money = int(getattr(player, "money", 0))
    max_bid = max(0, min(money - reserve, int(price * 1.5)))
    total, mine, rival = _group_stats(
        game, player, getattr(property_obj, "color_group", None))
    completes = 1.0 if total > 1 and mine == total - 1 else 0.0

    state[1] = price / 1000.0
    state[2] = max_bid / 2000.0
    state[3] = min(2.0, max_bid / price) / 2.0
    state[4] = min(6.0, money / price) / 6.0
    state[5] = reserve / 2000.0
    state[6] = total / 10.0
    state[7] = (mine / total) if total else 0.0
    state[8] = completes
    state[9] = (rival / total) if total else 0.0
    state[10] = ((total - mine - rival) / total) if total else 0.0
    state[11] = (max((int(getattr(other, "money", 0))
                      for other in others), default=0) / 2000.0)
    state[12] = sum(len(getattr(other, "properties", []))
                    for other in others) / 28.0
    state[13] = int(getattr(property_obj, "position", 0)) / 40.0
    state[14] = _type_code(property_obj)
    state[15] = turn_count / 200.0
    return state


def build_trade_context(game, proposer, partner, target=None,
                        turn_count=0):
    """Features 64-79 propias de una oferta de comercio."""
    state = np.zeros(CONTEXT_SIZE, dtype=np.float32)
    state[0] = ROUTE_TRADE
    active = _active_players(game)
    reserve = cash_reserve(proposer)
    max_cash = max(0, int(getattr(proposer, "money", 0)) - reserve)

    if target is not None:
        price = max(1, int(getattr(target, "price", 0)))
        total, mine, _rival = _group_stats(
            game, proposer, getattr(target, "color_group", None))
        partner_owned = sum(
            1 for prop in _group_properties(
                game, getattr(target, "color_group", None))
            if getattr(prop, "owner", None) is partner)
        completes = 1.0 if total > 1 and mine == total - 1 else 0.0
    else:
        price = 0
        total = mine = partner_owned = 0
        completes = 0.0

    state[1] = price / 1000.0
    state[2] = max_cash / 2000.0
    state[3] = min(4.0, max_cash / max(1, price)) / 4.0
    state[4] = total / 10.0
    state[5] = (mine / total) if total else 0.0
    state[6] = (partner_owned / total) if total else 0.0
    state[7] = completes
    state[8] = int(getattr(partner, "money", 0)) / 2000.0
    state[9] = len(getattr(partner, "properties", [])) / 28.0
    state[10] = _count_monopolies(game, partner) / 8.0
    state[11] = _net_worth(game, partner) / 20000.0
    state[12] = len(active) / MAX_PLAYERS
    state[13] = int(getattr(proposer, "position", 0)) / 40.0
    state[14] = int(getattr(partner, "position", 0)) / 40.0
    state[15] = turn_count / 200.0
    return state


def build_target_context(game, player, property_obj):
    """Features 64-79 de una propiedad candidata para una accion con objetivo.

    La ruta ``+2`` distingue este contexto del estado principal. La cabeza de
    objetivos recibe ademas la accion elegida, asi que los mismos valores
    sirven para construir, hipotecar, deshipotecar y vender una casa.
    """
    state = np.zeros(CONTEXT_SIZE, dtype=np.float32)
    state[0] = ROUTE_TARGET
    if property_obj is None:
        return state

    owner = getattr(property_obj, "owner", None)
    total, mine, rival = _group_stats(
        game, player, getattr(property_obj, "color_group", None))
    houses = int(getattr(property_obj, "houses", 0))
    rent_now = _rent_value(game, property_obj)
    rent_next = rent_now
    rent_table = getattr(property_obj, "rent", None)
    if rent_table and _is_type(property_obj, "street"):
        index = min(houses + 1, len(rent_table) - 1)
        rent_next = int(rent_table[index])

    mortgage_getter = getattr(game, "mortgage_value", None)
    if mortgage_getter is not None:
        mortgage_value = int(mortgage_getter(property_obj))
    else:
        mortgage_value = int(getattr(property_obj, "price", 0)) // 2
    unmortgage_getter = getattr(game, "unmortgage_cost", None)
    if unmortgage_getter is not None:
        unmortgage_cost = int(unmortgage_getter(property_obj))
    else:
        unmortgage_cost = mortgage_value + int(mortgage_value * 0.10)

    state[1] = int(getattr(property_obj, "price", 0)) / 1000.0
    state[2] = _type_code(property_obj)
    state[3] = houses / 5.0
    state[4] = 1.0 if getattr(property_obj, "mortgaged", False) else 0.0
    state[5] = 1.0 if owner is player else 0.0
    state[6] = total / 10.0
    state[7] = (mine / total) if total else 0.0
    state[8] = (rival / total) if total else 0.0
    state[9] = 1.0 if total and mine == total else 0.0
    state[10] = rent_now / 1000.0
    state[11] = rent_next / 1000.0
    state[12] = int(getattr(property_obj, "house_cost", 0)) / 1000.0
    state[13] = mortgage_value / 1000.0
    state[14] = unmortgage_cost / 1000.0
    state[15] = int(getattr(property_obj, "position", 0)) / 40.0
    return state


def build_main_state(game, player):
    """Estado completo para comprar, construir, hipotecar o pasar."""
    return np.concatenate((
        build_base_state(game, player),
        build_main_context(game, player),
    )).astype(np.float32)


def build_auction_state(game, player, property_obj, turn_count=0):
    """Estado completo para elegir una puja."""
    return np.concatenate((
        build_base_state(game, player),
        build_auction_context(game, player, property_obj, turn_count),
    )).astype(np.float32)


def build_trade_state(game, proposer, partner, target=None, turn_count=0):
    """Estado completo para elegir una oferta de comercio."""
    return np.concatenate((
        build_base_state(game, proposer),
        build_trade_context(game, proposer, partner, target, turn_count),
    )).astype(np.float32)
