"""
Sistemas de recompensa y personalidades para entrenamiento de agentes RL.
Define diferentes estrategias de reward shaping para diversificar comportamientos.
"""


class RewardControllers:
    """Controladores que trackean metricas de cada agente durante un episodio"""

    def __init__(self):
        self.reset_all()

    def reset_all(self):
        self.properties_bought = {}
        self.houses_built = {}
        self.rent_collected = {}
        self.rent_paid = {}
        self.times_in_jail = {}
        self.times_bankrupt = {}
        self.money_earned_go = {}
        self.taxes_paid = {}
        self.mortgages_done = {}
        self.unmortgages_done = {}
        self.houses_sold = {}
        self.funds_raised = {}
        self.auctions_entered = {}
        self.auctions_won = {}
        self.auction_spend = {}
        self.auction_overpay = {}
        self.trades_proposed = {}
        self.trades_accepted = {}
        self.trades_rejected = {}
        self.trades_received = {}
        self.monopolies_via_trade = {}
        self.net_worth_start = {}
        self.net_worth_end = {}

    def init_agent(self, name, starting_money=1500):
        if name not in self.properties_bought:
            self.properties_bought[name] = 0
            self.houses_built[name] = 0
            self.rent_collected[name] = 0
            self.rent_paid[name] = 0
            self.times_in_jail[name] = 0
            self.times_bankrupt[name] = 0
            self.money_earned_go[name] = 0
            self.taxes_paid[name] = 0
            self.mortgages_done[name] = 0
            self.unmortgages_done[name] = 0
            self.houses_sold[name] = 0
            self.funds_raised[name] = 0
            self.auctions_entered[name] = 0
            self.auctions_won[name] = 0
            self.auction_spend[name] = 0
            self.auction_overpay[name] = 0
            self.trades_proposed[name] = 0
            self.trades_accepted[name] = 0
            self.trades_rejected[name] = 0
            self.trades_received[name] = 0
            self.monopolies_via_trade[name] = 0
            self.net_worth_start[name] = starting_money
            self.net_worth_end[name] = starting_money

    def record_buy(self, name, price):
        self.properties_bought[name] = self.properties_bought.get(name, 0) + 1

    def record_build(self, name):
        self.houses_built[name] = self.houses_built.get(name, 0) + 1

    def record_rent_collected(self, name, amount):
        self.rent_collected[name] = self.rent_collected.get(name, 0) + amount

    def record_rent_paid(self, name, amount):
        self.rent_paid[name] = self.rent_paid.get(name, 0) + amount

    def record_jail(self, name):
        self.times_in_jail[name] = self.times_in_jail.get(name, 0) + 1

    def record_bankrupt(self, name):
        self.times_bankrupt[name] = self.times_bankrupt.get(name, 0) + 1

    def record_go_pass(self, name):
        self.money_earned_go[name] = self.money_earned_go.get(name, 0) + 1

    def record_tax(self, name, amount):
        self.taxes_paid[name] = self.taxes_paid.get(name, 0) + amount

    def record_mortgage(self, name):
        self.mortgages_done[name] = self.mortgages_done.get(name, 0) + 1

    def record_unmortgage(self, name):
        self.unmortgages_done[name] = self.unmortgages_done.get(name, 0) + 1

    def record_sell_house(self, name):
        self.houses_sold[name] = self.houses_sold.get(name, 0) + 1

    def record_funds_raised(self, name, amount):
        self.funds_raised[name] = self.funds_raised.get(name, 0) + int(amount)

    def record_auction(self, name, won, bid, price):
        self.auctions_entered[name] = self.auctions_entered.get(name, 0) + 1
        if won:
            self.auctions_won[name] = self.auctions_won.get(name, 0) + 1
            self.auction_spend[name] = (
                self.auction_spend.get(name, 0) + int(bid))
            self.auction_overpay[name] = (
                self.auction_overpay.get(name, 0)
                + max(0, int(bid) - int(price)))

    def record_trade(self, proposer, partner, accepted):
        """Registra un trato desde el punto de vista del proponente.

        ``trades_accepted`` cuenta solo los tratos que el agente propuso y
        fueron aceptados; ``trades_received`` cuenta los que aceptó como
        socio. Así la tasa aceptada/propuesta nunca supera el 100 %.
        """
        self.trades_proposed[proposer] = (
            self.trades_proposed.get(proposer, 0) + 1)
        if accepted:
            self.trades_accepted[proposer] = (
                self.trades_accepted.get(proposer, 0) + 1)
            self.trades_received[partner] = (
                self.trades_received.get(partner, 0) + 1)
        else:
            self.trades_rejected[proposer] = (
                self.trades_rejected.get(proposer, 0) + 1)

    def record_trade_monopoly(self, name):
        self.monopolies_via_trade[name] = (
            self.monopolies_via_trade.get(name, 0) + 1)

    def set_net_worth_end(self, name, worth):
        self.net_worth_end[name] = worth


PERSONALITIES = {}

# --- Balanceado (default) ---
PERSONALITIES["Balanceado"] = {
    "description": "Recompensa el cambio de net worth de cada turno (por defecto)",
    "reward_fn": None  # usa el codigo existente
}

