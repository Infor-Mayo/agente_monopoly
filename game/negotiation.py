"""Habilidades avanzadas de entrenamiento: subastas y comercio.

El espacio de acciones del modelo se mantiene en 10 para no romper los
checkpoints existentes. Las decisiones de subasta y de comercio reutilizan la
misma red como un selector entre opciones discretas: la red recibe un estado
contextual de 20 features y elige una de las opciones legales. Asi los agentes
aprenden *cuanto pujar* y *que trato proponer* sin cambiar ``action_size``.
"""

from dataclasses import dataclass
import random

import numpy as np

from .engine import PropertyType
from .trading import TradeError, execute_trade, validate_trade


DEFAULT_SKILLS = {
    "auctions": True,
    "trading": True,
    "fund_management": True,
}

SKILL_LABELS = {
    "auctions": "Subastas",
    "trading": "Comercio",
    "fund_management": "Gestion de fondos",
}


def normalize_skills(skills=None):
    """Completa una configuracion parcial de habilidades con los valores por defecto."""
    normalized = dict(DEFAULT_SKILLS)
    if isinstance(skills, dict):
        for key in normalized:
            if key in skills:
                normalized[key] = bool(skills[key])
    return normalized


def cash_reserve(player):
    """Colchon que el agente intenta no gastar (20 %, minimo $120)."""
    return _reserve_for_money(player.money)


def _reserve_for_money(money):
    if money <= 0:
        return 0
    return min(money, max(120, int(money * 0.20)))


def _active_players(game):
    return [player for player in game.players if not player.bankrupt]


def rotate_trade_proposer(active_players, round_index):
    """Elige al proponente rotando por ronda de comercio.

    No se usa el número de turno: si ``trade_every`` comparte factor con el
    número de jugadores, las rondas caerían siempre en el mismo índice y solo
    un jugador propondría tratos.
    """
    if not active_players:
        return None
    return active_players[int(round_index) % len(active_players)]


def _group_properties(game, color_group):
    return [prop for prop in game.properties.values()
            if prop.color_group == color_group]


def _owned_in_group(game, player, color_group):
    return sum(1 for prop in _group_properties(game, color_group)
               if prop.owner is player)


def _count_monopolies(game, player):
    groups = set()
    for prop in player.properties:
        if prop.color_group in (None, "none", "railroad", "utility"):
            continue
        if game.owns_color_group(player, prop.color_group):
            groups.add(prop.color_group)
    return len(groups)


def _count_monopolies_in(game, player, properties):
    groups = set()
    for prop in properties:
        if prop.color_group in (None, "none", "railroad", "utility"):
            continue
        group_props = _group_properties(game, prop.color_group)
        if all(any(owned is prop2 for owned in properties)
               for prop2 in group_props):
            groups.add(prop.color_group)
    return len(groups)


# ---------------------------------------------------------------------------
# Subastas
# ---------------------------------------------------------------------------

def auction_state(game, player, property_obj, turn_count=0):
    """Estado contextual de 20 features para decidir la puja."""
    active = _active_players(game)
    others = [other for other in active if other is not player]
    reserve = cash_reserve(player)
    max_bid = max(0, min(player.money - reserve,
                         int(property_obj.price * 1.5)))
    group = _group_properties(game, property_obj.color_group)
    owned = sum(1 for prop in group if prop.owner is player)
    total = max(1, len(group))
    completes = 1.0 if total > 1 and owned == total - 1 else 0.0
    unowned = sum(1 for prop in game.properties.values()
                  if prop.owner is None)
    other_max = max((other.money for other in others), default=0)
    other_props = sum(len(other.properties) for other in others)

    return np.array([
        min(player.money, 4000) / 2000.0,
        min(property_obj.price, 1000) / 1000.0,
        max_bid / 2000.0,
        max_bid / max(1, property_obj.price),
        player.money / max(1, property_obj.price),
        reserve / 2000.0,
        len(player.properties) / 28.0,
        min(game.get_net_worth(player), 40000) / 20000.0,
        _count_monopolies(game, player) / 8.0,
        owned / total,
        total / 10.0,
        completes,
        other_max / 2000.0,
        other_props / 28.0,
        unowned / 28.0,
        player.position / 40.0,
        property_obj.position / 40.0,
        turn_count / 200.0,
        1.0 if property_obj.property_type == PropertyType.STREET else 0.0,
        1.0,
    ], dtype=np.float32)


