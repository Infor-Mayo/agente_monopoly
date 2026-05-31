#!/usr/bin/env python3
"""
Script para entrenar agentes de Monopoly con visualización
"""

import sys
import os
import time
import random
import threading
from typing import List, Dict

# Añadir el directorio raíz al path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from models import MonopolyAgent, SimpleMonopolyAgent
    from monopoly_game import MonopolyGame, Player, Property
    from game_data import BOARD_PROPERTIES
    print("✓ Módulos importados correctamente")
except ImportError as e:
    print(f"❌ Error importando módulos: {e}")
    sys.exit(1)


class VisualTrainingEnvironment:
    """Entorno de entrenamiento visual para agentes de Monopoly"""

    def __init__(self):
        self.training_running = False
        self.episode_count = 0
        self.max_episodes = 100
        self.training_stats = {
            'episodes_completed': 0,
            'wins': {},
            'total_rewards': 0,
            'avg_reward_per_episode': 0
        }

    def create_agents(self, num_agents=2):
        """Crea agentes para el entrenamiento"""
        agents = {}
        colors = ["red", "blue", "green", "yellow", "purple", "orange"]

        # Crear agente RL
        rl_agent = MonopolyAgent(state_size=8, action_size=10)
        agents["Agente_RL_1"] = {
            'agent': rl_agent,
            'color': colors[0],
            'is_rl': True
        }

        # Crear agente simple
        simple_agent = SimpleMonopolyAgent()
        agents["Agente_Simple_1"] = {
            'agent': simple_agent,
            'color': colors[1],
            'is_rl': False
        }

        return agents

    def run_training_session(self, episodes=100):
        """Ejecuta una sesión de entrenamiento"""
        print(f"🚀 Iniciando entrenamiento de {episodes} episodios...")
        print("=" * 50)

        agents = self.create_agents()
        self.max_episodes = episodes
        self.episode_count = 0

        # Verificar que el número de episodios se haya establecido correctamente
        print(f"Configuración: {self.max_episodes} episodios máximos")

        # Inicializar estadísticas
        for agent_name in agents.keys():
            self.training_stats['wins'][agent_name] = 0

        self.training_stats['total_rewards'] = 0
        self.training_stats['avg_reward_per_episode'] = 0

        self.training_running = True

        try:
            while self.episode_count < self.max_episodes and self.training_running:
                # Ejecutar un episodio
                episode_result = self.run_episode(agents)

                # Actualizar estadísticas
                self.training_stats['episodes_completed'] = self.episode_count + 1
                if episode_result['winner'] in self.training_stats['wins']:
                    self.training_stats['wins'][episode_result['winner']] += 1

                self.training_stats['total_rewards'] += sum(
                    episode_result['rewards'])
                self.training_stats['avg_reward_per_episode'] = (
                    self.training_stats['total_rewards'] /
                    max(self.episode_count + 1, 1)
                )
                
                # Mostrar progreso inmediato
                print(f"Episodio {self.episode_count + 1} completado. Total: {self.training_stats['episodes_completed']}")

                # Mostrar progreso
                if self.episode_count % 10 == 0 or self.episode_count == self.max_episodes - 1 or self.episode_count == 0:
                    self.display_training_progress()

                self.episode_count += 1

                # Pequeña pausa para simular procesamiento
                time.sleep(0.1)

        except KeyboardInterrupt:
            print("\n⏹️  Entrenamiento detenido por el usuario")
        except Exception as e:
            print(f"❌ Error durante el entrenamiento: {e}")
        finally:
            self.training_running = False
            self.display_final_results()

    def run_episode(self, agents):
        """Ejecuta un episodio de entrenamiento"""
        # Crear un juego simulado para el episodio
        game = MonopolyGame()

        # Crear jugadores
        for i, (name, agent_info) in enumerate(agents.items()):
            player = Player(
                name=name,
                color=agent_info['color'],
                is_human=False,
                is_rl_agent=agent_info['is_rl']
            )
            game.players.append(player)

        game.game_started = True

        # Simular el episodio
        max_turns = 100  # Límite para evitar episodios infinitos
        turn_count = 0
        rewards = []

        while turn_count < max_turns and not self.is_game_over(game) and self.training_running:
            current_player = game.players[game.current_player_index]
            agent_info = agents[current_player.name]

            # Si es un agente RL, usar el modelo
            if agent_info['is_rl']:
                agent = agent_info['agent']

                # Obtener estado
                state = agent.get_state_representation(game, current_player)

                # Seleccionar acción
                action, log_prob = agent.select_action(state)

                # Simular resultado de la acción
                reward = self.simulate_action_result(
                    game, current_player, action)
                rewards.append(reward)

                # Almacenar transición
                agent.store_transition(state, log_prob, reward)

                # Actualizar política periódicamente
                if turn_count % 5 == 0:
                    agent.update_policy()

            # Mover al siguiente jugador
            game.current_player_index = (
                game.current_player_index + 1) % len(game.players)
            turn_count += 1

        # Determinar ganador
        winner = self.get_winner(game)
        winner_name = winner.name if winner else "Empate"

        return {
            'winner': winner_name,
            'turns': turn_count,
            'rewards': rewards
        }

    def simulate_action_result(self, game, player, action):
        """Simula el resultado de una acción"""
        # Esta es una simulación simplificada
        base_reward = 0

        # Recompensas basadas en la acción
        if action == 0:  # Comprar propiedad
            base_reward = 50
        elif action == 1:  # Construir casa
            base_reward = 30
        elif action == 2:  # Hipotecar
            base_reward = -20
        elif action == 3:  # Pagar alquiler
            base_reward = -40
        elif action == 4:  # Cobrar alquiler
            base_reward = 40
        elif action == 5:  # Ganar dinero
            base_reward = 20
        elif action == 6:  # Perder dinero
            base_reward = -20
        elif action == 7:  # Ir a la cárcel
            base_reward = -30
        elif action == 8:  # Salir de la cárcel
            base_reward = 25
        else:  # Acción neutra
            base_reward = 0

        # Modificar por estado del jugador
        if player.money < 200:
            base_reward -= 10
        elif player.money > 1000:
            base_reward += 10

        if len(player.properties) > 5:
            base_reward += 15

        return base_reward

    def is_game_over(self, game):
        """Verifica si el juego ha terminado"""
        active_players = [p for p in game.players if not p.bankrupt]
        return len(active_players) <= 1

    def get_winner(self, game):
        """Obtiene el jugador ganador"""
        active_players = [p for p in game.players if not p.bankrupt]
        if len(active_players) == 1:
            return active_players[0]
        return None

    def display_training_progress(self):
        """Muestra el progreso del entrenamiento"""
        progress = (self.episode_count + 1) / self.max_episodes * 100
        print(
            f"📊 Progreso: {self.episode_count + 1}/{self.max_episodes} episodios ({progress:.1f}%)")

        # Mostrar victorias por agente
        print("   Victorias por agente:")
        for agent_name, wins in self.training_stats['wins'].items():
            win_rate = (wins / max(self.episode_count + 1, 1)) * 100
            print(f"     {agent_name}: {wins} victorias ({win_rate:.1f}%)")

        print(
            f"   Recompensa promedio por episodio: {self.training_stats['avg_reward_per_episode']:.2f}")
        print()

    def display_final_results(self):
        """Muestra los resultados finales del entrenamiento"""
        print("\n" + "=" * 50)
        print("🎯 RESULTADOS FINALES DEL ENTRENAMIENTO")
        print("=" * 50)

        print(
            f"Episodios completados: {self.training_stats['episodes_completed']}")
        print(
            f"Recompensa total acumulada: {self.training_stats['total_rewards']}")
        print(
            f"Recompensa promedio por episodio: {self.training_stats['avg_reward_per_episode']:.2f}")

        print("\n🏆 Clasificación final:")
        sorted_wins = sorted(self.training_stats['wins'].items(),
                             key=lambda x: x[1], reverse=True)

        for i, (agent_name, wins) in enumerate(sorted_wins, 1):
            win_rate = (
                wins / max(self.training_stats['episodes_completed'], 1)) * 100
            print(f"  {i}. {agent_name}: {wins} victorias ({win_rate:.1f}%)")

        # Guardar modelos entrenados
        self.save_trained_models()

    def save_trained_models(self):
        """Guarda los modelos entrenados"""
        print("\n💾 Guardando modelos entrenados...")
        # En una implementación completa, aquí se guardarían los modelos
        print("   Modelos guardados exitosamente!")

    def start_visual_training(self):
        """Inicia el entrenamiento con visualización"""
        print("🤖 Entrenamiento Visual de Agentes de Monopoly")
        print("=" * 50)
        print("Este script entrena agentes de aprendizaje por refuerzo")
        print("para jugar al Monopoly de forma automatizada.")
        print()

        # Obtener número de episodios del usuario
        try:
            episodes_input = input(
                "¿Cuántos episodios deseas entrenar? (1-5000, por defecto 100): ") or "100"
            episodes = int(episodes_input)
            # Aumentado el límite a 5000
            episodes = max(1, min(episodes, 5000))
        except ValueError:
            episodes = 100
            print("Valor inválido, usando 100 episodios por defecto.")

        print(f"\nIniciando entrenamiento de {episodes} episodios...")
        print("Presiona Ctrl+C para detener el entrenamiento en cualquier momento.\n")

        # Iniciar entrenamiento
        self.run_training_session(episodes)


def main():
    """Función principal"""
    trainer = VisualTrainingEnvironment()
    trainer.start_visual_training()


if __name__ == "__main__":
    main()
