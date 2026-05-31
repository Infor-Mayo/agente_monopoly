#!/usr/bin/env python3
"""
Agente simple para jugar Monopoly
"""

import random
from monopoly_game import Player


class SimpleMonopolyAgent:
    """
    Agente simple basado en reglas para jugar Monopoly
    """

    def __init__(self, name="Agente Simple"):
        self.name = name

    def get_state_representation(self, game_state, player):
        """
        Representación simplificada del estado

        Args:
            game_state: Estado completo del juego
            player: Jugador para el cual generar el estado

        Returns:
            dict: Representación del estado
        """
        return {
            'money': player.money,
            'position': player.position,
            'properties': len(player.properties),
            'in_jail': player.in_jail,
            'jail_cards': player.get_out_of_jail_cards
        }

    def select_action(self, state, possible_actions=None):
        """
        Selección de acción basada en reglas simples

        Args:
            state: Estado del juego
            possible_actions: Lista de acciones posibles

        Returns:
            int: Acción seleccionada
        """
        # Estrategia simple:
        # 1. Si hay dinero suficiente, comprar propiedades
        # 2. Construir casas en monopolios
        # 3. Hipotecar propiedades si hay problemas de dinero

        # Por ahora, selección aleatoria ponderada
        if possible_actions is None:
            possible_actions = list(range(10))  # Acciones por defecto 0-9

        # Preferir acciones de compra si hay dinero
        if state['money'] > 500 and 0 in possible_actions:
            return 0  # Comprar propiedad

        # Preferir construir si tiene monopolios
        if state['properties'] > 3 and 1 in possible_actions:
            return 1  # Construir casa

        return random.choice(possible_actions) if possible_actions else 0

    def get_reward(self, player, game_state, action_result):
        """
        Calcula la recompensa para el agente

        Args:
            player: Jugador del agente
            game_state: Estado del juego
            action_result: Resultado de la acción

        Returns:
            float: Recompensa
        """
        # Recompensa basada en cambio de dinero
        reward = 0

        # Bonus por tener más propiedades
        reward += len(player.properties) * 10

        # Bonus por tener monopolios
        # (Esta lógica se implementaría completamente en el juego)

        # Penalización por estar en bancarrota
        if player.bankrupt:
            reward -= 1000

        return reward


if __name__ == "__main__":
    # Ejemplo de uso
    agent = SimpleMonopolyAgent("Agente de Prueba")
    print(f"Agente creado: {agent.name}")

    # Crear un jugador de ejemplo
    player = Player("Jugador de Prueba", "red", is_human=False)

    # Obtener representación del estado
    state = agent.get_state_representation(None, player)
    print(f"Estado: {state}")

    # Seleccionar una acción
    action = agent.select_action(state)
    print(f"Acción seleccionada: {action}")

    # Calcular recompensa
    reward = agent.get_reward(player, None, None)
    print(f"Recompensa: {reward}")
