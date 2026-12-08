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

from models import STATE_SIZE, MonopolyAgent
from models.model_store import (
    COLOR_TO_NAME,
    ensure_model_dir,
    load_agent_for_color,
    load_latest_agent_for_color,
    model_filename,
    parse_model_filename,
    register_model,
)
from game.training_checkpoint import (
    latest_training_episode,
    load_training_state,
    save_training_state,
)
from game.negotiation import normalize_skills
from game.training_env import (
    PERSONALITY_NAMES,
    TERMINATION_FIRST_PLAYER,
    TERMINATION_LABELS,
    TERMINATION_TOTAL_MINUS_ONE,
    run_training_episode,
)


SKILL_ALIASES = {
    "subastas": "auctions",
    "subasta": "auctions",
    "auctions": "auctions",
    "comercio": "trading",
    "tratos": "trading",
    "trading": "trading",
    "fondos": "fund_management",
    "gestion": "fund_management",
    "fund_management": "fund_management",
}


def parse_skills(raw):
    """Convierte ``--skills`` en el mapa de habilidades del entorno."""
    if not raw:
        return normalize_skills()
    entries = [entry.strip().lower() for entry in str(raw).split(",")
               if entry.strip()]
    if not entries or entries[0] in ("ninguna", "none", "no"):
        return normalize_skills({
            "auctions": False, "trading": False,
            "fund_management": False})
    if entries[0] in ("todas", "all", "si", "yes"):
        return normalize_skills()

    selected = {"auctions": False, "trading": False,
                "fund_management": False}
    for entry in entries:
        key = SKILL_ALIASES.get(entry)
        if key is None:
            raise ValueError(
                f"Habilidad no valida: {entry}. Opciones: subastas, "
                "comercio, fondos o todas.")
        selected[key] = True
    return normalize_skills(selected)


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
            "skill_metrics": {},
        }
        self.agents = {}
        self.personality = "Balanceado"
        self.personalities = {}
        self.termination_mode = TERMINATION_TOTAL_MINUS_ONE
        self.skills = normalize_skills()
        self.trade_every = 15
        self.exploration = 0.0
        self.build_exploration = 0.0
        self.max_turns = 2000
        self.episode_offset = 0
        self.save_every = 50

    def create_agents(self, num_agents=4, load_existing=False,
                      load_latest=False):
        colors = list(COLOR_TO_NAME.keys())
        num_agents = max(2, min(int(num_agents), len(colors)))
        self.agents = {}
        for color in colors[:num_agents]:
            name = f"Agente_{COLOR_TO_NAME[color]}"
            agent = None
            path = None
            if load_latest:
                agent, path = load_latest_agent_for_color(color)
            elif load_existing:
                agent, path = load_agent_for_color(color)
            if agent is None:
                agent = MonopolyAgent(state_size=STATE_SIZE, action_size=10)
            personality = self.personalities.get(name, self.personality)
            if path is not None and name not in self.personalities:
                parsed = parse_model_filename(path)
                if parsed and parsed.get("personality"):
                    personality = parsed["personality"]
                    self.personalities[name] = personality
            self.agents[name] = {
                "agent": agent,
                "color": color,
                "is_rl": True,
                "personality": personality,
                "model_path": str(path) if path is not None else None,
            }
        return self.agents

    def _total_episodes(self):
        return self.episode_offset + self.episode_count

    def _load_state(self):
        return load_training_state()

    def _save_state(self, model_dir=None):
        if not self.agents:
            return None
        total = self._total_episodes()
        return save_training_state({
            "episode": total,
            "num_agents": len(self.agents),
            "wins": dict(self.training_stats.get("wins", {})),
            "agent_rewards": dict(
                self.training_stats.get("agent_rewards", {})),
            "total_rewards": float(
                self.training_stats.get("total_rewards", 0.0)),
            "reward_steps": int(
                self.training_stats.get("reward_steps", 0)),
            "personalities": {
                name: info.get("personality") or self.personality
                for name, info in self.agents.items()},
            "termination_mode": self.termination_mode,
            "save_every": self.save_every,
            "skills": dict(self.skills),
            "trade_every": self.trade_every,
            "exploration": self.exploration,
            "build_exploration": self.build_exploration,
            "skill_metrics": {
                name: dict(metrics)
                for name, metrics in
                self.training_stats.get("skill_metrics", {}).items()},
        }, model_dir=model_dir)

    def _restore_state(self, state):
        wins = state.get("wins") or {}
        rewards = state.get("agent_rewards") or {}
        for name in self.agents:
            self.training_stats["wins"][name] = int(wins.get(name, 0))
            self.training_stats["agent_rewards"][name] = float(
                rewards.get(name, 0.0))
            self.training_stats["skill_metrics"].setdefault(name, {})
        saved_skills = state.get("skill_metrics") or {}
        for name, metrics in saved_skills.items():
            if name not in self.training_stats["skill_metrics"]:
                continue
            target = self.training_stats["skill_metrics"][name]
            for key, value in (metrics or {}).items():
                if key == "cash":
                    target[key] = value
                else:
                    target[key] = target.get(key, 0) + value
        self.training_stats["total_rewards"] = float(
            state.get("total_rewards", 0.0))
        self.training_stats["reward_steps"] = int(
            state.get("reward_steps", 0))
        self.training_stats["episodes_completed"] = self.episode_offset

    def run_training_session(self, episodes=100, num_agents=4,
                             personality="Balanceado", load_existing=False,
                             max_turns=2000, personalities=None,
                             termination_mode=TERMINATION_TOTAL_MINUS_ONE,
                             resume=True, save_every=25, skills=None,
                             trade_every=15, exploration=0.0,
                             build_exploration=0.0):
        self.max_episodes = int(episodes)
        self.max_turns = max_turns or None
        self.personality = personality
        self.personalities = dict(personalities or {})
        self.termination_mode = termination_mode
        self.skills = normalize_skills(skills)
        self.trade_every = max(1, int(trade_every or 1))
        self.exploration = max(0.0, min(1.0, float(exploration or 0.0)))
        self.build_exploration = max(
            0.0, min(1.0, float(build_exploration or 0.0)))
        self.save_every = max(0, int(save_every))

        resume_models = bool(resume and not load_existing)
        state = self._load_state() if resume_models else {}
        if resume_models and not self.personalities:
            # Al reanudar, conservamos las personalidades de la sesión previa.
            self.personalities = dict(state.get("personalities") or {})

        self.create_agents(num_agents, load_existing=load_existing,
                           load_latest=resume_models)
        loaded_any = any(
            info.get("model_path") for info in self.agents.values())
        if resume_models and not loaded_any:
            print("No hay checkpoints compatibles con el estado rico de "
                  f"{STATE_SIZE} features; se inicia una sesión nueva.")
            state = {}
            resume_models = False

        self.episode_offset = 0
        if resume_models:
            stored = int(state.get("episode") or 0)
            # El estado de la sesión manda; el escaneo de checkpoints es solo
            # un respaldo cuando no hay estado (puede haber modelos antiguos
            # de otras sesiones con números de episodio más altos).
            self.episode_offset = (
                stored if stored > 0 else latest_training_episode())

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
            "skill_metrics": {name: {} for name in self.agents},
        }
        self.episode_count = 0
        if state and self.episode_offset:
            self._restore_state(state)
        if not resume_models:
            # Una sesión nueva invalida el estado anterior para que una
            # interrupción no reanude por error la partida vieja.
            self._save_state()
        self.training_running = True

        total_label = "infinito" if self.max_episodes == 0 else str(self.max_episodes)
        turn_label = ("sin limite" if self.max_turns is None
                      else str(self.max_turns))
        if self.episode_offset:
            print(f"Reanudando desde el episodio {self.episode_offset} "
                  f"(autoguardado cada {self.save_every or 'fin'} episodios).")
        print(f"Iniciando entrenamiento: {total_label} episodios, "
              f"{len(self.agents)} agentes, turnos/episodio {turn_label}")
        print("Personalidades: " + ", ".join(
            f"{name}={info['personality']}"
            for name, info in self.agents.items()))
        print("Fin del episodio: "
              + TERMINATION_LABELS.get(self.termination_mode,
                                       self.termination_mode))
        active_skills = [label for key, label in (
            ("auctions", "subastas"), ("trading", "comercio"),
            ("fund_management", "gestion de fondos"))
            if self.skills.get(key)]
        print("Habilidades: " + (", ".join(active_skills) or "ninguna")
              + f" · trato cada {self.trade_every} turnos")
        if self.exploration:
            print(f"Exploracion: {self.exploration:.0%} de acciones "
                  "legales al azar")
        if self.build_exploration:
            print(f"Exploracion de construccion: "
                  f"{self.build_exploration:.0%} de turnos legales")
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
                    skills=self.skills,
                    trade_every=self.trade_every,
                    exploration=self.exploration,
                    build_exploration=self.build_exploration,
                    seed=self.episode_offset + self.episode_count,
                )
                self.episode_count += 1
                self.training_stats["episodes_completed"] = (
                    self._total_episodes())
                winner = result["winner"]
                if winner in self.training_stats["wins"]:
                    self.training_stats["wins"][winner] += 1
                self.training_stats["total_rewards"] += sum(result["rewards"])
                self.training_stats["reward_steps"] += len(result["rewards"])
                self.training_stats["losses"].extend(result["losses"])
                self._accumulate_metrics(result)

                if self.save_every and self.episode_count % self.save_every == 0:
                    total = self._total_episodes()
                    print(f"\nAutoguardado en el episodio {total}...")
                    self.save_trained_models(label=total)
                    self._save_state()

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
            self._save_state()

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
            skill_target = stats["skill_metrics"].setdefault(name, {})
            for key, value in result.get(
                    "skill_metrics", {}).get(name, {}).items():
                if key == "cash":
                    skill_target[key] = value
                else:
                    skill_target[key] = skill_target.get(key, 0) + value

    def display_training_progress(self):
        total = self._total_episodes()
        completed = max(total, 1)
        if self.episode_offset:
            print(f"Episodio {total} "
                  f"(esta sesion: {self.episode_count}"
                  + (f"/{self.max_episodes}" if self.max_episodes else "")
                  + ")")
        else:
            print(f"Episodio {total}"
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
            skills = self.training_stats["skill_metrics"].get(name, {})
            if skills.get("auctions_entered") or skills.get("trades_proposed"):
                print(
                    f"    subastas {skills.get('auctions_won', 0)}/"
                    f"{skills.get('auctions_entered', 0)} · "
                    f"tratos {skills.get('trades_accepted', 0)}/"
                    f"{skills.get('trades_proposed', 0)} · "
                    f"colores por trato "
                    f"{skills.get('monopolies_via_trade', 0)}")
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
        print(f"Episodios completados: {self._total_episodes()}")
        if self.episode_offset:
            print(f"  (esta sesion: {self.episode_count}, "
                  f"reanudado desde {self.episode_offset})")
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
        total_episodes = max(self._total_episodes(), 1)
        print("Clasificacion:")
        for i, (name, wins) in enumerate(
                sorted(self.training_stats["wins"].items(),
                       key=lambda item: -item[1]), 1):
            pct = wins / total_episodes * 100
            avg_agent = (self.training_stats["agent_rewards"].get(name, 0.0)
                         / total_episodes)
            strategies = self.training_stats["strategies"].get(name, {})
            top_strategy = (max(strategies, key=strategies.get)
                            if strategies else "Sin datos")
            print(f"  {i}. {name}: {wins} victorias ({pct:.1f}%), "
                  f"recompensa/ep {avg_agent:+.1f}, "
                  f"estrategia {top_strategy}")
            skills = self.training_stats["skill_metrics"].get(name, {})
            if skills:
                print(
                    f"     subastas ganadas "
                    f"{skills.get('auctions_won', 0)}/"
                    f"{skills.get('auctions_entered', 0)} · "
                    f"tratos aceptados "
                    f"{skills.get('trades_accepted', 0)}/"
                    f"{skills.get('trades_proposed', 0)} "
                    f"(recibidos {skills.get('trades_received', 0)}) · "
                    f"monopolios por trato "
                    f"{skills.get('monopolies_via_trade', 0)} · "
                    f"fondos reunidos ${skills.get('funds_raised', 0)}")

    def save_trained_models(self, label=None):
        if not self.agents:
            print("No hay agentes que guardar.")
            return []
        save_dir = ensure_model_dir()
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        total = self._total_episodes()
        label = str(label if label is not None else total)
        if not total:
            label = "0"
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
                        / max(total, 1))
            info["agent"].save_model(
                path,
                episodes=total,
                personality=personality,
                win_rate=win_rate,
                avg_reward=avg_reward,
            )
            register_model(
                path,
                {
                    "agent": name,
                    "color": info.get("color"),
                    "episodes": total,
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
                        help="Carga el mejor modelo compatible de cada color "
                             "y empieza una sesion nueva con esos pesos.")
    parser.add_argument("--fresh", action="store_true",
                        help="Ignora el progreso guardado y empieza de cero.")
    parser.add_argument("--save-every", type=int, default=25,
                        help="Guarda estado y modelos cada N episodios "
                             "(0 = solo al terminar).")
    parser.add_argument("--max-turns", type=int, default=2000,
                        help="Turnos maximos por episodio (0 = sin limite).")
    parser.add_argument("--termination", choices=[
        TERMINATION_TOTAL_MINUS_ONE, TERMINATION_FIRST_PLAYER,
    ], default=TERMINATION_TOTAL_MINUS_ONE,
        help="Fin del episodio: total_minus_one (quede 1 jugador) o "
             "first_player (quiebre el primer jugador).")
    parser.add_argument("--skills", default="todas",
                        help="Habilidades avanzadas: todas, ninguna o lista "
                             "con subastas, comercio y fondos.")
    parser.add_argument("--trade-every", type=int, default=15,
                        help="Cada cuantos turnos se intenta un intercambio.")
    parser.add_argument("--exploration", type=float, default=0.0,
                        help="Probabilidad (0-1) de probar una accion legal "
                             "al azar durante el entrenamiento.")
    parser.add_argument("--build-exploration", type=float, default=0.0,
                        help="Probabilidad (0-1) de forzar construir cuando "
                             "es legal; acelera el aprendizaje de casas.")
    args = parser.parse_args()

    try:
        skills = parse_skills(args.skills)
    except ValueError as exc:
        parser.error(str(exc))
    trade_every = max(1, int(args.trade_every or 1))
    exploration = max(0.0, min(1.0, float(args.exploration or 0.0)))
    build_exploration = max(
        0.0, min(1.0, float(args.build_exploration or 0.0)))

    personalities = None
    if args.personalities:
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
        resume=not args.fresh,
        save_every=args.save_every,
        skills=skills,
        trade_every=trade_every,
        exploration=exploration,
        build_exploration=build_exploration,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
