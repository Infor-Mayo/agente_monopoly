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
        try:
            episodes = int(input("Número de episodios (0 = infinito) [200]: ")
                           or "200")
            num_agents = int(input("Número de agentes (2-6) [4]: ") or "4")
        except (ValueError, KeyboardInterrupt, EOFError):
            print("Entrada no válida. Usando 200 episodios y 4 agentes.")
            episodes, num_agents = 200, 4

        from train_agents_visual import VisualTrainingEnvironment
        trainer = VisualTrainingEnvironment()
        trainer.run_training_session(
            episodes=max(0, episodes), num_agents=num_agents)
        return 0

    print("Opción no válida.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