def auction_bid_options(game, player, property_obj):
    """Pujas legales ordenadas, siempre por debajo del colchon de efectivo.

    La opcion 0 es no pujar. El resto son fracciones del precio (hasta 1.3x)
    limitadas por ``efectivo - colchon``. La red elige una de ellas.
    """
    reserve = cash_reserve(player)
    max_bid = max(0, min(player.money - reserve,
                         int(property_obj.price * 1.5)))
    min_bid = max(1, int(property_obj.price * 0.25))
    if max_bid < min_bid:
        return [0]

    fractions = (0.35, 0.5, 0.65, 0.8, 0.9, 1.0, 1.15, 1.3)
    bids = {0, max_bid}
    for fraction in fractions:
        value = int(property_obj.price * fraction)
        if min_bid <= value <= max_bid:
            bids.add(value)

    ordered = sorted(bids)
    if len(ordered) > 10:
        # Conservar los extremos y repartir el resto uniformemente.
        interior = ordered[1:-1]
        step = max(1, len(interior) // 8)
        ordered = sorted(set([0] + interior[::step][:8] + [max_bid]))
    return ordered


def _policy_choose(agent, state, legal_actions):
    """Selecciona una opción y conserva los metadatos de PPO si existen."""
    selector = getattr(agent, "select_action_with_info", None)
    if selector is not None:
        action, log_prob, info = selector(
            state, legal_actions=legal_actions)
        return action, log_prob, info
    action, log_prob = agent.select_action(
        state, legal_actions=legal_actions)
    return action, log_prob, None


def _choose_auction_bid_with_info(agent, game, player, property_obj,
                                  turn_count=0):
    options = auction_bid_options(game, player, property_obj)
    state = auction_state(game, player, property_obj, turn_count)
    if len(options) < 2 or agent is None:
        return 0, None, state, options, None
    index, log_prob, info = _policy_choose(
        agent, state, list(range(len(options))))
    return options[index], log_prob, state, options, info


def choose_auction_bid(agent, game, player, property_obj, turn_count=0):
    """La red elige una puja entre las opciones legales."""
    bid, log_prob, state, options, _info = _choose_auction_bid_with_info(
        agent, game, player, property_obj, turn_count)
    return bid, log_prob, state, options


def resolve_training_auction(game, property_obj, participants, agents,
                             controllers, action_log, turn_count):
    """Resuelve una subasta sellada entre los jugadores activos.

    Cada pujador elige una opcion (o se usa el maximo de su limite si no es
    RL). Gana la puja mas alta; si nadie llega al minimo, la propiedad queda
    libre. No muta el estado hasta tener un ganador valido.
    """
    if property_obj.owner is not None:
        return None

    decisions = []
    for player in participants:
        info = agents.get(player.name) if agents else None
        agent = info.get("agent") if info and info.get("is_rl") else None
        if agent is not None:
            bid, log_prob, state, options, info = \
                _choose_auction_bid_with_info(
                    agent, game, player, property_obj, turn_count)
            used_policy = True
        else:
            options = auction_bid_options(game, player, property_obj)
            state = auction_state(game, player, property_obj, turn_count)
            bid = options[-1] if len(options) > 1 else 0
            log_prob = None
            info = None
            used_policy = False
        decisions.append({
            "player": player,
            "bid": int(bid),
            "options": options,
            "state": state,
            "log_prob": log_prob,
            "info": info,
            "used_policy": used_policy,
        })

    positive = [decision for decision in decisions if decision["bid"] > 0]
    winner = None
    winning_bid = 0
    if positive:
        best = max(decision["bid"] for decision in positive)
        tied = [decision for decision in positive
                if decision["bid"] == best]
        chosen = random.choice(tied) if len(tied) > 1 else tied[0]
        min_bid = max(1, int(property_obj.price * 0.25))
        if chosen["bid"] >= min_bid:
            winner = chosen["player"]
            winning_bid = chosen["bid"]

    applied = False
    if winner is not None:
        applied = game.apply_auction_result(
            property_obj, winner, winning_bid)

    for decision in decisions:
        player = decision["player"]
        won = applied and player is winner
        controllers.record_auction(
            player.name, won, decision["bid"], property_obj.price)
        if player.is_human is False:
            if won:
                action_log.append(
                    f"T{turn_count} {player.name}: GANA SUBASTA de "
                    f"{property_obj.name} por ${winning_bid}")
            elif decision["bid"] > 0:
                action_log.append(
                    f"T{turn_count} {player.name}: puja ${decision['bid']} "
                    f"en subasta de {property_obj.name}")
            else:
                action_log.append(
                    f"T{turn_count} {player.name}: no puja por "
                    f"{property_obj.name}")

    if winner is None:
        action_log.append(
            f"T{turn_count} SUBASTA {property_obj.name}: sin comprador")

    return {
        "winner": winner,
        "bid": winning_bid,
        "applied": applied,
        "decisions": decisions,
    }


# ---------------------------------------------------------------------------
# Comercio
# ---------------------------------------------------------------------------

@dataclass
class TradeOffer:
    label: str
    target: object
    give_props: tuple
    get_props: tuple
    money_give: int = 0
    money_get: int = 0

    def key(self):
        return (
            tuple(sorted(id(prop) for prop in self.give_props)),
            tuple(sorted(id(prop) for prop in self.get_props)),
            int(self.money_give),
            int(self.money_get),
        )


def _property_value(game, prop):
    value = prop.price
    if prop.mortgaged:
        value -= game.mortgage_value(prop)
    return value


def _net_worth_with(game, player, properties, money):
    return int(money) + sum(_property_value(game, prop)
                            for prop in properties)


def _would_complete_group(game, player, property_obj):
    group = _group_properties(game, property_obj.color_group)
    if not group or property_obj.owner is player:
        return False
    owned = sum(1 for prop in group if prop.owner is player)
    return owned == len(group) - 1


def _trade_targets(game, proposer, partner):
    """Propiedades del socio que completarian un color del proponente."""
    targets = []
    seen_groups = set()
    for prop in game.properties.values():
        if prop.owner is not partner or prop.houses > 0:
            continue
        group = prop.color_group
        if group in (None, "none"):
            continue
        if group in seen_groups:
            continue
        owned = _owned_in_group(game, proposer, group)
        if owned <= 0:
            continue
        total = len(_group_properties(game, group))
        if owned >= total:
            continue
        seen_groups.add(group)
        targets.append(prop)

    def sort_key(prop):
        group = _group_properties(game, prop.color_group)
        owned = sum(1 for item in group if item.owner is proposer)
        return (-owned, prop.price, prop.position)

    return sorted(targets, key=sort_key)


def _trade_chips(game, proposer, partner):
    """Propiedades que el proponente puede ofrecer sin romper un monopolio."""
    chips = []
    for prop in proposer.properties:
        if prop.houses > 0:
            continue
        group = prop.color_group
        if group in (None, "none"):
            continue
        if game.owns_color_group(proposer, group):
            continue
        # Evitar grupos con edificios: el motor exige venderlos antes.
        if any(item.houses > 0 for item in _group_properties(game, group)):
            continue
        partner_owned = _owned_in_group(game, partner, group)
        chips.append((1 if partner_owned > 0 else 0,
                      -prop.price, prop.position, prop))
    chips.sort(reverse=True)
    return [item[-1] for item in chips]


def build_trade_options(game, proposer, partner, max_offers=9):
    """Genera hasta 10 opciones: no proponer + ofertas validas.

    Las ofertas combinan dinero y propiedades. Se filtran con las reglas
    reales de ``trading.py`` para que ninguna opcion pueda romper la partida.
    """
    targets = _trade_targets(game, proposer, partner)
    if not targets:
        return []

    max_cash = max(0, proposer.money - cash_reserve(proposer))
    offers = []
    seen = set()

    def add_offer(label, target, give_props, money_give=0, money_get=0):
        offer = TradeOffer(
            label=label, target=target,
            give_props=tuple(give_props), get_props=(target,),
            money_give=int(money_give), money_get=int(money_get))
        if offer.key() in seen:
            return
        if offer.money_give > max_cash or offer.money_give < 0:
            return
        try:
            validate_trade(
                game, proposer, partner,
                list(offer.give_props), list(offer.get_props),
                offer.money_give, offer.money_get)
        except TradeError:
            return
        seen.add(offer.key())
        offers.append(offer)

    chips = _trade_chips(game, proposer, partner)
    for target in targets[:4]:
        for fraction, label in (
                (0.6, "oferta baja"),
                (0.85, "oferta justa"),
                (1.0, "precio de lista"),
                (1.2, "oferta atractiva"),
                (1.4, "oferta fuerte")):
            add_offer(label, target, (),
                      money_give=min(max_cash, int(target.price * fraction)))

        for chip in chips[:3]:
            difference = max(0, target.price - chip.price)
            add_offer("cambio + efectivo", target, (chip,),
                      money_give=min(max_cash, difference))
            add_offer("cambio directo", target, (chip,),
                      money_give=0)

    if not offers:
        return []

    def score(offer):
        target = offer.target
        give_value = sum(_property_value(game, prop)
                         for prop in offer.give_props)
        value = (target.price - give_value
                 - offer.money_give + offer.money_get)
        completes = 1 if _would_complete_group(
            game, proposer, target) else 0
        partner_need = sum(
            1 for prop in offer.give_props
            if _would_complete_group(game, partner, prop))
        return value + completes * 400 + partner_need * 150

    offers.sort(key=score, reverse=True)
    return [TradeOffer("No proponer", None, (), ())] + offers[:max_offers]


def trade_state(game, proposer, partner, target=None, turn_count=0):
    """Estado contextual de 20 features para elegir una oferta."""
    active = _active_players(game)
    reserve = cash_reserve(proposer)
    max_cash = max(0, proposer.money - reserve)
    price = target.price if target is not None else 0
    owned = total = 0
    completes = 0.0
    partner_owned = 0
    if target is not None:
        group = _group_properties(game, target.color_group)
        total = len(group)
        owned = sum(1 for prop in group if prop.owner is proposer)
        partner_owned = sum(1 for prop in group
                            if prop.owner is partner)
        completes = 1.0 if total > 1 and owned == total - 1 else 0.0

    return np.array([
        min(proposer.money, 4000) / 2000.0,
        max_cash / 2000.0,
        len(proposer.properties) / 28.0,
        min(game.get_net_worth(proposer), 40000) / 20000.0,
        _count_monopolies(game, proposer) / 8.0,
        owned / max(1, total),
        max(0, total - owned) / 3.0,
        completes,
        min(partner.money, 4000) / 2000.0,
        len(partner.properties) / 28.0,
        _count_monopolies(game, partner) / 8.0,
        min(price, 1000) / 1000.0,
        partner_owned / max(1, total),
        max_cash / max(1, price),
        len(active) / 6.0,
        1.0,
        proposer.position / 40.0,
        partner.position / 40.0,
        turn_count / 200.0,
        1.0,
    ], dtype=np.float32)


def _partner_personality(agents, partner):
    info = agents.get(partner.name) if agents else None
    return (info or {}).get("personality") or "Balanceado"


def trade_is_acceptable(game, partner, offer, proposer, agents=None):
    """Evalua la oferta desde el punto de vista del socio.

    Acepta si no pierde patrimonio y conserva su colchon; exige una prima si
    la operacion le completa un color al proponente. Las personalidades
    Conservador y Agresivo ajustan el umbral.
    """
    if offer is None or offer.target is None:
        return False

    personality = _partner_personality(agents, partner)
    give = list(offer.give_props)       # el socio los recibe
    receive = list(offer.get_props)     # el socio los entrega
    after_money = (partner.money + offer.money_give - offer.money_get)
    after_props = [prop for prop in partner.properties
                   if all(prop is not given for given in receive)]
    after_props.extend(give)
    before_value = game.get_net_worth(partner)
    after_value = _net_worth_with(game, partner, after_props, after_money)
    before_monopolies = _count_monopolies(game, partner)
    after_monopolies = _count_monopolies_in(game, partner, after_props)
    new_monopoly = after_monopolies > before_monopolies
    lost_monopoly = after_monopolies < before_monopolies

    required_gain = 0
    reserve_ratio = 0.20
    if personality == "Conservador":
        required_gain = max(1, int(offer.target.price * 0.10))
        reserve_ratio = 0.35
    elif personality == "Agresivo":
        required_gain = -max(1, int(offer.target.price * 0.05))
        reserve_ratio = 0.10
    elif personality == "Negociador":
        reserve_ratio = 0.25

    proposer_after = [prop for prop in proposer.properties
                      if all(prop is not received
                             for received in offer.get_props)]
    proposer_after.extend(offer.give_props)
    proposer_before_monopolies = _count_monopolies(game, proposer)
    proposer_after_monopolies = _count_monopolies_in(
        game, proposer, proposer_after)
    if (proposer_after_monopolies > proposer_before_monopolies
            and not new_monopoly):
        required_gain = max(
            required_gain, int(offer.target.price * 0.20))

    if lost_monopoly:
        required_gain = max(required_gain,
                            int(offer.target.price * 0.50))
    if after_money < max(0, int(partner.money * reserve_ratio)) \
            and not new_monopoly:
        return False
    return after_value >= before_value + required_gain


def resolve_training_trade(game, proposer, partner, agents, controllers,
                           action_log, turn_count):
    """Propone y resuelve un trato entre dos jugadores."""
    options = build_trade_options(game, proposer, partner)
    if not options:
        return None

    agent_info = agents.get(proposer.name) if agents else None
    agent = (agent_info.get("agent")
             if agent_info and agent_info.get("is_rl") else None)
    state = trade_state(
        game, proposer, partner,
        next((offer.target for offer in options[1:] if offer.target), None),
        turn_count)
    if agent is not None:
        index, log_prob, decision_info = _policy_choose(
            agent, state, list(range(len(options))))
    else:
        index, log_prob, decision_info = 1, None, None

    offer = options[index]
    if offer.target is None:
        return None

    accepted = trade_is_acceptable(
        game, partner, offer, proposer, agents)
    proposer_before = _count_monopolies(game, proposer)
    partner_before = _count_monopolies(game, partner)
    if accepted:
        try:
            execute_trade(
                game, proposer, partner,
                list(offer.give_props), list(offer.get_props),
                offer.money_give, offer.money_get)
        except TradeError as exc:
            action_log.append(
                f"T{turn_count} TRATO RECHAZADO: {exc}")
            controllers.record_trade(proposer.name, partner.name, False)
            return {
                "proposer": proposer, "partner": partner,
                "offer": offer, "accepted": False,
                "state": state, "log_prob": log_prob,
                "info": decision_info,
            }

        proposer_after = _count_monopolies(game, proposer)
        partner_after = _count_monopolies(game, partner)
        if proposer_after > proposer_before:
            controllers.record_trade_monopoly(proposer.name)
        if partner_after > partner_before:
            controllers.record_trade_monopoly(partner.name)
        controllers.record_trade(proposer.name, partner.name, True)
        action_log.append(
            f"T{turn_count} TRATO: {proposer.name} ofrece "
            f"{offer.label} a {partner.name} por {offer.target.name} "
            "y lo acepta")
    else:
        controllers.record_trade(proposer.name, partner.name, False)
        action_log.append(
            f"T{turn_count} TRATO: {proposer.name} propone "
            f"{offer.label} a {partner.name} por {offer.target.name} "
            "y lo rechaza")

    return {
        "proposer": proposer,
        "partner": partner,
        "offer": offer,
        "accepted": accepted,
        "state": state,
        "log_prob": log_prob,
        "info": decision_info,
    }
