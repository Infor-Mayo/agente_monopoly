"""
Entorno de entrenamiento headless con las reglas reales del motor.

Se usa tanto desde la GUI (``TrainingVisualizer``) como desde los scripts de
consola. No depende de Tkinter ni de CustomTkinter.
"""

import random
import time

from .actions import (
    ACTION_BUILD,
    ACTION_BUY,
    ACTION_MORTGAGE,
    ACTION_NAMES,
    ACTION_PASS,
    ACTION_SELL_HOUSE,
    ACTION_UNMORTGAGE,
    apply_action,
    get_legal_actions,
    normalize_action,
)
from .data import BOARD_PROPERTIES
from .engine import MonopolyGame, Player, PropertyType
from .negotiation import (
    cash_reserve,
    normalize_skills,
    resolve_training_auction,
    resolve_training_trade,
    rotate_trade_proposer,
)
from .rewards import PERSONALITIES, RewardControllers, calculate_reward
from .targeting import (
    build_target_options,
    filter_actions_without_targets,
    select_agent_action,
)

TERMINATION_TOTAL_MINUS_ONE = "total_minus_one"
TERMINATION_FIRST_PLAYER = "first_player"
TERMINATION_MODES = (
    TERMINATION_TOTAL_MINUS_ONE,
    TERMINATION_FIRST_PLAYER,
)
TERMINATION_LABELS = {
    TERMINATION_TOTAL_MINUS_ONE: "Hasta que quede 1 jugador (total - 1)",
    TERMINATION_FIRST_PLAYER: "Hasta que quiebre el primer jugador",
}
PERSONALITY_NAMES = tuple(PERSONALITIES.keys())


def _safe_build_available(game, player, buffer=100):
    """Indica si construir deja al agente con colchon suficiente.

    La exploracion dirigida solo debe forzar construcciones seguras: si
    fuerza una casa que deja al agente sin efectivo, la siguiente renta lo
    lleva a la quiebra y la politica aprende que construir es malo.
    """
    reserve = cash_reserve(player)
    for prop in player.properties:
        if (game.can_build_house(player, prop)
                and player.money - prop.house_cost >= reserve + buffer):
            return True
    return False


def _agent_personality(agents, name, default="Balanceado"):
    """Personalidad configurada para un agente concreto."""
    info = agents.get(name) or {}
    return info.get("personality") or default


def _normalize_termination(termination_mode):
    """Devuelve un modo de finalización válido."""
    if termination_mode in TERMINATION_MODES:
        return termination_mode
    return TERMINATION_TOTAL_MINUS_ONE


def _episode_finished(game, termination_mode=TERMINATION_TOTAL_MINUS_ONE):
    """Indica si el episodio alcanzó la condición de bancarrota elegida."""
    if termination_mode == TERMINATION_FIRST_PLAYER:
        return bool(game.players and game.players[0].bankrupt)
    return len([p for p in game.players if not p.bankrupt]) <= 1


def _notify(callback, game, dice1, dice2, message):
    if callback is not None:
        callback(game, dice1, dice2, message)


def _record_action(controllers, player, action, description,
                   action_counts=None):
    action = normalize_action(action)
    if action_counts is not None:
        counts = action_counts.setdefault(player.name, {})
        label = ACTION_NAMES.get(action, f"accion_{action}")
        counts[label] = counts.get(label, 0) + 1
    if action == ACTION_BUY:
        controllers.record_buy(player.name, 0)
    elif action == ACTION_BUILD:
        controllers.record_build(player.name)
    elif action == ACTION_MORTGAGE:
        controllers.record_mortgage(player.name)
    elif action == ACTION_UNMORTGAGE:
        controllers.record_unmortgage(player.name)
    elif action == ACTION_SELL_HOUSE:
        controllers.record_sell_house(player.name)


def _record_raised_funds(controllers, player, actions, action_log,
                         turn_count):
    """Registra las ventas/hipotecas usadas para reunir efectivo."""
    if not actions:
        return
    for kind, prop in actions:
        if kind == "vender_casa":
            controllers.record_sell_house(player.name)
            action_log.append(
                f"T{turn_count} {player.name}: VENDE CASA en {prop.name} "
                "para reunir efectivo")
        elif kind == "hipotecar":
            controllers.record_mortgage(player.name)
            action_log.append(
                f"T{turn_count} {player.name}: HIPOTECA {prop.name} "
                "para reunir efectivo")


