"""
Agente PPO (actor-crítico) con LSTM para jugar Monopoly.

La entrada es el estado rico de 80 features definido en ``models.observation``
y la salida sigue teniendo 10 acciones. La red incorpora una cabeza de valor,
otra de objetivos para elegir la propiedad concreta de construir, hipotecar,
deshipotecar o vender, y el entrenamiento usa ventaja generalizada (GAE),
recorte de política, entropía y normalización de ventajas.
"""

from datetime import datetime
import os
import random

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.distributions import Categorical
import torch.optim as optim

from .observation import CONTEXT_SIZE, STATE_SIZE, build_main_state

ARCHITECTURE = "lstm_ppo_v4"


class MonopolyPolicyNetwork(nn.Module):
    """Tronco LSTM con cabezas de política, valor y selección de objetivo."""

    def __init__(self, state_size, action_size, hidden_size=256,
                 target_hidden=128):
        super(MonopolyPolicyNetwork, self).__init__()
        self.hidden_size = hidden_size
        self.action_size = action_size
        self.target_hidden = target_hidden

        self.input_layer = nn.Linear(state_size, hidden_size)
        self.input_norm = nn.LayerNorm(hidden_size)
        self.lstm = nn.LSTM(hidden_size, hidden_size, batch_first=True)
        self.output_layer = nn.Linear(hidden_size, action_size)
        self.value_layer = nn.Linear(hidden_size, 1)
        # Cabeza de objetivos: puntua una propiedad candidata combinando la
        # representacion LSTM, la accion elegida y su contexto de 16 valores.
        self.target_layer = nn.Sequential(
            nn.Linear(hidden_size + action_size + CONTEXT_SIZE, target_hidden),
            nn.ReLU(),
            nn.Linear(target_hidden, 1),
        )

    def forward_features(self, state, hidden=None):
        x = torch.relu(self.input_norm(self.input_layer(state)))
        if x.dim() == 1:
            x = x.view(1, 1, -1)
        elif x.dim() == 2:
            x = x.unsqueeze(1)
        out, hidden = self.lstm(x, hidden)
        return out.squeeze(1), hidden

    def forward_with_features(self, state, hidden=None):
        features, hidden = self.forward_features(state, hidden)
        logits = self.output_layer(features)
        value = self.value_layer(features).squeeze(-1)
        return logits, value, hidden, features

    def forward(self, state, hidden=None):
        logits, value, hidden, _features = self.forward_with_features(
            state, hidden)
        return logits, value, hidden

    def score_targets(self, features, actions, contexts):
        """Puntua propiedades candidatas para la accion elegida.

        ``features`` es la representacion LSTM por decision, ``actions`` la
        accion tomada y ``contexts`` el contexto de cada candidata. Devuelve
        un logit por candidata.
        """
        if features.dim() == 1:
            features = features.unsqueeze(0)
        if actions.dim() == 0:
            actions = actions.reshape(1)
        if contexts.dim() == 1:
            contexts = contexts.unsqueeze(0)
        action_onehot = F.one_hot(
            actions.long(), num_classes=self.action_size).to(features.dtype)
        count = contexts.shape[0]
        if features.shape[0] == 1 and count > 1:
            features = features.expand(count, -1)
        if action_onehot.shape[0] == 1 and count > 1:
            action_onehot = action_onehot.expand(count, -1)
        combined = torch.cat((features, action_onehot, contexts), dim=-1)
        return self.target_layer(combined).squeeze(-1)


