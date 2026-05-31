#!/usr/bin/env python3
"""
Agente de aprendizaje por refuerzo para jugar Monopoly
"""

import numpy as np
import random
from agents.simple_agent import SimpleMonopolyAgent


class RLMonopolyAgent:
    """
    Agente de aprendizaje por refuerzo para jugar Monopoly
    Implementación básica de Q-Learning
    """

    def __init__(self, name="Agente RL", learning_rate=0.1, discount_factor=0.95, epsilon=0.1):
        self.name = name
        self.learning_rate = learning_rate
        self.discount_factor = discount_factor
        self.epsilon = epsilon

        # Tabla Q para Q-Learning (estado, acción) -> valor
        self.q_table = {}

        # Historial para aprendizaje
        self.state_action_history = []

    def get_state_representation(self, game_state, player):
        """
        Convierte el estado del juego en una representación numérica

        Args:
            game_state: Estado completo del juego
            player: Jugador para el cual generar el estado

        Returns:
            tuple: Estado representado como una tupla de características discretizadas
        """
        # Discretizar el estado para hacerlo manejable
        # Dinero en incrementos de 100, máximo 2000
        money_state = min(player.money // 100, 20)
        position_state = player.position // 5  # Posición agrupada cada 5 casillas
        properties_state = min(len(player.properties),
                               10)  # Máximo 10 propiedades
        jail_state = 1 if player.in_jail else 0
        jail_cards_state = min(
            player.get_out_of_jail_cards, 3)  # Máximo 3 tarjetas

        return (money_state, position_state, properties_state, jail_state, jail_cards_state)

    def get_q_value(self, state, action):
        """
        Obtiene el valor Q para un estado-acción

        Args:
            state: Estado
            action: Acción

        Returns:
            float: Valor Q
        """
        return self.q_table.get((state, action), 0.0)

    def update_q_value(self, state, action, reward, next_state, next_actions):
        """
        Actualiza el valor Q usando la ecuación de Q-Learning

        Args:
            state: Estado actual
            action: Acción tomada
            reward: Recompensa recibida
            next_state: Siguiente estado
            next_actions: Acciones posibles en el siguiente estado
        """
        # Valor Q actual
        current_q = self.get_q_value(state, action)

        # Valor Q máximo para el siguiente estado
        if next_actions:
            max_next_q = max([self.get_q_value(next_state, next_action)
                             for next_action in next_actions])
        else:
            max_next_q = 0.0

        # Actualización Q-Learning
        new_q = current_q + self.learning_rate * (
            reward + self.discount_factor * max_next_q - current_q
        )

        self.q_table[(state, action)] = new_q

    def select_action(self, state, possible_actions=None):
        """
        Selecciona una acción usando ε-greedy

        Args:
            state: Estado actual
            possible_actions: Lista de acciones posibles

        Returns:
            int: Acción seleccionada
        """
        if possible_actions is None:
            possible_actions = list(range(10))  # Acciones por defecto 0-9

        # Exploración: elegir acción aleatoria
        if random.random() < self.epsilon:
            return random.choice(possible_actions)

        # Explotación: elegir la mejor acción conocida
        q_values = [self.get_q_value(state, action)
                    for action in possible_actions]

        # Si todos los valores Q son 0, usar selección aleatoria
        if all(q == 0 for q in q_values):
            return random.choice(possible_actions)

        # Elegir la acción con el mayor valor Q
        max_q = max(q_values)
        best_actions = [action for action, q in zip(possible_actions, q_values)
                        if q == max_q]

        return random.choice(best_actions)

    def update_policy(self, state, action, reward, next_state, next_actions):
        """
        Actualiza la política del agente

        Args:
            state: Estado actual
            action: Acción tomada
            reward: Recompensa recibida
            next_state: Siguiente estado
            next_actions: Acciones posibles en el siguiente estado
        """
        self.update_q_value(state, action, reward, next_state, next_actions)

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

        # Bonus por dinero
        reward += player.money / 100

        # Penalización por estar en bancarrota
        if player.bankrupt:
            reward -= 1000

        # Bonus por tener monopolios (simplificado)
        if len(player.properties) > 5:
            reward += 50

        return reward


def train_simple_rl_agent(episodes=100):
    """
    Función de ejemplo para entrenar un agente RL simple

    Args:
        episodes: Número de episodios de entrenamiento

    Returns:
        RLMonopolyAgent: Agente entrenado
    """
    print("Iniciando entrenamiento de agente RL...")

    # Crear agente
    agent = RLMonopolyAgent("Agente RL Entrenado")

    # Simular entrenamiento
    for episode in range(episodes):
        # Aquí iría la lógica real de entrenamiento
        # Por ahora solo mostramos progreso
        if episode % 20 == 0:
            print(f"Episodio {episode}/{episodes}")

        # Simular un estado y acción
        state = (10, 5, 3, 0, 1)  # Estado de ejemplo
        action = agent.select_action(state)
        reward = random.randint(-50, 100)  # Recompensa aleatoria
        next_state = (12, 6, 3, 0, 1)  # Siguiente estado
        next_actions = [0, 1, 2, 3, 4]  # Acciones posibles

        # Actualizar política
        agent.update_policy(state, action, reward, next_state, next_actions)

    print(
        f"Entrenamiento completado. Tabla Q tiene {len(agent.q_table)} entradas.")
    return agent


if __name__ == "__main__":
    # Ejemplo de uso
    print("=== Agente RL para Monopoly ===")

    # Crear agente
    rl_agent = RLMonopolyAgent("Agente RL de Prueba")
    print(f"Agente RL creado: {rl_agent.name}")

    # Crear estado de ejemplo
    # Dinero=1500, posición=35, 4 propiedades, etc.
    example_state = (15, 7, 4, 0, 2)
    print(f"Estado de ejemplo: {example_state}")

    # Seleccionar acción
    action = rl_agent.select_action(example_state)
    print(f"Acción seleccionada: {action}")

    # Entrenar agente
    print("\n--- Entrenando agente ---")
    trained_agent = train_simple_rl_agent(50)

    # Probar agente entrenado
    test_state = (12, 6, 3, 0, 1)
    test_action = trained_agent.select_action(test_state)
    print(f"Acción del agente entrenado: {test_action}")
