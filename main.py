#!/usr/bin/env python3
"""
Monopoly Game - Punto de entrada principal
Ejecuta la aplicación de escritorio del Monopoly
"""

import sys
import os

# Agregar el directorio actual al path para importar módulos
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from game_gui import MonopolyGUI
    
    def main():
        """Función principal del juego"""
        print("Iniciando Monopoly Game...")
        print("=" * 50)
        print("¡Bienvenido al Monopoly!")
        print("Aplicación de escritorio creada con Python y Tkinter")
        print("=" * 50)
        
        # Crear y ejecutar la interfaz gráfica
        game = MonopolyGUI()
        game.run()
        
        print("¡Gracias por jugar Monopoly!")

    if __name__ == "__main__":
        main()
        
except ImportError as e:
    print(f"Error al importar módulos: {e}")
    print("Asegúrate de que todos los archivos estén en el mismo directorio")
    input("Presiona Enter para salir...")
except Exception as e:
    print(f"Error inesperado: {e}")
    input("Presiona Enter para salir...")