def _handle_jail(game, player, dice1, dice2, controllers, action_log,
                 turn_count, manage_funds=False):
    """Política simple para agentes en la cárcel, sin diálogos."""
    if (manage_funds and player.money < 50 and player.jail_turns >= 2
            and player.get_out_of_jail_cards == 0):
        before = player.money
        actions = game.raise_funds(player, 50)
        _record_raised_funds(controllers, player, actions, action_log,
                             turn_count)
        controllers.record_funds_raised(player.name, player.money - before)

    if player.get_out_of_jail_cards > 0:
        success, message = game.try_leave_jail(
            player, dice1, dice2, use_card=True)
    elif player.money >= 50 and player.jail_turns >= 2:
        success, message = game.try_leave_jail(
            player, dice1, dice2, pay_fine=True)
    else:
        success, message = game.try_leave_jail(player, dice1, dice2)

    if player.bankrupt:
        game.bankrupt_player(player, None)
        controllers.record_bankrupt(player.name)
        action_log.append(f"T{turn_count} {player.name}: BANCARROTA EN CÁRCEL")
        return False
    if success:
        action_log.append(f"T{turn_count} {player.name}: SALE DE CÁRCEL ({message})")
    else:
        action_log.append(f"T{turn_count} {player.name}: CÁRCEL ({message})")
    return success


def _resolve_landing(game, player, dice_roll, controllers, action_log,
                     turn_count, allow_card=True, rent_multiplier=1,
                     manage_funds=False):
    """Resuelve la casilla actual: impuestos, cartas, alquiler o compra."""
    position = player.position
    square = BOARD_PROPERTIES.get(position)
    if square is None:
        return

    square_type = square["type"]

    if square_type == "tax":
        amount = square["amount"]
        if manage_funds and player.money < amount:
            before = player.money
            actions = game.raise_funds(player, amount)
            _record_raised_funds(controllers, player, actions, action_log,
                                 turn_count)
            controllers.record_funds_raised(
                player.name, player.money - before)
        player.money -= amount
        controllers.record_tax(player.name, amount)
        action_log.append(f"T{turn_count} {player.name}: IMPUESTO -${amount}")
        if player.money < 0:
            game.bankrupt_player(player, None)
            controllers.record_bankrupt(player.name)
            action_log.append(f"T{turn_count} {player.name}: BANCARROTA POR IMPUESTO")
        return

    if square_type in ("chance", "community_chest"):
        if not allow_card:
            return
        if square_type == "chance":
            card = game.draw_chance_card(player)
            label = "SUERTE"
        else:
            card = game.draw_community_chest_card(player)
            label = "COMUNIDAD"
        old_position = player.position
        game.process_card_action(player, card)
        action_log.append(
            f"T{turn_count} {player.name}: {label} - {card['text'][:50]}")

        if player.bankrupt:
            game.bankrupt_player(player, None)
            controllers.record_bankrupt(player.name)
            action_log.append(f"T{turn_count} {player.name}: BANCARROTA POR CARTA")
            return

        if player.position != old_position and player.position not in (10, 30):
            multiplier = card.get("multiplier", 1) \
                if card.get("action") == "move_to_nearest" else 1
            _resolve_landing(
                game, player, dice_roll, controllers, action_log, turn_count,
                allow_card=False, rent_multiplier=multiplier,
                manage_funds=manage_funds)
        return

    prop = game.get_property_at_position(position)
    if prop is None or prop.owner is None or prop.owner == player:
        return
    if prop.mortgaged:
        return

    rent = game.calculate_rent(prop) * max(1, rent_multiplier)
    if prop.property_type == PropertyType.UTILITY:
        rent *= max(1, dice_roll)

    if manage_funds and player.money < rent:
        before = player.money
        actions = game.raise_funds(player, rent)
        _record_raised_funds(controllers, player, actions, action_log,
                             turn_count)
        controllers.record_funds_raised(player.name, player.money - before)

    if player.money >= rent:
        game.pay_rent(player, prop, dice_roll,
                      multiplier=rent_multiplier)
        controllers.record_rent_paid(player.name, rent)
        controllers.record_rent_collected(prop.owner.name, rent)
        action_log.append(
            f"T{turn_count} {player.name}: PAGA ALQUILER ${rent} "
            f"a {prop.owner.name}")
    else:
        game.bankrupt_player(player, prop.owner)
        controllers.record_bankrupt(player.name)
        action_log.append(
            f"T{turn_count} {player.name}: BANCARROTA "
            f"(alquiler ${rent} a {prop.owner.name})")


