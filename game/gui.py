#!/usr/bin/env python3
"""
Interfaz gráfica para el juego Monopoly
"""

import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox
import random
from .engine import MonopolyGame, Player, Property, PropertyType
from .data import BOARD_PROPERTIES
from .board_renderer import BoardRenderer
from .settings import Settings
from .trading import TradeError, execute_trade
from .actions import (
    ACTION_BUY,
    apply_action,
    get_legal_actions,
    normalize_action,
)

# Intentar importar modelos de agentes RL
try:
    from models import MonopolyAgent
    from models.model_store import load_agent_for_color
    RL_AGENT_AVAILABLE = True
except ImportError:
    RL_AGENT_AVAILABLE = False
    print("Advertencia: No se pudieron cargar los modelos de agentes RL")

# Intentar importar visualizador de entrenamiento
try:
    from .training_visualizer import TrainingVisualizer
    TRAINING_AVAILABLE = True
except ImportError:
    TRAINING_AVAILABLE = False
    print("Advertencia: No se pudo cargar el visualizador de entrenamiento")

# Configurar tema de CustomTkinter
ctk.set_appearance_mode("light")  # Modes: "System" (standard), "Dark", "Light"
# Themes: "blue" (standard), "green", "dark-blue"
ctk.set_default_color_theme("blue")


