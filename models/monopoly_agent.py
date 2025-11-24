"""
Modelo de agente de aprendizaje por refuerzo para jugar Monopoly
Implementación básica de REINFORCE algorithm
"""

import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from collections import deque
import random


class MonopolyPolicyNetwork(nn.Module):
    """
    Red neuronal para política de decisiones en Monopoly
    """
    
    def __init__(self, state_size, action_size, hidden_size=128):
        super(MonopolyPolicyNetwork, self).__init__()
        
        self.state_size = state_size
        self.action_size = action_size
        
        # Capas de la red neuronal
        self.network = nn.Sequential(
            nn.Linear(state_size, hidden_size),
            nn.ReLU(),
            nn.Linear(hidden_size, hidden_size),
            nn.ReLU(),
            nn.Linear(hidden_size, hidden_size),
            nn.ReLU(),
            nn.Linear(hidden_size, action_size),
            nn.Softmax(dim=-1)  # Para obtener probabilidades
        )
    
    def forward(self, state):
        """Forward pass de la red"""
        return self.network(state)


class MonopolyAgent:
    """
    Agente de aprendizaje por refuerzo para jugar Monopoly
    Utiliza el algoritmo REINFORCE
    """
    
    def __init__(self, state_size, action_size, lr=0.001, gamma=0.99):
        self.state_size = state_size
        self.action_size = action_size
        self.gamma = gamma  # Factor de descuento
        self.lr = lr  # Tasa de aprendizaje
        
        # Red de política
        self.policy_network = MonopolyPolicyNetwork(state_size, action_size)
        self.optimizer = optim.Adam(self.policy_network.parameters(), lr=lr)
        
        # Memoria para episodios
        self.memory = []
        
        # Estadísticas de entrenamiento
        self.rewards_history = []
        self.loss_history = []
    
    def get_state_representation(self, game_state, player):
        """
        Convierte el estado del juego en una representación numérica
        
        Args:
            game_state: Estado completo del juego
            player: Jugador para el cual generar el estado
            
        Returns:
            np.array: Vector de características del estado
        """
        # Características del jugador
        player_money = player.money / 2000.0  # Normalizado
        player_position = player.position / 40.0  # Normalizado
        property_count = len(player.properties) / 28.0  # Normalizado
        in_jail = 1.0 if player.in_jail else 0.0
        jail_cards = player.get_out_of_jail_cards / 2.0  # Normalizado
        
        # Propiedades del tablero
        total_properties = len([p for p in game_state.properties.values() 
                              if p.owner is not None]) / 28.0
        owned_properties = len([p for p in game_state.properties.values() 
                              if p.owner == player]) / 28.0
        
        # Dinero promedio de otros jugadores
        other_players_money = 0
        active_players = [p for p in game_state.players if not p.bankrupt and p != player]
        if active_players:
            other_players_money = sum(p.money for p in active_players) / len(active_players) / 2000.0
        
        # Estado combinado
        state = np.array([
            player_money,
            player_position,
            property_count,
            in_jail,
            jail_cards,
            total_properties,
            owned_properties,
            other_players_money
        ], dtype=np.float32)
        
        return state
    
    def select_action(self, state):
        """
        Selecciona una acción basada en la política actual
        
        Args:
            state: Estado actual del juego
            
        Returns:
            int: Acción seleccionada
            float: Probabilidad de la acción
        """
        state_tensor = torch.FloatTensor(state).unsqueeze(0)
        probs = self.policy_network(state_tensor)
        action_probs = torch.distributions.Categorical(probs)
        action = action_probs.sample()
        
        return action.item(), action_probs.log_prob(action)
    
    def store_transition(self, state, action_log_prob, reward):
        """
        Almacena una transición en la memoria
        
        Args:
            state: Estado
            action_log_prob: Log probabilidad de la acción
            reward: Recompensa obtenida
        """
        self.memory.append((state, action_log_prob, reward))
    
    def compute_returns(self, rewards):
        """
        Calcula los retornos descontados
        
        Args:
            rewards: Lista de recompensas
            
        Returns:
            list: Retornos descontados
        """
        returns = []
        R = 0
        
        # Calcular retornos hacia atrás
        for r in reversed(rewards):
            R = r + self.gamma * R
            returns.insert(0, R)
        
        # Normalizar retornos
        returns = torch.tensor(returns)
        if len(returns) > 1:
            returns = (returns - returns.mean()) / (returns.std() + 1e-8)
        
        return returns
    
    def update_policy(self):
        """
        Actualiza la política usando el algoritmo REINFORCE
        """
        if not self.memory:
            return
        
        # Extraer experiencias
        states, action_log_probs, rewards = zip(*self.memory)
        
        # Calcular retornos
        returns = self.compute_returns(list(rewards))
        
        # Convertir a tensores
        action_log_probs = torch.stack(list(action_log_probs))
        
        # Calcular pérdida (policy gradient)
        loss = (-action_log_probs * returns).mean()
        
        # Actualizar red
        self.optimizer.zero_grad()
        loss.backward()
        self.optimizer.step()
        
        # Guardar estadísticas
        self.loss_history.append(loss.item())
        self.rewards_history.extend(rewards)
        
        # Limpiar memoria
        self.memory = []
    
    def save_model(self, filepath):
        """
        Guarda el modelo entrenado
        
        Args:
            filepath: Ruta donde guardar el modelo
        """
        torch.save({
            'policy_network_state_dict': self.policy_network.state_dict(),
            'optimizer_state_dict': self.optimizer.state_dict(),
            'gamma': self.gamma,
            'lr': self.lr
        }, filepath)
    
    def load_model(self, filepath):
        """
        Carga un modelo entrenado
        
        Args:
            filepath: Ruta del modelo a cargar
        """
        checkpoint = torch.load(filepath)
        self.policy_network.load_state_dict(checkpoint['policy_network_state_dict'])
        self.optimizer.load_state_dict(checkpoint['optimizer_state_dict'])


