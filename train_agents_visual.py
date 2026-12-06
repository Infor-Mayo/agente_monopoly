#!/usr/bin/env python3
"""Entrenamiento headless de agentes con las reglas reales del motor.

Uso:
    python train_agents_visual.py --episodes 100 --agents 4
    python train_agents_visual.py --episodes 100 --agents 4 --max-turns 2000
    python train_agents_visual.py --episodes 0   # infinito hasta Ctrl+C
    python train_agents_visual.py --episodes 100 --max-turns 0  # sin tope
"""

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from models import MonopolyAgent
from models.model_store import (
    COLOR_TO_NAME,
    ensure_model_dir,
    load_agent_for_color,
    model_filename,
    register_model,
)
from game.training_env import (
    PERSONALITY_NAMES,
    TERMINATION_FIRST_PLAYER,
    TERMINATION_LABELS,
    TERMINATION_TOTAL_MINUS_ONE,
    run_training_episode,
)


def parse_personalities(raw, num_agents, default="Balanceado"):
    """Convierte ``--personalities`` en un mapa nombre -> personalidad.

    Acepta una lista posicional separada por comas
    (``Balanceado,Agresivo``) o pares ``Agente_Rojo=Agresivo``.
    """
    colors = list(COLOR_TO_NAME.keys())[
        :max(2, min(int(num_agents), len(COLOR_TO_NAME)))]
    names = [f"Agente_{COLOR_TO_NAME[color]}" for color in colors]
    personalities = {name: default for name in names}
    if not raw:
        return personalities

    entries = [entry.strip() for entry in raw.split(",") if entry.strip()]
    positional = []
    named_targets = set()
    for entry in entries:
        if "=" not in entry:
            positional.append(entry)
            continue
        key, value = (part.strip() for part in entry.split("=", 1))
        target = None
        for name, color in zip(names, colors):
            aliases = {
                name.lower(),
                f"agente_{COLOR_TO_NAME[color].lower()}",
                color.lower(),
                COLOR_TO_NAME[color].lower(),
            }
            if key.lower() in aliases:
                target = name
                break
        if target is None:
            raise ValueError(f"Agente desconocido: {key}")
        personalities[target] = value
        named_targets.add(target)

    # Las posicionales completan los agentes que no fueron nombrados.
    available = [name for name in names if name not in named_targets]
    if len(positional) > len(available):
        raise ValueError(
            f"Se indicaron {len(positional)} personalidades para "
            f"{len(available)} agentes sin asignar.")
    for name, value in zip(available, positional):
        personalities[name] = value

    invalid = sorted({value for value in personalities.values()
                      if value not in PERSONALITY_NAMES})
    if invalid:
        raise ValueError(
            f"Personalidad no valida: {', '.join(invalid)}. "
            f"Opciones: {', '.join(PERSONALITY_NAMES)}")
    return personalities