def _count_monopolies(game, player):
    """Cuenta los grupos de color completos que posee el jugador."""
    groups = set()
    for prop in player.properties:
        group = prop.color_group
        if group not in (None, "none", "railroad", "utility"):
            if game.owns_color_group(player, group):
                groups.add(group)
    return len(groups)


def _classify_strategy(game, player, controllers, action_counts):
    """Etiqueta la estrategia observada a partir de las acciones del agente."""
    name = player.name
    buys = controllers.properties_bought.get(name, 0)
    builds = controllers.houses_built.get(name, 0)
    flips = (controllers.mortgages_done.get(name, 0)
             + controllers.unmortgages_done.get(name, 0))
    houses = sum(prop.houses for prop in player.properties)
    monopolies = _count_monopolies(game, player)
    worth = max(1, game.get_net_worth(player))
    cash_ratio = player.money / worth
    property_count = len(player.properties)

    total_actions = max(1, sum(action_counts.values()))
    buy_ratio = action_counts.get("comprar", 0) / total_actions
    build_ratio = action_counts.get("construir", 0) / total_actions
    flip_ratio = (action_counts.get("hipotecar", 0)
                  + action_counts.get("deshipotecar", 0)) / total_actions

    if builds >= 3 or houses >= 3 or build_ratio >= 0.25:
        return "Constructor"
    if monopolies >= 1:
        return "Monopolista"
    if flips >= 3 or flip_ratio >= 0.25:
        return "Especulador"
    if buys >= 4 or buy_ratio >= 0.4 or property_count >= 4:
        return "Agresivo"
    if cash_ratio >= 0.65 and property_count <= 1:
        return "Conservador"
    if controllers.money_earned_go.get(name, 0) >= 3:
        return "Oportunista"
    return "Balanceado"


def _winner(game):
    active = [p for p in game.players if not p.bankrupt]
    if len(active) == 1:
        return active[0]
    if active:
        return max(active, key=game.get_net_worth)
    return None


