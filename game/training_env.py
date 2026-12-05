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
    ACTION_SELL_HOUSE,
    ACTION_UNMORTGAGE,
    apply_action,
    get_legal_actions,
    normalize_action,
)
from .data import BOARD_PROPERTIES
from .engine import MonopolyGame, Player, PropertyType
from .rewards import RewardControllers, calculate_reward


def _notify(callback, game, dice1, dice2, message):
    if callback is not None:
        callback(game, dice1, dice2, message)


def _record_action(controllers, player, action, description):
    action = normalize_action(action)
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


def _winner(game):
    active = [p for p in game.players if not p.bankrupt]
    if len(active) == 1:
        return active[0]
    if active:
        return max(active, key=game.get_net_worth)
    return None


def run_training_episode(agents, personality="Balanceado", max_turns=500,
                         stop_check=None, pause_check=None,
                         turn_callback=None, seed=None):
    """Ejecuta un episodio completo y devuelve estadísticas.

    ``agents`` es un dict ``name -> {'agent': MonopolyAgent, 'color': str,
    'is_rl': bool}``.
    """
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

    # La recompensa base es el net worth total. Para el bucle RL usamos su
    # incremento respecto al turno anterior: es una señal densa y evita que
    # la normalización por lote amplifique diferencias minúsculas.
    previous_rewards = {
        player.name: calculate_reward(
            game, player, controllers, personality)
        for player in game.players
    }

    rewards = []
    losses = []
    action_log = []
    turn_count = 0

    def should_stop():
        return stop_check is not None and stop_check()

    while turn_count < max_turns and not should_stop():
        active = [p for p in game.players if not p.bankrupt]
        if len(active) <= 1:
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

        dice1, dice2 = random.randint(1, 6), random.randint(1, 6)
        rolled = dice1 + dice2
        last_message = ""

        if player.in_jail:
            success = _handle_jail(
                game, player, dice1, dice2, controllers, action_log,
                turn_count)
            last_message = action_log[-1] if action_log else ""
            if not success:
                _notify(turn_callback, game, dice1, dice2, last_message)
                if player.bankrupt:
                    game.current_player_index = (
                        game.current_player_index + 1) % len(game.players)
                else:
                    game.current_player_index = (
                        game.current_player_index + 1) % len(game.players)
                turn_count += 1
                continue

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
            action_log.append(f"T{turn_count} {player.name}: IR A CÁRCEL")
            last_message = action_log[-1]
            _notify(turn_callback, game, dice1, dice2, last_message)
            game.current_player_index = (
                game.current_player_index + 1) % len(game.players)
            turn_count += 1
            continue

        _resolve_landing(
            game, player, rolled, controllers, action_log, turn_count,
            allow_card=True)

        if player.bankrupt:
            last_message = action_log[-1] if action_log else ""
            _notify(turn_callback, game, dice1, dice2, last_message)
            game.current_player_index = (
                game.current_player_index + 1) % len(game.players)
            turn_count += 1
            continue

        info = agents.get(player.name)
        if player.is_rl_agent and info is not None and info.get("is_rl"):
            agent = info["agent"]
            state = agent.get_state_representation(game, player)
            legal_actions = get_legal_actions(game, player)
            action, log_prob = agent.select_action(state, legal_actions)
            success, description = apply_action(game, player, action)
            if success:
                _record_action(controllers, player, action, description)
                action_log.append(f"T{turn_count} {player.name}: {description}")

            raw_reward = calculate_reward(
                game, player, controllers, personality)
            reward = raw_reward - previous_rewards.get(player.name, 0.0)
            previous_rewards[player.name] = raw_reward
            rewards.append(reward)
            agent.store_transition(state, log_prob, reward)
            # Actualizar por agente: el contador global impedía que los
            # jugadores de los turnos impares aprendieran en partidas de 2.
            if len(agent.memory) >= 10:
                agent.update_policy()
                if agent.loss_history:
                    losses.append(agent.loss_history[-1])

        last_message = action_log[-1] if action_log else ""
        _notify(turn_callback, game, dice1, dice2, last_message)

        if len([p for p in game.players if not p.bankrupt]) <= 1:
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

    winner = _winner(game)
    return {
        "winner": winner.name if winner else "Empate",
        "turns": turn_count,
        "rewards": rewards,
        "losses": losses,
        "action_log": action_log,
        "game": game,
    }