class MonopolyAgent:
    def __init__(self, state_size=STATE_SIZE, action_size=10, lr=0.0003,
                 gamma=0.99, gae_lambda=0.95, clip_ratio=0.2,
                 entropy_coef=0.01, value_coef=0.5, max_grad_norm=0.5,
                 ppo_epochs=4, ppo_batch_size=64, reward_scale=0.001):
        self.state_size = state_size
        self.action_size = action_size
        self.gamma = gamma
        self.lr = lr

        # Hiperparámetros de PPO.
        self.gae_lambda = gae_lambda
        self.clip_ratio = clip_ratio
        self.entropy_coef = entropy_coef
        self.value_coef = value_coef
        self.max_grad_norm = max_grad_norm
        self.ppo_epochs = max(1, int(ppo_epochs))
        self.ppo_batch_size = max(1, int(ppo_batch_size))
        # Las recompensas del juego se miden en miles de dolares. Escalarlas
        # mantiene el critic en un rango estable sin cambiar la politica,
        # porque las ventajas se normalizan por lote.
        self.reward_scale = float(reward_scale)

        self.policy_network = MonopolyPolicyNetwork(state_size, action_size)
        self.optimizer = optim.Adam(self.policy_network.parameters(), lr=lr)

        self.memory = []
        self.rewards_history = []
        self.loss_history = []
        self.policy_loss_history = []
        self.value_loss_history = []
        self.entropy_history = []
        self.kl_history = []
        self.clip_fraction_history = []
        self.hidden_state = None
        self._last_decision = None
        # Prior opcional para las acciones principales (comprar/construir).
        # No se aplica en subastas ni tratos, que usan la misma red con
        # otro significado para los indices.
        self.action_prior = np.zeros(self.action_size, dtype=np.float32)

    def reset_episode(self):
        self.hidden_state = None
        self.memory = []
        self._last_decision = None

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
        """Construye el estado rico compartido por todas las decisiones."""
        if self.state_size != STATE_SIZE:
            raise ValueError(
                f"El estado rico requiere {STATE_SIZE} entradas, pero este "
                f"agente se creo con {self.state_size}. Los checkpoints "
                "lstm_ppo_v2 de 20 features no son compatibles.")
        return build_main_state(game, player)

    def _prior_vector(self, action_prior):
        if action_prior is None:
            return self.action_prior
        values = np.asarray(action_prior, dtype=np.float32).reshape(-1)
        if values.size != self.action_size:
            return np.zeros(self.action_size, dtype=np.float32)
        return values

    def _legal_mask(self, legal_actions):
        mask = np.zeros(self.action_size, dtype=np.float32)
        if legal_actions is None:
            mask[:] = 1.0
            return mask
        legal = sorted({int(action) for action in legal_actions
                        if 0 <= int(action) < self.action_size})
        if not legal:
            # Sin información de legalidad se deja la distribución completa;
            # es preferible a producir NaN por enmascarar todas las salidas.
            mask[:] = 1.0
            return mask
        mask[legal] = 1.0
        return mask

    @staticmethod
    def _detach_hidden(hidden):
        if not isinstance(hidden, tuple):
            return None
        first, second = hidden
        if first is None or second is None:
            return None
        return (first.detach().clone(), second.detach().clone())

    def _target_contexts(self, action, target_options):
        """Contextos legales de las propiedades candidatas para ``action``."""
        if not target_options:
            return None
        option = target_options.get(int(action))
        if option is None:
            return None
        contexts = np.asarray(option, dtype=np.float32)
        if contexts.ndim == 1:
            contexts = contexts.reshape(1, -1)
        if (contexts.ndim != 2 or contexts.shape[0] == 0
                or contexts.shape[1] != CONTEXT_SIZE):
            return None
        return contexts

    def select_action(self, state, legal_actions=None, epsilon=0.0,
                      forced_action=None, action_prior=None,
                      target_options=None):
        """Selecciona una acción como en la versión anterior.

        Se mantiene el retorno ``(accion, log_prob)`` para que la GUI y los
        consumidores existentes sigan funcionando. El entrenamiento usa
        :meth:`select_action_with_info` para conservar valor, máscara, estado
        oculto y la propiedad objetivo elegida.
        """
        action, log_prob, _info = self.select_action_with_info(
            state, legal_actions=legal_actions, epsilon=epsilon,
            forced_action=forced_action, action_prior=action_prior,
            target_options=target_options)
        return action, log_prob

    def select_action_with_info(self, state, legal_actions=None, epsilon=0.0,
                                forced_action=None, action_prior=None,
                                target_options=None):
        """Selecciona una acción y devuelve también los datos para PPO.

        ``info`` contiene la acción, el valor estimado, la máscara legal, el
        prior aplicado, el estado oculto previo y si la acción procede de la
        política (``on_policy``). Las acciones forzadas o las elegidas al azar
        se usan para explorar y para el valor, pero no para la pérdida de
        política.

        ``target_options`` asocia cada acción con un array ``[n, 16]`` de
        contextos de propiedades candidatas. Si la acción elegida tiene más de
        una candidata, la cabeza de objetivos elige una y la probabilidad
        conjunta (acción + objetivo) se guarda en ``info['log_prob']``.
        """
        prior = self._prior_vector(action_prior)
        mask = self._legal_mask(legal_actions)
        state_array = np.asarray(state, dtype=np.float32).reshape(-1)
        if state_array.size != self.state_size:
            raise ValueError(
                f"El estado tiene {state_array.size} valores y la red espera "
                f"{self.state_size}.")
        state_tensor = torch.as_tensor(
            state_array, dtype=torch.float32).reshape(1, -1)

        prev_hidden = self.hidden_state
        with torch.no_grad():
            logits, value, hidden_out, features = \
                self.policy_network.forward_with_features(
                    state_tensor, prev_hidden)
            adjusted = logits + torch.as_tensor(
                prior, dtype=logits.dtype).reshape(1, -1)
            mask_tensor = torch.as_tensor(
                mask, dtype=logits.dtype).reshape(1, -1)
            adjusted = adjusted.masked_fill(mask_tensor <= 0, -1e9)
            distribution = Categorical(logits=adjusted)

            allowed = list(range(self.action_size))
            if legal_actions is not None:
                legal = sorted({int(action) for action in legal_actions
                                if 0 <= int(action) < self.action_size})
                if legal:
                    allowed = legal

            on_policy = True
            if forced_action is not None and int(forced_action) in allowed:
                action = int(forced_action)
                on_policy = False
            elif (epsilon > 0 and legal_actions is not None
                    and random.random() < epsilon):
                action = int(random.choice(allowed))
                on_policy = False
            else:
                action = int(distribution.sample().item())

            log_prob = distribution.log_prob(
                torch.tensor([action], dtype=torch.long))
            action_log_prob = float(log_prob.reshape(-1)[0].item())
            value_estimate = float(value.reshape(-1)[0].item())

            # Seleccion de la propiedad objetivo. Solo hay factor de politica
            # cuando existen al menos dos candidatas; con una sola propiedad
            # la probabilidad condicionada es 1 y no aporta aprendizaje.
            contexts = self._target_contexts(action, target_options)
            use_target = contexts is not None and len(contexts) > 1
            target_index = -1
            target_log_prob_value = 0.0
            if use_target:
                action_tensor = torch.tensor([action], dtype=torch.long)
                context_tensor = torch.as_tensor(
                    contexts, dtype=torch.float32)
                target_scores = self.policy_network.score_targets(
                    features, action_tensor, context_tensor)
                target_distribution = Categorical(logits=target_scores)
                if on_policy:
                    target_index = int(target_distribution.sample().item())
                else:
                    target_index = random.randrange(len(contexts))
                target_log_prob = target_distribution.log_prob(
                    torch.tensor([target_index], dtype=torch.long))
                target_log_prob_value = float(
                    target_log_prob.reshape(-1)[0].item())
                log_prob = log_prob + target_log_prob

        self.hidden_state = self._detach_hidden(hidden_out)
        info = {
            "action": action,
            "log_prob": float(log_prob.reshape(-1)[0].item()),
            "action_log_prob": action_log_prob,
            "value": value_estimate,
            "mask": mask.copy(),
            "prior": prior.copy(),
            "hidden": self._detach_hidden(prev_hidden),
            "on_policy": on_policy,
            "target_contexts": contexts if use_target else None,
            "target_index": target_index,
            "target_log_prob": target_log_prob_value,
        }
        self._last_decision = info
        return action, log_prob, info

    def _legacy_info(self, action_log_prob):
        """Transición sin metadatos: se conserva para compatibilidad."""
        try:
            log_prob = float(torch.as_tensor(
                action_log_prob).reshape(-1)[0].item())
        except (TypeError, ValueError, RuntimeError):
            log_prob = 0.0
        return {
            "action": 0,
            "log_prob": log_prob,
            "action_log_prob": log_prob,
            "value": 0.0,
            "mask": np.ones(self.action_size, dtype=np.float32),
            "prior": np.zeros(self.action_size, dtype=np.float32),
            "hidden": None,
            "on_policy": False,
            "target_contexts": None,
            "target_index": -1,
            "target_log_prob": 0.0,
        }

    def store_transition(self, state, action_log_prob, reward, info=None,
                         done=False):
        """Guarda una transición con toda la información que necesita PPO.

        Si no se pasa ``info`` se reutiliza la última decisión de
        :meth:`select_action`, lo que mantiene compatible el flujo antiguo
        ``select_action -> store_transition``. Si tampoco hay decisión previa,
        la transición se conserva para la cabeza de valor pero no para la
        pérdida de política.
        """
        if info is None:
            cached = self._last_decision
            if cached is not None:
                cached_log_prob = float(cached.get("log_prob", 0.0))
                try:
                    current = float(torch.as_tensor(
                        action_log_prob).reshape(-1)[0].item())
                except (TypeError, ValueError, RuntimeError):
                    current = cached_log_prob
                if abs(current - cached_log_prob) < 1e-7:
                    info = cached
        if info is None:
            info = self._legacy_info(action_log_prob)

        mask = np.asarray(
            info.get("mask", np.ones(self.action_size)),
            dtype=np.float32).reshape(-1)
        if mask.size != self.action_size:
            mask = np.ones(self.action_size, dtype=np.float32)
        prior = np.asarray(
            info.get("prior", np.zeros(self.action_size)),
            dtype=np.float32).reshape(-1)
        if prior.size != self.action_size:
            prior = np.zeros(self.action_size, dtype=np.float32)

        target_index = int(info.get("target_index", -1))
        target_contexts = info.get("target_contexts")
        if target_contexts is not None and target_index >= 0:
            target_contexts = np.asarray(
                target_contexts, dtype=np.float32)
            if target_contexts.ndim != 2 or target_index >= len(target_contexts):
                target_contexts = None
                target_index = -1
            else:
                target_contexts = target_contexts.copy()
        else:
            target_contexts = None
            target_index = -1

        self.memory.append({
            "state": np.asarray(state, dtype=np.float32).reshape(-1).copy(),
            "action": int(info.get("action", 0)),
            "log_prob": float(info.get("log_prob", 0.0)),
            "reward": float(reward) * self.reward_scale,
            "value": float(info.get("value", 0.0)),
            "done": bool(done),
            "mask": mask.copy(),
            "prior": prior.copy(),
            "hidden": self._detach_hidden(info.get("hidden")),
            "on_policy": bool(info.get("on_policy", False)),
            "target_contexts": target_contexts,
            "target_index": target_index,
            "target_log_prob": float(info.get("target_log_prob", 0.0)),
        })
        self._last_decision = None

    def mark_last_transition_done(self):
        """Marca la última transición como terminal para el cálculo de GAE."""
        if self.memory:
            self.memory[-1]["done"] = True

    def compute_returns(self, rewards):
        """Retornos descontados normalizados (compatibilidad y diagnóstico)."""
        returns = []
        R = 0
        for r in reversed(rewards):
            R = r + self.gamma * R
            returns.insert(0, R)
        returns = torch.tensor(returns, dtype=torch.float32)
        if len(returns) > 1:
            returns = (returns - returns.mean()) / (returns.std() + 1e-8)
        return returns

    def compute_gae(self, rewards, values, dones):
        """Ventaja generalizada (GAE) y objetivos de valor.

        El último paso del lote no tiene siguiente estado observable, así que
        se trata como truncado. Las transiciones terminales cortan la
        propagación de la ventaja.
        """
        rewards = torch.as_tensor(rewards, dtype=torch.float32).reshape(-1)
        values = torch.as_tensor(values, dtype=torch.float32).reshape(-1)
        dones = torch.as_tensor(dones, dtype=torch.float32).reshape(-1)
        advantages = torch.zeros_like(rewards)
        last_advantage = 0.0
        for index in range(len(rewards) - 1, -1, -1):
            nonterminal = 1.0 - dones[index].item()
            next_value = values[index + 1].item() \
                if index + 1 < len(values) else 0.0
            delta = (rewards[index].item()
                     + self.gamma * next_value * nonterminal
                     - values[index].item())
            last_advantage = (
                delta + self.gamma * self.gae_lambda
                * nonterminal * last_advantage)
            advantages[index] = last_advantage
        returns = advantages + values
        return advantages, returns

    def _normalize_memory_entry(self, entry):
        if isinstance(entry, dict):
            return entry
        # Formato antiguo: (estado, log_prob, recompensa).
        state, log_prob, reward = entry
        return {
            "state": np.asarray(state, dtype=np.float32).reshape(-1),
            "action": 0,
            "log_prob": float(torch.as_tensor(log_prob).reshape(-1)[0]),
            "reward": float(reward) * self.reward_scale,
            "value": 0.0,
            "done": False,
            "mask": np.ones(self.action_size, dtype=np.float32),
            "prior": np.zeros(self.action_size, dtype=np.float32),
            "hidden": None,
            "on_policy": False,
            "target_contexts": None,
            "target_index": -1,
            "target_log_prob": 0.0,
        }

    def _stack_hidden(self, entries):
        hidden_size = self.policy_network.hidden_size
        hidden_states = []
        cell_states = []
        for entry in entries:
            hidden = entry.get("hidden")
            if isinstance(hidden, tuple) and hidden[0] is not None:
                first, second = hidden
                hidden_states.append(first.reshape(1, 1, hidden_size))
                cell_states.append(second.reshape(1, 1, hidden_size))
            else:
                hidden_states.append(torch.zeros(
                    1, 1, hidden_size, dtype=torch.float32))
                cell_states.append(torch.zeros(
                    1, 1, hidden_size, dtype=torch.float32))
        return (torch.cat(hidden_states, dim=0),
                torch.cat(cell_states, dim=0))

    def update_policy(self):
        """Actualiza la política y el crítico con PPO."""
        if not self.memory:
            return None

        entries = [self._normalize_memory_entry(entry)
                   for entry in self.memory]
        states = torch.tensor(
            np.stack([entry["state"] for entry in entries]),
            dtype=torch.float32)
        actions = torch.tensor(
            [entry["action"] for entry in entries], dtype=torch.long)
        old_log_probs = torch.tensor(
            [entry["log_prob"] for entry in entries], dtype=torch.float32)
        old_values = torch.tensor(
            [entry["value"] for entry in entries], dtype=torch.float32)
        rewards = torch.tensor(
            [entry["reward"] for entry in entries], dtype=torch.float32)
        dones = torch.tensor(
            [1.0 if entry["done"] else 0.0 for entry in entries],
            dtype=torch.float32)
        masks = torch.tensor(
            np.stack([entry["mask"] for entry in entries]),
            dtype=torch.float32)
        priors = torch.tensor(
            np.stack([entry["prior"] for entry in entries]),
            dtype=torch.float32)
        policy_mask = torch.tensor(
            [1.0 if entry["on_policy"] else 0.0 for entry in entries],
            dtype=torch.float32)
        hidden = self._stack_hidden(entries)

        # Contextos de objetivo por transicion. Solo las decisiones con mas de
        # una candidata aportan un factor de politica condicionado.
        target_contexts = []
        target_indices = []
        for entry in entries:
            contexts = entry.get("target_contexts")
            index = int(entry.get("target_index", -1))
            if (contexts is not None and len(contexts) > 1
                    and 0 <= index < len(contexts)):
                target_contexts.append(np.asarray(
                    contexts, dtype=np.float32))
                target_indices.append(index)
            else:
                target_contexts.append(None)
                target_indices.append(-1)

        advantages, returns = self.compute_gae(rewards, old_values, dones)
        if len(advantages) > 1:
            advantages = ((advantages - advantages.mean())
                          / (advantages.std() + 1e-8))

        total = len(entries)
        batch_size = max(1, min(self.ppo_batch_size, total))
        policy_losses = []
        value_losses = []
        entropies = []
        kls = []
        clip_fractions = []

        for _epoch in range(self.ppo_epochs):
            permutation = torch.randperm(total)
            for start in range(0, total, batch_size):
                batch = permutation[start:start + batch_size]
                batch_hidden = (
                    hidden[0][batch].transpose(0, 1),
                    hidden[1][batch].transpose(0, 1))
                logits, values, _, features = \
                    self.policy_network.forward_with_features(
                        states[batch], batch_hidden)
                logits = logits + priors[batch]
                logits = logits.masked_fill(masks[batch] <= 0, -1e9)
                distribution = Categorical(logits=logits)
                new_log_probs = distribution.log_prob(actions[batch])

                # La probabilidad conjunta suma la accion principal y la
                # eleccion de propiedad, igual que se guardo al decidir.
                target_log_probs = torch.zeros(
                    len(batch), dtype=new_log_probs.dtype)
                target_entropy_terms = []
                flat_contexts = []
                flat_parents = []
                flat_actions = []
                for local_index, global_index in enumerate(batch.tolist()):
                    contexts = target_contexts[global_index]
                    if contexts is None:
                        continue
                    flat_contexts.append(contexts)
                    flat_parents.extend([local_index] * len(contexts))
                    flat_actions.extend(
                        [int(actions[global_index].item())] * len(contexts))
                if flat_contexts:
                    context_tensor = torch.as_tensor(
                        np.concatenate(flat_contexts, axis=0),
                        dtype=torch.float32)
                    parent_tensor = torch.tensor(
                        flat_parents, dtype=torch.long)
                    action_tensor = torch.tensor(
                        flat_actions, dtype=torch.long)
                    target_scores = self.policy_network.score_targets(
                        features[parent_tensor], action_tensor, context_tensor)
                    offset = 0
                    for local_index, global_index in enumerate(
                            batch.tolist()):
                        contexts = target_contexts[global_index]
                        if contexts is None:
                            continue
                        count = len(contexts)
                        scores = target_scores[offset:offset + count]
                        log_probs = torch.log_softmax(scores, dim=0)
                        index = target_indices[global_index]
                        target_log_probs[local_index] = log_probs[index]
                        target_entropy_terms.append(
                            -(log_probs.exp() * log_probs).sum())
                        offset += count
                new_log_probs = new_log_probs + target_log_probs

                log_ratio = new_log_probs - old_log_probs[batch]
                ratio = torch.exp(torch.clamp(log_ratio, -20.0, 20.0))
                advantage = advantages[batch]
                surrogate_1 = ratio * advantage
                surrogate_2 = torch.clamp(
                    ratio, 1.0 - self.clip_ratio,
                    1.0 + self.clip_ratio) * advantage
                weights = policy_mask[batch]
                denominator = weights.sum().clamp(min=1.0)
                policy_loss = -(
                    torch.min(surrogate_1, surrogate_2) * weights).sum() \
                    / denominator

                value_loss = F.smooth_l1_loss(values, returns[batch])
                entropy = distribution.entropy().mean()
                if target_entropy_terms:
                    entropy = entropy + torch.stack(
                        target_entropy_terms).mean()
                loss = (policy_loss + self.value_coef * value_loss
                        - self.entropy_coef * entropy)

                self.optimizer.zero_grad()
                loss.backward()
                nn.utils.clip_grad_norm_(
                    self.policy_network.parameters(), self.max_grad_norm)
                self.optimizer.step()

                policy_losses.append(float(policy_loss.item()))
                value_losses.append(float(value_loss.item()))
                entropies.append(float(entropy.item()))
                kls.append(float(
                    ((torch.exp(log_ratio) - 1.0) - log_ratio
                     ).mean().item()))
                clip_fractions.append(float(
                    (torch.abs(ratio - 1.0) > self.clip_ratio
                     ).float().mean().item()))

        self.loss_history.append(
            float(np.mean(np.asarray(policy_losses)
                          + self.value_coef * np.asarray(value_losses))))
        self.policy_loss_history.append(float(np.mean(policy_losses)))
        self.value_loss_history.append(float(np.mean(value_losses)))
        self.entropy_history.append(float(np.mean(entropies)))
        self.kl_history.append(float(np.mean(kls)))
        self.clip_fraction_history.append(float(np.mean(clip_fractions)))
        self.rewards_history.extend(
            [entry["reward"] for entry in entries])
        self.memory = []
        return self.loss_history[-1]

    def save_model(self, filepath, **metadata):
        directory = os.path.dirname(os.path.abspath(filepath))
        os.makedirs(directory, exist_ok=True)
        checkpoint = {
            'architecture': ARCHITECTURE,
            'algorithm': 'ppo',
            'policy_network_state_dict': self.policy_network.state_dict(),
            'optimizer_state_dict': self.optimizer.state_dict(),
            'gamma': self.gamma,
            'lr': self.lr,
            'state_size': self.state_size,
            'action_size': self.action_size,
            'hidden_size': self.policy_network.hidden_size,
            'target_hidden': self.policy_network.target_hidden,
            'created_at': datetime.now().isoformat(timespec='seconds'),
            'action_prior': self.action_prior.tolist(),
            'ppo': {
                'gae_lambda': self.gae_lambda,
                'clip_ratio': self.clip_ratio,
                'entropy_coef': self.entropy_coef,
                'value_coef': self.value_coef,
                'max_grad_norm': self.max_grad_norm,
                'ppo_epochs': self.ppo_epochs,
                'ppo_batch_size': self.ppo_batch_size,
                'reward_scale': self.reward_scale,
            },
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
        hidden_size = checkpoint.get('hidden_size')
        if hidden_size is not None and \
                hidden_size != self.policy_network.hidden_size:
            print(f"Modelo con hidden_size incompatible "
                  f"({hidden_size} != {self.policy_network.hidden_size}): "
                  f"{filepath}")
            return False
        target_hidden = checkpoint.get('target_hidden')
        if target_hidden is not None and \
                target_hidden != self.policy_network.target_hidden:
            print(f"Modelo con target_hidden incompatible "
                  f"({target_hidden} != "
                  f"{self.policy_network.target_hidden}): {filepath}")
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
        ppo = checkpoint.get('ppo') or {}
        for key in ('gae_lambda', 'clip_ratio', 'entropy_coef',
                    'value_coef', 'max_grad_norm', 'reward_scale'):
            if key in ppo:
                setattr(self, key, float(ppo[key]))
        for key in ('ppo_epochs', 'ppo_batch_size'):
            if key in ppo:
                setattr(self, key, max(1, int(ppo[key])))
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
    rl_agent = MonopolyAgent(state_size=STATE_SIZE, action_size=10)
    print(f"Agente RL creado con {rl_agent.state_size} entradas y LSTM PPO")
    for episode in range(episodes):
        if episode % 100 == 0:
            print(f"Episodio {episode}/{episodes}")
    rl_agent.save_model("monopoly_agent.pth")
    print("Modelo guardado como 'monopoly_agent.pth'")
    return rl_agent


if __name__ == "__main__":
    agent = train_agents(100)
    print("Entrenamiento completado!")
