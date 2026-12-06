#!/usr/bin/env python3
"""Entrenador de agentes de Monopoly (consola).

Este script es un atajo sobre ``train_agents_visual.py``. Para control total
usa directamente:

    python train_agents_visual.py --episodes 500 --agents 4
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def main():
    print("ENTRENADOR DE AGENTES DE MONOPOLY")
    print("=" * 40)

    try:
        import torch
        print(f"PyTorch {torch.__version__} disponible.")
    except ImportError:
        print("ERROR: PyTorch no está instalado.")
        print("Instálalo con: pip install -r requirements-train.txt")
        return 1

    print("\nSelecciona el modo de entrenamiento:")
    print("1. Entrenamiento visual (interfaz gráfica)")
    print("2. Entrenamiento rápido (100 episodios, 4 agentes)")
    print("3. Entrenamiento personalizado")

    try:
        option = input("\nIngresa tu opción (1-3): ").strip()
    except (KeyboardInterrupt, EOFError):
        print("\nCancelado.")
        return 1

    if option == "1":
        from launch_training import main as launcher_main
        launcher_main()
        return 0

    if option == "2":
        from train_agents_visual import VisualTrainingEnvironment
        trainer = VisualTrainingEnvironment()
        trainer.run_training_session(episodes=100, num_agents=4)
        return 0

    if option == "3":
        from train_agents_visual import (
            VisualTrainingEnvironment,
            parse_personalities,
            parse_skills,
        )
        from game.training_env import (
            TERMINATION_FIRST_PLAYER,
            TERMINATION_TOTAL_MINUS_ONE,
        )

        try:
            episodes = int(input("Número de episodios (0 = infinito) [200]: ")
                           or "200")
            num_agents = int(input("Número de agentes (2-10) [4]: ") or "4")
            default_personality = input(
                "Personalidad por defecto [Balanceado]: "
            ).strip() or "Balanceado"
            raw_personalities = input(
                "Personalidades por agente separadas por coma "
                "(vacío = usar la de por defecto): ").strip()
            finish = input(
                "Fin del episodio (1 = quede 1 jugador, "
                "2 = primer jugador) [1]: ").strip()
            raw_skills = input(
                "Habilidades (todas, ninguna o subastas,comercio,fondos) "
                "[todas]: ").strip() or "todas"
            trade_every = int(input(
                "Intentar un trato cada N turnos [15]: ") or "15")
        except (ValueError, KeyboardInterrupt, EOFError):
            print("Entrada no válida. Usando 200 episodios y 4 agentes.")
            episodes, num_agents = 200, 4
            default_personality = "Balanceado"
            raw_personalities = ""
            finish = "1"
            raw_skills = "todas"
            trade_every = 15

        try:
            personalities = parse_personalities(
                raw_personalities, num_agents, default_personality)
        except ValueError as exc:
            print(f"Personalidades no válidas: {exc}")
            print("Se usará la personalidad por defecto.")
            personalities = None

        try:
            skills = parse_skills(raw_skills)
        except ValueError as exc:
            print(f"Habilidades no válidas: {exc}")
            print("Se usarán todas las habilidades.")
            skills = parse_skills("todas")

        termination_mode = (
            TERMINATION_FIRST_PLAYER if finish == "2"
            else TERMINATION_TOTAL_MINUS_ONE)

        trainer = VisualTrainingEnvironment()
        trainer.run_training_session(
            episodes=max(0, episodes), num_agents=num_agents,
            personality=default_personality,
            personalities=personalities,
            termination_mode=termination_mode,
            skills=skills, trade_every=max(1, trade_every))
        return 0

    print("Opción no válida.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
