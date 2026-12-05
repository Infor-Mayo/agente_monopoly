#!/usr/bin/env python3
"""Punto de entrada del juego Monopoly."""

import os
import sys
from pathlib import Path

if getattr(sys, "frozen", False):
    # En un ejecutable --windowed no hay consola: evitar prints a None.
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def show_fatal_error(message):
    """Muestra un error en consola o en un cuadro de diálogo."""
    try:
        import tkinter as tk
        from tkinter import messagebox
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("Monopoly - Error", message)
        root.destroy()
    except Exception:
        print(message)
    if sys.stdin is not None and sys.stdin.isatty():
        try:
            input("Presiona Enter para salir...")
        except EOFError:
            pass


def main():
    print("Iniciando Monopoly Game...")
    print("=" * 50)
    print("¡Bienvenido al Monopoly!")

    from game.gui import MonopolyGUI

    game = MonopolyGUI()
    game.run()
    print("¡Gracias por jugar Monopoly!")


if __name__ == "__main__":
    try:
        main()
    except ImportError as error:
        show_fatal_error(f"Error al importar módulos: {error}")
        raise SystemExit(1)
    except Exception as error:
        show_fatal_error(f"Error inesperado: {error}")
        raise SystemExit(1)
