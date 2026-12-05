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
    "description": "Premia acumular efectivo, penaliza deuda e hipotecas; prioriza seguridad",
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
    "description": "Premia tener monopolios completos y castiga propiedades fragmentadas",
    "reward_fn": "monopolist"
}

# --- Especulador ---
PERSONALITIES["Especulador"] = {
    "description": "Premia hipotecar y deshipotecar, rotacion de propiedades, alto riesgo financiero",
    "reward_fn": "speculator"
}


def calculate_reward(game, player, controllers, personality="Balanceado"):
    """Calcula la recompensa segun la personalidad seleccionada"""
    if personality == "Balanceado" or personality not in PERSONALITIES:
        return player.money + sum(p.price for p in player.properties)

    if personality == "Agresivo":
        return _aggressive_reward(game, player, controllers)

    if personality == "Conservador":
        return _conservative_reward(game, player, controllers)

    if personality == "Constructor":
        return _builder_reward(game, player, controllers)

    if personality == "Oportunista":
        return _opportunist_reward(game, player, controllers)

    if personality == "Monopolista":
        return _monopolist_reward(game, player, controllers)

    if personality == "Especulador":
        return _speculator_reward(game, player, controllers)

    return player.money + sum(p.price for p in player.properties)


def _aggressive_reward(game, player, controllers):
    name = player.name
    net_worth = player.money + sum(p.price for p in player.properties)
    bought = controllers.properties_bought.get(name, 0)
    houses = controllers.houses_built.get(name, 0)
    rent_in = controllers.rent_collected.get(name, 0)

    bonus = (bought * 50) + (houses * 100) + (rent_in * 0.5)
    penalty = -player.money * 0.05
    return net_worth + bonus + penalty


def _conservative_reward(game, player, controllers):
    name = player.name
    net_worth = player.money + sum(p.price for p in player.properties)
    prop_val = sum(p.price for p in player.properties)
    mortgages = controllers.mortgages_done.get(name, 0)
    rent_paid = controllers.rent_paid.get(name, 0)

    cash_bonus = player.money * 0.1
    mortgage_penalty = -mortgages * 80
    rent_penalty = -rent_paid * 0.3
    property_penalty = -prop_val * 0.02
    return net_worth + cash_bonus + mortgage_penalty + rent_penalty + property_penalty


def _builder_reward(game, player, controllers):
    name = player.name
    houses = controllers.houses_built.get(name, 0)
    total_houses = sum(p.houses for p in player.properties)

    monopolies = 0
    for prop in player.properties:
        if prop.color_group != "none" and game.owns_color_group(player, prop.color_group):
            monopolies += 1

    hotel_bonus = sum(1 for p in player.properties if p.houses == 5) * 500
    return (total_houses * 150) + (houses * 200) + (monopolies * 300) + hotel_bonus


def _opportunist_reward(game, player, controllers):
    name = player.name
    net_worth = player.money + sum(p.price for p in player.properties)
    go_passes = controllers.money_earned_go.get(name, 0)
    jail = controllers.times_in_jail.get(name, 0)

    go_bonus = go_passes * 300
    jail_penalty = -jail * 200
    return net_worth + go_bonus + jail_penalty


def _monopolist_reward(game, player, controllers):
    net_worth = player.money + sum(p.price for p in player.properties)

    monopolies = 0
    fragmented = 0
    color_seen = set()
    for prop in player.properties:
        if prop.color_group != "none" and prop.color_group not in ("railroad", "utility"):
            if prop.color_group not in color_seen:
                color_seen.add(prop.color_group)
                if game.owns_color_group(player, prop.color_group):
                    monopolies += 1
                else:
                    for p2 in player.properties:
                        if p2.color_group == prop.color_group:
                            fragmented += 1
                            break

    monopoly_bonus = monopolies * 500
    fragmented_penalty = -fragmented * 100
    return net_worth + monopoly_bonus + fragmented_penalty


def _speculator_reward(game, player, controllers):
    name = player.name
    net_worth = player.money + sum(p.price for p in player.properties)
    mortgages = controllers.mortgages_done.get(name, 0)
    unmortgages = controllers.unmortgages_done.get(name, 0)

    flip_bonus = (mortgages + unmortgages) * 75
    return net_worth + flip_bonus
