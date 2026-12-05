"""Reglas de intercambio de propiedades y dinero entre jugadores.

La validación y la aplicación del intercambio viven aquí, separadas de la
interfaz, para poder probarlas sin abrir diálogos de Tkinter. La operación es
atómica: si alguna parte del trato no es válida no se modifica el estado.
"""


class TradeError(ValueError):
    """El intercambio solicitado no cumple las reglas del juego."""


def _validate_player(game, player):
    if player not in game.players:
        raise TradeError("El jugador no pertenece a la partida")
    if player.bankrupt:
        raise TradeError(
            f"{player.name} está en bancarrota y no puede intercambiar")


def _validate_money(player, amount, label):
    try:
        amount = int(amount)
    except (TypeError, ValueError) as exc:
        raise TradeError(f"{label} debe ser un número entero") from exc
    if amount < 0:
        raise TradeError(f"{label} no puede ser negativo")
    if amount > player.money:
        raise TradeError(f"{player.name} no tiene suficiente dinero")
    return amount


def _validate_properties(game, player, properties, label):
    seen = []
    for prop in properties:
        if prop is None:
            raise TradeError(f"{label} contiene una propiedad inválida")
        if prop.owner is not player:
            raise TradeError(f"{player.name} no posee {prop.name}")
        if any(prop is other for other in seen):
            raise TradeError(f"{prop.name} está repetida en el intercambio")
        if getattr(prop, "houses", 0) > 0:
            raise TradeError(
                f"Vende las casas de {prop.name} antes de intercambiarla")
        seen.append(prop)

    # Regla oficial: antes de intercambiar una propiedad de un grupo con
    # edificios hay que vender todas las casas/hoteles de ese grupo.
    groups = {
        prop.color_group for prop in properties
        if prop.color_group not in ("none", "railroad", "utility")
    }
    for group in groups:
        group_props = [
            prop for prop in player.properties
            if prop.color_group == group
        ]
        if game.owns_color_group(player, group) and any(
                prop.houses > 0 for prop in group_props):
            raise TradeError(
                "Vende las casas del grupo antes de intercambiar sus "
                "propiedades")
    return seen


def validate_trade(game, player1, player2, properties_from_p1,
                   properties_from_p2, money_from_p1, money_from_p2):
    """Valida un intercambio y devuelve los valores normalizados.

    Lanza ``TradeError`` con un mensaje apto para mostrar al usuario si el
    trato no es válido.
    """
    if player1 is player2:
        raise TradeError("No puedes intercambiar con el mismo jugador")

    _validate_player(game, player1)
    _validate_player(game, player2)

    props1 = list(properties_from_p1 or [])
    props2 = list(properties_from_p2 or [])
    money1 = _validate_money(player1, money_from_p1, "El dinero ofrecido")
    money2 = _validate_money(player2, money_from_p2, "El dinero ofrecido")

    props1 = _validate_properties(game, player1, props1, "La oferta")
    props2 = _validate_properties(game, player2, props2, "La oferta")

    if not props1 and not props2 and money1 == 0 and money2 == 0:
        raise TradeError(
            "Selecciona propiedades o dinero para intercambiar")

    return props1, props2, money1, money2


def execute_trade(game, player1, player2, properties_from_p1,
                  properties_from_p2, money_from_p1, money_from_p2):
    """Valida y aplica un intercambio entre dos jugadores."""
    props1, props2, money1, money2 = validate_trade(
        game, player1, player2, properties_from_p1, properties_from_p2,
        money_from_p1, money_from_p2)

    for prop in props1:
        player1.properties.remove(prop)
        player2.properties.append(prop)
        prop.owner = player2

    for prop in props2:
        player2.properties.remove(prop)
        player1.properties.append(prop)
        prop.owner = player1

    player1.money -= money1
    player1.money += money2
    player2.money -= money2
    player2.money += money1