class SimpleMonopolyAgent:
    """
    Agente simple basado en reglas para jugar Monopoly
    Útil como baseline o para juegos rápidos
    """
    
    def __init__(self):
        self.name = "Simple Agent"
    
    def get_state_representation(self, game_state, player):
        """
        Representación simplificada del estado
        """
        return np.array([
            player.money / 2000.0,
            player.position / 40.0,
            len(player.properties) / 28.0,
            1.0 if player.in_jail else 0.0
        ], dtype=np.float32)
    
    def select_action(self, state, possible_actions):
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
        
        # Por ahora, selección aleatoria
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


# Función de ejemplo para entrenar agentes
def train_agents(episodes=1000):
    """
    Función de ejemplo para entrenar agentes de Monopoly
    
    Args:
        episodes: Número de episodios de entrenamiento
    """
    print("Iniciando entrenamiento de agentes...")
    
    # Crear agentes
    rl_agent = MonopolyAgent(state_size=8, action_size=10)
    simple_agent = SimpleMonopolyAgent()
    
    print(f"Agente RL creado con {rl_agent.policy_network.network[0].in_features} entradas")
    print(f"Agente simple creado")
    
    # Simular entrenamiento
    for episode in range(episodes):
        # Aquí iría la lógica de simulación del juego
        # Por ahora solo mostramos progreso
        if episode % 100 == 0:
            print(f"Episodio {episode}/{episodes}")
    
    # Guardar modelo
    rl_agent.save_model("monopoly_agent.pth")
    print("Modelo guardado como 'monopoly_agent.pth'")
    
    return rl_agent, simple_agent


if __name__ == "__main__":
    # Ejemplo de uso
    rl_agent, simple_agent = train_agents(100)
    print("Entrenamiento completado!")
