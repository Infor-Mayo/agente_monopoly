#!/usr/bin/env python3
"""
Interfaz gráfica para el juego Monopoly
"""

import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox, ttk
import random
from monopoly_game import MonopolyGame, Player, Property, PropertyType
from game_data import BOARD_PROPERTIES, PROPERTY_COLORS
from game.board_renderer import BoardRenderer

# Intentar importar modelos de agentes RL
try:
    from models import MonopolyAgent
    RL_AGENT_AVAILABLE = True
except ImportError:
    RL_AGENT_AVAILABLE = False
    print("Advertencia: No se pudieron cargar los modelos de agentes RL")

# Intentar importar visualizador de entrenamiento
try:
    from game.training_visualizer import TrainingVisualizer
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
        self.root.geometry("1400x900")
        self.root.configure(fg_color="#2E8B57")

        self.game = MonopolyGame()
        self.board_size = 750
        self.last_dice_roll = (0, 0)
        self.animate_dice = True
        self.animation_speed = 200
        self.training_visualization_enabled = False
        self.setup_ui()

    def setup_ui(self):
        """Configura la interfaz de usuario"""
        # Frame principal
        main_frame = ctk.CTkFrame(self.root, fg_color="#2E8B57")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Frame del tablero (izquierda)
        self.board_frame = ctk.CTkFrame(
            main_frame, fg_color="white", border_width=2)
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

        # Frame de controles (derecha)
        self.control_frame = tk.Frame(main_frame, bg="#2E8B57")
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

    def setup_players_panel(self, parent):
        """Configura el panel de información de jugadores"""
        self.players_frame = tk.LabelFrame(
            parent, text="Jugadores", bg="#2E8B57", fg="white")
        self.players_frame.pack(fill=tk.BOTH, expand=True)

        # Scrollable frame para jugadores
        canvas = tk.Canvas(self.players_frame, bg="#2E8B57")
        scrollbar = ttk.Scrollbar(
            self.players_frame, orient="vertical", command=canvas.yview)
        self.scrollable_frame = tk.Frame(canvas, bg="#2E8B57")

        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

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

        num_players_var = tk.IntVar(value=2)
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
        player_types = ["Humano", "Agente Simple", "Agente RL"]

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
            self.game.players = []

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
                        from models import MonopolyAgent
                        rl_agent = MonopolyAgent(state_size=8, action_size=10)
                        model_file = None
                        color_map = {
                            "red": "trained_agent_Agente_RL_Red.pth",
                            "blue": "trained_agent_Agente_RL_Blue.pth",
                            "green": "trained_agent_Agente_RL_Green.pth",
                        }
                        if player_color in color_map:
                            model_file = color_map[player_color]
                        import os
                        if model_file and os.path.exists(model_file):
                            rl_agent.load_model(model_file)
                        elif os.path.exists("example_monopoly_agent.pth"):
                            rl_agent.load_model("example_monopoly_agent.pth")
                        player.rl_agent_model = rl_agent
                        player.is_rl_agent = True
                    except Exception as e:
                        messagebox.showwarning(
                            "Advertencia", f"No se pudo cargar el agente RL para {name}: {e}")
                        player.is_human = True

                self.game.players.append(player)

            self.animate_dice = anim_var.get()
            self.game.game_started = True
            self.update_players_display()
            self.draw_players_on_board()
            self.update_turn_display()

            # Habilitar controles
            self.roll_button.configure(state="normal")
            self.setup_button.configure(state="disabled")
            self.build_button.configure(state="normal")
            self.mortgage_button.configure(state="normal")
            self.trade_button.configure(state="normal")

            dialog.destroy()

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
        """Actualiza la visualización de los jugadores (update in-place, sin recrear widgets)"""
        if not hasattr(self, '_player_widgets'):
            self._player_widgets = []

        widgets = self._player_widgets

        # Agregar o quitar filas según cantidad de jugadores
        while len(widgets) < len(self.game.players):
            pw = {'active': True}
            pw['frame'] = tk.Frame(self.scrollable_frame, relief=tk.RAISED)
            pw['frame'].pack(fill=tk.X, pady=3, padx=5)

            pw['name'] = tk.Label(pw['frame'], font=("Arial", 11, "bold"))
            pw['name'].pack()

            pw['money'] = tk.Label(pw['frame'], font=("Arial", 10, "bold"))
            pw['money'].pack()

            pw['pos'] = tk.Label(pw['frame'], font=("Arial", 9))
            pw['pos'].pack()

            pw['props'] = tk.Label(pw['frame'], font=("Arial", 9))
            pw['mono'] = tk.Label(pw['frame'], font=("Arial", 9, "bold"))
            pw['jail'] = tk.Label(pw['frame'], font=("Arial", 9, "bold"))
            pw['card'] = tk.Label(pw['frame'], font=("Arial", 8))
            pw['bankrupt'] = tk.Label(pw['frame'], font=("Arial", 10, "bold"))
            widgets.append(pw)

        while len(widgets) > len(self.game.players):
            pw = widgets.pop()
            pw['frame'].destroy()

        for i, player in enumerate(self.game.players):
            pw = widgets[i]
            is_current = i == self.game.current_player_index
            bg_color = player.color if not is_current else self.darken_color(player.color)
            bd = 3 if is_current else 2

            pw['frame'].configure(bg=bg_color, bd=bd)
            turn_indicator = "► " if is_current else "  "
            pw['name'].configure(text=turn_indicator + player.name, bg=bg_color, fg="white")

            money_color = "#00FF00" if player.money > 500 else "#FFD700" if player.money > 200 else "#FF6B6B"
            pw['money'].configure(text=f"💰 Dinero: ${player.money}", bg=bg_color, fg=money_color)

            pos_name = BOARD_PROPERTIES.get(player.position, {}).get("name", f"Casilla {player.position}")
            pw['pos'].configure(text=f"📍 {pos_name}", bg=bg_color, fg="white")

            if player.properties:
                props_text = f"🏠 Propiedades: {len(player.properties)}"
                total_houses = sum(p.houses for p in player.properties)
                if total_houses > 0:
                    props_text += f" | 🏘️ Casas/Hoteles: {total_houses}"
                pw['props'].configure(text=props_text, bg=bg_color, fg="white")
                pw['props'].pack()
                monopolies = set()
                for prop in player.properties:
                    if prop.color_group != "none" and self.game.owns_color_group(player, prop.color_group):
                        monopolies.add(prop.color_group)
                if monopolies:
                    pw['mono'].configure(text=f"⭐ Monopolios: {len(monopolies)}", bg=bg_color, fg="#FFD700")
                    pw['mono'].pack()
                else:
                    pw['mono'].pack_forget()
            else:
                pw['props'].pack_forget()
                pw['mono'].pack_forget()

            if player.in_jail:
                pw['jail'].configure(text=f"🔒 EN CÁRCEL (Turno {player.jail_turns}/3)", bg="#FF0000", fg="white")
                pw['jail'].pack(fill=tk.X)
            else:
                pw['jail'].pack_forget()

            if player.get_out_of_jail_cards > 0:
                pw['card'].configure(text=f"🎫 Cartas de salir: {player.get_out_of_jail_cards}", bg=bg_color, fg="#FFD700")
                pw['card'].pack()
            else:
                pw['card'].pack_forget()

            if player.bankrupt:
                pw['bankrupt'].configure(text="💀 ¡BANCARROTA!", bg="#8B0000", fg="white")
                pw['bankrupt'].pack(fill=tk.X)
            else:
                pw['bankrupt'].pack_forget()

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

    def roll_dice(self):
        """Lanza los dados y mueve al jugador"""
        current_player = self.game.players[self.game.current_player_index]

        # Si es un agente, jugar automáticamente
        if not current_player.is_human:
            self.roll_dice_for_agent(current_player)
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
        if hasattr(player, 'rl_agent_model') and player.rl_agent_model and RL_AGENT_AVAILABLE:
            try:
                state = player.rl_agent_model.get_state_representation(self.game, player)
                action, _ = player.rl_agent_model.select_action(state)
            except Exception as e:
                print(f"Error usando agente RL: {e}")

        dice1 = random.randint(1, 6)
        dice2 = random.randint(1, 6)

        is_doubles = dice1 == dice2
        self.dice_label.configure(
            text=f"Dados: {dice1} + {dice2} = {dice1 + dice2}" + (" (DOBLES!)" if is_doubles else ""))

        self.roll_button.configure(state="disabled")
        self.process_dice_result(player, dice1, dice2)

        if not player.is_human:
            self.root.after(1000, self.end_turn_for_agent)

    def end_turn_for_agent(self):
        """Termina el turno automáticamente para un agente"""
        # Verificar si el botón de terminar turno está habilitado
        if self.end_turn_button.cget("state") == "normal":
            self.end_turn()

    def _get_state_for_agent(self, player):
        if hasattr(player, 'rl_agent_model') and player.rl_agent_model:
            return player.rl_agent_model.get_state_representation(self.game, player)
        if RL_AGENT_AVAILABLE:
            from models import MonopolyAgent
            agent = MonopolyAgent(state_size=8, action_size=10)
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
        if new_pos < old_pos or (old_pos < 40 and new_pos >= 0 and player.position < old_pos):
            player.money += 200
            messagebox.showinfo(
                "¡Salida!", f"{player.name} pasó por la Salida y recibió $200")

        # Verificar si cayó en "Ir a la Cárcel"
        if player.position == 30:
            self.game.send_to_jail(player)
            messagebox.showwarning(
                "¡A la Cárcel!", f"{player.name} fue enviado a la cárcel")
            self.update_players_display()
            self.draw_players_on_board()
            self.update_turn_display()
            self.end_turn_button.configure(state="normal")
            return

        # Procesar la casilla donde cayó
        self.process_landing(
            player, self.last_dice_roll[0] + self.last_dice_roll[1])

        self.update_players_display()
        self.draw_players_on_board()

        # Verificar victoria
        self.check_victory()

        # Habilitar botón de terminar turno
        self.end_turn_button.configure(state="normal")

    def process_landing(self, player: Player, dice_roll: int):
        """Procesa las acciones cuando un jugador cae en una casilla"""
        position = player.position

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
            should_buy = player.money >= property_obj.price + 50
            if hasattr(player, 'rl_agent_model') and player.rl_agent_model:
                try:
                    state = player.rl_agent_model.get_state_representation(self.game, player)
                    action, _ = player.rl_agent_model.select_action(state)
                    should_buy = action % 2 == 0 and player.money >= property_obj.price
                except Exception:
                    pass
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

    def pay_rent_to_owner(self, player: Player, property_obj: Property, dice_roll: int):
        """Paga el alquiler al dueño de la propiedad con diálogo mejorado"""
        rent = self.game.calculate_rent(property_obj)

        if property_obj.property_type == PropertyType.UTILITY:
            rent *= dice_roll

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

                # Realizar el pago
                if not self.game.pay_rent(player, property_obj, dice_roll):
                    messagebox.showerror(
                        "🚫 Bancarrota",
                        f"{player.name} no puede pagar el alquiler de ${rent}.\n¡Ha caído en bancarrota!"
                    )
                    player.bankrupt = True
                else:
                    # Actualizar visualización
                    self.update_players_display()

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
                if player.is_human:
                    messagebox.showinfo("Impuesto",
                                        f"{player.name} paga ${tax_amount} de impuestos")

            elif square_type == "chance":
                card = self.game.draw_chance_card(player)
                old_pos = player.position
                message = self.game.process_card_action(player, card)
                self._show_card_dialog(player, "SUERTE", card, message)
                self.update_players_display()
                self.draw_players_on_board()
                if player.position != old_pos and player.position not in (10, 30):
                    self._process_card_landing(player, old_pos, player.position)

            elif square_type == "community_chest":
                card = self.game.draw_community_chest_card(player)
                old_pos = player.position
                message = self.game.process_card_action(player, card)
                self._show_card_dialog(player, "CAJA DE COMUNIDAD", card, message)
                self.update_players_display()
                self.draw_players_on_board()
                if player.position != old_pos and player.position not in (10, 30):
                    self._process_card_landing(player, old_pos, player.position)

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

    def _process_card_landing(self, player, old_pos, new_pos):
        if new_pos < old_pos or old_pos >= new_pos + 10:
            player.money += 200
        prop = self.game.get_property_at_position(new_pos)
        if prop:
            if prop.owner is None:
                self.offer_property_purchase(player, prop)
            elif prop.owner != player:
                import random as rnd
                dice_val = rnd.randint(2, 12)
                self.pay_rent_to_owner(player, prop, dice_val)

    def draw_players_on_board(self):
        self.board_canvas.delete("player")
        self.board_canvas.delete("house")

        for position, prop in self.game.properties.items():
            if prop.houses > 0:
                self.renderer.draw_houses(position, prop.houses)

        for i, player in enumerate(self.game.players):
            if player.bankrupt:
                continue
            cx, cy = self.renderer._get_center(player.position)
            off = i * 8
            self.board_canvas.create_oval(
                cx + off + 2, cy + off + 2,
                cx + off + 17, cy + off + 17,
                fill="#666", outline="", tags="player"
            )
            self.board_canvas.create_oval(
                cx + off, cy + off,
                cx + off + 15, cy + off + 15,
                fill=player.color, outline="black", width=2, tags="player"
            )
            if player.in_jail:
                self.board_canvas.create_text(
                    cx + off + 7, cy + off + 7, text="J",
                    font=("Arial", 7, "bold"), fill="white", tags="player"
                )

    def get_board_position(self, position):
        cx, cy = self.renderer._get_center(position)
        return cx - 7, cy - 7

    def end_turn(self):
        """Termina el turno del jugador actual"""
        self.game.current_player_index = (
            self.game.current_player_index + 1) % len(self.game.players)

        # Saltar jugadores en bancarrota
        attempts = 0
        while self.game.players[self.game.current_player_index].bankrupt and attempts < len(self.game.players):
            self.game.current_player_index = (
                self.game.current_player_index + 1) % len(self.game.players)
            attempts += 1

        self.update_turn_display()

        # Resetear controles
        self.roll_button.configure(state="normal")
        self.end_turn_button.configure(state="disabled")
        self.dice_label.configure(text="Dados: - -")

    def handle_jail_turn(self, player: Player, dice1: int, dice2: int):
        """Maneja el turno de un jugador en la cárcel"""
        # Preguntar qué quiere hacer
        options = ["Lanzar dados (intentar dobles)"]

        if player.money >= 50:
            options.append("Pagar $50 de multa")

        if player.get_out_of_jail_cards > 0:
            options.append("Usar carta de salir de la cárcel")

        message = f"{player.name} está en la cárcel (turno {player.jail_turns + 1}/3)\n\n¿Qué deseas hacer?"

        # Crear ventana de diálogo personalizada
        dialog = tk.Toplevel(self.root)
        dialog.title("Cárcel")
        dialog.geometry("400x250")
        dialog.configure(bg="#2E8B57")
        dialog.transient(self.root)
        dialog.grab_set()

        tk.Label(dialog, text=message, bg="#2E8B57", fg="white", font=("Arial", 12),
                 justify=tk.CENTER, wraplength=350).pack(pady=20)

        choice = tk.StringVar(value="dice")

        def on_choice():
            dialog.destroy()

        if "Lanzar dados" in options[0]:
            tk.Radiobutton(dialog, text="Lanzar dados (intentar dobles)", variable=choice,
                           value="dice", bg="#2E8B57", fg="white",
                           selectcolor="#1e5f3d", font=("Arial", 10)).pack(anchor=tk.W, padx=40)

        if player.money >= 50:
            tk.Radiobutton(dialog, text="Pagar $50 de multa", variable=choice,
                           value="pay", bg="#2E8B57", fg="white",
                           selectcolor="#1e5f3d", font=("Arial", 10)).pack(anchor=tk.W, padx=40)

        if player.get_out_of_jail_cards > 0:
            tk.Radiobutton(dialog, text=f"Usar carta ({player.get_out_of_jail_cards} disponible(s))",
                           variable=choice, value="card", bg="#2E8B57", fg="white",
                           selectcolor="#1e5f3d", font=("Arial", 10)).pack(anchor=tk.W, padx=40)

        tk.Button(dialog, text="Aceptar", command=on_choice, bg="#4CAF50", fg="white",
                  font=("Arial", 12, "bold"), relief=tk.RAISED, bd=3).pack(pady=20)

        dialog.wait_window()

        # Procesar la elección
        pay_fine = choice.get() == "pay"
        use_card = choice.get() == "card"

        if use_card:
            player.get_out_of_jail_cards -= 1
            player.in_jail = False
            player.jail_turns = 0
            messagebox.showinfo("Saliste de la Cárcel",
                                "Usaste tu carta para salir de la cárcel")
            # Ahora se puede mover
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
        current_player = self.game.players[self.game.current_player_index]

        # Filtrar propiedades donde se puede construir
        buildable = [p for p in current_player.properties
                     if self.game.can_build_house(current_player, p)]

        if not buildable:
            messagebox.showinfo("Construir",
                                "No tienes propiedades donde puedas construir.\n\n" +
                                "Necesitas poseer todos los terrenos de un grupo de color.")
            return

        # Crear ventana de diálogo
        dialog = tk.Toplevel(self.root)
        dialog.title("Construir Casa/Hotel")
        dialog.geometry("500x400")
        dialog.configure(bg="#2E8B57")
        dialog.transient(self.root)

        tk.Label(dialog, text="Selecciona una propiedad para construir:",
                 bg="#2E8B57", fg="white", font=("Arial", 14, "bold")).pack(pady=10)

        # Frame con scroll
        canvas = tk.Canvas(dialog, bg="#2E8B57", highlightthickness=0)
        scrollbar = ttk.Scrollbar(
            dialog, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg="#2E8B57")

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        for prop in buildable:
            house_text = "HOTEL" if prop.houses == 4 else f"{prop.houses} casa(s)"
            next_text = "HOTEL" if prop.houses == 4 else "Casa"

            frame = tk.Frame(scrollable_frame, bg="white",
                             relief=tk.RAISED, bd=2)
            frame.pack(fill=tk.X, padx=10, pady=5)

            info_text = f"{prop.name}\nActual: {house_text} | Costo: ${prop.house_cost}"
            tk.Label(frame, text=info_text, bg="white", font=(
                "Arial", 10)).pack(side=tk.LEFT, padx=10)

            btn = tk.Button(frame, text=f"Construir {next_text}",
                            command=lambda p=prop: self.build_house_action(
                                p, dialog),
                            bg="#9C27B0", fg="white", font=("Arial", 10, "bold"))
            btn.pack(side=tk.RIGHT, padx=10, pady=5)

        canvas.pack(side="left", fill="both",
                    expand=True, padx=(10, 0), pady=10)
        scrollbar.pack(side="right", fill="y", pady=10, padx=(0, 10))

        tk.Button(dialog, text="Cerrar", command=dialog.destroy,
                  bg="#F44336", fg="white", font=("Arial", 12, "bold")).pack(pady=10)

    def build_house_action(self, property_obj: Property, dialog):
        """Acción de construir una casa"""
        current_player = self.game.players[self.game.current_player_index]

        if self.game.build_house(current_player, property_obj):
            house_text = "HOTEL" if property_obj.houses == 5 else f"casa #{property_obj.houses}"
            messagebox.showinfo("¡Construcción exitosa!",
                                f"Construiste una {house_text} en {property_obj.name}")
            self.update_players_display()
            dialog.destroy()
        else:
            messagebox.showerror("Error", "No se pudo construir")

    def mortgage_dialog(self):
        """Diálogo para gestionar hipotecas"""
        current_player = self.game.players[self.game.current_player_index]

        if not current_player.properties:
            messagebox.showinfo("Hipotecas", "No tienes propiedades")
            return

        # Crear ventana de diálogo
        dialog = tk.Toplevel(self.root)
        dialog.title("Gestionar Hipotecas")
        dialog.geometry("550x450")
        dialog.configure(bg="#2E8B57")
        dialog.transient(self.root)

        tk.Label(dialog, text="Gestiona las hipotecas de tus propiedades:",
                 bg="#2E8B57", fg="white", font=("Arial", 14, "bold")).pack(pady=10)

        # Frame con scroll
        canvas = tk.Canvas(dialog, bg="#2E8B57", highlightthickness=0)
        scrollbar = ttk.Scrollbar(
            dialog, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg="#2E8B57")

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        for prop in current_player.properties:
            frame = tk.Frame(scrollable_frame, bg="white",
                             relief=tk.RAISED, bd=2)
            frame.pack(fill=tk.X, padx=10, pady=5)

            status = "HIPOTECADA" if prop.mortgaged else "Normal"
            houses_text = f" ({prop.houses} casas)" if prop.houses > 0 else ""

            info_text = f"{prop.name}{houses_text}\nEstado: {status} | Valor: ${prop.price // 2}"
            tk.Label(frame, text=info_text, bg="white", font=(
                "Arial", 10)).pack(side=tk.LEFT, padx=10)

            if prop.mortgaged:
                cost = int(prop.price * 0.55)
                btn = tk.Button(frame, text=f"Quitar hipoteca (${cost})",
                                command=lambda p=prop: self.unmortgage_action(
                                    p, dialog),
                                bg="#4CAF50", fg="white", font=("Arial", 10, "bold"))
            elif prop.houses == 0:
                btn = tk.Button(frame, text=f"Hipotecar (+${prop.price // 2})",
                                command=lambda p=prop: self.mortgage_action(
                                    p, dialog),
                                bg="#FF9800", fg="white", font=("Arial", 10, "bold"))
            else:
                btn = tk.Label(frame, text="Vende las casas primero",
                               bg="#9E9E9E", fg="white", font=("Arial", 9))

            btn.pack(side=tk.RIGHT, padx=10, pady=5)

        canvas.pack(side="left", fill="both",
                    expand=True, padx=(10, 0), pady=10)
        scrollbar.pack(side="right", fill="y", pady=10, padx=(0, 10))

        tk.Button(dialog, text="Cerrar", command=dialog.destroy,
                  bg="#F44336", fg="white", font=("Arial", 12, "bold")).pack(pady=10)

    def mortgage_action(self, property_obj: Property, dialog):
        """Acción de hipotecar"""
        current_player = self.game.players[self.game.current_player_index]

        if self.game.mortgage_property(current_player, property_obj):
            messagebox.showinfo("¡Hipoteca exitosa!",
                                f"Hipotecaste {property_obj.name} y recibiste ${property_obj.price // 2}")
            self.update_players_display()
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
            dialog.destroy()
            self.mortgage_dialog()  # Reabrir para mostrar cambios
        else:
            messagebox.showerror("Error", "No se pudo quitar la hipoteca")

    def _start_auction(self, property_obj):
        active = [p for p in self.game.players if not p.bankrupt and p.money > 0 and p != property_obj.owner]
        if len(active) < 1:
            return

        winner = None
        winning_bid = 0
        all_bids = {}

        if any(not p.is_human for p in active):
            w, bid = self.game.auction_property(property_obj)
            if w:
                all_bids[w.name] = bid
                winner, winning_bid = w, bid

        human_players = [p for p in active if p.is_human and p.name not in all_bids]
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
            ctk.CTkLabel(dialog, text=f"Precio base: ${property_obj.price}",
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
                    bid = bid_vars[p.name].get()
                    if bid > winning_bid and bid <= p.money:
                        winner, winning_bid = p, bid
                        all_bids[p.name] = bid
                dialog.destroy()

            ctk.CTkButton(dialog, text="🔨 Cerrar Subasta", command=do_auction,
                         fg_color="#FF9800", font=ctk.CTkFont(size=14, weight="bold"),
                         width=180, height=40).pack(pady=15)
            dialog.wait_window()

        if winner and winning_bid > 0:
            winner.money -= winning_bid
            property_obj.owner = winner
            if property_obj not in winner.properties:
                winner.properties.append(property_obj)
            self.update_players_display()
            self._draw_owner_indicators()
            msg = f"¡{winner.name} ganó la subasta de {property_obj.name} por ${winning_bid}!"
            if winner.is_human:
                messagebox.showinfo("🏆 ¡Subasta completada!", msg)
        else:
            if any(p.is_human for p in active):
                messagebox.showinfo("Subasta", f"Nadie compró {property_obj.name}")

    def check_victory(self):
        """Verifica si hay un ganador"""
        active_players = [p for p in self.game.players if not p.bankrupt]

        if len(active_players) == 1:
            winner = active_players[0]
            total_value = winner.money + \
                sum(p.price for p in winner.properties)

            message = f"¡{winner.name} ha ganado el juego!\n\n" + \
                f"Dinero: ${winner.money}\n" + \
                f"Propiedades: {len(winner.properties)}\n" + \
                f"Valor total: ${total_value}"

            messagebox.showinfo("¡VICTORIA!", message)

            # Deshabilitar controles
            self.roll_button.configure(state="disabled")
            self.end_turn_button.configure(state="disabled")
            self.build_button.configure(state="disabled")
            self.mortgage_button.configure(state="disabled")
            self.trade_button.configure(state="disabled")

    def show_options(self):
        """Muestra el menú de opciones y ajustes"""
        dialog = ctk.CTkToplevel(self.root)
        dialog.title("⚙️ Opciones y Ajustes")
        dialog.geometry("500x400")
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
        main_frame = ctk.CTkFrame(dialog, fg_color="#3a9f6e")
        main_frame.pack(pady=10, padx=30, fill="both", expand=True)

        # Animación de dados
        anim_frame = ctk.CTkFrame(main_frame, fg_color="#2d7a56")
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
        speed_frame = ctk.CTkFrame(main_frame, fg_color="#2d7a56")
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
            main_frame,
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
        speed_labels_frame = ctk.CTkFrame(main_frame, fg_color="#3a9f6e")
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

        # Información del tablero
        info_frame = ctk.CTkFrame(main_frame, fg_color="#2d7a56")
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
            self.animate_dice = anim_var.get()
            self.animation_speed = speed_var.get()
            messagebox.showinfo(
                "✅ Guardado", "Configuración guardada correctamente")
            dialog.destroy()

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
        main_frame = ctk.CTkFrame(dialog, fg_color="#3a9f6e")
        main_frame.pack(pady=10, padx=20, fill="both", expand=True)

        # Jugador 1
        left_frame = ctk.CTkFrame(main_frame, fg_color="#2d7a56")
        left_frame.pack(side="left", padx=10, pady=10,
                        fill="both", expand=True)

        ctk.CTkLabel(
            left_frame,
            text="👤 Jugador 1:",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="white"
        ).pack(pady=5)

        player1_var = tk.StringVar()
        player1_combo = ctk.CTkComboBox(
            left_frame,
            values=[p.name for p in self.game.players if p.properties],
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
        right_frame = ctk.CTkFrame(main_frame, fg_color="#2d7a56")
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
            values=[p.name for p in self.game.players if p.properties],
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

            if player1_name == player2_name:
                messagebox.showwarning(
                    "Advertencia", "No puedes intercambiar contigo mismo")
                return

            player1 = next(
                (p for p in self.game.players if p.name == player1_name), None)
            player2 = next(
                (p for p in self.game.players if p.name == player2_name), None)

            # Obtener propiedades seleccionadas
            props1 = [prop for var, prop in prop1_vars if var.get()]
            props2 = [prop for var, prop in prop2_vars if var.get()]

            money1 = money1_var.get()
            money2 = money2_var.get()

            # Validar dinero disponible
            if money1 > player1.money:
                messagebox.showerror(
                    "Error", f"{player1.name} no tiene suficiente dinero")
                return

            if money2 > player2.money:
                messagebox.showerror(
                    "Error", f"{player2.name} no tiene suficiente dinero")
                return

            # Verificar que ningún jugador se quede sin dinero si solo intercambia dinero
            if not props1 and not props2 and money1 == 0 and money2 == 0:
                messagebox.showwarning("Advertencia", "Selecciona propiedades o dinero para intercambiar")
                return
            for prop in props1:
                player1.properties.remove(prop)
                player2.properties.append(prop)
                prop.owner = player2

            for prop in props2:
                player2.properties.remove(prop)
                player1.properties.append(prop)
                prop.owner = player1

            # Transferir dinero
            player1.money -= money1
            player1.money += money2
            player2.money -= money2
            player2.money += money1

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
        """Lanza el visualizador de entrenamiento con integración en tablero principal"""
        if not TRAINING_AVAILABLE:
            messagebox.showerror(
                "Error",
                "El visualizador de entrenamiento no está disponible.\n"
                "Asegúrate de que todos los módulos necesarios estén instalados."
            )
            return

        try:
            # Crear entrenador con integración directa en el tablero principal
            trainer = TrainingVisualizer(self)

            # Opción 1: Mostrar ventana de entrenamiento
            show_window = messagebox.askyesno(
                "Entrenamiento",
                "¿Deseas abrir la ventana de entrenamiento visual?\n\n"
                "Selecciona 'Sí' para abrir la ventana de entrenamiento.\n"
                "Selecciona 'No' para entrenar directamente en el tablero principal."
            )

            if show_window:
                # Mostrar ventana de entrenamiento
                trainer.create_training_window()
            else:
                episodes, speed = self._ask_episodes_dialog(trainer)
                if episodes is not None:
                    self.training_visualization_enabled = True
                    self._add_training_pause_button(trainer)
                    trainer.main_board_visualization = True
                    trainer.training_speed = speed
                    label = "infinito" if episodes == 0 else str(episodes)
                    trainer.start_training_on_main_board(episodes)
                    messagebox.showinfo(
                        "Entrenamiento iniciado",
                        f"Entrenamiento de {label} episodios iniciado.\n"
                        "Observa los movimientos en el tablero principal."
                    )
        except Exception as e:
            messagebox.showerror(
                "Error",
                f"No se pudo iniciar el visualizador de entrenamiento:\n{str(e)}"
            )

    def _ask_episodes_dialog(self, trainer):
        dialog = ctk.CTkToplevel(self.root)
        dialog.title("Configurar Entrenamiento")
        dialog.geometry("420x400")
        dialog.configure(fg_color="#2E8B57")
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(False, False)

        ctk.CTkLabel(
            dialog, text="Configuración del Entrenamiento",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color="white"
        ).pack(pady=(15, 5))

        main_frame = ctk.CTkFrame(dialog, fg_color="#3a9f6e")
        main_frame.pack(pady=5, padx=25, fill="x")

        episodes_var = tk.IntVar(value=100)

        ctk.CTkLabel(
            main_frame, text="Cantidad de Episodios",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="white"
        ).pack(pady=(12, 2))

        def update_ep_label(v):
            val = int(v)
            if val == 0:
                value_label.configure(text="∞ (Infinito)")
            else:
                value_label.configure(text=str(val))

        ep_slider = ctk.CTkSlider(
            main_frame, from_=0, to=10000, variable=episodes_var,
            fg_color="#4CAF50", progress_color="#45a049",
            command=update_ep_label
        )
        ep_slider.pack(pady=(5, 2), padx=20, fill="x")

        value_label = ctk.CTkLabel(
            main_frame, text="100",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color="white"
        )
        value_label.pack(pady=2)

        ctk.CTkLabel(
            main_frame, text="(0 = entrenamiento infinito)",
            font=ctk.CTkFont(size=10),
            text_color="#ccc"
        ).pack(pady=(0, 8))

        sep = ctk.CTkFrame(main_frame, height=2, fg_color="#1e5f3d")
        sep.pack(pady=5, padx=30, fill="x")

        speed_var = tk.IntVar(value=50)

        ctk.CTkLabel(
            main_frame, text="Velocidad por turno (ms)",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="white"
        ).pack(pady=(8, 2))

        def update_sp_label(v):
            speed_val_label.configure(text=f"{int(v)} ms")

        sp_slider = ctk.CTkSlider(
            main_frame, from_=1, to=500, variable=speed_var,
            fg_color="#4CAF50", progress_color="#45a049",
            command=update_sp_label
        )
        sp_slider.pack(pady=(5, 2), padx=20, fill="x")

        speed_val_label = ctk.CTkLabel(
            main_frame, text="50 ms",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color="white"
        )
        speed_val_label.pack(pady=2)

        ctk.CTkLabel(
            main_frame, text="Menor = más rápido, Mayor = más lento",
            font=ctk.CTkFont(size=10),
            text_color="#ccc"
        ).pack(pady=(0, 10))

        result = [None, None]

        def on_ok():
            result[0] = episodes_var.get()
            result[1] = speed_var.get()
            dialog.destroy()

        def on_cancel():
            dialog.destroy()

        btn_frame = ctk.CTkFrame(dialog, fg_color="#2E8B57")
        btn_frame.pack(pady=12)

        ctk.CTkButton(
            btn_frame, text="INICIAR ENTRENAMIENTO",
            command=on_ok,
            fg_color="#4CAF50", hover_color="#45a049",
            font=ctk.CTkFont(size=14, weight="bold"),
            width=160, height=40
        ).pack(side="left", padx=8)

        ctk.CTkButton(
            btn_frame, text="Cancelar",
            command=on_cancel,
            fg_color="#F44336", hover_color="#d32f2f",
            font=ctk.CTkFont(size=14, weight="bold"),
            width=120, height=40
        ).pack(side="right", padx=8)

        dialog.wait_window()
        return result[0], result[1]

    def _add_training_pause_button(self, trainer):
        self.training_pause_btn = ctk.CTkButton(
            self.control_frame,
            text="⏸️ Pausar Entrenamiento",
            command=lambda: self._toggle_training_pause(trainer),
            fg_color="#FF9800",
            hover_color="#e68900",
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.training_pause_btn.pack(pady=5, padx=10, fill=tk.X)

    def _toggle_training_pause(self, trainer):
        if trainer.training_paused:
            trainer.resume_training()
            self.training_pause_btn.configure(text="⏸️ Pausar Entrenamiento")
        else:
            trainer.pause_training()
            self.training_pause_btn.configure(text="▶️ Reanudar Entrenamiento")

    def run(self):
        """Ejecuta el juego"""
        self.root.mainloop()


if __name__ == "__main__":
    game_gui = MonopolyGUI()
    game_gui.run()
