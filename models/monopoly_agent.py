"""
Modelo de agente de aprendizaje por refuerzo para jugar Monopoly
Arquitectura: Policy Gradient (REINFORCE) con LSTM y 20 features de estado
"""

from datetime import datetime
import os
import random

import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim

ARCHITECTURE = "lstm_v1"

RAILROAD_POSITIONS = (5, 15, 25, 35)
UTILITY_POSITIONS = (12, 28)


class MonopolyPolicyNetwork(nn.Module):
    def __init__(self, state_size, action_size, hidden_size=256):
        super(MonopolyPolicyNetwork, self).__init__()
        self.hidden_size = hidden_size

        self.input_layer = nn.Linear(state_size, hidden_size)
        self.lstm = nn.LSTM(hidden_size, hidden_size, batch_first=True)
        self.output_layer = nn.Linear(hidden_size, action_size)

    def forward(self, state, hidden=None):
        x = torch.relu(self.input_layer(state))
        if x.dim() == 1:
            x = x.view(1, 1, -1)
        elif x.dim() == 2:
            x = x.unsqueeze(1)
        out, hidden = self.lstm(x, hidden)
        out = out.squeeze(1)
        logits = self.output_layer(out)
        return torch.softmax(logits, dim=-1), hidden


class MonopolyAgent:
    def __init__(self, state_size=20, action_size=10, lr=0.0005, gamma=0.99):
        self.state_size = state_size
        self.action_size = action_size
        self.gamma = gamma
        self.lr = lr

        self.policy_network = MonopolyPolicyNetwork(state_size, action_size)
        self.optimizer = optim.Adam(self.policy_network.parameters(), lr=lr)

        self.memory = []
        self.rewards_history = []
        self.loss_history = []
        self.hidden_state = None
        # Prior opcional para las acciones principales (comprar/construir).
        # No se aplica en subastas ni tratos, que usan la misma red con
        # otro significado para los indices.
        self.action_prior = np.zeros(self.action_size, dtype=np.float32)

    def reset_episode(self):
        self.hidden_state = None
        self.memory = []

    def set_action_prior(self, buy=0.0, build=0.0):
        """Fija el prior de las acciones principales.

        Los indices 0 y 2 son comprar y construir en el espacio principal;
        no se aplican a subastas ni tratos, que reutilizan la misma salida
        con otro significado.
        """
        self.action_prior = np.zeros(self.action_size, dtype=np.float32)
        if self.action_size > 0:
            self.action_prior[0] = float(buy)
        if self.action_size > 2:
            self.action_prior[2] = float(build)

    def get_state_representation(self, game, player):
        p = player
        players_alive = [pl for pl in game.players if not pl.bankrupt]
        num_alive = len(players_alive)
        rank = 1 + sum(1 for pl in players_alive if pl.money > p.money)

        props_val = sum(prop.price for prop in p.properties)
        total_houses = sum(prop.houses for prop in p.properties)
        mortgaged = sum(1 for prop in p.properties if prop.mortgaged)

        def _is_type(prop, type_name):
            prop_type = getattr(prop, "property_type", None)
            return getattr(prop_type, "value", prop_type) == type_name

        railroads = sum(1 for prop in p.properties if _is_type(prop, "railroad"))
        utilities = sum(1 for prop in p.properties if _is_type(prop, "utility"))

        # Distancia en el sentido de avance del tablero.
        dist_rr = min((pos - p.position) % 40 for pos in RAILROAD_POSITIONS)
        dist_util = min((pos - p.position) % 40 for pos in UTILITY_POSITIONS)

        other_props = sum(len(pl.properties)
                          for pl in players_alive if pl != p)
        other_avg_money = 0
        if len(players_alive) > 1:
            other_avg_money = sum(pl.money for pl in players_alive
                                  if pl != p) / (len(players_alive) - 1)

        properties = getattr(game, "properties", {})
        state = np.array([
            p.money / 2000.0,
            p.position / 40.0,
            len(p.properties) / 28.0,
            1.0 if p.in_jail else 0.0,
            getattr(p, "jail_turns", 0) / 3.0,
            getattr(p, "get_out_of_jail_cards", 0) / 2.0,
            props_val / 20000.0,
            total_houses / 32.0,
            mortgaged / 28.0,
            num_alive / 6.0,
            rank / 6.0,
            railroads / 4.0,
            utilities / 2.0,
            dist_rr / 40.0,
            dist_util / 40.0,
            other_props / 28.0,
            other_avg_money / 2000.0,
            sum(1 for pr in properties.values() if pr.owner is not None) / 28.0,
            sum(1 for pr in properties.values() if pr.owner == p) / 28.0,
            (1.0 if getattr(p, "bankrupt", False) else 0.0)
        ], dtype=np.float32)

        return state

    def select_action(self, state, legal_actions=None, epsilon=0.0,
                      forced_action=None, action_prior=None):
        """Selecciona una acción. Si se pasan acciones legales, enmascara el resto.

        ``epsilon`` activa exploración epsilon-greedy sobre las acciones
        legales. ``forced_action`` permite exploración dirigida: si la acción
        es legal, se elige aunque la política apenas la considere (por ejemplo,
        construir). Se usa solo durante el entrenamiento. ``action_prior``
        suma el prior en los logits antes de enmascarar; se usa para reforzar
        acciones dominantes como comprar o construir sin afectar a las
        decisiones de subasta o trato.
        """
        state_tensor = torch.FloatTensor(state).unsqueeze(0)
        probs, self.hidden_state = self.policy_network(
            state_tensor, self.hidden_state)
        if isinstance(self.hidden_state, tuple):
            self.hidden_state = (self.hidden_state[0].detach(),
                                 self.hidden_state[1].detach())

        if action_prior is not None:
            prior = torch.as_tensor(action_prior, dtype=probs.dtype)
            if prior.numel() == self.action_size:
                probs = probs * torch.exp(prior).unsqueeze(0)
                probs = probs / probs.sum()

        legal = []
        if legal_actions is not None:
            legal = sorted(set(int(a) for a in legal_actions
                               if 0 <= int(a) < self.action_size))
            if legal:
                mask = torch.zeros_like(probs)
                mask[0, legal] = 1.0
                probs = probs * mask
                total = probs.sum()
                if total.item() <= 0:
                    probs = torch.zeros_like(probs)
                    probs[0, legal] = 1.0 / len(legal)
                else:
                    probs = probs / total

        action_probs = torch.distributions.Categorical(probs)
        if forced_action is not None:
            forced = int(forced_action)
            allowed = legal if legal_actions is not None else list(
                range(self.action_size))
            if forced in allowed:
                return forced, action_probs.log_prob(
                    torch.tensor([forced]))
        if epsilon > 0 and legal and random.random() < epsilon:
            action = int(random.choice(legal))
            return action, action_probs.log_prob(torch.tensor([action]))

        action = action_probs.sample()
        return action.item(), action_probs.log_prob(action)

    def store_transition(self, state, action_log_prob, reward):
        self.memory.append((state, action_log_prob, reward))

    def compute_returns(self, rewards):
        returns = []
        R = 0
        for r in reversed(rewards):
            R = r + self.gamma * R
            returns.insert(0, R)
        returns = torch.tensor(returns, dtype=torch.float32)
        if len(returns) > 1:
            returns = (returns - returns.mean()) / (returns.std() + 1e-8)
        return returns

    def update_policy(self):
        if not self.memory:
            return
        states, action_log_probs, rewards = zip(*self.memory)
        returns = self.compute_returns(list(rewards))
        # log_prob tiene forma (1,), así que se aplana a (N,) para que la
        # multiplicación sea elemento a elemento y no un broadcasting (N, N).
        action_log_probs = torch.cat(
            [lp.reshape(-1) for lp in action_log_probs]).reshape(-1)
        loss = (-action_log_probs * returns).mean()
        self.optimizer.zero_grad()
        loss.backward()
        self.optimizer.step()
        self.loss_history.append(loss.item())
        self.rewards_history.extend(rewards)
        self.memory = []

    def save_model(self, filepath, **metadata):
        directory = os.path.dirname(os.path.abspath(filepath))
        os.makedirs(directory, exist_ok=True)
        checkpoint = {
            'architecture': ARCHITECTURE,
            'policy_network_state_dict': self.policy_network.state_dict(),
            'optimizer_state_dict': self.optimizer.state_dict(),
            'gamma': self.gamma,
            'lr': self.lr,
            'state_size': self.state_size,
            'action_size': self.action_size,
            'created_at': datetime.now().isoformat(timespec='seconds'),
            'action_prior': self.action_prior.tolist(),
        }
        checkpoint.update(metadata)
        torch.save(checkpoint, filepath)

    def load_model(self, filepath):
        """Carga un checkpoint compatible. Devuelve True si se cargó."""
        try:
            checkpoint = torch.load(filepath, map_location='cpu',
                                    weights_only=True)
        except Exception as e:
            print(f"No se pudo leer el modelo {filepath}: {e}")
            return False

        if not isinstance(checkpoint, dict) or \
                'policy_network_state_dict' not in checkpoint:
            print(f"Modelo incompatible (sin state_dict): {filepath}")
            return False

        architecture = checkpoint.get('architecture')
        if architecture is not None and architecture != ARCHITECTURE:
            print(f"Modelo con arquitectura incompatible "
                  f"({architecture} != {ARCHITECTURE}): {filepath}")
            return False

        state_size = checkpoint.get('state_size')
        action_size = checkpoint.get('action_size')
        if state_size is not None and state_size != self.state_size:
            print(f"Modelo con state_size incompatible "
                  f"({state_size} != {self.state_size}): {filepath}")
            return False
        if action_size is not None and action_size != self.action_size:
            print(f"Modelo con action_size incompatible "
                  f"({action_size} != {self.action_size}): {filepath}")
            return False

        try:
            self.policy_network.load_state_dict(
                checkpoint['policy_network_state_dict'])
        except Exception as e:
            print(f"No se pudo cargar el modelo existente: {e}")
            return False

        optimizer_state = checkpoint.get('optimizer_state_dict')
        if optimizer_state is not None:
            try:
                self.optimizer.load_state_dict(optimizer_state)
            except Exception as e:
                print(f"No se pudo restaurar el optimizador: {e}")

        if 'gamma' in checkpoint:
            self.gamma = checkpoint['gamma']
        if 'lr' in checkpoint:
            self.lr = checkpoint['lr']
        prior = checkpoint.get('action_prior')
        if prior is not None:
            try:
                values = np.asarray(prior, dtype=np.float32).reshape(-1)
                if values.size == self.action_size:
                    self.action_prior = values
            except (TypeError, ValueError):
                pass
        return True


def train_agents(episodes=1000):
    print("Iniciando entrenamiento de agentes...")
    rl_agent = MonopolyAgent(state_size=20, action_size=10)
    print(f"Agente RL creado con {rl_agent.state_size} entradas y LSTM")
    for episode in range(episodes):
        if episode % 100 == 0:
            print(f"Episodio {episode}/{episodes}")
    rl_agent.save_model("monopoly_agent.pth")
    print("Modelo guardado como 'monopoly_agent.pth'")
    return rl_agent


if __name__ == "__main__":
    agent = train_agents(100)
    print("Entrenamiento completado!")