def run_training_episode(agents, personality="Balanceado", max_turns=None,
                         stop_check=None, pause_check=None,
                         turn_callback=None, seed=None,
                         termination_mode=TERMINATION_TOTAL_MINUS_ONE,
                         skills=None, trade_every=15, exploration=0.0,
                         build_exploration=0.0, update_every=128):
    """Ejecuta un episodio completo y devuelve estadísticas.

    ``agents`` es un dict ``name -> {'agent': MonopolyAgent, 'color': str,
    'is_rl': bool, 'personality': str}``. Cada agente puede usar una
    personalidad distinta; ``personality`` actúa como valor por defecto.
    ``max_turns=None`` (o ``0``) significa sin límite.

    ``termination_mode`` decide cuándo termina el episodio:

    - ``total_minus_one``: cuando todos menos uno han quebrado.
    - ``first_player``: cuando quiebra el primer jugador de la partida.

    ``skills`` activa las habilidades avanzadas: subastas, comercio y
    gestión de fondos. ``trade_every`` indica cada cuántos turnos se intenta
    un intercambio. ``exploration`` prueba acciones legales al azar con esa
    probabilidad para descubrir conductas nuevas (por ejemplo, construir).
    ``build_exploration`` fuerza construir cuando es legal con esa
    probabilidad; al ser una acción poco frecuente, la exploración uniforme
    apenas la muestrea y la política no aprende su valor. ``update_every``
    controla cada cuántas decisiones se actualiza la política; un horizonte
    mayor permite que construir reciba el crédito de los alquileres futuros.
    """
    termination_mode = _normalize_termination(termination_mode)
    skills = normalize_skills(skills)
    trade_every = max(1, int(trade_every or 1))
    exploration = max(0.0, min(1.0, float(exploration or 0.0)))
    build_exploration = max(
        0.0, min(1.0, float(build_exploration or 0.0)))
    update_every = max(1, int(update_every or 1))
    if seed is not None:
        random.seed(seed)

    game = MonopolyGame()
    game.players = []

    for name, info in agents.items():
        player = Player(
            name=name,
            color=info["color"],
            is_human=False,
            is_rl_agent=info.get("is_rl", True),
        )
        game.players.append(player)
        if info.get("is_rl"):
            info["agent"].reset_episode()

    game.game_started = True
    game.current_player_index = 0

    controllers = RewardControllers()
    for name in agents:
        controllers.init_agent(name)

    personalities = {
        player.name: _agent_personality(agents, player.name, personality)
        for player in game.players
    }

    # La recompensa base es el net worth total. Para el bucle RL usamos su
    # incremento respecto al turno anterior: es una señal densa y evita que
    # la normalización por lote amplifique diferencias minúsculas.
    previous_rewards = {
        player.name: calculate_reward(
            game, player, controllers, personalities[player.name])
        for player in game.players
    }

    rewards = []
    losses = []
    action_log = []
    action_counts = {name: {} for name in agents}
    agent_rewards = {name: 0.0 for name in agents}
    turn_count = 0

    def _snapshot_rewards():
        return {
            p.name: calculate_reward(
                game, p, controllers, personalities[p.name])
            for p in game.players
        }

    def _apply_policy_event(decisions, before):
        """Guarda las transiciones de una subasta o de un trato.

        El estado de la partida antes del evento ya está en ``before``; la
        diferencia de recompensa respecto a ese punto es la señal inmediata
        para la decisión contextual.
        """
        after = _snapshot_rewards()
        for decision in decisions:
            if (not decision.get("used_policy")
                    or decision.get("log_prob") is None):
                continue
            player = decision["player"]
            info = agents.get(player.name)
            if not info or not info.get("is_rl"):
                continue
            agent = info["agent"]
            reward = after.get(player.name, 0.0) \
                - before.get(player.name, 0.0)
            rewards.append(reward)
            agent_rewards[player.name] = (
                agent_rewards.get(player.name, 0.0) + reward)
            agent.store_transition(
                decision["state"], decision["log_prob"], reward,
                info=decision.get("info"))
            if len(agent.memory) >= update_every:
                agent.update_policy()
                if agent.loss_history:
                    losses.append(agent.loss_history[-1])
        previous_rewards.update(after)
        return after

    def _run_auction_event(property_obj):
        participants = [
            p for p in game.players if not p.bankrupt and p.money > 0]
        if not participants:
            return
        before = _snapshot_rewards()
        event = resolve_training_auction(
            game, property_obj, participants, agents, controllers,
            action_log, turn_count)
        if event is None:
            return
        _apply_policy_event(event["decisions"], before)

    trade_rounds = 0

    def _run_trade_round():
        nonlocal trade_rounds
        active = [p for p in game.players if not p.bankrupt]
        if len(active) < 2:
            return
        proposer = rotate_trade_proposer(active, trade_rounds)
        trade_rounds += 1
        partners = [p for p in active if p is not proposer]
        random.shuffle(partners)
        for partner in partners:
            before = _snapshot_rewards()
            event = resolve_training_trade(
                game, proposer, partner, agents, controllers,
                action_log, turn_count)
            if event is None:
                continue
            _apply_policy_event([{
                "player": event["proposer"],
                "state": event["state"],
                "log_prob": event["log_prob"],
                "info": event.get("info"),
                "used_policy": event["log_prob"] is not None,
            }], before)
            break

    def should_stop():
        return stop_check is not None and stop_check()

    unlimited = max_turns is None or max_turns <= 0
    while (unlimited or turn_count < max_turns) and not should_stop():
        if _episode_finished(game, termination_mode):
            break

        while pause_check is not None and pause_check() and not should_stop():
            time.sleep(0.05)
        if should_stop():
            break

        player = game.players[game.current_player_index]
        if player.bankrupt:
            game.current_player_index = (
                game.current_player_index + 1) % len(game.players)
            continue

        # Un turno puede tener varias tiradas si se sacan dobles.
        game.reset_turn_doubles()
        while True:
            dice1, dice2 = random.randint(1, 6), random.randint(1, 6)
            rolled = dice1 + dice2
            last_message = ""
            roll_kind = "normal"

            if player.in_jail:
                success = _handle_jail(
                    game, player, dice1, dice2, controllers, action_log,
                    turn_count,
                    manage_funds=skills["fund_management"])
                last_message = action_log[-1] if action_log else ""
                _notify(turn_callback, game, dice1, dice2, last_message)
                if player.bankrupt or not success:
                    break
                # Al salir de la cárcel se camina esta tirada, pero los
                # dobles no conceden otra.
            else:
                roll_kind = game.register_doubles(dice1, dice2)
                if roll_kind == "jail":
                    game.send_to_jail(player)
                    controllers.record_jail(player.name)
                    action_log.append(
                        f"T{turn_count} {player.name}: 3 DOBLES - "
                        "VA A LA CÁRCEL SIN MOVERSE")
                    last_message = action_log[-1]
                    _notify(turn_callback, game, dice1, dice2, last_message)
                    break

            old_position = player.position
            player.position = (player.position + rolled) % 40
            if player.position < old_position:
                player.money += 200
                controllers.record_go_pass(player.name)
                action_log.append(
                    f"T{turn_count} {player.name}: PASA POR SALIDA +$200")

            if player.position == 30:
                game.send_to_jail(player)
                controllers.record_jail(player.name)
                action_log.append(
                    f"T{turn_count} {player.name}: IR A CÁRCEL")
                last_message = action_log[-1]
                _notify(turn_callback, game, dice1, dice2, last_message)
                break

            _resolve_landing(
                game, player, rolled, controllers, action_log, turn_count,
                allow_card=True,
                manage_funds=skills["fund_management"])

            if player.bankrupt:
                last_message = action_log[-1] if action_log else ""
                _notify(turn_callback, game, dice1, dice2, last_message)
                break

            info = agents.get(player.name)
            if player.is_rl_agent and info is not None and info.get("is_rl"):
                agent = info["agent"]
                state = agent.get_state_representation(game, player)
                legal_actions = get_legal_actions(game, player)
                min_reserve = (cash_reserve(player)
                               if skills["fund_management"] else 0)
                target_contexts, target_properties = build_target_options(
                    game, player, legal_actions,
                    min_cash_reserve=min_reserve)
                legal_actions = filter_actions_without_targets(
                    legal_actions, target_properties)
                forced_action = None
                if (build_exploration > 0
                        and ACTION_BUILD in legal_actions
                        and _safe_build_available(game, player)
                        and random.random() < build_exploration):
                    forced_action = ACTION_BUILD
                action, log_prob, decision_info = select_agent_action(
                    agent, state, legal_actions, epsilon=exploration,
                    forced_action=forced_action,
                    action_prior=getattr(agent, "action_prior", None),
                    target_options=target_contexts)
                target_index = (decision_info or {}).get("target_index", -1)
                candidates = target_properties.get(
                    normalize_action(action), [])
                target_property = None
                if 0 <= int(target_index) < len(candidates):
                    target_property = candidates[int(target_index)]
                success, description = apply_action(
                    game, player, action, min_cash_reserve=min_reserve,
                    target_property=target_property)
                if success:
                    _record_action(controllers, player, action, description,
                                   action_counts)
                    action_log.append(
                        f"T{turn_count} {player.name}: {description}")

                raw_reward = calculate_reward(
                    game, player, controllers, personalities[player.name])
                reward = raw_reward - previous_rewards.get(player.name, 0.0)
                previous_rewards[player.name] = raw_reward
                rewards.append(reward)
                agent_rewards[player.name] = (
                    agent_rewards.get(player.name, 0.0) + reward)
                agent.store_transition(
                    state, log_prob, reward, info=decision_info,
                    done=bool(player.bankrupt))
                # Actualizar por agente: el contador global impedía que los
                # jugadores de los turnos impares aprendieran en partidas de 2.
                if len(agent.memory) >= update_every:
                    agent.update_policy()
                    if agent.loss_history:
                        losses.append(agent.loss_history[-1])

                # Si el agente decide no comprar (o no puede), la propiedad
                # pasa a subasta. La puja se aprende con la misma politica.
                landing_prop = game.get_property_at_position(player.position)
                if (skills["auctions"] and not player.bankrupt
                        and landing_prop is not None
                        and landing_prop.owner is None
                        and normalize_action(action) == ACTION_PASS):
                    _run_auction_event(landing_prop)

            last_message = action_log[-1] if action_log else ""
            _notify(turn_callback, game, dice1, dice2, last_message)

            if player.bankrupt or player.in_jail:
                break
            if roll_kind != "double":
                break
            # Dobles: el mismo jugador vuelve a tirar.

        if _episode_finished(game, termination_mode):
            break

        game.current_player_index = (
            game.current_player_index + 1) % len(game.players)
        turn_count += 1

        # Ronda de comercio: un jugador intenta completar un color con una
        # propiedad del socio. Se hace después del turno para no alterar la
        # acción principal que acaba de aprender el agente.
        if (skills["trading"] and turn_count % trade_every == 0
                and not _episode_finished(game, termination_mode)):
            _run_trade_round()

    # Aprovechar las transiciones que no completaron el lote de PPO.
    episode_ended = _episode_finished(game, termination_mode)
    for player in game.players:
        info = agents.get(player.name)
        agent = info.get("agent") if info else None
        if not info or not info.get("is_rl") or agent is None:
            continue
        if agent.memory and (episode_ended or player.bankrupt):
            agent.mark_last_transition_done()
        if agent.memory:
            agent.update_policy()
            if agent.loss_history:
                losses.append(agent.loss_history[-1])

    if _episode_finished(game, termination_mode):
        termination_reason = (
            "bancarrota_primer_jugador"
            if termination_mode == TERMINATION_FIRST_PLAYER else "victoria")
    elif not unlimited and turn_count >= max_turns:
        termination_reason = "limite_turnos"
    elif stop_check is not None:
        termination_reason = "detenido"
    else:
        termination_reason = "fin"

    winner = _winner(game)
    net_worths = {}
    property_counts = {}
    house_counts = {}
    monopolies = {}
    strategies = {}
    skill_metrics = {}
    for player in game.players:
        net_worths[player.name] = game.get_net_worth(player)
        property_counts[player.name] = len(player.properties)
        house_counts[player.name] = sum(
            prop.houses for prop in player.properties)
        monopolies[player.name] = _count_monopolies(game, player)
        strategies[player.name] = _classify_strategy(
            game, player, controllers, action_counts.get(player.name, {}))
        name = player.name
        skill_metrics[name] = {
            "auctions_entered": controllers.auctions_entered.get(name, 0),
            "auctions_won": controllers.auctions_won.get(name, 0),
            "auction_spend": controllers.auction_spend.get(name, 0),
            "auction_overpay": controllers.auction_overpay.get(name, 0),
            "trades_proposed": controllers.trades_proposed.get(name, 0),
            "trades_accepted": controllers.trades_accepted.get(name, 0),
            "trades_rejected": controllers.trades_rejected.get(name, 0),
            "trades_received": controllers.trades_received.get(name, 0),
            "monopolies_via_trade": controllers.monopolies_via_trade.get(
                name, 0),
            "funds_raised": controllers.funds_raised.get(name, 0),
            "houses_sold": controllers.houses_sold.get(name, 0),
            "cash": player.money,
        }

    return {
        "winner": winner.name if winner else "Empate",
        "turns": turn_count,
        "termination_reason": termination_reason,
        "termination_mode": termination_mode,
        "personalities": personalities,
        "rewards": rewards,
        "losses": losses,
        "action_log": action_log,
        "agent_rewards": agent_rewards,
        "action_counts": action_counts,
        "net_worths": net_worths,
        "property_counts": property_counts,
        "house_counts": house_counts,
        "monopolies": monopolies,
        "strategies": strategies,
        "skills": skills,
        "trade_every": trade_every,
        "skill_metrics": skill_metrics,
        "game": game,
    }
