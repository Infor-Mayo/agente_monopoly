#!/usr/bin/env python3
"""
Script para iniciar fácilmente el entorno de entrenamiento visual de agentes RL
"""

import sys
import os

# Añadir el directorio raíz al path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))


def main():
    """Función principal para iniciar el entrenamiento"""
    print("🚀 Iniciando Entorno de Entrenamiento Visual de Agentes RL")
    print("=" * 60)

    # Verificar dependencias
    try:
        import customtkinter as ctk
        print("✓ CustomTkinter disponible")
    except ImportError:
        print("❌ CustomTkinter no está instalado")
        print("Por favor, instala las dependencias con: pip install -r requirements.txt")
        return

    try:
        from game.training_visualizer import TrainingVisualizer
        from game_gui import MonopolyGUI
        print("✓ Módulos de entrenamiento disponibles")
    except ImportError as e:
        print(f"❌ Error importando módulos: {e}")
        print("Asegúrate de que todos los archivos del proyecto estén presentes")
        return

    # Importar e iniciar el lanzador
    try:
        from launch_training import TrainingLauncher
        print("✓ Lanzador de entrenamiento disponible")

        print("\n🎯 Iniciando interfaz de entrenamiento...")
        launcher = TrainingLauncher()
        launcher.run()

    except ImportError as e:
        print(f"❌ Error iniciando el lanzador: {e}")
        print("Intentando ejecutar directamente el visualizador...")

        # Fallback: ejecutar directamente el visualizador
        try:
            gui = MonopolyGUI()
            gui.root.withdraw()  # Ocultar ventana principal

            trainer = TrainingVisualizer(gui)
            trainer.create_training_window()

            gui.root.mainloop()
        except Exception as e:
            print(f"❌ Error ejecutando el visualizador directamente: {e}")
            print("Por favor, ejecuta 'python launch_training.py' manualmente")


if __name__ == "__main__":
    main()