class MonopolyGUI:
    def __init__(self):
        self.root = ctk.CTk()
        self.root.title("Monopoly - Juego de Mesa")

        # Adaptar el tamaño inicial a la pantalla para que el tablero y los
        # controles quepan también en portátiles de 1366x768.
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        self.board_size = max(560, min(750, screen_height - 240))
        window_width = min(1400, max(1000, screen_width - 60))
        window_height = min(900, max(640, screen_height - 90))
        self.root.geometry(f"{window_width}x{window_height}")
        self.root.minsize(960, 620)
        self.root.configure(fg_color="#2E8B57")

        self.game = MonopolyGame()
        self.settings = Settings()
        self.last_dice_roll = (0, 0)
        self.animate_dice = bool(self.settings.get("animate_dice", True))
        self.animation_speed = int(self.settings.get("animation_speed", 200))
        self.model_dir = str(self.settings.get("model_dir") or "")
        self.training_visualization_enabled = False
        self._training_active = False
        self._agent_turn_scheduled = False
        self._agent_turn_active = False
        self._game_generation = 0
        self._game_over_shown = False
        self.setup_ui()

    def setup_ui(self):
        """Configura la interfaz de usuario"""
        # Frame principal
        scroll_frame = ctk.CTkFrame(self.root, fg_color="#2E8B57")
        scroll_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Frame del tablero (izquierda)
        self.board_frame = ctk.CTkFrame(
            scroll_frame, fg_color="white", border_width=2)
        self.board_frame.pack(side=tk.LEFT, padx=(0, 10))

        # Canvas del tablero
        self.board_canvas = tk.Canvas(
            self.board_frame,
            width=self.board_size,
            height=self.board_size,
            bg="#2E8B57"
        )
        self.board_canvas.pack(padx=5, pady=5)
        self.renderer = BoardRenderer(self.board_canvas, self.board_size)

        # Frame de log (entre tablero y controles, oculto por defecto)
        from .ui_theme import BG_DARK
        self.log_frame = ctk.CTkFrame(scroll_frame, fg_color=BG_DARK)
        self.log_header = ctk.CTkFrame(self.log_frame, fg_color=BG_DARK)
        self.log_header.pack(pady=(6, 2), padx=8, fill="x")
        ctk.CTkLabel(self.log_header, text="LOG DE ACCIONES",
                     font=ctk.CTkFont(size=13, weight="bold"),
                     text_color="#00ff88").pack()
        self.log_textbox = ctk.CTkTextbox(
            self.log_frame, font=ctk.CTkFont(family="Consolas", size=10),
            fg_color="#0a1a0a", text_color="#00ff88", width=280
        )
        self.log_textbox.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)
        self.log_visible = False

        # Frame de controles (derecha). Es desplazable para que todos los
        # botones sigan accesibles en ventanas bajas.
        self.control_frame = ctk.CTkScrollableFrame(
            scroll_frame, fg_color="#2E8B57", width=330,
            scrollbar_button_color="#1e5f3d",
            scrollbar_button_hover_color="#2d7a56")
        self.control_frame.pack(side=tk.RIGHT, fill=tk.Y)
        control_frame = self.control_frame

        # Panel de información del juego
        self.setup_game_info_panel(control_frame)

        # Panel de controles
        self.setup_control_panel(control_frame)

        # Panel de jugadores
        self.setup_players_panel(control_frame)

        # Dibujar el tablero inicial
        self.draw_board()

    def setup_game_info_panel(self, parent):
        """Configura el panel de información del juego"""
        info_frame = ctk.CTkFrame(parent, fg_color="#2E8B57", border_width=2)
        info_frame.pack(fill=tk.X, pady=(0, 10))

        # Título del panel
        title_label = ctk.CTkLabel(info_frame, text="Información del Juego",
                                   font=ctk.CTkFont(size=14, weight="bold"),
                                   text_color="white")
        title_label.pack(pady=(10, 5))

        self.turn_label = ctk.CTkLabel(info_frame, text="Turno: Configurando juego...",
                                       text_color="white",
                                       font=ctk.CTkFont(size=12, weight="bold"))
        self.turn_label.pack(pady=5)

        self.dice_label = ctk.CTkLabel(info_frame, text="Dados: - -",
                                       text_color="white",
                                       font=ctk.CTkFont(size=10))
        self.dice_label.pack(pady=2)

    def setup_control_panel(self, parent):
        """Configura el panel de controles"""
        control_frame = ctk.CTkFrame(
            parent, fg_color="#2E8B57", border_width=2)
        control_frame.pack(fill=tk.X, pady=(0, 10))

        # Título del panel
        title_label = ctk.CTkLabel(control_frame, text="Controles",
                                   font=ctk.CTkFont(size=14, weight="bold"),
                                   text_color="white")
        title_label.pack(pady=(10, 5))

        # Botón para configurar jugadores
        self.setup_button = ctk.CTkButton(
            control_frame,
            text="Configurar Jugadores",
            command=self.setup_players,
            fg_color="#4CAF50",
            hover_color="#45a049",
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.setup_button.pack(pady=5, padx=10, fill=tk.X)

        # Botón para reiniciar la partida sin cerrar la aplicación
        self.new_game_button = ctk.CTkButton(
            control_frame,
            text="Nuevo Juego",
            command=self.new_game,
            fg_color="#607D8B",
            hover_color="#455A64",
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.new_game_button.pack(pady=5, padx=10, fill=tk.X)

        # Botón para lanzar dados
        self.roll_button = ctk.CTkButton(
            control_frame,
            text="Lanzar Dados",
            command=self.roll_dice,
            fg_color="#FF9800",
            hover_color="#e68900",
            font=ctk.CTkFont(size=12, weight="bold"),
            state="disabled"
        )
        self.roll_button.pack(pady=5, padx=10, fill=tk.X)

        # Botón para terminar turno
        self.end_turn_button = ctk.CTkButton(
            control_frame,
            text="Terminar Turno",
            command=self.end_turn,
            fg_color="#F44336",
            hover_color="#d32f2f",
            font=ctk.CTkFont(size=12, weight="bold"),
            state="disabled"
        )
        self.end_turn_button.pack(pady=5, padx=10, fill=tk.X)

        # Botón para construir casas
        self.build_button = ctk.CTkButton(
            control_frame,
            text="Construir Casa/Hotel",
            command=self.build_house_dialog,
            fg_color="#9C27B0",
            hover_color="#7B1FA2",
            font=ctk.CTkFont(size=12, weight="bold"),
            state="disabled"
        )
        self.build_button.pack(pady=5, padx=10, fill=tk.X)

        # Botón para vender casas/hoteles
        self.sell_button = ctk.CTkButton(
            control_frame,
            text="Vender Casa/Hotel",
            command=self.sell_house_dialog,
            fg_color="#7B1FA2",
            hover_color="#6A1B9A",
            font=ctk.CTkFont(size=12, weight="bold"),
            state="disabled"
        )
        self.sell_button.pack(pady=5, padx=10, fill=tk.X)

        # Botón para hipotecar
        self.mortgage_button = ctk.CTkButton(
            control_frame,
            text="Gestionar Hipotecas",
            command=self.mortgage_dialog,
            fg_color="#607D8B",
            hover_color="#455A64",
            font=ctk.CTkFont(size=12, weight="bold"),
            state="disabled"
        )
        self.mortgage_button.pack(pady=5, padx=10, fill=tk.X)

        # Botón para intercambiar propiedades
        self.trade_button = ctk.CTkButton(
            control_frame,
            text="🔄 Intercambiar Propiedades",
            command=self.trade_dialog,
            fg_color="#FF9800",
            hover_color="#e68900",
            font=ctk.CTkFont(size=12, weight="bold"),
            state="disabled"
        )
        self.trade_button.pack(pady=5, padx=10, fill=tk.X)

        # Botón de Opciones/Ajustes
        self.options_button = ctk.CTkButton(
            control_frame,
            text="⚙️ Opciones",
            command=self.show_options,
            fg_color="#9E9E9E",
            hover_color="#757575",
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.options_button.pack(pady=5, padx=10, fill=tk.X)

        # Botón de Entrenamiento de Agentes (solo si está disponible)
        if TRAINING_AVAILABLE:
            self.training_button = ctk.CTkButton(
                control_frame,
                text="🤖 Entrenar Agentes",
                command=self.launch_training_visualizer,
                fg_color="#2196F3",
                hover_color="#1976D2",
                font=ctk.CTkFont(size=12, weight="bold")
            )
            self.training_button.pack(pady=5, padx=10, fill=tk.X)

        # Botón de Log (siempre visible)
        self.log_toggle_btn = ctk.CTkButton(
            control_frame,
            text="📋 Mostrar Log",
            command=self._toggle_log_panel,
            fg_color="#1B5E20",
            hover_color="#2E7D32",
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.log_toggle_btn.pack(pady=5, padx=10, fill=tk.X)

    def setup_players_panel(self, parent):
        """Configura el panel de información de jugadores"""
        from .ui_theme import BG_DARK

        self.players_frame = ctk.CTkFrame(parent, fg_color=BG_DARK)
        self.players_frame.pack(fill=tk.BOTH, expand=True)

        header = ctk.CTkFrame(self.players_frame, fg_color=BG_DARK)
        header.pack(pady=(6, 2), padx=8, fill="x")
        ctk.CTkLabel(header, text="JUGADORES",
                     font=ctk.CTkFont(size=13, weight="bold"),
                     text_color="#FFD700").pack()

        self.scrollable_frame = ctk.CTkScrollableFrame(
            self.players_frame, fg_color=BG_DARK)
        self.scrollable_frame.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)

    def draw_board(self):
        self.renderer.draw_board()
        p = self.renderer.params
        self.board_params = {
            'canvas_size': p['margin'] * 2 + p['board'],
            'margin': p['margin'],
            'board_size': p['board'],
            'corner_size': p['corner'],
            'property_width': p['pw']
        }
        self._draw_owner_indicators()

    def _draw_owner_indicators(self):
        for pos, prop in self.game.properties.items():
            if prop.owner:
                self.renderer.draw_owner_indicator(pos, prop.owner.color)

    def new_game(self):
        """Reinicia la partida y deja la app lista para configurar otra."""
        if self._training_active:
            messagebox.showwarning(
                "Entrenamiento en curso",
                "Detén el entrenamiento antes de iniciar una partida nueva.")
            return
        if self.game.game_started and self.game.players:
            if not messagebox.askyesno(
                    "Nuevo Juego", "¿Reiniciar la partida actual?"):
                return

        self._game_generation += 1
        self._game_over_shown = False
        self._agent_turn_scheduled = False
        self._agent_turn_active = False
        self.last_dice_roll = (0, 0)
        self.game.reset()

        self.turn_label.configure(text="Turno: Configurando juego...")
        self.dice_label.configure(text="Dados: - -")
        self.draw_board()
        self.draw_players_on_board()
        self.update_players_display()
        self.setup_button.configure(state="normal")
        self.roll_button.configure(state="disabled")
        self.end_turn_button.configure(state="disabled")
        for button in (self.build_button, self.sell_button,
                       self.mortgage_button, self.trade_button):
            button.configure(state="disabled")

    def setup_players(self):
        """Configura los jugadores del juego con interfaz mejorada"""
        # Crear ventana de diálogo personalizada
        dialog = ctk.CTkToplevel(self.root)
        dialog.title("⚽ Configuración de Jugadores y Agentes")
        # Aumentado para acomodar mejor los controles
        dialog.geometry("700x600")
        dialog.configure(fg_color="#2E8B57")
        dialog.transient(self.root)
        dialog.grab_set()

        # Título
        title_label = ctk.CTkLabel(
            dialog,
            text="🎲 Configuración de Jugadores - Monopoly",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color="white"
        )
        title_label.pack(pady=20)

        # Frame para número de jugadores
        num_frame = ctk.CTkFrame(dialog, fg_color="#3a9f6e")
        num_frame.pack(pady=10, padx=30, fill="x")

        ctk.CTkLabel(
            num_frame,
            text="Número de jugadores (2-10):",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="white"
        ).pack(side="left", padx=20, pady=10)

        num_players_var = tk.IntVar(
            value=max(2, min(10, int(self.settings.get("last_num_players", 2)))))
        num_spinbox = ctk.CTkOptionMenu(
            num_frame,
            values=["2", "3", "4", "5", "6", "7", "8", "9", "10"],
            variable=num_players_var,
            fg_color="#4CAF50",
            button_color="#45a049",
            font=ctk.CTkFont(size=14, weight="bold"),
            width=100
        )
        num_spinbox.pack(side="right", padx=20, pady=10)

        # Frame para nombres de jugadores
        names_frame = ctk.CTkScrollableFrame(
            dialog,
            fg_color="#3a9f6e",
            height=300  # Aumentado para mejor visualización
        )
        names_frame.pack(pady=10, padx=30, fill="both", expand=True)

        player_entries = []
        player_type_vars = []  # Para seleccionar humano/agente
        colors = ["red", "blue", "green", "yellow", "purple", "orange"]
        color_names = ["Rojo 🔴", "Azul 🔵", "Verde 🟢",
                       "Amarillo 🟡", "Púrpura 🟣", "Naranja 🟠"]

        # Tipos de jugador disponibles
        player_types = ["Humano", "Agente RL"]

        # Colores y nombres extendidos para más jugadores
        extended_colors = colors + ["pink", "brown", "cyan", "magenta"]
        extended_color_names = color_names + \
            ["Rosa 🩷", "Marrón 🟤", "Celeste 🩵", "Magenta 🟣"]

        for i in range(10):  # Aumentado a 10 jugadores
            player_frame = ctk.CTkFrame(names_frame, fg_color="#2d7a56")
            # Aumentado pady para mejor espaciado
            player_frame.pack(pady=8, padx=10, fill="x")

            # Color y nombre
            color_label = ctk.CTkLabel(
                player_frame,
                text=extended_color_names[i] if i < len(
                    extended_color_names) else f"Color {i+1}",
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color="white",
                width=120
            )
            color_label.pack(side="left", padx=10, pady=8)

            entry = ctk.CTkEntry(
                player_frame,
                placeholder_text=f"Jugador {i+1}",
                font=ctk.CTkFont(size=12),
                width=200  # Reducido para acomodar el combobox
            )
            entry.pack(side="left", padx=10, pady=8)
            player_entries.append(entry)

            # Tipo de jugador (Humano/Agente)
            type_var = tk.StringVar(value="Humano")
            type_combo = ctk.CTkComboBox(
                player_frame,
                values=player_types,
                variable=type_var,
                font=ctk.CTkFont(size=11),
                width=150,
                state="readonly"
            )
            type_combo.pack(side="right", padx=10, pady=8)
            player_type_vars.append(type_var)

        # Checkbox para animación de dados
        anim_var = tk.BooleanVar(value=self.animate_dice)
        anim_check = ctk.CTkCheckBox(
            dialog,
            text="🎲 Activar animación de dados",
            variable=anim_var,
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="white",
            fg_color="#4CAF50",
            hover_color="#45a049"
        )
        anim_check.pack(pady=10)

        # Frame para botones
        button_frame = ctk.CTkFrame(dialog, fg_color="#2E8B57")
        button_frame.pack(pady=15)

        def on_start():
            num = int(num_players_var.get())
            self._game_generation += 1
            self._agent_turn_scheduled = False
            self._agent_turn_active = False
            self._game_over_shown = False
            self.last_dice_roll = (0, 0)
            self.game.reset()
            self.game.players = []
            self.dice_label.configure(text="Dados: - -")

            model_warnings = []

            for i in range(num):
                name = player_entries[i].get().strip()
                if not name:
                    name = f"Jugador {i+1}"

                # Determinar tipo de jugador
                player_type = player_type_vars[i].get()
                is_human = player_type == "Humano"
                is_rl_agent = player_type == "Agente RL"

                # Usar colores extendidos
                player_color = extended_colors[i] if i < len(
                    extended_colors) else f"color{i}"
                player = Player(name=name, color=player_color,
                                is_human=is_human)

                if is_rl_agent:
                    try:
                        if not RL_AGENT_AVAILABLE:
                            raise ImportError("PyTorch no está disponible")
                        rl_agent, model_path = load_agent_for_color(
                            player_color, self.model_dir or None)
                        if rl_agent is None:
                            rl_agent = MonopolyAgent(
                                state_size=20, action_size=10)
                            model_warnings.append(
                                f"{name}: no hay modelo compatible, "
                                f"se usará un agente nuevo.")
                        player.rl_agent_model = rl_agent
                        player.model_path = str(model_path) if model_path else None
                        player.is_rl_agent = True
                    except Exception as e:
                        model_warnings.append(
                            f"{name}: no se pudo cargar el agente RL ({e}). "
                            f"Se jugará como humano.")
                        player.is_human = True

                self.game.players.append(player)

            self.animate_dice = anim_var.get()
            self.settings.set("animate_dice", self.animate_dice)
            self.settings.set("last_num_players", num)
            self.settings.save()
            self.game.game_started = True
            self.game.current_player_index = 0

            self.update_players_display()
            self.draw_board()
            self.draw_players_on_board()
            self.update_turn_display()

            # Habilitar controles según el tipo de jugador inicial
            self.setup_button.configure(state="disabled")
            self.build_button.configure(state="normal")
            self.sell_button.configure(state="normal")
            self.mortgage_button.configure(state="normal")
            self.trade_button.configure(state="normal")
            self.end_turn_button.configure(state="disabled")
            self.roll_button.configure(state="disabled")

            dialog.destroy()

            if self.game.players and not self.game.players[0].is_human:
                self._schedule_agent_turn()
            else:
                self.roll_button.configure(state="normal")

            if model_warnings:
                self.root.after(
                    150,
                    lambda: messagebox.showwarning(
                        "Agentes RL",
                        "\n".join(model_warnings[:6])))

        def on_cancel():
            dialog.destroy()

        start_button = ctk.CTkButton(
            button_frame,
            text="▶️ Iniciar Juego",
            command=on_start,
            fg_color="#4CAF50",
            hover_color="#45a049",
            font=ctk.CTkFont(size=14, weight="bold"),
            width=150,
            height=40
        )
        start_button.pack(side="left", padx=10)

        cancel_button = ctk.CTkButton(
            button_frame,
            text="❌ Cancelar",
            command=on_cancel,
            fg_color="#F44336",
            hover_color="#d32f2f",
            font=ctk.CTkFont(size=14, weight="bold"),
            width=150,
            height=40
        )
        cancel_button.pack(side="right", padx=10)

        dialog.wait_window()

    def update_players_display(self):
        """Actualiza la visualización de los jugadores: solo nombre, color y dinero"""
        if not hasattr(self, '_player_widgets'):
            self._player_widgets = []

        widgets = self._player_widgets

        while len(widgets) < len(self.game.players):
            pw = {'active': True}
            pw['frame'] = ctk.CTkFrame(self.scrollable_frame, corner_radius=6)
            pw['frame'].pack(fill=tk.X, pady=2, padx=4)

            pw['name'] = ctk.CTkLabel(pw['frame'], font=ctk.CTkFont(size=12, weight="bold"))
            pw['name'].pack(pady=(4, 0))

            pw['money'] = ctk.CTkLabel(pw['frame'], font=ctk.CTkFont(size=11, weight="bold"))
            pw['money'].pack(pady=(0, 1))

            pw['detail'] = ctk.CTkLabel(pw['frame'], font=ctk.CTkFont(size=9))
            pw['detail'].pack(pady=(0, 4))
            widgets.append(pw)

        while len(widgets) > len(self.game.players):
            pw = widgets.pop()
            pw['frame'].destroy()

        for i, player in enumerate(self.game.players):
            pw = widgets[i]
            is_current = i == self.game.current_player_index
            bg_color = player.color if not is_current else self.darken_color(player.color)

            pw['frame'].configure(fg_color=bg_color)
            border_width = 3 if is_current else 1
            pw['frame'].configure(border_width=border_width, border_color="white" if is_current else bg_color)
            turn_indicator = "► " if is_current else "  "

            status = ""
            if player.bankrupt:
                status = " 💀"
            elif player.in_jail:
                status = " 🔒"

            pw['name'].configure(text=turn_indicator + player.name + status, text_color="white")

            money_color = "#00FF00" if player.money > 500 else "#FFD700" if player.money > 200 else "#FF6B6B"
            pw['money'].configure(text=f"💰 ${player.money}", text_color=money_color)

            houses = sum(p.houses for p in player.properties)
            net_worth = self.game.get_net_worth(player)
            pw['detail'].configure(
                text=f"🏠 {len(player.properties)} props · {houses} casas · neto ${net_worth}",
                text_color="#DDDDDD")

    def darken_color(self, color: str) -> str:
        """Oscurece un color para el efecto de turno actual"""
        color_map = {
            "red": "#8B0000",
            "blue": "#00008B",
            "green": "#006400",
            "yellow": "#B8860B",
            "purple": "#4B0082",
            "orange": "#FF8C00"
        }
        return color_map.get(color, color)

    def update_turn_display(self):
        """Actualiza la visualización del turno actual"""
        if self.game.players:
            current_player = self.game.players[self.game.current_player_index]
            jail_status = " (EN CÁRCEL)" if current_player.in_jail else ""
            self.turn_label.configure(
                text=f"Turno: {current_player.name}{jail_status}")

    # ------------------------------------------------------------------
    # Control de turnos automáticos de agentes
    # ------------------------------------------------------------------
    def _active_players(self):
        return [p for p in self.game.players if not p.bankrupt]

    def _disable_game_controls(self):
        for name in ("setup_button", "roll_button", "end_turn_button",
                     "build_button", "sell_button", "mortgage_button",
                     "trade_button"):
            button = getattr(self, name, None)
            if button is not None:
                button.configure(state="disabled")

    def _enable_human_controls(self):
        for name in ("build_button", "sell_button", "mortgage_button",
                     "trade_button"):
            button = getattr(self, name, None)
            if button is not None:
                button.configure(state="normal")
        self.roll_button.configure(state="normal")
        self.end_turn_button.configure(state="disabled")

    def _schedule_agent_turn(self, delay=450):
        """Programa el turno del agente actual sin bloquear la UI."""
        if self._training_active or self._game_over_shown:
            return
        if not self.game.players or not self.game.game_started:
            return
        if self._agent_turn_scheduled or self._agent_turn_active:
            return
        if self.game.current_player_index >= len(self.game.players):
            return
        player = self.game.players[self.game.current_player_index]
        if player.is_human:
            self._enable_human_controls()
            return

        self._agent_turn_scheduled = True
        generation = self._game_generation
        index = self.game.current_player_index
        self._disable_game_controls()
        self.root.after(
            delay, lambda: self._begin_agent_turn(generation, index))

    def _begin_agent_turn(self, generation, index):
        self._agent_turn_scheduled = False
        if generation != self._game_generation:
            return
        if self._training_active or self._game_over_shown:
            return
        if not self.game.players or index != self.game.current_player_index:
            return
        player = self.game.players[index]
        if player.bankrupt:
            self._advance_turn()
            return
        if player.is_human:
            self._enable_human_controls()
            return

        self._agent_turn_active = True
        self.roll_dice_for_agent(player)

    def _finish_agent_turn(self, player):
        """Aplica la acción del modelo y cede el turno."""
        self._agent_turn_active = False
        if self._training_active or self._game_over_shown:
            return
        if not self.game.players:
            return
        if self.game.players[self.game.current_player_index] is not player:
            return
        if player.bankrupt:
            self._advance_turn()
            return

        self._perform_agent_action(player)
        self.update_players_display()
        self.draw_players_on_board()
        self.check_victory()
        if not self._game_over_shown:
            self._advance_turn()

    def _perform_agent_action(self, player):
        """Usa el modelo para construir/hipotecar/vender tras el movimiento."""
        legal = [a for a in get_legal_actions(self.game, player)
                 if a != ACTION_BUY]
        if not legal:
            return
        model = getattr(player, "rl_agent_model", None)
        if model is None:
            return
        try:
            state = model.get_state_representation(self.game, player)
            action, _ = model.select_action(state, legal)
            success, description = apply_action(self.game, player, action)
            if success:
                self.append_training_log(f"{player.name}: {description}")
        except Exception as exc:
            print(f"Error aplicando acción del agente {player.name}: {exc}")

    def _advance_turn(self):
        """Avanza al siguiente jugador activo y programa su turno."""
        if not self.game.players or self._training_active:
            return
        self._agent_turn_active = False
        self._agent_turn_scheduled = False

        if self._game_over_shown:
            return
        if len(self._active_players()) <= 1:
            self.check_victory()
            return

        total = len(self.game.players)
        for _ in range(total):
            self.game.current_player_index = (
                self.game.current_player_index + 1) % total
            if not self.game.players[self.game.current_player_index].bankrupt:
                break

        self.update_turn_display()
        self.dice_label.configure(text="Dados: - -")
        self.end_turn_button.configure(state="disabled")
        self.roll_button.configure(state="disabled")
        self.draw_players_on_board()
        self.update_players_display()

        current = self.game.players[self.game.current_player_index]
        if current.is_human:
            self._enable_human_controls()
        else:
            self._disable_game_controls()
            self._schedule_agent_turn()

    def roll_dice(self):
        """Lanza los dados y mueve al jugador"""
        if (self._training_active or self._game_over_shown
                or not self.game.players or not self.game.game_started):
            return
        current_player = self.game.players[self.game.current_player_index]

        # Si es un agente, jugar automáticamente
        if not current_player.is_human:
            self._schedule_agent_turn(0)
            return

        # Deshabilitar botones durante la animación
        self.roll_button.configure(state="disabled")

        if self.animate_dice:
            # Animación de dados
            self.animate_dice_roll(current_player)
        else:
            # Sin animación, movimiento directo
            dice1 = random.randint(1, 6)
            dice2 = random.randint(1, 6)
            self.process_dice_result(current_player, dice1, dice2)

    def roll_dice_for_agent(self, player):
        if (self._training_active or self._game_over_shown
                or not self.game.players
                or self.game.players[self.game.current_player_index] is not player):
            return
        dice1 = random.randint(1, 6)
        dice2 = random.randint(1, 6)

        is_doubles = dice1 == dice2
        self.dice_label.configure(
            text=f"Dados: {dice1} + {dice2} = {dice1 + dice2}" + (" (DOBLES!)" if is_doubles else ""))

        self.roll_button.configure(state="disabled")
        self.process_dice_result(player, dice1, dice2)

    def end_turn_for_agent(self):
        """Termina el turno automáticamente para un agente"""
        if self._training_active or self._game_over_shown:
            return
        if not self.game.players:
            return
        player = self.game.players[self.game.current_player_index]
        if player.is_human:
            return
        self._finish_agent_turn(player)

    def _get_state_for_agent(self, player):
        if hasattr(player, 'rl_agent_model') and player.rl_agent_model:
            return player.rl_agent_model.get_state_representation(self.game, player)
        if RL_AGENT_AVAILABLE:
            from models import MonopolyAgent
            agent = MonopolyAgent(state_size=20, action_size=10)
            return agent.get_state_representation(self.game, player)
        return None

    def animate_dice_roll(self, player):
        """Anima el lanzamiento de dados"""
        animation_steps = 15
        current_step = [0]

        def animate_step():
            if current_step[0] < animation_steps:
                # Generar números aleatorios para la animación
                d1 = random.randint(1, 6)
                d2 = random.randint(1, 6)
                self.dice_label.configure(
                    text=f"🎲 Dados: {d1} + {d2} = {d1 + d2}")
                current_step[0] += 1
                self.root.after(50, animate_step)
            else:
                # Resultado final
                dice1 = random.randint(1, 6)
                dice2 = random.randint(1, 6)
                self.process_dice_result(player, dice1, dice2)

        animate_step()

    def process_dice_result(self, current_player, dice1, dice2):
        """Procesa el resultado de los dados y mueve al jugador"""
        total = dice1 + dice2
        self.last_dice_roll = (dice1, dice2)

        is_doubles = dice1 == dice2
        self.dice_label.configure(
            text=f"🎲 Dados: {dice1} + {dice2} = {total}" + (" (¡DOBLES!)" if is_doubles else ""))

        # Verificar si está en la cárcel
        if current_player.in_jail:
            self.handle_jail_turn(current_player, dice1, dice2)
            return

        # Mover jugador progresivamente
        old_position = current_player.position
        new_position = (current_player.position + total) % 40

        # Movimiento progresivo casilla por casilla
        self.move_player_animated(
            current_player, old_position, new_position, total)

    def move_player_animated(self, player, old_pos, new_pos, steps):
        """Mueve al jugador de forma animada casilla por casilla"""
        current_step = [0]
        current_position = [old_pos]

        def move_step():
            if current_step[0] < steps:
                current_position[0] = (current_position[0] + 1) % 40
                player.position = current_position[0]
                self.draw_players_on_board()
                current_step[0] += 1
                # Usar velocidad configurable
                self.root.after(self.animation_speed, move_step)
            else:
                # Movimiento completado
                self.finish_player_movement(player, old_pos, new_pos)

        move_step()

    def finish_player_movement(self, player, old_pos, new_pos):
        """Finaliza el movimiento del jugador y procesa la casilla"""
        # Verificar si pasó por la Salida
        if new_pos < old_pos:
            player.money += 200
            if player.is_human:
                messagebox.showinfo(
                    "¡Salida!", f"{player.name} pasó por la Salida y recibió $200")
            else:
                self.append_training_log(
                    f"{player.name}: PASA POR SALIDA +$200")

        # Verificar si cayó en "Ir a la Cárcel"
        if player.position == 30:
            self.game.send_to_jail(player)
            if player.is_human:
                messagebox.showwarning(
                    "¡A la Cárcel!", f"{player.name} fue enviado a la cárcel")
            self.update_players_display()
            self.draw_players_on_board()
            self.update_turn_display()
            if player.is_human:
                self.end_turn_button.configure(state="normal")
            else:
                self.root.after(350, lambda: self._finish_agent_turn(player))
            return

        # Procesar la casilla donde cayó
        self.process_landing(
            player, self.last_dice_roll[0] + self.last_dice_roll[1])

        self.update_players_display()
        self.draw_players_on_board()

        # Verificar victoria
        self.check_victory()

        if self._game_over_shown:
            return
        if player.is_human:
            self.end_turn_button.configure(state="normal")
        else:
            self.root.after(350, lambda: self._finish_agent_turn(player))

    def process_landing(self, player: Player, dice_roll: int):
        """Procesa las acciones cuando un jugador cae en una casilla"""
        position = player.position

        if position == 30:
            self.game.send_to_jail(player)
            if player.is_human:
                messagebox.showwarning(
                    "¡A la Cárcel!", f"{player.name} fue enviado a la cárcel")
            return

        # Verificar si es una propiedad
        property_obj = self.game.get_property_at_position(position)

        if property_obj:
            if property_obj.owner is None:
                # Propiedad disponible para comprar
                self.offer_property_purchase(player, property_obj)
            elif property_obj.owner != player:
                # Pagar alquiler
                self.pay_rent_to_owner(player, property_obj, dice_roll)
        else:
            # Procesar casillas especiales
            self.process_special_square(player, position)

    def offer_property_purchase(self, player: Player, property_obj: Property):
        if property_obj.owner is not None:
            return

        if not player.is_human:
            legal = get_legal_actions(self.game, player)
            should_buy = ACTION_BUY in legal and player.money >= property_obj.price
            model = getattr(player, 'rl_agent_model', None)
            if model is not None:
                try:
                    state = model.get_state_representation(self.game, player)
                    action, _ = model.select_action(state, legal)
                    should_buy = (normalize_action(action) == ACTION_BUY
                                  and ACTION_BUY in legal)
                except Exception as exc:
                    print(f"Error consultando agente {player.name}: {exc}")
            if should_buy and self.game.can_buy_property(player, property_obj.position):
                if self.game.buy_property(player, property_obj.position):
                    self.update_players_display()
                    self._draw_owner_indicators()
            else:
                self._start_auction(property_obj)
            return

        dialog = ctk.CTkToplevel(self.root)
        dialog.title("💰 Comprar Propiedad")
        dialog.geometry("450x350")
        dialog.configure(fg_color="#2E8B57")
        dialog.transient(self.root)
        dialog.grab_set()

        ctk.CTkLabel(dialog, text="🏠 Propiedad Disponible",
                     font=ctk.CTkFont(size=20, weight="bold"),
                     text_color="white").pack(pady=15)
        frame = ctk.CTkFrame(dialog, fg_color="#3a9f6e")
        frame.pack(pady=10, padx=20, fill="both", expand=True)
        ctk.CTkLabel(frame, text=property_obj.name,
                     font=ctk.CTkFont(size=16, weight="bold"),
                     text_color="#FFD700").pack(pady=10)
        ctk.CTkLabel(frame, text=f"Precio: ${property_obj.price}",
                     font=ctk.CTkFont(size=14), text_color="white").pack(pady=5)
        ctk.CTkLabel(frame, text=f"Tu dinero: ${player.money}",
                     font=ctk.CTkFont(size=14),
                     text_color="white" if player.money >= property_obj.price else "#FF6B6B").pack(pady=5)

        result = [False]
        def buy():
            if self.game.can_buy_property(player, property_obj.position) and self.game.buy_property(player, property_obj.position):
                self.update_players_display()
                self._draw_owner_indicators()
                result[0] = True
            dialog.destroy()
        def decline():
            result[0] = False
            dialog.destroy()

        btn_frame = ctk.CTkFrame(dialog, fg_color="#2E8B57")
        btn_frame.pack(pady=15)
        ctk.CTkButton(btn_frame, text="✅ Comprar", command=buy,
                      fg_color="#4CAF50", font=ctk.CTkFont(size=13, weight="bold"),
                      width=120, height=35,
                      state="normal" if player.money >= property_obj.price else "disabled"
                      ).pack(side="left", padx=8)
        ctk.CTkButton(btn_frame, text="❌ Subastar", command=decline,
                      fg_color="#FF9800", font=ctk.CTkFont(size=13, weight="bold"),
                      width=120, height=35).pack(side="right", padx=8)
        dialog.wait_window()

        if not result[0] and property_obj.owner is None:
            self._start_auction(property_obj)

    def pay_rent_to_owner(self, player: Player, property_obj: Property,
                          dice_roll: int, multiplier: int = 1):
        """Paga el alquiler al dueño de la propiedad.

        Para agentes se resuelve sin diálogos modales; para humanos se
        mantiene el diálogo informativo.
        """
        rent = self.game.calculate_rent(property_obj) * max(1, multiplier)

        if property_obj.property_type == PropertyType.UTILITY:
            rent *= max(1, dice_roll)

        if rent <= 0:
            return

        if not player.is_human:
            if player.money >= rent:
                self.game.pay_rent(player, property_obj, dice_roll,
                                   multiplier=multiplier)
            else:
                self.game.bankrupt_player(player, property_obj.owner)
            self.update_players_display()
            self.draw_players_on_board()
            self.check_victory()
            return

        if rent > 0:
            # Crear diálogo personalizado para pago de alquiler
            dialog = ctk.CTkToplevel(self.root)
            dialog.title("💰 Pago de Alquiler")
            dialog.geometry("450x350")
            dialog.configure(fg_color="#2E8B57")
            dialog.transient(self.root)
            dialog.grab_set()

            # Título
            title = ctk.CTkLabel(
                dialog,
                text="💰 Pago de Alquiler",
                font=ctk.CTkFont(size=20, weight="bold"),
                text_color="white"
            )
            title.pack(pady=15)

            # Frame de información
            info_frame = ctk.CTkFrame(dialog, fg_color="#3a9f6e")
            info_frame.pack(pady=10, padx=20, fill="both", expand=True)

            # Información de la propiedad
            prop_info = ctk.CTkLabel(
                info_frame,
                text=f"🏠 Propiedad: {property_obj.name}",
                font=ctk.CTkFont(size=14, weight="bold"),
                text_color="white"
            )
            prop_info.pack(pady=10)

            # Dueño
            owner_info = ctk.CTkLabel(
                info_frame,
                text=f"👤 Dueño: {property_obj.owner.name}",
                font=ctk.CTkFont(size=13),
                text_color="yellow"
            )
            owner_info.pack(pady=5)

            # Inquilino
            tenant_info = ctk.CTkLabel(
                info_frame,
                text=f"👤 Inquilino: {player.name}",
                font=ctk.CTkFont(size=13),
                text_color="lightblue"
            )
            tenant_info.pack(pady=5)

            # Separador
            separator = ctk.CTkFrame(info_frame, height=2, fg_color="white")
            separator.pack(pady=10, padx=30, fill="x")

            # Monto del alquiler
            rent_label = ctk.CTkLabel(
                info_frame,
                text=f"💵 Alquiler a pagar: ${rent}",
                font=ctk.CTkFont(size=16, weight="bold"),
                text_color="#FFD700"
            )
            rent_label.pack(pady=10)

            # Dinero disponible
            money_label = ctk.CTkLabel(
                info_frame,
                text=f"💰 Tu dinero: ${player.money}",
                font=ctk.CTkFont(size=13),
                text_color="white" if player.money >= rent else "#FF6B6B"
            )
            money_label.pack(pady=5)

            # Dinero después del pago
            remaining = player.money - rent
            remaining_label = ctk.CTkLabel(
                info_frame,
                text=f"📉 Después del pago: ${remaining}",
                font=ctk.CTkFont(size=13),
                text_color="#90EE90" if remaining >= 0 else "#FF4444"
            )
            remaining_label.pack(pady=5)

            # Mensaje de advertencia si no tiene suficiente
            if player.money < rent:
                warning = ctk.CTkLabel(
                    info_frame,
                    text="⚠️ NO TIENES SUFICIENTE DINERO - BANCARROTA",
                    font=ctk.CTkFont(size=12, weight="bold"),
                    text_color="#FF4444"
                )
                warning.pack(pady=10)

            # Botón de aceptar
            def on_accept():
                dialog.destroy()

                # Realizar el pago una sola vez con las reglas del motor.
                if not self.game.pay_rent(player, property_obj, dice_roll,
                                          multiplier=multiplier):
                    messagebox.showerror(
                        "🚫 Bancarrota",
                        f"{player.name} no puede pagar el alquiler de ${rent}.\n¡Ha caído en bancarrota!"
                    )
                    self.game.bankrupt_player(player, property_obj.owner)
                self.update_players_display()
                self.draw_players_on_board()
                self.check_victory()

            accept_btn = ctk.CTkButton(
                dialog,
                text="💸 Pagar Alquiler",
                command=on_accept,
                fg_color="#4CAF50" if player.money >= rent else "#F44336",
                hover_color="#45a049" if player.money >= rent else "#d32f2f",
                font=ctk.CTkFont(size=14, weight="bold"),
                width=200,
                height=40
            )
            accept_btn.pack(pady=15)

            dialog.wait_window()

    def process_special_square(self, player: Player, position: int):
        if position in BOARD_PROPERTIES:
            square_data = BOARD_PROPERTIES[position]
            square_type = square_data["type"]

            if square_type == "tax":
                tax_amount = square_data["amount"]
                player.money -= tax_amount
                if player.money < 0:
                    self.game.bankrupt_player(player, None)
                if player.is_human:
                    messagebox.showinfo("Impuesto",
                                        f"{player.name} paga ${tax_amount} de impuestos")
                self.update_players_display()
                self.draw_players_on_board()
                self.check_victory()

            elif square_type == "chance":
                card = self.game.draw_chance_card(player)
                old_pos = player.position
                message = self.game.process_card_action(player, card)
                self._show_card_dialog(player, "SUERTE", card, message)
                if player.bankrupt:
                    self.game.bankrupt_player(player, None)
                    self.update_players_display()
                    self.draw_players_on_board()
                    self.check_victory()
                    return
                self.update_players_display()
                self.draw_players_on_board()
                if player.position != old_pos and player.position not in (10, 30):
                    dice_roll = sum(self.last_dice_roll) or 7
                    multiplier = (card.get("multiplier", 1)
                                  if card.get("action") == "move_to_nearest"
                                  else 1)
                    self._process_card_landing(
                        player, old_pos, player.position,
                        dice_roll=dice_roll, multiplier=multiplier)

            elif square_type == "community_chest":
                card = self.game.draw_community_chest_card(player)
                old_pos = player.position
                message = self.game.process_card_action(player, card)
                self._show_card_dialog(player, "CAJA DE COMUNIDAD", card, message)
                if player.bankrupt:
                    self.game.bankrupt_player(player, None)
                    self.update_players_display()
                    self.draw_players_on_board()
                    self.check_victory()
                    return
                self.update_players_display()
                self.draw_players_on_board()
                if player.position != old_pos and player.position not in (10, 30):
                    dice_roll = sum(self.last_dice_roll) or 7
                    self._process_card_landing(
                        player, old_pos, player.position,
                        dice_roll=dice_roll)

    def _show_card_dialog(self, player, card_type, card, message):
        if not player.is_human:
            return
        dialog = ctk.CTkToplevel(self.root)
        dialog.title(f"🎴 {card_type}")
        dialog.geometry("500x350")
        dialog.configure(fg_color="#2E8B57")
        dialog.transient(self.root)
        dialog.grab_set()
        color = "#FF8C00" if card_type == "SUERTE" else "#4A90D9"
        ctk.CTkLabel(dialog, text=f"🎴 {card_type}",
                     font=ctk.CTkFont(size=20, weight="bold"),
                     text_color=color).pack(pady=15)
        ctk.CTkFrame(dialog, fg_color=color, height=3).pack(fill="x", padx=40)
        ctk.CTkLabel(dialog, text=card.get("text", ""),
                     font=ctk.CTkFont(size=14),
                     text_color="white", wraplength=400,
                     justify="center").pack(pady=20, padx=20, fill="both", expand=True)
        def on_close():
            if hasattr(player, 'position') and player.position == 10:
                pass
            dialog.destroy()
        ctk.CTkButton(dialog, text="OK", command=on_close,
                      fg_color=color, font=ctk.CTkFont(size=14, weight="bold"),
                      width=120).pack(pady=15)
        dialog.wait_window()

    def _process_card_landing(self, player, old_pos, new_pos,
                              dice_roll=0, multiplier=1):
        prop = self.game.get_property_at_position(new_pos)
        if prop:
            if prop.owner is None:
                self.offer_property_purchase(player, prop)
            elif prop.owner != player and not prop.mortgaged:
                self.pay_rent_to_owner(
                    player, prop, dice_roll or sum(self.last_dice_roll) or 7,
                    multiplier=multiplier)

    def draw_players_on_board(self):
        self.board_canvas.delete("house")
        for position, prop in self.game.properties.items():
            if prop.houses > 0:
                self.renderer.draw_houses(position, prop.houses)
        self.renderer.draw_players(self.game.players)

    def get_board_position(self, position):
        cx, cy = self.renderer._get_center(position)
        return cx - 7, cy - 7

    def end_turn(self):
        """Termina el turno del jugador actual y avanza al siguiente."""
        self._advance_turn()

    def _handle_agent_jail(self, player, dice1, dice2):
        """Política simple de cárcel para agentes, sin diálogos."""
        if player.get_out_of_jail_cards > 0:
            success, msg = self.game.try_leave_jail(
                player, dice1, dice2, use_card=True)
        elif player.money >= 50 and player.jail_turns >= 2:
            success, msg = self.game.try_leave_jail(
                player, dice1, dice2, pay_fine=True)
        else:
            success, msg = self.game.try_leave_jail(player, dice1, dice2)

        if player.bankrupt:
            self.game.bankrupt_player(player, None)
            self.update_players_display()
            self.draw_players_on_board()
            self.check_victory()
            if not self._game_over_shown:
                self._advance_turn()
            return

        self.append_training_log(f"{player.name}: CÁRCEL - {msg}")

        if success:
            old_position = player.position
            player.position = (player.position + dice1 + dice2) % 40
            if player.position < old_position:
                player.money += 200
            if player.position == 30:
                self.game.send_to_jail(player)
            else:
                self.process_landing(player, dice1 + dice2)

        self.update_players_display()
        self.draw_players_on_board()
        self.update_turn_display()
        self.check_victory()

        if self._game_over_shown:
            return
        if success:
            self.root.after(350, lambda: self._finish_agent_turn(player))
        else:
            self._advance_turn()

    def handle_jail_turn(self, player: Player, dice1: int, dice2: int):
        """Maneja el turno de un jugador en la cárcel"""
        if not player.is_human:
            self._handle_agent_jail(player, dice1, dice2)
            return

        from .ui_theme import (BG_DARK, BG_MID, TEXT_GOLD,
                              BTN_GREEN, BTN_GREEN_HOVER, BTN_RED,
                              BTN_RED_HOVER, BTN_BLUE, BTN_BLUE_HOVER,
                              DIALOG_JAIL_SIZE)

        options = []
        options.append(("Lanzar dados (intentar dobles)", "dice"))
        if player.money >= 50:
            options.append(("Pagar $50 de multa", "pay"))
        if player.get_out_of_jail_cards > 0:
            options.append((f"Usar carta ({player.get_out_of_jail_cards} disponible(s))", "card"))

        message = f"{player.name} está en la cárcel (turno {player.jail_turns + 1}/3)\n\n¿Qué deseas hacer?"

        dialog = ctk.CTkToplevel(self.root)
        dialog.title("Cárcel")
        dialog.geometry(DIALOG_JAIL_SIZE)
        dialog.configure(fg_color=BG_DARK)
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(False, False)

        header_frame = ctk.CTkFrame(dialog, fg_color=BG_MID, corner_radius=8)
        header_frame.pack(pady=(15, 5), padx=20, fill="x")
        ctk.CTkLabel(header_frame, text="🔒 CÁRCEL",
                     font=ctk.CTkFont(size=18, weight="bold"),
                     text_color=TEXT_GOLD).pack(pady=(10, 2))
        ctk.CTkLabel(header_frame, text=message,
                     font=ctk.CTkFont(size=12),
                     text_color="white", wraplength=380,
                     justify="center").pack(pady=(2, 10))

        choice = tk.StringVar(value="dice")

        btn_frame = ctk.CTkFrame(dialog, fg_color=BG_DARK)
        btn_frame.pack(pady=10, padx=20, fill="x")

        for text, val in options:
            fg = BTN_GREEN if val == "dice" else BTN_BLUE if val == "card" else BTN_RED
            hov = BTN_GREEN_HOVER if val == "dice" else BTN_BLUE_HOVER if val == "card" else BTN_RED_HOVER
            ctk.CTkButton(btn_frame, text=text,
                          command=lambda v=val: (choice.set(v), dialog.destroy()),
                          fg_color=fg, hover_color=hov,
                          font=ctk.CTkFont(size=12, weight="bold"),
                          height=38, corner_radius=6).pack(pady=4, fill="x", padx=10)

        dialog.wait_window()

        pay_fine = choice.get() == "pay"
        use_card = choice.get() == "card"

        if use_card:
            player.get_out_of_jail_cards -= 1
            player.in_jail = False
            player.jail_turns = 0
            messagebox.showinfo("Saliste de la Cárcel",
                                "Usaste tu carta para salir de la cárcel")
            old_position = player.position
            player.position = (player.position + dice1 + dice2) % 40
            if player.position < old_position:
                player.money += 200
                messagebox.showinfo(
                    "¡Salida!", f"{player.name} pasó por la Salida y recibió $200")
            self.process_landing(player, dice1 + dice2)
        else:
            success, msg = self.game.try_leave_jail(
                player, dice1, dice2, pay_fine)

            if success:
                messagebox.showinfo("¡Libre!", msg)
                # Si salió, se mueve
                if not player.in_jail:
                    old_position = player.position
                    player.position = (player.position + dice1 + dice2) % 40
                    if player.position < old_position:
                        player.money += 200
                        messagebox.showinfo(
                            "¡Salida!", f"{player.name} pasó por la Salida y recibió $200")
                    self.process_landing(player, dice1 + dice2)
            else:
                messagebox.showwarning("Aún en la cárcel", msg)

        self.update_players_display()
        self.draw_players_on_board()
        self.update_turn_display()
        self.check_victory()

        self.end_turn_button.configure(state="normal")
        self.roll_button.configure(state="disabled")

    def build_house_dialog(self):
        """Diálogo para construir casas/hoteles"""
        from .ui_theme import (BG_DARK, BG_MID, TEXT_GOLD, TEXT_DIM,
                              BTN_PURPLE, BTN_PURPLE_HOVER, BTN_RED, BTN_RED_HOVER,
                              DIALOG_BUILD_SIZE)

        current_player = self.game.players[self.game.current_player_index]

        buildable = [p for p in current_player.properties
                     if self.game.can_build_house(current_player, p)]

        if not buildable:
            messagebox.showinfo("Construir",
                                "No tienes propiedades donde puedas construir.\n\n" +
                                "Necesitas poseer todos los terrenos de un grupo de color.")
            return

        dialog = ctk.CTkToplevel(self.root)
        dialog.title("Construir Casa/Hotel")
        dialog.geometry(DIALOG_BUILD_SIZE)
        dialog.configure(fg_color=BG_DARK)
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(False, False)

        header_frame = ctk.CTkFrame(dialog, fg_color=BG_MID, corner_radius=8)
        header_frame.pack(pady=(12, 5), padx=15, fill="x")
        ctk.CTkLabel(header_frame, text="CONSTRUIR CASA / HOTEL",
                     font=ctk.CTkFont(size=16, weight="bold"),
                     text_color=TEXT_GOLD).pack(pady=(8, 2))
        ctk.CTkLabel(header_frame, text="Selecciona una propiedad para construir",
                     font=ctk.CTkFont(size=11),
                     text_color=TEXT_DIM).pack(pady=(0, 8))

        scroll = ctk.CTkScrollableFrame(dialog, fg_color=BG_DARK)
        scroll.pack(pady=5, padx=15, fill="both", expand=True)

        for prop in buildable:
            house_text = "HOTEL" if prop.houses == 4 else f"casa #{prop.houses}"
            next_text = "HOTEL" if prop.houses == 4 else "Casa"

            prop_frame = ctk.CTkFrame(scroll, fg_color=BG_MID, corner_radius=6)
            prop_frame.pack(fill="x", padx=5, pady=4)

            info_text = f"{prop.name}  |  {house_text}  |  Costo: ${prop.house_cost}"
            ctk.CTkLabel(prop_frame, text=info_text,
                         font=ctk.CTkFont(size=11),
                         text_color="white", anchor="w").pack(side="left", padx=10, pady=8, fill="x", expand=True)

            ctk.CTkButton(prop_frame, text=f"Construir {next_text}",
                          command=lambda p=prop, d=dialog: self.build_house_action(p, d),
                          fg_color=BTN_PURPLE, hover_color=BTN_PURPLE_HOVER,
                          font=ctk.CTkFont(size=11, weight="bold"),
                          width=110, height=30, corner_radius=6).pack(side="right", padx=8)

        btn_frame = ctk.CTkFrame(dialog, fg_color=BG_DARK)
        btn_frame.pack(pady=10)
        ctk.CTkButton(btn_frame, text="Cerrar", command=dialog.destroy,
                      fg_color=BTN_RED, hover_color=BTN_RED_HOVER,
                      font=ctk.CTkFont(size=12, weight="bold"),
                      width=120, height=35, corner_radius=6).pack()

    def build_house_action(self, property_obj: Property, dialog):
        """Acción de construir una casa"""
        current_player = self.game.players[self.game.current_player_index]

        if self.game.build_house(current_player, property_obj):
            house_text = "HOTEL" if property_obj.houses == 5 else f"casa #{property_obj.houses}"
            messagebox.showinfo("¡Construcción exitosa!",
                                f"Construiste una {house_text} en {property_obj.name}")
            self.update_players_display()
            self.draw_players_on_board()
            self._draw_owner_indicators()
            dialog.destroy()
        else:
            messagebox.showerror("Error", "No se pudo construir")

    def sell_house_dialog(self):
        """Diálogo para vender casas/hoteles."""
        from .ui_theme import (BG_DARK, BG_MID, TEXT_GOLD, TEXT_DIM,
                               BTN_GREEN, BTN_GREEN_HOVER, BTN_RED,
                               BTN_RED_HOVER, DIALOG_BUILD_SIZE)

        current_player = self.game.players[self.game.current_player_index]
        sellable = [p for p in current_player.properties
                    if self.game.can_sell_house(current_player, p)]

        if not sellable:
            messagebox.showinfo(
                "Vender casas",
                "No tienes casas u hoteles que puedas vender.")
            return

        dialog = ctk.CTkToplevel(self.root)
        dialog.title("Vender Casa/Hotel")
        dialog.geometry(DIALOG_BUILD_SIZE)
        dialog.configure(fg_color=BG_DARK)
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(False, False)

        header_frame = ctk.CTkFrame(dialog, fg_color=BG_MID, corner_radius=8)
        header_frame.pack(pady=(12, 5), padx=15, fill="x")
        ctk.CTkLabel(header_frame, text="VENDER CASA / HOTEL",
                     font=ctk.CTkFont(size=16, weight="bold"),
                     text_color=TEXT_GOLD).pack(pady=(8, 2))
        ctk.CTkLabel(header_frame, text="Recibes la mitad del costo de la casa",
                     font=ctk.CTkFont(size=11),
                     text_color=TEXT_DIM).pack(pady=(0, 8))

        scroll = ctk.CTkScrollableFrame(dialog, fg_color=BG_DARK)
        scroll.pack(pady=5, padx=15, fill="both", expand=True)

        for prop in sellable:
            house_text = "HOTEL" if prop.houses == 5 else f"{prop.houses} casa(s)"
            refund = prop.house_cost // 2
            prop_frame = ctk.CTkFrame(scroll, fg_color=BG_MID, corner_radius=6)
            prop_frame.pack(fill="x", padx=5, pady=4)
            ctk.CTkLabel(
                prop_frame,
                text=f"{prop.name}  |  {house_text}  |  Recibes: ${refund}",
                font=ctk.CTkFont(size=11), text_color="white",
                anchor="w").pack(side="left", padx=10, pady=8,
                                 fill="x", expand=True)
            ctk.CTkButton(
                prop_frame, text="Vender",
                command=lambda p=prop, d=dialog: self.sell_house_action(p, d),
                fg_color=BTN_GREEN, hover_color=BTN_GREEN_HOVER,
                font=ctk.CTkFont(size=11, weight="bold"),
                width=90, height=30, corner_radius=6).pack(side="right", padx=8)

        btn_frame = ctk.CTkFrame(dialog, fg_color=BG_DARK)
        btn_frame.pack(pady=10)
        ctk.CTkButton(btn_frame, text="Cerrar", command=dialog.destroy,
                      fg_color=BTN_RED, hover_color=BTN_RED_HOVER,
                      font=ctk.CTkFont(size=12, weight="bold"),
                      width=120, height=35, corner_radius=6).pack()

    def sell_house_action(self, property_obj: Property, dialog):
        """Vende una casa/hotel y actualiza el tablero."""
        current_player = self.game.players[self.game.current_player_index]
        if self.game.sell_house(current_player, property_obj):
            messagebox.showinfo(
                "Venta realizada",
                f"Vendiste una casa en {property_obj.name} por "
                f"${property_obj.house_cost // 2}")
            self.update_players_display()
            self.draw_players_on_board()
            self._draw_owner_indicators()
            dialog.destroy()
            self.sell_house_dialog()
        else:
            messagebox.showerror("Error", "No se pudo vender la casa")

    def mortgage_dialog(self):
        """Diálogo para gestionar hipotecas"""
        from .ui_theme import (BG_DARK, BG_MID, TEXT_GOLD, TEXT_DIM,
                               BTN_GREEN, BTN_GREEN_HOVER,
                               BTN_ORANGE, BTN_ORANGE_HOVER,
                               BTN_GRAY, BTN_RED, BTN_RED_HOVER,
                               DIALOG_MORTGAGE_SIZE)

        current_player = self.game.players[self.game.current_player_index]

        if not current_player.properties:
            messagebox.showinfo("Hipotecas", "No tienes propiedades")
            return

        dialog = ctk.CTkToplevel(self.root)
        dialog.title("Gestionar Hipotecas")
        dialog.geometry(DIALOG_MORTGAGE_SIZE)
        dialog.configure(fg_color=BG_DARK)
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(False, False)

        header_frame = ctk.CTkFrame(dialog, fg_color=BG_MID, corner_radius=8)
        header_frame.pack(pady=(12, 5), padx=15, fill="x")
        ctk.CTkLabel(header_frame, text="GESTIONAR HIPOTECAS",
                     font=ctk.CTkFont(size=16, weight="bold"),
                     text_color=TEXT_GOLD).pack(pady=(8, 2))
        ctk.CTkLabel(header_frame, text="Administra las hipotecas de tus propiedades",
                     font=ctk.CTkFont(size=11),
                     text_color=TEXT_DIM).pack(pady=(0, 8))

        scroll = ctk.CTkScrollableFrame(dialog, fg_color=BG_DARK)
        scroll.pack(pady=5, padx=15, fill="both", expand=True)

        for prop in current_player.properties:
            status = "HIPOTECADA" if prop.mortgaged else "Normal"
            houses_text = f" ({prop.houses} casas)" if prop.houses > 0 else ""
            info_text = f"{prop.name}{houses_text}  |  {status}  |  Valor hipoteca: ${prop.price // 2}"

            prop_frame = ctk.CTkFrame(scroll, fg_color=BG_MID, corner_radius=6)
            prop_frame.pack(fill="x", padx=5, pady=4)

            ctk.CTkLabel(prop_frame, text=info_text,
                         font=ctk.CTkFont(size=11),
                         text_color="white", anchor="w").pack(side="left", padx=10, pady=8, fill="x", expand=True)

            if prop.mortgaged:
                cost = int(prop.price * 0.55)
                ctk.CTkButton(prop_frame, text=f"Quitar hipoteca (${cost})",
                              command=lambda p=prop, d=dialog: self.unmortgage_action(p, d),
                              fg_color=BTN_GREEN, hover_color=BTN_GREEN_HOVER,
                              font=ctk.CTkFont(size=11, weight="bold"),
                              width=130, height=30, corner_radius=6).pack(side="right", padx=8)
            elif prop.houses == 0:
                ctk.CTkButton(prop_frame, text=f"Hipotecar (+${prop.price // 2})",
                              command=lambda p=prop, d=dialog: self.mortgage_action(p, d),
                              fg_color=BTN_ORANGE, hover_color=BTN_ORANGE_HOVER,
                              font=ctk.CTkFont(size=11, weight="bold"),
                              width=130, height=30, corner_radius=6).pack(side="right", padx=8)
            else:
                ctk.CTkLabel(prop_frame, text="Vende las casas primero",
                             font=ctk.CTkFont(size=10),
                             text_color=BTN_GRAY).pack(side="right", padx=10)

        btn_frame = ctk.CTkFrame(dialog, fg_color=BG_DARK)
        btn_frame.pack(pady=10)
        ctk.CTkButton(btn_frame, text="Cerrar", command=dialog.destroy,
                      fg_color=BTN_RED, hover_color=BTN_RED_HOVER,
                      font=ctk.CTkFont(size=12, weight="bold"),
                      width=120, height=35, corner_radius=6).pack()

    def mortgage_action(self, property_obj: Property, dialog):
        """Acción de hipotecar"""
        current_player = self.game.players[self.game.current_player_index]

        if self.game.mortgage_property(current_player, property_obj):
            messagebox.showinfo("¡Hipoteca exitosa!",
                                f"Hipotecaste {property_obj.name} y recibiste ${property_obj.price // 2}")
            self.update_players_display()
            self.draw_players_on_board()
            self._draw_owner_indicators()
            dialog.destroy()
            self.mortgage_dialog()  # Reabrir para mostrar cambios
        else:
            messagebox.showerror("Error", "No se pudo hipotecar")

    def unmortgage_action(self, property_obj: Property, dialog):
        """Acción de quitar hipoteca"""
        current_player = self.game.players[self.game.current_player_index]
        cost = int(property_obj.price * 0.55)

        if current_player.money < cost:
            messagebox.showerror(
                "Sin dinero", f"Necesitas ${cost} para quitar la hipoteca")
            return

        if self.game.unmortgage_property(current_player, property_obj):
            messagebox.showinfo("¡Hipoteca pagada!",
                                f"Quitaste la hipoteca de {property_obj.name} por ${cost}")
            self.update_players_display()
            self.draw_players_on_board()
            self._draw_owner_indicators()
            dialog.destroy()
            self.mortgage_dialog()  # Reabrir para mostrar cambios
        else:
            messagebox.showerror("Error", "No se pudo quitar la hipoteca")

    def _start_auction(self, property_obj):
        """Subasta una propiedad y aplica el resultado una sola vez."""
        if property_obj.owner is not None:
            return

        active = [p for p in self.game.players
                  if not p.bankrupt and p.money > 0]
        if not active:
            return

        # Los agentes calculan su puja en el motor; los humanos la introducen
        # en el diálogo. La transacción se aplica al final una sola vez.
        agent_bidders = [p for p in active if not p.is_human]
        winner, winning_bid = (None, 0)
        if agent_bidders:
            winner, winning_bid = self.game.auction_property(
                property_obj, bidders=agent_bidders)

        human_players = [p for p in active if p.is_human]
        if human_players:
            dialog = ctk.CTkToplevel(self.root)
            dialog.title("🔨 SUBASTA")
            dialog.geometry("550x500")
            dialog.configure(fg_color="#2E8B57")
            dialog.transient(self.root)
            dialog.grab_set()

            ctk.CTkLabel(dialog, text="🔨 SUBASTA DE PROPIEDAD",
                         font=ctk.CTkFont(size=20, weight="bold"),
                         text_color="#FFD700").pack(pady=15)
            ctk.CTkLabel(dialog, text=property_obj.name,
                         font=ctk.CTkFont(size=14), text_color="white").pack(pady=5)
            base_text = f"Precio base: ${property_obj.price}"
            if winner is not None:
                base_text += f"  |  Mejor puja de agente: ${winning_bid}"
            ctk.CTkLabel(dialog, text=base_text,
                         font=ctk.CTkFont(size=12), text_color="#aaa").pack()

            frame = ctk.CTkFrame(dialog, fg_color="#3a9f6e")
            frame.pack(pady=15, padx=20, fill="both", expand=True)

            bid_vars = {}
            for p in human_players:
                pf = ctk.CTkFrame(frame, fg_color="#2d7a56")
                pf.pack(pady=5, padx=10, fill="x")
                ctk.CTkLabel(pf, text=f"{p.name} (${p.money})",
                             font=ctk.CTkFont(size=12, weight="bold"),
                             text_color="white", width=200).pack(side="left", padx=5)
                var = tk.IntVar(value=0)
                bid_vars[p.name] = var
                ctk.CTkEntry(pf, textvariable=var,
                            font=ctk.CTkFont(size=12), width=100).pack(side="right", padx=5)
                ctk.CTkLabel(pf, text=" $",
                            font=ctk.CTkFont(size=12, weight="bold"),
                            text_color="white").pack(side="right")

            def do_auction():
                nonlocal winner, winning_bid
                for p in human_players:
                    try:
                        bid = int(bid_vars[p.name].get())
                    except (tk.TclError, ValueError):
                        continue
                    if bid > winning_bid and 0 < bid <= p.money:
                        winner, winning_bid = p, bid
                dialog.destroy()

            ctk.CTkButton(dialog, text="🔨 Cerrar Subasta", command=do_auction,
                         fg_color="#FF9800", font=ctk.CTkFont(size=14, weight="bold"),
                         width=180, height=40).pack(pady=15)
            dialog.wait_window()

        if winner is not None and winning_bid > 0:
            if self.game.apply_auction_result(property_obj, winner, winning_bid):
                self.update_players_display()
                self._draw_owner_indicators()
                self.draw_players_on_board()
                msg = (f"¡{winner.name} ganó la subasta de "
                       f"{property_obj.name} por ${winning_bid}!")
                if winner.is_human:
                    messagebox.showinfo("🏆 ¡Subasta completada!", msg)
                else:
                    self.append_training_log(msg)
                return

        if any(p.is_human for p in active):
            messagebox.showinfo("Subasta",
                                f"Nadie compró {property_obj.name}")

    def check_victory(self):
        """Verifica si hay un ganador y detiene los turnos automáticos."""
        if self._game_over_shown:
            return
        active_players = [p for p in self.game.players if not p.bankrupt]
        if len(active_players) > 1:
            return

        self._game_over_shown = True
        self._agent_turn_scheduled = False
        self._agent_turn_active = False
        self._disable_game_controls()

        if not active_players:
            if not self._training_active:
                messagebox.showinfo("Fin del juego", "Todos los jugadores quebraron.")
            return

        winner = active_players[0]
        total_value = self.game.get_net_worth(winner)
        message = (f"¡{winner.name} ha ganado el juego!\n\n"
                   f"Dinero: ${winner.money}\n"
                   f"Propiedades: {len(winner.properties)}\n"
                   f"Valor total: ${total_value}")
        if not self._training_active:
            messagebox.showinfo("¡VICTORIA!", message)
        else:
            self.append_training_log(f"GANADOR: {winner.name} (${total_value})")

    def show_options(self):
        """Muestra el menú de opciones y ajustes"""
        from .ui_theme import DIALOG_OPTIONS_SIZE

        dialog = ctk.CTkToplevel(self.root)
        dialog.title("⚙️ Opciones y Ajustes")
        dialog.geometry(DIALOG_OPTIONS_SIZE)
        dialog.configure(fg_color="#2E8B57")
        dialog.transient(self.root)
        dialog.grab_set()

        # Título
        title = ctk.CTkLabel(
            dialog,
            text="⚙️ Opciones y Ajustes",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color="white"
        )
        title.pack(pady=20)

        # Frame principal
        scroll_frame = ctk.CTkScrollableFrame(dialog, fg_color="#3a9f6e")
        scroll_frame.pack(pady=10, padx=30, fill="both", expand=True)

        # Animación de dados
        anim_frame = ctk.CTkFrame(scroll_frame, fg_color="#2d7a56")
        anim_frame.pack(pady=10, padx=15, fill="x")

        anim_label = ctk.CTkLabel(
            anim_frame,
            text="🎲 Animación de dados:",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="white"
        )
        anim_label.pack(side="left", padx=15, pady=10)

        anim_var = tk.BooleanVar(value=self.animate_dice)
        anim_switch = ctk.CTkSwitch(
            anim_frame,
            text="Activada" if self.animate_dice else "Desactivada",
            variable=anim_var,
            fg_color="#4CAF50",
            progress_color="#45a049",
            command=lambda: anim_switch.configure(
                text="Activada" if anim_var.get() else "Desactivada")
        )
        anim_switch.pack(side="right", padx=15, pady=10)

        # Velocidad de movimiento
        speed_frame = ctk.CTkFrame(scroll_frame, fg_color="#2d7a56")
        speed_frame.pack(pady=10, padx=15, fill="x")

        speed_label = ctk.CTkLabel(
            speed_frame,
            text="💨 Velocidad de movimiento:",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="white"
        )
        speed_label.pack(side="left", padx=15, pady=10)

        speed_var = tk.IntVar(value=self.animation_speed)
        speed_value_label = ctk.CTkLabel(
            speed_frame,
            text=f"{self.animation_speed}ms",
            font=ctk.CTkFont(size=12),
            text_color="white"
        )
        speed_value_label.pack(side="right", padx=15, pady=10)

        def update_speed(value):
            speed_value_label.configure(text=f"{int(value)}ms")

        speed_slider = ctk.CTkSlider(
            scroll_frame,
            from_=50,
            to=500,
            number_of_steps=45,
            variable=speed_var,
            command=update_speed,
            fg_color="#4CAF50",
            progress_color="#45a049"
        )
        speed_slider.pack(pady=5, padx=30, fill="x")

        # Labels de velocidad
        speed_labels_frame = ctk.CTkFrame(scroll_frame, fg_color="#3a9f6e")
        speed_labels_frame.pack(fill="x", padx=30)

        ctk.CTkLabel(
            speed_labels_frame,
            text="Rápido",
            font=ctk.CTkFont(size=10),
            text_color="white"
        ).pack(side="left")

        ctk.CTkLabel(
            speed_labels_frame,
            text="Lento",
            font=ctk.CTkFont(size=10),
            text_color="white"
        ).pack(side="right")

        # Carpeta de modelos
        models_frame = ctk.CTkFrame(scroll_frame, fg_color="#2d7a56")
        models_frame.pack(pady=10, padx=15, fill="x")

        ctk.CTkLabel(
            models_frame,
            text="📁 Carpeta de modelos:",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="white"
        ).pack(anchor="w", padx=15, pady=(10, 2))

        model_var = tk.StringVar(value=self.model_dir)
        model_row = ctk.CTkFrame(models_frame, fg_color="transparent")
        model_row.pack(fill="x", padx=15, pady=(0, 10))

        def browse_models():
            from tkinter import filedialog
            initial = model_var.get().strip()
            options = {"initialdir": initial} if initial else {}
            directory = filedialog.askdirectory(**options)
            if directory:
                model_var.set(directory)

        ctk.CTkButton(
            model_row, text="Examinar...", command=browse_models,
            fg_color="#4CAF50", hover_color="#45a049",
            font=ctk.CTkFont(size=11, weight="bold"),
            width=90
        ).pack(side="right")
        ctk.CTkEntry(
            model_row, textvariable=model_var,
            font=ctk.CTkFont(size=11)
        ).pack(side="left", fill="x", expand=True, padx=(0, 8))

        # Información del tablero
        info_frame = ctk.CTkFrame(scroll_frame, fg_color="#2d7a56")
        info_frame.pack(pady=15, padx=15, fill="x")

        info_label = ctk.CTkLabel(
            info_frame,
            text=f"🎲 Tamaño del tablero: {self.board_size}x{self.board_size} px",
            font=ctk.CTkFont(size=12),
            text_color="white"
        )
        info_label.pack(pady=10, padx=15)

        # Botones
        button_frame = ctk.CTkFrame(dialog, fg_color="#2E8B57")
        button_frame.pack(pady=15)

        def on_save():
            self.animate_dice = bool(anim_var.get())
            self.animation_speed = int(speed_var.get())
            self.model_dir = model_var.get().strip()
            self.settings.set("animate_dice", self.animate_dice)
            self.settings.set("animation_speed", self.animation_speed)
            self.settings.set("model_dir", self.model_dir)
            self.settings.save()
            messagebox.showinfo(
                "✅ Guardado", "Configuración guardada correctamente")
            dialog.destroy()

        def on_reset():
            self.settings.reset()
            self.animate_dice = bool(self.settings.get("animate_dice", True))
            self.animation_speed = int(
                self.settings.get("animation_speed", 200))
            self.model_dir = str(self.settings.get("model_dir") or "")
            anim_var.set(self.animate_dice)
            speed_var.set(self.animation_speed)
            model_var.set(self.model_dir)
            anim_switch.configure(
                text="Activada" if self.animate_dice else "Desactivada")
            speed_value_label.configure(text=f"{self.animation_speed}ms")

        def on_cancel():
            dialog.destroy()

        save_btn = ctk.CTkButton(
            button_frame,
            text="✅ Guardar",
            command=on_save,
            fg_color="#4CAF50",
            hover_color="#45a049",
            font=ctk.CTkFont(size=14, weight="bold"),
            width=120
        )
        save_btn.pack(side="left", padx=10)

        reset_btn = ctk.CTkButton(
            button_frame,
            text="Restablecer",
            command=on_reset,
            fg_color="#9E9E9E",
            hover_color="#757575",
            font=ctk.CTkFont(size=13, weight="bold"),
            width=120
        )
        reset_btn.pack(side="left", padx=10)

        cancel_btn = ctk.CTkButton(
            button_frame,
            text="❌ Cancelar",
            command=on_cancel,
            fg_color="#F44336",
            hover_color="#d32f2f",
            font=ctk.CTkFont(size=14, weight="bold"),
            width=120
        )
        cancel_btn.pack(side="right", padx=10)

        dialog.wait_window()

    def trade_dialog(self):
        """Diálogo para intercambiar propiedades entre jugadores"""
        if not self.game.game_started or len(self.game.players) < 2:
            messagebox.showwarning(
                "Advertencia", "Se necesitan al menos 2 jugadores para intercambiar")
            return

        dialog = ctk.CTkToplevel(self.root)
        dialog.title("🔄 Intercambiar Propiedades")
        dialog.geometry("700x600")
        dialog.configure(fg_color="#2E8B57")
        dialog.transient(self.root)
        dialog.grab_set()

        # Título
        title = ctk.CTkLabel(
            dialog,
            text="🔄 Intercambio de Propiedades entre Jugadores",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color="white"
        )
        title.pack(pady=15)

        # Frame principal con dos columnas
        scroll_frame = ctk.CTkFrame(dialog, fg_color="#3a9f6e")
        scroll_frame.pack(pady=10, padx=20, fill="both", expand=True)

        # Jugador 1
        left_frame = ctk.CTkFrame(scroll_frame, fg_color="#2d7a56")
        left_frame.pack(side="left", padx=10, pady=10,
                        fill="both", expand=True)

        ctk.CTkLabel(
            left_frame,
            text="👤 Jugador 1:",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="white"
        ).pack(pady=5)

        trade_players = [p for p in self.game.players if not p.bankrupt]
        player1_var = tk.StringVar()
        player1_combo = ctk.CTkComboBox(
            left_frame,
            values=[p.name for p in trade_players],
            variable=player1_var,
            font=ctk.CTkFont(size=12),
            state="readonly"
        )
        player1_combo.pack(pady=5, padx=10, fill="x")

        ctk.CTkLabel(
            left_frame,
            text="Propiedades:",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="white"
        ).pack(pady=5)

        prop1_frame = ctk.CTkScrollableFrame(
            left_frame, fg_color="#1e5f3d", height=200)
        prop1_frame.pack(pady=5, padx=10, fill="both", expand=True)

        prop1_vars = []

        def update_player1_props(*args):
            for widget in prop1_frame.winfo_children():
                widget.destroy()
            prop1_vars.clear()

            player_name = player1_var.get()
            if player_name:
                player = next(
                    (p for p in self.game.players if p.name == player_name), None)
                if player and player.properties:
                    for prop in player.properties:
                        var = tk.BooleanVar()
                        prop1_vars.append((var, prop))
                        cb = ctk.CTkCheckBox(
                            prop1_frame,
                            text=f"{prop.name} (${prop.price})",
                            variable=var,
                            font=ctk.CTkFont(size=11),
                            text_color="white"
                        )
                        cb.pack(anchor="w", pady=2, padx=5)

        player1_var.trace('w', update_player1_props)

        # Dinero de jugador 1
        ctk.CTkLabel(
            left_frame,
            text="Dinero a ofrecer:",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="white"
        ).pack(pady=5)

        money1_var = tk.IntVar(value=0)
        money1_entry = ctk.CTkEntry(
            left_frame,
            textvariable=money1_var,
            font=ctk.CTkFont(size=12),
            width=120
        )
        money1_entry.pack(pady=5)

        # Jugador 2
        right_frame = ctk.CTkFrame(scroll_frame, fg_color="#2d7a56")
        right_frame.pack(side="right", padx=10, pady=10,
                         fill="both", expand=True)

        ctk.CTkLabel(
            right_frame,
            text="👤 Jugador 2:",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="white"
        ).pack(pady=5)

        player2_var = tk.StringVar()
        player2_combo = ctk.CTkComboBox(
            right_frame,
            values=[p.name for p in trade_players],
            variable=player2_var,
            font=ctk.CTkFont(size=12),
            state="readonly"
        )
        player2_combo.pack(pady=5, padx=10, fill="x")

        ctk.CTkLabel(
            right_frame,
            text="Propiedades:",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="white"
        ).pack(pady=5)

        prop2_frame = ctk.CTkScrollableFrame(
            right_frame, fg_color="#1e5f3d", height=200)
        prop2_frame.pack(pady=5, padx=10, fill="both", expand=True)

        prop2_vars = []

        def update_player2_props(*args):
            for widget in prop2_frame.winfo_children():
                widget.destroy()
            prop2_vars.clear()

            player_name = player2_var.get()
            if player_name:
                player = next(
                    (p for p in self.game.players if p.name == player_name), None)
                if player and player.properties:
                    for prop in player.properties:
                        var = tk.BooleanVar()
                        prop2_vars.append((var, prop))
                        cb = ctk.CTkCheckBox(
                            prop2_frame,
                            text=f"{prop.name} (${prop.price})",
                            variable=var,
                            font=ctk.CTkFont(size=11),
                            text_color="white"
                        )
                        cb.pack(anchor="w", pady=2, padx=5)

        player2_var.trace('w', update_player2_props)

        # Dinero de jugador 2
        ctk.CTkLabel(
            right_frame,
            text="Dinero a ofrecer:",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="white"
        ).pack(pady=5)

        money2_var = tk.IntVar(value=0)
        money2_entry = ctk.CTkEntry(
            right_frame,
            textvariable=money2_var,
            font=ctk.CTkFont(size=12),
            width=120
        )
        money2_entry.pack(pady=5)

        # Botones
        button_frame = ctk.CTkFrame(dialog, fg_color="#2E8B57")
        button_frame.pack(pady=15)

        def on_trade():
            player1_name = player1_var.get()
            player2_name = player2_var.get()

            if not player1_name or not player2_name:
                messagebox.showwarning(
                    "Advertencia", "Selecciona ambos jugadores")
                return

            player1 = next(
                (p for p in self.game.players if p.name == player1_name), None)
            player2 = next(
                (p for p in self.game.players if p.name == player2_name), None)
            if player1 is None or player2 is None:
                messagebox.showerror("Error", "Jugador no encontrado")
                return

            # Obtener propiedades seleccionadas
            props1 = [prop for var, prop in prop1_vars if var.get()]
            props2 = [prop for var, prop in prop2_vars if var.get()]

            try:
                money1 = money1_var.get()
                money2 = money2_var.get()
            except tk.TclError:
                messagebox.showerror(
                    "Error", "El dinero debe ser un número entero")
                return

            try:
                execute_trade(
                    self.game, player1, player2,
                    props1, props2, money1, money2)
            except TradeError as exc:
                messagebox.showerror("Error", str(exc))
                return

            # Actualizar visualización
            self.update_players_display()
            self.draw_board()
            self.draw_players_on_board()

            messagebox.showinfo(
                "✅ Intercambio exitoso",
                f"Intercambio completado entre {player1.name} y {player2.name}"
            )
            dialog.destroy()

        def on_cancel():
            dialog.destroy()

        trade_btn = ctk.CTkButton(
            button_frame,
            text="🔄 Realizar Intercambio",
            command=on_trade,
            fg_color="#4CAF50",
            hover_color="#45a049",
            font=ctk.CTkFont(size=14, weight="bold"),
            width=180
        )
        trade_btn.pack(side="left", padx=10)

        cancel_btn = ctk.CTkButton(
            button_frame,
            text="❌ Cancelar",
            command=on_cancel,
            fg_color="#F44336",
            hover_color="#d32f2f",
            font=ctk.CTkFont(size=14, weight="bold"),
            width=120
        )
        cancel_btn.pack(side="right", padx=10)

        dialog.wait_window()

    def launch_training_visualizer(self):
        """Lanza entrenamiento directo en el tablero principal"""
        if not TRAINING_AVAILABLE:
            messagebox.showerror(
                "Error",
                "El visualizador de entrenamiento no está disponible.\n"
                "Asegúrate de que todos los módulos necesarios estén instalados."
            )
            return

        try:
            trainer = TrainingVisualizer(self)
            episodes, speed, num_agents, personality, load_existing = self._ask_episodes_dialog(trainer)
            if episodes is not None:
                self.training_visualization_enabled = True
                trainer.main_board_visualization = True
                trainer.training_speed = speed
                trainer.start_training_on_main_board(episodes, num_agents, personality, load_existing)
                self._add_training_pause_button(trainer)
                self._add_training_stop_button(trainer)
        except Exception as e:
            messagebox.showerror(
                "Error",
                f"No se pudo iniciar el entrenamiento:\n{str(e)}"
            )

    def _ask_episodes_dialog(self, trainer):
        BG_DARK = "#1a3a2a"
        BG_MID = "#245040"
        ACCENT = "#4CAF50"
        ACCENT_HOVER = "#45a049"
        GOLD = "#FFD700"
        RED = "#F44336"
        TEXT = "white"
        TEXT_DIM = "#b0c4b0"

        dialog = ctk.CTkToplevel(self.root)
        dialog.title("Configurar Entrenamiento")
        dialog.geometry("450x520")
        dialog.configure(fg_color=BG_DARK)
        dialog.transient(self.root)
        dialog.grab_set()

        header = ctk.CTkFrame(dialog, fg_color=BG_MID, corner_radius=10)
        header.pack(pady=(15, 5), padx=20, fill="x")
        ctk.CTkLabel(
            header, text="CONFIGURAR ENTRENAMIENTO",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=GOLD
        ).pack(pady=(12, 4))
        ctk.CTkLabel(
            header, text="Ajusta los parametros antes de comenzar",
            font=ctk.CTkFont(size=11),
            text_color=TEXT_DIM
        ).pack(pady=(0, 10))

        scroll_frame = ctk.CTkScrollableFrame(dialog, fg_color=BG_MID, corner_radius=8)
        scroll_frame.pack(pady=5, padx=20, fill="both", expand=True)

        episodes_var = tk.IntVar(value=100)

        ctk.CTkLabel(
            scroll_frame, text="CANTIDAD DE EPISODIOS",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=GOLD
        ).pack(pady=(12, 2))

        def update_ep_label(v):
            val = int(v)
            if val == 0:
                value_label.configure(text="∞ (Infinito)")
            else:
                value_label.configure(text=str(val))

        ep_slider = ctk.CTkSlider(
            scroll_frame, from_=0, to=10000, variable=episodes_var,
            fg_color=ACCENT, progress_color=ACCENT_HOVER,
            command=update_ep_label
        )
        ep_slider.pack(pady=(5, 2), padx=20, fill="x")

        value_label = ctk.CTkLabel(
            scroll_frame, text="100",
            font=ctk.CTkFont(size=24, weight="bold"),
            text_color=TEXT
        )
        value_label.pack(pady=2)

        ctk.CTkLabel(
            scroll_frame, text="0 = entrenamiento infinito (hasta detener manualmente)",
            font=ctk.CTkFont(size=10),
            text_color=TEXT_DIM
        ).pack(pady=(0, 10))

        ctk.CTkFrame(scroll_frame, height=2, fg_color=BG_DARK).pack(pady=5, padx=20, fill="x")

        speed_var = tk.IntVar(value=50)
        speed_in_sec = tk.BooleanVar(value=False)

        ctk.CTkLabel(
            scroll_frame, text="VELOCIDAD POR TURNO",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=GOLD
        ).pack(pady=(8, 2))

        def update_sp_label(v):
            val = int(v)
            if speed_in_sec.get():
                speed_val_label.configure(text=f"{val/1000:.3f} s")
            else:
                speed_val_label.configure(text=f"{val} ms")

        sp_slider = ctk.CTkSlider(
            scroll_frame, from_=1, to=2000, variable=speed_var,
            fg_color=ACCENT, progress_color=ACCENT_HOVER,
            command=update_sp_label
        )
        sp_slider.pack(pady=(5, 2), padx=20, fill="x")

        speed_val_label = ctk.CTkLabel(
            scroll_frame, text="50 ms",
            font=ctk.CTkFont(size=24, weight="bold"),
            text_color=TEXT
        )
        speed_val_label.pack(pady=2)

        speed_unit_check = ctk.CTkCheckBox(
            scroll_frame, text="Mostrar en segundos",
            variable=speed_in_sec,
            command=lambda: update_sp_label(speed_var.get()),
            fg_color=ACCENT, hover_color=ACCENT_HOVER,
            text_color=TEXT,
            font=ctk.CTkFont(size=10)
        )
        speed_unit_check.pack(pady=2)

        ctk.CTkLabel(
            scroll_frame, text="1ms = maximo rapido  |  2000ms = muy lento",
            font=ctk.CTkFont(size=9),
            text_color=TEXT_DIM
        ).pack(pady=(0, 10))

        ctk.CTkFrame(scroll_frame, height=2, fg_color=BG_DARK).pack(pady=5, padx=20, fill="x")

        agents_var = tk.IntVar(value=4)

        ctk.CTkLabel(scroll_frame, text="CANTIDAD DE AGENTES",
                     font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=GOLD
        ).pack(pady=(8, 2))

        agent_row = ctk.CTkFrame(scroll_frame, fg_color=BG_MID, corner_radius=6)
        agent_row.pack(pady=(2, 10), padx=20, fill="x")
        ctk.CTkLabel(agent_row, text="Agentes RL:",
                     font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=TEXT, width=120, anchor="w").pack(side="left", padx=(8, 4))
        ctk.CTkOptionMenu(agent_row, values=["2", "3", "4", "5", "6",
                                              "7", "8", "9", "10"],
                          variable=agents_var,
                          fg_color=ACCENT, button_color=ACCENT_HOVER,
                          font=ctk.CTkFont(size=12), width=60).pack(side="left", padx=4)

        ctk.CTkFrame(scroll_frame, height=2, fg_color=BG_DARK).pack(pady=5, padx=20, fill="x")

        personality_var = tk.StringVar(value="Balanceado")

        ctk.CTkLabel(scroll_frame, text="PERSONALIDAD DE ENTRENAMIENTO",
                     font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=GOLD
        ).pack(pady=(8, 2))

        ctk.CTkOptionMenu(scroll_frame,
                          values=["Balanceado", "Agresivo", "Conservador", "Constructor",
                                  "Oportunista", "Monopolista", "Especulador"],
                          variable=personality_var,
                          fg_color=ACCENT, button_color=ACCENT_HOVER,
                          font=ctk.CTkFont(size=12)).pack(pady=(2, 4), padx=20, fill="x")

        personality_desc = ctk.CTkLabel(scroll_frame, text="",
                                        font=ctk.CTkFont(size=10),
                                        text_color=TEXT_DIM, wraplength=350)
        personality_desc.pack(pady=(0, 10))

        def update_personality_desc(*_):
            descs = {
                "Balanceado": "Recompensa el cambio de net worth de cada turno",
                "Agresivo": "Premia comprar, construir y cobrar renta; penaliza efectivo ocioso",
                "Conservador": "Premia acumular efectivo; penaliza deuda e hipotecas",
                "Constructor": "Premia construir casas/hoteles y monopolios; ignora efectivo",
                "Oportunista": "Premia pasar por salida y evitar carcel; penaliza ir a carcel",
                "Monopolista": "Premia monopolios completos; penaliza propiedades fragmentadas",
                "Especulador": "Premia hipotecar/deshipotecar; alto riesgo financiero"
            }
            personality_desc.configure(text=descs.get(personality_var.get(), ""))
        personality_var.trace_add("write", update_personality_desc)
        update_personality_desc()

        ctk.CTkFrame(scroll_frame, height=2, fg_color=BG_DARK).pack(pady=5, padx=20, fill="x")

        load_existing_var = tk.BooleanVar(value=False)

        ctk.CTkLabel(scroll_frame, text="MODELOS PREVIOS",
                     font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=GOLD
        ).pack(pady=(8, 2))

        load_row = ctk.CTkFrame(scroll_frame, fg_color=BG_MID, corner_radius=6)
        load_row.pack(pady=(2, 10), padx=20, fill="x")
        ctk.CTkCheckBox(load_row, text="Cargar modelos .pth existentes de agents/",
                        variable=load_existing_var,
                        fg_color=ACCENT, hover_color=ACCENT_HOVER,
                        text_color=TEXT,
                        font=ctk.CTkFont(size=11)).pack(pady=8, padx=8)
        ctk.CTkLabel(load_row,
                     text="Re-entrena agentes desde modelos guardados anteriormente",
                     font=ctk.CTkFont(size=9),
                     text_color=TEXT_DIM).pack(pady=(0, 8))

        result = [None, None, None, None, None]

        def on_ok():
            result[0] = episodes_var.get()
            result[1] = speed_var.get()
            result[2] = agents_var.get()
            result[3] = personality_var.get()
            result[4] = load_existing_var.get()
            dialog.destroy()

        def on_cancel():
            dialog.destroy()

        btn_frame = ctk.CTkFrame(dialog, fg_color=BG_DARK, corner_radius=8)
        btn_frame.pack(pady=12)

        ctk.CTkButton(
            btn_frame, text="INICIAR",
            command=on_ok,
            fg_color=ACCENT, hover_color=ACCENT_HOVER,
            font=ctk.CTkFont(size=14, weight="bold"),
            width=140, height=40, corner_radius=8
        ).pack(side="left", padx=8)

        ctk.CTkButton(
            btn_frame, text="CANCELAR",
            command=on_cancel,
            fg_color=RED, hover_color="#d32f2f",
            font=ctk.CTkFont(size=14, weight="bold"),
            width=120, height=40, corner_radius=8
        ).pack(side="right", padx=8)

        dialog.wait_window()
        return result[0], result[1], result[2], result[3], result[4]

    def _add_training_pause_button(self, trainer):
        self._trainer = trainer
        self.training_pause_btn = ctk.CTkButton(
            self.control_frame,
            text="⏸️ Pausar Entrenamiento",
            command=lambda: self._toggle_training_pause(trainer),
            fg_color="#FF9800",
            hover_color="#e68900",
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.training_pause_btn.pack(pady=5, padx=10, fill=tk.X)

    def _add_training_stop_button(self, trainer):
        self.training_stop_btn = ctk.CTkButton(
            self.control_frame,
            text="⏹️ Detener Entrenamiento",
            command=self._stop_training_action,
            fg_color="#C62828",
            hover_color="#B71C1C",
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.training_stop_btn.pack(pady=5, padx=10, fill=tk.X)

    def _remove_training_controls(self):
        """Elimina los botones temporales de pausa/detener."""
        for name in ("training_pause_btn", "training_stop_btn"):
            button = getattr(self, name, None)
            if button is not None:
                try:
                    button.pack_forget()
                    button.destroy()
                except tk.TclError:
                    pass
                setattr(self, name, None)
        self._trainer = None

    def _stop_training_action(self):
        if hasattr(self, '_trainer') and self._trainer.training_running:
            self._trainer.stop_training()
            self._remove_training_controls()
            if self.log_visible:
                self._toggle_log_panel()

    def _toggle_training_pause(self, trainer):
        if trainer.training_paused:
            trainer.resume_training()
            self.training_pause_btn.configure(text="⏸️ Pausar Entrenamiento")
        else:
            trainer.pause_training()
            self.training_pause_btn.configure(text="▶️ Reanudar Entrenamiento")

    def _toggle_log_panel(self):
        self.log_visible = not self.log_visible
        if self.log_visible:
            self.log_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10), before=self.control_frame)
            self.log_toggle_btn.configure(text="📋 Ocultar Log")
        else:
            self.log_frame.pack_forget()
            self.log_toggle_btn.configure(text="📋 Mostrar Log")

    def append_training_log(self, text):
        if not self.log_visible:
            return
        def ui():
            if hasattr(self, 'log_textbox'):
                self.log_textbox.configure(state="normal")
                self.log_textbox.insert("end", text + "\n")
                self.log_textbox.see("end")
                self.log_textbox.configure(state="disabled")
        self.root.after(0, ui)

    def _restore_game_controls(self, after_training=False):
        """Restaura los controles tras un entrenamiento o una partida."""
        self.training_visualization_enabled = False
        self._training_active = False
        self._agent_turn_scheduled = False
        self._agent_turn_active = False
        if after_training or not self.game.players or self._game_over_shown:
            self._disable_game_controls()
            self.setup_button.configure(state="normal")
            return
        current = self.game.players[self.game.current_player_index]
        self.setup_button.configure(state="disabled")
        if current.is_human:
            self._enable_human_controls()
        else:
            self._disable_game_controls()

    def run(self):
        """Ejecuta el juego"""
        self.root.mainloop()


if __name__ == "__main__":
    game_gui = MonopolyGUI()
    game_gui.run()