# --- Agresivo ---
PERSONALITIES["Agresivo"] = {
    "description": "Premia comprar propiedades, construir casas y cobrar renta; penaliza tener efectivo ocioso",
    "reward_fn": "aggressive"
}

# --- Conservador ---
PERSONALITIES["Conservador"] = {
    "description": "Premia mantener un colchon de efectivo y evitar hipotecas; compra sin descapitalizarse",
    "reward_fn": "conservative"
}

# --- Constructor ---
PERSONALITIES["Constructor"] = {
    "description": "Premia construir casas/hoteles y completar grupos de color; ignora el efectivo",
    "reward_fn": "builder"
}

# --- Oportunista ---
PERSONALITIES["Oportunista"] = {
    "description": "Premia pasar por salida, evitar carcel y aprovechar cartas de suerte/comunidad",
    "reward_fn": "opportunist"
}

# --- Monopolista ---
PERSONALITIES["Monopolista"] = {
    "description": "Premia avanzar hacia grupos de color completos y logra un gran bonus con cada monopolio",
    "reward_fn": "monopolist"
}

# --- Especulador ---
PERSONALITIES["Especulador"] = {
    "description": "Premia comprar barato, recuperar hipotecas y mantener propiedades activas",
    "reward_fn": "speculator"
}

# --- Negociador ---
PERSONALITIES["Negociador"] = {
    "description": "Premia subastas eficientes, tratos para completar colores y mantener un colchon de efectivo",
    "reward_fn": "negotiator"
}


def _skill_bonus(controllers, name):
    """Bonificacion comun por negociar bien (subastas, tratos y monopolios).

    Es pequena frente al patrimonio para no dominar la senal, pero suficiente
    para que la politica distinga una subasta eficiente de una que gasta de
    mas o un trato que completa un color.
    """
    auctions = controllers.auctions_won.get(name, 0)
    overpay = controllers.auction_overpay.get(name, 0)
    trades = controllers.trades_accepted.get(name, 0)
    trade_monopolies = controllers.monopolies_via_trade.get(name, 0)
    return (auctions * 80) - overpay + (trades * 100) \
        + (trade_monopolies * 500)


def _cash_buffer(game, player, target=300):
    """Premia mantener efectivo cerca del colchon y castiga quedarse seco."""
    return min(player.money, target) * 0.1 \
        - max(0, target - player.money) * 0.5


def _color_group_stats(game, player):
    """Devuelve ``color -> (propiedades del grupo, propiedades propias)``."""
    stats = {}
    for prop in game.properties.values():
        group = prop.color_group
        if group in (None, "none", "railroad", "utility"):
            continue
        total, owned = stats.get(group, (0, 0))
        stats[group] = (total + 1, owned + (1 if prop.owner is player else 0))
    return stats


def _portfolio_bonus(game, player):
    """Incentivo comun para adquirir y conservar propiedades.

    Comprar al precio es neutro en patrimonio. Sin esta senal, las
    personalidades que priorizan efectivo o que castigan grupos incompletos
    aprenden a no comprar nada, y sin propiedades no pueden comerciar ni
    construir. El bonus escala con el valor de la cartera y con el avance
    hacia cada grupo de color.
    """
    asset_value = sum(prop.price for prop in player.properties)
    owned = len(player.properties)
    progress = 0.0
    monopolies = 0
    for total, count in _color_group_stats(game, player).values():
        if total and count:
            progress += count / total
            if count == total:
                monopolies += 1
    return (int(asset_value * 0.05) + owned * 20
            + int(progress * 40) + monopolies * 150)


def _development_bonus(game, player):
    """Incentivo comun para que toda personalidad aprenda a construir.

    Cada personalidad conserva sus propios bonuses y penalizaciones, pero
    ninguna se queda sin una senal positiva para edificar cuando completa un
    color. Sin esto, varias personalidades nunca elegirian construir.
    """
    houses = sum(prop.houses for prop in player.properties)
    hotels = sum(1 for prop in player.properties if prop.houses == 5)
    developed = {
        prop.color_group for prop in player.properties
        if prop.houses > 0
        and prop.color_group not in (None, "none", "railroad", "utility")
        and game.owns_color_group(player, prop.color_group)
    }
    # El bono debe cubrir la casa mas cara ($200) para que ninguna
    # personalidad aprenda a construir solo en grupos baratos.
    return houses * 250 + hotels * 400 + len(developed) * 200


def calculate_reward(game, player, controllers, personality="Balanceado"):
    """Calcula la recompensa segun la personalidad seleccionada."""
    if personality == "Negociador":
        reward = _negotiator_reward(game, player, controllers)
    elif personality == "Agresivo":
        reward = _aggressive_reward(game, player, controllers)
    elif personality == "Conservador":
        reward = _conservative_reward(game, player, controllers)
    elif personality == "Constructor":
        reward = _builder_reward(game, player, controllers)
    elif personality == "Oportunista":
        reward = _opportunist_reward(game, player, controllers)
    elif personality == "Monopolista":
        reward = _monopolist_reward(game, player, controllers)
    elif personality == "Especulador":
        reward = _speculator_reward(game, player, controllers)
    else:
        reward = (game.get_net_worth(player)
                  + _skill_bonus(controllers, player.name))

    return (reward + _portfolio_bonus(game, player)
            + _development_bonus(game, player))