class VisualTrainingEnvironment:
    """Sesion de entrenamiento por consola usando ``game.training_env``."""

    def __init__(self):
        self.training_running = False
        self.episode_count = 0
        self.max_episodes = 100
        self.training_stats = {
            "episodes_completed": 0,
            "wins": {},
            "total_rewards": 0.0,
            "reward_steps": 0,
            "losses": [],
            "agent_rewards": {},
            "net_worths": {},
            "strategies": {},
            "action_counts": {},
            "terminations": {},
        }
        self.agents = {}
        self.personality = "Balanceado"
        self.personalities = {}
        self.termination_mode = TERMINATION_TOTAL_MINUS_ONE
        self.max_turns = 2000

    def create_agents(self, num_agents=4, load_existing=False):
        colors = list(COLOR_TO_NAME.keys())
        num_agents = max(2, min(int(num_agents), len(colors)))
        self.agents = {}
        for color in colors[:num_agents]:
            name = f"Agente_{COLOR_TO_NAME[color]}"
            agent = None
            if load_existing:
                agent, _path = load_agent_for_color(color)
            if agent is None:
                agent = MonopolyAgent(state_size=20, action_size=10)
            self.agents[name] = {
                "agent": agent,
                "color": color,
                "is_rl": True,
                "personality": self.personalities.get(name, self.personality),
            }
        return self.agents

    def run_training_session(self, episodes=100, num_agents=4,
                             personality="Balanceado", load_existing=False,
                             max_turns=2000, personalities=None,
                             termination_mode=TERMINATION_TOTAL_MINUS_ONE):
        self.max_episodes = int(episodes)
        self.max_turns = max_turns or None
        self.personality = personality
        self.personalities = dict(personalities or {})
        self.termination_mode = termination_mode
        self.create_agents(num_agents, load_existing=load_existing)
        self.training_stats = {
            "episodes_completed": 0,
            "wins": {name: 0 for name in self.agents},
            "total_rewards": 0.0,
            "reward_steps": 0,
            "losses": [],
            "agent_rewards": {name: 0.0 for name in self.agents},
            "net_worths": {name: [] for name in self.agents},
            "strategies": {name: {} for name in self.agents},
            "action_counts": {name: {} for name in self.agents},
            "terminations": {},
        }
        self.episode_count = 0
        self.training_running = True

        total_label = "infinito" if self.max_episodes == 0 else str(self.max_episodes)
        turn_label = ("sin limite" if self.max_turns is None
                      else str(self.max_turns))
        print(f"Iniciando entrenamiento: {total_label} episodios, "
              f"{len(self.agents)} agentes, turnos/episodio {turn_label}")
        print("Personalidades: " + ", ".join(
            f"{name}={info['personality']}"
            for name, info in self.agents.items()))
        print("Fin del episodio: "
              + TERMINATION_LABELS.get(self.termination_mode,
                                       self.termination_mode))
        print("=" * 60)

        try:
            while self.training_running:
                if self.max_episodes and self.episode_count >= self.max_episodes:
                    break
                result = run_training_episode(
                    self.agents,
                    personality=self.personality,
                    max_turns=self.max_turns,
                    termination_mode=self.termination_mode,
                    seed=self.episode_count,
                )
                self.episode_count += 1
                self.training_stats["episodes_completed"] = self.episode_count
                winner = result["winner"]
                if winner in self.training_stats["wins"]:
                    self.training_stats["wins"][winner] += 1
                self.training_stats["total_rewards"] += sum(result["rewards"])
                self.training_stats["reward_steps"] += len(result["rewards"])
                self.training_stats["losses"].extend(result["losses"])
                self._accumulate_metrics(result)

                if (self.episode_count <= 3
                        or self.episode_count % 10 == 0
                        or self.episode_count == self.max_episodes):
                    self.display_training_progress()
                time.sleep(0.01)
        except KeyboardInterrupt:
            print("\nEntrenamiento detenido por el usuario.")
            self.training_running = False
        finally:
            self.training_running = False
            self.display_final_results()
            self.save_trained_models()

    def _accumulate_metrics(self, result):
        stats = self.training_stats
        reason = result.get("termination_reason", "fin")
        stats["terminations"][reason] = (
            stats["terminations"].get(reason, 0) + 1)
        for name in self.agents:
            stats["agent_rewards"][name] = (
                stats["agent_rewards"].get(name, 0.0)
                + result.get("agent_rewards", {}).get(name, 0.0))
            worth = result.get("net_worths", {}).get(name)
            if worth is not None:
                stats["net_worths"].setdefault(name, []).append(worth)
            strategy = result.get("strategies", {}).get(name)
            if strategy:
                strategies = stats["strategies"].setdefault(name, {})
                strategies[strategy] = strategies.get(strategy, 0) + 1
            counts = stats["action_counts"].setdefault(name, {})
            for action, count in result.get(
                    "action_counts", {}).get(name, {}).items():
                counts[action] = counts.get(action, 0) + count

    def display_training_progress(self):
        completed = max(self.episode_count, 1)
        print(f"Episodio {self.episode_count}"
              + (f"/{self.max_episodes}" if self.max_episodes else ""))
        for name, wins in sorted(self.training_stats["wins"].items(),
                                 key=lambda item: -item[1]):
            print(f"  {name}: {wins} victorias "
                  f"({wins / completed * 100:.1f}%)")
            avg_agent = (self.training_stats["agent_rewards"].get(name, 0.0)
                         / completed)
            worths = self.training_stats["net_worths"].get(name, [])
            if worths:
                print(f"    patrimonio {worths[-1]} · "
                      f"recompensa/ep {avg_agent:+.1f}")
            strategies = self.training_stats["strategies"].get(name, {})
            if strategies:
                top = max(strategies, key=strategies.get)
                print(f"    estrategia detectada: {top}")
        avg = (self.training_stats["total_rewards"]
               / max(1, self.training_stats["reward_steps"]))
        print(f"  Recompensa media por turno: {avg:.2f}")
        if self.training_stats["losses"]:
            recent = self.training_stats["losses"][-1]
            print(f"  Ultima perdida: {recent:.6f}")
        print()

    def display_final_results(self):
        print("=" * 60)
        print("RESULTADOS FINALES")
        print(f"Episodios completados: {self.episode_count}")
        avg_reward = (self.training_stats["total_rewards"]
                      / max(1, self.training_stats["reward_steps"]))
        print(f"Recompensa media por turno: {avg_reward:.2f}")
        if self.training_stats["losses"]:
            avg_loss = sum(self.training_stats["losses"]) / len(
                self.training_stats["losses"])
            print(f"Perdida media: {avg_loss:.6f}")
        terminations = self.training_stats.get("terminations", {})
        if terminations:
            labels = {
                "victoria": "victoria",
                "bancarrota_primer_jugador": "bancarrota del primer jugador",
                "limite_turnos": "limite de turnos",
                "detenido": "detenido",
                "fin": "fin",
            }
            print("Cierres de episodio: " + ", ".join(
                f"{labels.get(reason, reason)} {count}"
                for reason, count in sorted(terminations.items())))
        print("Clasificacion:")
        for i, (name, wins) in enumerate(
                sorted(self.training_stats["wins"].items(),
                       key=lambda item: -item[1]), 1):
            pct = wins / max(self.episode_count, 1) * 100
            avg_agent = (self.training_stats["agent_rewards"].get(name, 0.0)
                         / max(1, self.episode_count))
            strategies = self.training_stats["strategies"].get(name, {})
            top_strategy = (max(strategies, key=strategies.get)
                            if strategies else "Sin datos")
            print(f"  {i}. {name}: {wins} victorias ({pct:.1f}%), "
                  f"recompensa/ep {avg_agent:+.1f}, "
                  f"estrategia {top_strategy}")

    def save_trained_models(self):
        if not self.agents:
            print("No hay agentes que guardar.")
            return []
        save_dir = ensure_model_dir()
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        label = str(self.episode_count) if self.episode_count else "0"
        avg_reward = (self.training_stats["total_rewards"]
                      / max(1, self.training_stats["reward_steps"]))
        saved = []
        for name, info in self.agents.items():
            if not info.get("is_rl"):
                continue
            personality = info.get("personality") or self.personality
            filename = model_filename(
                name, label, personality, timestamp)
            path = Path(save_dir) / filename
            win_rate = (self.training_stats["wins"].get(name, 0)
                        / max(self.episode_count, 1))
            info["agent"].save_model(
                path,
                episodes=self.episode_count,
                personality=personality,
                win_rate=win_rate,
                avg_reward=avg_reward,
            )
            register_model(
                path,
                {
                    "agent": name,
                    "color": info.get("color"),
                    "episodes": self.episode_count,
                    "personality": personality,
                    "win_rate": win_rate,
                    "avg_reward": avg_reward,
                },
                model_dir=save_dir,
            )
            saved.append(path)
            print(f"Modelo guardado: {path}")
        return saved


