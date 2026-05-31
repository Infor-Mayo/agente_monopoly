#!/usr/bin/env python3
"""
Script simplificado para entrenar agentes de Monopoly
"""

import sys
import os

# Añadir el directorio raíz al path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))


def main():
    """Función principal para entrenar agentes"""
    print("🤖 ENTRENADOR DE AGENTES DE MONOPOLY")
    print("=" * 40)

    # Verificar dependencias
    try:
        import torch
        import customtkinter as ctk
        print("✅ Dependencias verificadas")
    except ImportError as e:
        print(f"❌ Error de dependencias: {e}")
        return

    # Preguntar al usuario qué tipo de entrenamiento quiere
    print("\nSelecciona el modo de entrenamiento:")
    print("1. Entrenamiento Visual (Interfaz Gráfica)")
    print("2. Entrenamiento Rápido (Sin Interfaz)")
    print("3. Entrenamiento Personalizado")

    try:
        opcion = input("\nIngresa tu opción (1-3): ").strip()

        if opcion == "1":
            # Entrenamiento visual
            print("\n🚀 Iniciando Entrenamiento Visual...")
            from launch_training import TrainingLauncher
            launcher = TrainingLauncher()
            launcher.run()

        elif opcion == "2":
            # Entrenamiento rápido
            print("\n⚡ Iniciando Entrenamiento Rápido...")
            from train_agents_visual import main as train_main
            train_main()

        elif opcion == "3":
            # Entrenamiento personalizado
            print("\n🔧 Configuración de Entrenamiento Personalizado")

            # Obtener parámetros del usuario
            try:
                episodios = int(
                    input("Número de episodios (1-10000) [1000]: ") or "1000")
                if episodios < 1 or episodios > 10000:
                    episodios = 1000
            except ValueError:
                episodios = 1000

            try:
                velocidad = int(
                    input("Velocidad (10-1000 ms) [100]: ") or "100")
                if velocidad < 10 or velocidad > 1000:
                    velocidad = 100
            except ValueError:
                velocidad = 100

            print(f"\nConfiguración:")
            print(f"  Episodios: {episodios}")
            print(f"  Velocidad: {velocidad} ms")

            # Confirmar
            confirmar = input(
                "\n¿Confirmar y comenzar entrenamiento? (s/n): ").strip().lower()
            if confirmar in ['s', 'si', 'y', 'yes']:
                print("\n🚀 Iniciando Entrenamiento Personalizado...")
                from train_agents_visual import train_agents_with_params
                train_agents_with_params(episodes=episodios, speed=velocidad)
            else:
                print("❌ Entrenamiento cancelado")

        else:
            print("❌ Opción no válida")

    except KeyboardInterrupt:
        print("\n\n👋 Entrenamiento cancelado por el usuario")
    except Exception as e:
        print(f"\n❌ Error durante el entrenamiento: {e}")


if __name__ == "__main__":
    main()
