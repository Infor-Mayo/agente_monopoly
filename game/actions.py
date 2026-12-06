"""
Espacio de acciones compartido por la GUI y el entorno de entrenamiento.

Se mantienen 10 acciones para no romper los checkpoints existentes
(``action_size=10``). Las acciones 6-9 son alias de las canónicas para
conservar el comportamiento de los modelos antiguos.
"""

ACTION_BUY = 0
ACTION_PASS = 1
ACTION_BUILD = 2
ACTION_MORTGAGE = 3
ACTION_UNMORTGAGE = 4
ACTION_SELL_HOUSE = 5

ACTION_BUY_ALT = 6
ACTION_PASS_ALT = 7
ACTION_BUILD_ALT = 8
ACTION_MORTGAGE_ALT = 9

ACTION_NAMES = {
    ACTION_BUY: "comprar",
    ACTION_PASS: "pasar",
    ACTION_BUILD: "construir",
    ACTION_MORTGAGE: "hipotecar",
    ACTION_UNMORTGAGE: "deshipotecar",
    ACTION_SELL_HOUSE: "vender casa",
}

_ACTION_ALIASES = {
    ACTION_BUY_ALT: ACTION_BUY,
    ACTION_PASS_ALT: ACTION_PASS,
    ACTION_BUILD_ALT: ACTION_BUILD,
    ACTION_MORTGAGE_ALT: ACTION_MORTGAGE,
}


def normalize_action(action):
    action = int(action) % 10
    return _ACTION_ALIASES.get(action, action)


def describe_action(action):
    return ACTION_NAMES.get(normalize_action(action), "pasar")


def get_legal_actions(game, player):
    """Devuelve las acciones canónicas legales para el jugador."""
    legal = {ACTION_PASS}

    prop = game.get_property_at_position(player.position)
    if prop is not None and game.can_buy_property(player, player.position):
        legal.add(ACTION_BUY)

    if any(game.can_build_house(player, p) for p in player.properties):
        legal.add(ACTION_BUILD)

    if any(not p.mortgaged and p.houses == 0 for p in player.properties):
        legal.add(ACTION_MORTGAGE)

    if any(p.mortgaged and player.money >= game.unmortgage_cost(p)
           for p in player.properties):
        legal.add(ACTION_UNMORTGAGE)

    if any(game.can_sell_house(player, p) for p in player.properties):
        legal.add(ACTION_SELL_HOUSE)

    return sorted(legal)


def apply_action(game, player, action, min_cash_reserve=0):
    """Aplica una acción con las reglas del motor.

    ``min_cash_reserve`` permite que el entrenamiento exija un colchón de
    efectivo antes de construir; la GUI y el resto de llamadas usan 0.

    Devuelve ``(success, description)``.
    """
    action = normalize_action(action)

    if action == ACTION_BUY:
        prop = game.get_property_at_position(player.position)
        if prop is None or not game.can_buy_property(player, player.position):
            return False, ""
        price = prop.price
        if game.buy_property(player, player.position):
            return True, f"COMPRA {prop.name} (${price})"
        return False, ""

    if action == ACTION_BUILD:
        for prop in player.properties:
            if game.can_build_house(player, prop):
                if player.money - prop.house_cost < max(0, min_cash_reserve):
                    continue
                if game.build_house(player, prop):
                    return True, f"CONSTRUYE en {prop.name} (casas:{prop.houses})"
        return False, ""

    if action == ACTION_MORTGAGE:
        for prop in player.properties:
            if not prop.mortgaged and prop.houses == 0:
                if game.mortgage_property(player, prop):
                    value = game.mortgage_value(prop)
                    return True, f"HIPOTECA {prop.name} (+${value})"
        return False, ""

    if action == ACTION_UNMORTGAGE:
        for prop in player.properties:
            if prop.mortgaged and game.unmortgage_property(player, prop):
                cost = game.unmortgage_cost(prop)
                return True, f"DESHIPOTECA {prop.name} (-${cost})"
        return False, ""

    if action == ACTION_SELL_HOUSE:
        for prop in player.properties:
            if game.can_sell_house(player, prop):
                if game.sell_house(player, prop):
                    return True, f"VENDE casa en {prop.name} (casas:{prop.houses})"
        return False, ""

    return False, ""
