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
    ACTION_SELL_HOUSE,
    ACTION_UNMORTGAGE,
    apply_action,
    get_legal_actions,
    normalize_action,
)
from .data import BOARD_PROPERTIES
from .engine import MonopolyGame, Player, PropertyType
from .rewards import PERSONALITIES, RewardControllers, calculate_reward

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
        pass


def _handle_jail(game, player, dice1, dice2, controllers, action_log,
                 turn_count):
    """Política simple para agentes en la cárcel, sin diálogos."""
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
                     turn_count, allow_card=True, rent_multiplier=1):
    """Resuelve la casilla actual: impuestos, cartas, alquiler o compra."""
    position = player.position
    square = BOARD_PROPERTIES.get(position)
    if square is None:
        return

    square_type = square["type"]

    if square_type == "tax":
        amount = square["amount"]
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
                allow_card=False, rent_multiplier=multiplier)
        return

    prop = game.get_property_at_position(position)
    if prop is None or prop.owner is None or prop.owner == player:
        return
    if prop.mortgaged:
        return

    rent = game.calculate_rent(prop) * max(1, rent_multiplier)
    if prop.property_type == PropertyType.UTILITY:
        rent *= max(1, dice_roll)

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
                         termination_mode=TERMINATION_TOTAL_MINUS_ONE):
    """Ejecuta un episodio completo y devuelve estadísticas.

    ``agents`` es un dict ``name -> {'agent': MonopolyAgent, 'color': str,
    'is_rl': bool, 'personality': str}``. Cada agente puede usar una
    personalidad distinta; ``personality`` actúa como valor por defecto.
    ``max_turns=None`` (o ``0``) significa sin límite.

    ``termination_mode`` decide cuándo termina el episodio:

    - ``total_minus_one``: cuando todos menos uno han quebrado.
    - ``first_player``: cuando quiebra el primer jugador de la partida.
    """
    termination_mode = _normalize_termination(termination_mode)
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
                    turn_count)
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
                allow_card=True)

            if player.bankrupt:
                last_message = action_log[-1] if action_log else ""
                _notify(turn_callback, game, dice1, dice2, last_message)
                break

            info = agents.get(player.name)
            if player.is_rl_agent and info is not None and info.get("is_rl"):
                agent = info["agent"]
                state = agent.get_state_representation(game, player)
                legal_actions = get_legal_actions(game, player)
                action, log_prob = agent.select_action(state, legal_actions)
                success, description = apply_action(game, player, action)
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
                agent.store_transition(state, log_prob, reward)
                # Actualizar por agente: el contador global impedía que los
                # jugadores de los turnos impares aprendieran en partidas de 2.
                if len(agent.memory) >= 10:
                    agent.update_policy()
                    if agent.loss_history:
                        losses.append(agent.loss_history[-1])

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

    # Aprovechar las transiciones que no completaron el lote de 10.
    for info in agents.values():
        agent = info.get("agent")
        if info.get("is_rl") and agent is not None and agent.memory:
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
    for player in game.players:
        net_worths[player.name] = game.get_net_worth(player)
        property_counts[player.name] = len(player.properties)
        house_counts[player.name] = sum(
            prop.houses for prop in player.properties)
        monopolies[player.name] = _count_monopolies(game, player)
        strategies[player.name] = _classify_strategy(
            game, player, controllers, action_counts.get(player.name, {}))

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
        "game": game,
    }
