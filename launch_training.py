#!/usr/bin/env python3
"""
Lanzador del entorno de entrenamiento visual para agentes de Monopoly
"""

import sys
import os
import subprocess
from pathlib import Path

# Añadir el directorio raíz al path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

try:
    import customtkinter as ctk
    from tkinter import messagebox
except ImportError:
    print("❌ Error: CustomTkinter no está instalado.")
    print("Por favor, instala las dependencias con: pip install customtkinter")
    sys.exit(1)

try:
    from game.training_visualizer import TrainingVisualizer
    from game.gui import MonopolyGUI
    print("✓ Módulos importados correctamente")
except ImportError as e:
    print(f"❌ Error importando módulos: {e}")
    sys.exit(1)


class TrainingLauncher:
    """Lanzador del entorno de entrenamiento visual"""

    def __init__(self):
        self.setup_gui()

    def setup_gui(self):
        """Configura la interfaz gráfica del lanzador"""
        # Crear ventana principal
        self.root = ctk.CTk()
        self.root.title("🚀 Lanzador de Entrenamiento - Monopoly")
        self.root.geometry("600x400")
        self.root.configure(fg_color="#2E8B57")

        # Título
        title_label = ctk.CTkLabel(
            self.root,
            text="🚀 Entrenamiento de Agentes de Monopoly",
            font=ctk.CTkFont(size=24, weight="bold"),
            text_color="white"
        )
        title_label.pack(pady=30)

        # Descripción
        desc_label = ctk.CTkLabel(
            self.root,
            text="Entrena agentes de aprendizaje por refuerzo\npara jugar al Monopoly de forma automatizada",
            font=ctk.CTkFont(size=14),
            text_color="white",
            justify="center"
        )
        desc_label.pack(pady=10)

        # Frame principal
        main_frame = ctk.CTkFrame(self.root, fg_color="#3a9f6e")
        main_frame.pack(pady=20, padx=30, fill="both", expand=True)

        # Opciones de entrenamiento
        options_frame = ctk.CTkFrame(main_frame, fg_color="#2d7a56")
        options_frame.pack(pady=20, padx=20, fill="both", expand=True)

        ctk.CTkLabel(
            options_frame,
            text="⚙️ Opciones de Entrenamiento",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color="white"
        ).pack(pady=15)

        # Botones de acción
        buttons_frame = ctk.CTkFrame(main_frame, fg_color="#2E8B57")
        buttons_frame.pack(pady=20, padx=20, fill="x")

        # Botón para iniciar entrenamiento visual
        train_button = ctk.CTkButton(
            buttons_frame,
            text="🤖 Iniciar Entrenamiento Visual",
            command=self.launch_visual_training,
            fg_color="#4CAF50",
            hover_color="#45a049",
            font=ctk.CTkFont(size=16, weight="bold"),
            height=50
        )
        train_button.pack(pady=10, padx=20, fill="x")

        # Botón para entrenamiento en segundo plano
        background_button = ctk.CTkButton(
            buttons_frame,
            text="⚙️ Entrenamiento en Segundo Plano",
            command=self.launch_background_training,
            fg_color="#FF9800",
            hover_color="#e68900",
            font=ctk.CTkFont(size=16, weight="bold"),
            height=50
        )
        background_button.pack(pady=10, padx=20, fill="x")

        # Botón para cargar modelos existentes
        load_button = ctk.CTkButton(
            buttons_frame,
            text="📂 Cargar Modelos Existentes",
            command=self.load_existing_models,
            fg_color="#2196F3",
            hover_color="#1976D2",
            font=ctk.CTkFont(size=16, weight="bold"),
            height=50
        )
        load_button.pack(pady=10, padx=20, fill="x")

        # Información
        info_frame = ctk.CTkFrame(main_frame, fg_color="#1e5f3d")
        info_frame.pack(pady=15, padx=20, fill="x")

        ctk.CTkLabel(
            info_frame,
            text="💡 Consejo: El entrenamiento visual muestra el progreso en tiempo real\n"
                 "mientras que el entrenamiento en segundo plano es más eficiente",
            font=ctk.CTkFont(size=12),
            text_color="white",
            justify="center"
        ).pack(pady=10, padx=10)

    def launch_visual_training(self):
        """Abre el juego y su ventana de entrenamiento real."""
        try:
            # Destruir el lanzador para no tener dos raices Tkinter.
            self.root.destroy()
            gui = MonopolyGUI()
            trainer = TrainingVisualizer(gui)
            trainer.create_training_window()
            gui.run()
        except Exception as e:
            messagebox.showerror(
                "Error",
                f"No se pudo iniciar el entrenamiento visual:\n{str(e)}"
            )

    def launch_background_training(self):
        """Lanza el entrenador real en una consola aparte."""
        script = Path(__file__).resolve().parent / "train_agents_visual.py"
        if not script.is_file():
            messagebox.showerror(
                "Error", f"No se encontro {script.name}.")
            return
        command = [sys.executable, str(script), "--episodes", "100",
                   "--agents", "4"]
        try:
            flags = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
            subprocess.Popen(command, cwd=str(script.parent),
                             creationflags=flags)
            messagebox.showinfo(
                "Entrenamiento iniciado",
                "Se abrio una consola con el entrenamiento real.\n"
                "Al terminar, los modelos se guardaran en agents/.")
        except OSError as exc:
            messagebox.showerror(
                "Error", f"No se pudo iniciar el entrenamiento:\n{exc}")

    def load_existing_models(self):
        """Muestra los modelos compatibles y como cargarlos."""
        try:
            from models.model_store import describe_models
            description = describe_models()
        except Exception as exc:
            description = f"No se pudieron leer los modelos: {exc}"
        messagebox.showinfo(
            "Modelos disponibles",
            description + "\n\nPara usarlos, configura un jugador como "
            "'Agente RL' en el juego principal.")

    def run(self):
        """Ejecuta el lanzador"""
        self.root.mainloop()


def main():
    """Función principal"""
    print("🚀 Iniciando Lanzador de Entrenamiento de Agentes de Monopoly...")

    # Configurar tema de CustomTkinter
    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("blue")

    # Crear y ejecutar el lanzador
    launcher = TrainingLauncher()
    launcher.run()


if __name__ == "__main__":
    main()