def main():
    parser = argparse.ArgumentParser(
        description="Entrena agentes de Monopoly con el motor real.")
    parser.add_argument("--episodes", type=int, default=100,
                        help="Numero de episodios (0 = infinito).")
    parser.add_argument("--agents", type=int, default=4,
                        help="Numero de agentes (2-10).")
    parser.add_argument("--personality", default="Balanceado",
                        help="Personalidad por defecto de los agentes.")
    parser.add_argument("--personalities", default=None,
                        help="Personalidades por agente: lista separada por "
                             "comas (Balanceado,Agresivo,...) o pares "
                             "Agente_Rojo=Agresivo,Agente_Azul=Conservador.")
    parser.add_argument("--load-existing", action="store_true",
                        help="Carga el mejor modelo compatible de cada color.")
    parser.add_argument("--max-turns", type=int, default=2000,
                        help="Turnos maximos por episodio (0 = sin limite).")
    parser.add_argument("--termination", choices=[
        TERMINATION_TOTAL_MINUS_ONE, TERMINATION_FIRST_PLAYER,
    ], default=TERMINATION_TOTAL_MINUS_ONE,
        help="Fin del episodio: total_minus_one (quede 1 jugador) o "
             "first_player (quiebre el primer jugador).")
    args = parser.parse_args()

    try:
        personalities = parse_personalities(
            args.personalities, args.agents, args.personality)
    except ValueError as exc:
        parser.error(str(exc))

    trainer = VisualTrainingEnvironment()
    trainer.run_training_session(
        episodes=args.episodes,
        num_agents=args.agents,
        personality=args.personality,
        load_existing=args.load_existing,
        max_turns=args.max_turns,
        personalities=personalities,
        termination_mode=args.termination,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