def _aggressive_reward(game, player, controllers):
    name = player.name
    net_worth = game.get_net_worth(player)
    bought = controllers.properties_bought.get(name, 0)
    houses = controllers.houses_built.get(name, 0)
    rent_in = controllers.rent_collected.get(name, 0)

    bonus = (bought * 50) + (houses * 100) + (rent_in * 0.5)
    penalty = -player.money * 0.05
    return (net_worth + bonus + penalty
            + _skill_bonus(controllers, name))


def _conservative_reward(game, player, controllers):
    name = player.name
    net_worth = game.get_net_worth(player)
    mortgages = controllers.mortgages_done.get(name, 0)
    rent_paid = controllers.rent_paid.get(name, 0)
    rent_in = controllers.rent_collected.get(name, 0)
    houses_sold = controllers.houses_sold.get(name, 0)

    # Prefiere liquidez y evita deudas, pero sin castigar tener propiedades:
    # el castigo por cartera hacia que el agente no comprara nada.
    cash_bonus = min(player.money, 1000) * 0.05
    mortgage_penalty = -mortgages * 80
    rent_penalty = -rent_paid * 0.3
    # Mantener las casas produce rentas; venderlas para pagar alquileres
    # dejaba a Rosa sin desarrollo. Un castigo pequeno evita ese ciclo.
    sale_penalty = -houses_sold * 75
    rent_bonus = rent_in * 0.15
    return (net_worth + cash_bonus + mortgage_penalty + rent_penalty
            + sale_penalty + rent_bonus
            + _skill_bonus(controllers, name))


def _builder_reward(game, player, controllers):
    name = player.name
    houses = controllers.houses_built.get(name, 0)
    total_houses = sum(p.houses for p in player.properties)

    monopolies = 0
    for prop in player.properties:
        if prop.color_group != "none" and game.owns_color_group(player, prop.color_group):
            monopolies += 1

    hotel_bonus = sum(1 for p in player.properties if p.houses == 5) * 500
    return ((total_houses * 150) + (houses * 200) + (monopolies * 300)
            + hotel_bonus + _cash_buffer(game, player)
            + _skill_bonus(controllers, name))


def _opportunist_reward(game, player, controllers):
    name = player.name
    net_worth = game.get_net_worth(player)
    go_passes = controllers.money_earned_go.get(name, 0)
    jail = controllers.times_in_jail.get(name, 0)

    go_bonus = go_passes * 300
    jail_penalty = -jail * 200
    return (net_worth + go_bonus + jail_penalty
            + _skill_bonus(controllers, name))


def _monopolist_reward(game, player, controllers):
    net_worth = game.get_net_worth(player)
    progress = 0.0
    monopolies = 0
    for total, owned in _color_group_stats(game, player).values():
        if not total or not owned:
            continue
        progress += owned / total
        if owned == total:
            monopolies += 1

    # Sin castigo por grupos incompletos: en una mesa de 8 jugadores ese
    # castigo ensenaba a no comprar. En su lugar premia el avance de grupo.
    monopoly_bonus = monopolies * 500
    progress_bonus = int(progress * 80)
    return (net_worth + monopoly_bonus + progress_bonus
            + _skill_bonus(controllers, player.name))


def _speculator_reward(game, player, controllers):
    name = player.name
    net_worth = game.get_net_worth(player)
    unmortgages = controllers.unmortgages_done.get(name, 0)
    active_props = sum(1 for prop in player.properties
                       if not prop.mortgaged)

    # Hipotecar era una recompensa gratis y el agente hipotecaba todo:
    # perdia rentas y quebraba. Ahora premia recuperar hipotecas y mantener
    # la cartera produciendo, no endeudarse por si solo.
    flip_bonus = unmortgages * 75 + active_props * 10
    return (net_worth + flip_bonus
            + _skill_bonus(controllers, player.name))


def _negotiator_reward(game, player, controllers):
    """Personalidad enfocada en subastas, tratos, liquidez y desarrollo."""
    name = player.name
    net_worth = game.get_net_worth(player)

    monopolies = set()
    for prop in player.properties:
        if prop.color_group not in (None, "none", "railroad", "utility"):
            if game.owns_color_group(player, prop.color_group):
                monopolies.add(prop.color_group)

    houses = sum(prop.houses for prop in player.properties)
    hotels = sum(1 for prop in player.properties if prop.houses == 5)
    developed = {
        prop.color_group for prop in player.properties
        if prop.houses > 0
        and prop.color_group not in (None, "none", "railroad", "utility")
        and game.owns_color_group(player, prop.color_group)
    }

    return (net_worth
            + len(monopolies) * 350
            + houses * 300
            + hotels * 500
            + len(developed) * 250
            + _cash_buffer(game, player, target=600)
            + _skill_bonus(controllers, name))
