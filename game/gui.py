#!/usr/bin/env python3
"""
Interfaz gráfica para el juego Monopoly
"""

import customtkinter as ctk
import tkinter as tk
import random
from .engine import (
    MonopolyGame,
    Player,
    Property,
    PropertyType,
    roll_for_first_player,
)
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
from .targeting import (
    build_target_options,
    filter_actions_without_targets,
    select_agent_action,
)
from .ui_components import (
    build_deed_card,
    draw_dice,
    draw_money_stack,
    property_accent,
)
from .ui_theme import (
    BG_DARK,
    BG_MID,
    BTN_BLUE,
    BTN_BLUE_GRAY,
    BTN_BLUE_GRAY_HOVER,
    BTN_BLUE_HOVER,
    BTN_GOLD,
    BTN_GOLD_HOVER,
    BTN_GRAY,
    BTN_GRAY_HOVER,
    BTN_GREEN,
    BTN_GREEN_HOVER,
    BTN_ORANGE,
    BTN_ORANGE_HOVER,
    BTN_RED,
    BTN_RED_HOVER,
    CREAM,
    CREAM_DARK,
    FELT,
    FELT_DEEP,
    FELT_LIGHT,
    FONT_DISPLAY,
    FONT_UI,
    GOLD,
    GOLD_DARK,
    GOLD_LIGHT,
    INK,
    INK_SOFT,
    PAPER,
    TEXT_DIM,
    WOOD_DARK,
    WOOD_LIGHT,
    bill_colors,
    format_money,
    player_hex,
)

# Intentar importar modelos de agentes RL
try:
    from models import STATE_SIZE, MonopolyAgent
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
        self.root.title("MONIPOLIAGENT — Monopoly de mesa")

        # Adaptar el tamaño inicial a la pantalla para que el tablero y los
        # controles quepan también en portátiles de 1366x768.
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        window_width = min(1500, max(1000, screen_width - 60))
        window_height = min(980, max(660, screen_height - 70))
        usable_height = min(window_height, screen_height - 40)
        self.board_size = max(540, min(820, usable_height - 70))
        pos_x = max(0, (screen_width - window_width) // 2)
        pos_y = max(0, (screen_height - window_height) // 2)
        self.root.geometry(
            f"{window_width}x{window_height}+{pos_x}+{pos_y}")
        self.root.minsize(1000, 640)
        self.root.configure(fg_color=FELT)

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
        self._human_extra_roll = False
        self._agent_extra_roll = False
        self._player_widgets = []
        self.trade_session = None
        self._money_anim_counter = 0
        self.setup_ui()

    # ------------------------------------------------------------------
    # Construcción de la interfaz principal
    # ------------------------------------------------------------------
    def _build_header(self):
        header = ctk.CTkFrame(
            self.root, fg_color=FELT_DEEP, corner_radius=0, height=68)
        header.pack(fill=tk.X)
        header.pack_propagate(False)

        brand = ctk.CTkFrame(header, fg_color="transparent")
        brand.pack(side=tk.LEFT, padx=22, pady=10)
        ctk.CTkLabel(
            brand, text="M", width=42, height=42, corner_radius=5,
            fg_color=WOOD_DARK, text_color=GOLD_LIGHT,
            font=ctk.CTkFont(family=FONT_DISPLAY, size=28, weight="bold"),
        ).pack(side=tk.LEFT, padx=(0, 12))

        titles = ctk.CTkFrame(brand, fg_color="transparent")
        titles.pack(side=tk.LEFT)
        ctk.CTkLabel(
            titles, text="MONIPOLIAGENT",
            font=ctk.CTkFont(family=FONT_DISPLAY, size=21, weight="bold"),
            text_color=GOLD_LIGHT,
        ).pack(anchor="w")
        ctk.CTkLabel(
            titles, text="M E S A   D E   A G E N T E S   ·   E D I C I Ó N   C L Á S I C A",
            font=ctk.CTkFont(family=FONT_UI, size=7, weight="bold"),
            text_color="#9FB8A8",
        ).pack(anchor="w", pady=(1, 0))

        meta = ctk.CTkFrame(header, fg_color="transparent")
        meta.pack(side=tk.RIGHT, padx=22)
        ctk.CTkLabel(
            meta, text="MONOPOLY CLÁSICO",
            font=ctk.CTkFont(family=FONT_DISPLAY, size=11, weight="bold"),
            text_color=GOLD_LIGHT,
        ).pack(anchor="e")
        ctk.CTkLabel(
            meta, text="2–10 jugadores  ·  agentes RL opcionales",
            font=ctk.CTkFont(family=FONT_UI, size=9),
            text_color="#9FB8A8",
        ).pack(anchor="e")

        ctk.CTkFrame(
            self.root, fg_color=GOLD_DARK, height=2, corner_radius=0
        ).pack(fill=tk.X)

    def setup_ui(self):
        """Configura la interfaz de usuario."""
        self._build_header()

        body = ctk.CTkFrame(self.root, fg_color=FELT, corner_radius=0)
        body.pack(fill=tk.BOTH, expand=True, padx=16, pady=(10, 16))

        # La mesa completa (tablero + barra lateral) se centra como un todo.
        self.table_frame = ctk.CTkFrame(
            body, fg_color=FELT, corner_radius=0)
        self.table_frame.pack(expand=True)

        self.board_frame = ctk.CTkFrame(
            self.table_frame, fg_color=WOOD_DARK, corner_radius=12,
            border_width=2, border_color=GOLD_DARK)
        self.board_frame.pack(side=tk.LEFT)

        self.board_canvas = tk.Canvas(
            self.board_frame,
            width=self.board_size,
            height=self.board_size,
            bg=WOOD_DARK,
            highlightthickness=0,
            bd=0,
        )
        self.board_canvas.pack(padx=2, pady=2)
        self.board_canvas.bind("<Button-1>", self._on_board_click)
        self.renderer = BoardRenderer(self.board_canvas, self.board_size)

        # Log opcional entre el tablero y la barra lateral.
        self.log_frame = ctk.CTkFrame(
            self.table_frame, fg_color=BG_DARK, width=260)
        self.log_header = ctk.CTkFrame(self.log_frame, fg_color=BG_DARK)
        self.log_header.pack(pady=(8, 2), padx=8, fill="x")
        ctk.CTkLabel(
            self.log_header, text="REGISTRO DE LA MESA",
            font=ctk.CTkFont(family=FONT_UI, size=11, weight="bold"),
            text_color="#8BE28B",
        ).pack()
        self.log_textbox = ctk.CTkTextbox(
            self.log_frame,
            font=ctk.CTkFont(family="Consolas", size=9),
            fg_color="#061712", text_color="#8BE28B", width=250,
        )
        self.log_textbox.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)
        self.log_visible = False

        # Barra lateral: controles fijos y lista de jugadores con scroll.
        self.control_frame = ctk.CTkFrame(
            self.table_frame, fg_color=FELT, width=390, corner_radius=0)
        self.control_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=(12, 0))
        self.control_frame.pack_propagate(False)
        control_frame = self.control_frame

        self.setup_game_info_panel(control_frame)
        self.setup_control_panel(control_frame)
        self.setup_session_toolbar(control_frame)
        self.setup_players_panel(control_frame)

        self.draw_board()

    def _create_section(self, parent, title, subtitle=None):
        card = ctk.CTkFrame(
            parent, fg_color=FELT_DEEP, corner_radius=10,
            border_width=1, border_color="#1D5A45")
        card.pack(fill=tk.X, pady=(0, 6), padx=2)

        head = ctk.CTkFrame(card, fg_color="transparent")
        head.pack(fill=tk.X, padx=12, pady=(4, 0))
        ctk.CTkLabel(
            head, text=title.upper(), height=14,
            font=ctk.CTkFont(family=FONT_UI, size=10, weight="bold"),
            text_color=GOLD_LIGHT,
        ).pack(side=tk.LEFT)
        ctk.CTkFrame(
            head, fg_color=GOLD_DARK, width=36, height=1
        ).pack(side=tk.RIGHT, pady=6)

        body = ctk.CTkFrame(card, fg_color="transparent")
        body.pack(fill=tk.X, padx=8, pady=(4, 5))
        return body

    def _action_button(self, parent, text, command, color, hover,
                       height=34, font_size=11, text_color="#FFFDF6"):
        return ctk.CTkButton(
            parent, text=text, command=command,
            fg_color=color, hover_color=hover, text_color=text_color,
            font=ctk.CTkFont(family=FONT_UI, size=font_size,
                             weight="bold"),
            height=height, corner_radius=6,
        )

    def setup_game_info_panel(self, parent):
        """Tarjeta de turno compacta con dados gráficos y efectivo."""
        info_frame = ctk.CTkFrame(
            parent, fg_color=CREAM, corner_radius=10,
            border_width=1, border_color=GOLD_DARK)
        info_frame.pack(fill=tk.X, pady=(2, 8), padx=2)

        name_row = ctk.CTkFrame(info_frame, fg_color="transparent")
        name_row.pack(fill=tk.X, padx=13, pady=(6, 0))
        self.turn_dot = ctk.CTkLabel(
            name_row, text="●", font=ctk.CTkFont(size=13),
            text_color=GOLD_DARK, width=14, height=24,
        )
        self.turn_dot.pack(side=tk.LEFT)
        self.turn_label = ctk.CTkLabel(
            name_row, text="Configurando...",
            text_color=INK, anchor="w", justify="left", height=24,
            font=ctk.CTkFont(family=FONT_DISPLAY, size=17, weight="bold"),
            wraplength=185,
        )
        self.turn_label.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.dice_canvas = tk.Canvas(
            name_row, width=56, height=28, bg=CREAM,
            highlightthickness=0, bd=0,
        )
        self.dice_canvas.pack(side=tk.RIGHT)
        draw_dice(self.dice_canvas, 0, 0, size=21, gap=6, background=CREAM)

        meta = ctk.CTkFrame(info_frame, fg_color="transparent")
        meta.pack(fill=tk.X, padx=13, pady=(0, 0))
        self.turn_cash_label = ctk.CTkLabel(
            meta, text="", text_color="#1F6B45", anchor="w", height=14,
            font=ctk.CTkFont(family=FONT_UI, size=9, weight="bold"),
        )
        self.turn_cash_label.pack(side=tk.LEFT)
        self.dice_label = ctk.CTkLabel(
            meta, text="Dados: - -", text_color=INK_SOFT,
            anchor="e", height=14,
            font=ctk.CTkFont(family=FONT_UI, size=9),
        )
        self.dice_label.pack(side=tk.RIGHT)

        self.turn_status_label = ctk.CTkLabel(
            info_frame, text="Configura una partida para comenzar",
            text_color=INK_SOFT, anchor="w", justify="left", height=14,
            font=ctk.CTkFont(family=FONT_UI, size=9),
            wraplength=300,
        )
        self.turn_status_label.pack(fill=tk.X, padx=13, pady=(0, 6))

    def _set_dice(self, dice1=0, dice2=0, message=None):
        if hasattr(self, "dice_canvas"):
            draw_dice(self.dice_canvas, dice1, dice2, size=21, gap=6,
                      background=CREAM)
        if message is None:
            if dice1 and dice2:
                message = f"{dice1} + {dice2} = {dice1 + dice2}"
            else:
                message = "Dados: - -"
        if hasattr(self, "dice_label"):
            self.dice_label.configure(text=message)

    def setup_control_panel(self, parent):
        """Controles agrupados por intención: turno, gestión y partida."""
        table = self._create_section(parent, "Mesa")

        self.roll_button = self._action_button(
            table, "LANZAR DADOS", self.roll_dice,
            BTN_GOLD, BTN_GOLD_HOVER, height=36, font_size=12,
            text_color=INK)
        self.roll_button.pack(fill=tk.X, pady=(0, 5))
        self.end_turn_button = self._action_button(
            table, "TERMINAR TURNO", self.end_turn,
            BTN_RED, BTN_RED_HOVER, height=30, font_size=9)
        self.end_turn_button.pack(fill=tk.X)
        self.roll_button.configure(state="disabled")
        self.end_turn_button.configure(state="disabled")

        management = self._create_section(parent, "Gestión")
        management.grid_columnconfigure(0, weight=1)
        management.grid_columnconfigure(1, weight=1)

        self.build_button = self._action_button(
            management, "Construir", self.build_house_dialog,
            BTN_GREEN, BTN_GREEN_HOVER, height=28, font_size=9)
        self.build_button.grid(row=0, column=0, sticky="ew", padx=3, pady=2)
        self.sell_button = self._action_button(
            management, "Vender", self.sell_house_dialog,
            "#3E6B62", "#31564F", height=28, font_size=9)
        self.sell_button.grid(row=0, column=1, sticky="ew", padx=3, pady=2)
        self.mortgage_button = self._action_button(
            management, "Hipotecas", self.mortgage_dialog,
            BTN_GRAY, BTN_GRAY_HOVER, height=28, font_size=9)
        self.mortgage_button.grid(row=1, column=0, sticky="ew", padx=3, pady=2)
        self.trade_button = self._action_button(
            management, "Intercambiar", self.trade_dialog,
            BTN_ORANGE, BTN_ORANGE_HOVER, height=28, font_size=9)
        self.trade_button.grid(row=1, column=1, sticky="ew", padx=3, pady=2)
        for button in (self.build_button, self.sell_button,
                       self.mortgage_button, self.trade_button):
            button.configure(state="disabled")

    def setup_session_toolbar(self, parent):
        """Acciones de partida en una franja compacta, siempre visible."""
        bar = ctk.CTkFrame(parent, fg_color="transparent")
        bar.pack(side=tk.BOTTOM, fill=tk.X, pady=(1, 0), padx=2)

        buttons = [
            ("Jugadores", self.setup_players, BTN_GREEN, BTN_GREEN_HOVER),
            ("Nuevo", self.new_game, BTN_BLUE_GRAY, BTN_BLUE_GRAY_HOVER),
            ("Opciones", self.show_options, BTN_GRAY, BTN_GRAY_HOVER),
        ]
        if TRAINING_AVAILABLE:
            buttons.append(("Entrenar", self.launch_training_visualizer,
                            BTN_BLUE, BTN_BLUE_HOVER))
        buttons.append(("Registro", self._toggle_log_panel,
                        "#1F4D36", "#2F7D5B"))

        self.setup_button = self._action_button(
            bar, buttons[0][0], buttons[0][1], buttons[0][2], buttons[0][3],
            height=27, font_size=8)
        self.setup_button.pack(side=tk.LEFT, fill=tk.X, expand=True,
                               padx=(0, 2))
        self.new_game_button = self._action_button(
            bar, buttons[1][0], buttons[1][1], buttons[1][2], buttons[1][3],
            height=27, font_size=8)
        self.new_game_button.pack(side=tk.LEFT, fill=tk.X, expand=True,
                                  padx=2)
        self.options_button = self._action_button(
            bar, buttons[2][0], buttons[2][1], buttons[2][2], buttons[2][3],
            height=27, font_size=8)
        self.options_button.pack(side=tk.LEFT, fill=tk.X, expand=True,
                                 padx=2)
        if TRAINING_AVAILABLE:
            self.training_button = self._action_button(
                bar, buttons[3][0], buttons[3][1], buttons[3][2], buttons[3][3],
                height=27, font_size=8)
            self.training_button.pack(side=tk.LEFT, fill=tk.X, expand=True,
                                      padx=2)
        self.log_toggle_btn = self._action_button(
            bar, buttons[-1][0], buttons[-1][1], buttons[-1][2], buttons[-1][3],
            height=27, font_size=8)
        self.log_toggle_btn.pack(side=tk.LEFT, fill=tk.X, expand=True,
                                 padx=(2, 0))

        for button in (self.setup_button, self.new_game_button,
                       self.options_button, self.log_toggle_btn):
            button.configure(width=1)
        if TRAINING_AVAILABLE:
            self.training_button.configure(width=1)

    def setup_players_panel(self, parent):
        """Panel de jugadores con tarjetas tipo billete."""
        self.players_frame = ctk.CTkFrame(parent, fg_color="transparent")
        self.players_frame.pack(fill=tk.BOTH, expand=True)

        header = ctk.CTkFrame(self.players_frame, fg_color="transparent")
        header.pack(pady=(0, 2), padx=4, fill="x")
        ctk.CTkLabel(
            header, text="JUGADORES", height=14,
            font=ctk.CTkFont(family=FONT_UI, size=10, weight="bold"),
            text_color=GOLD_LIGHT,
        ).pack(side=tk.LEFT, padx=(4, 0))
        self.players_count_label = ctk.CTkLabel(
            header, text="0 EN MESA", height=14,
            font=ctk.CTkFont(family=FONT_UI, size=9),
            text_color=TEXT_DIM,
        )
        self.players_count_label.pack(side=tk.RIGHT, padx=(0, 4))

        self.scrollable_frame = ctk.CTkScrollableFrame(
            self.players_frame, fg_color=FELT,
            scrollbar_button_color="#2A5A47",
            scrollbar_button_hover_color=GOLD_DARK,
        )
        self.scrollable_frame.pack(fill=tk.BOTH, expand=True,
                                   padx=2, pady=0)

        self.players_empty_label = ctk.CTkLabel(
            self.scrollable_frame,
            text=("Aún no hay jugadores en la mesa.\n\n"
                  "Usa «Configurar» para abrir la partida."),
            fg_color=CREAM_DARK, text_color=INK_SOFT, corner_radius=8,
            height=80, justify="center",
            font=ctk.CTkFont(family=FONT_UI, size=10),
        )
        self.players_empty_label.pack(fill=tk.X, padx=4, pady=8)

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
        self._draw_trade_highlights()

    def _draw_owner_indicators(self):
        self.board_canvas.delete("owner_mark")
        for pos, prop in self.game.properties.items():
            if prop.owner:
                self.renderer.draw_owner_indicator(
                    pos, player_hex(prop.owner.color))

    # ------------------------------------------------------------------
    # Selección de propiedades en el tablero durante un intercambio
    # ------------------------------------------------------------------
    def _on_board_click(self, event):
        """Marca la propiedad clicada mientras la mesa de tratos está abierta."""
        if self.trade_session is None:
            return
        position = self.renderer.position_at(event.x, event.y)
        if position is None:
            return
        self.toggle_trade_property(position)

    def _new_trade_session(self, owner_player=None):
        """Crea el estado compartido entre el diálogo y los clics del tablero."""
        session = {
            "dialog": None,
            "owner_player": owner_player,
            "player1": None,
            "player2": None,
            "player1_var": None,
            "player2_var": None,
            "vars1": {},
            "vars2": {},
            "legend": None,
            "status": None,
        }
        self.trade_session = session
        self.board_canvas.configure(cursor="hand2")
        return session

    def _end_trade_session(self):
        """Cierra la selección activa y limpia el resaltado del tablero."""
        self.trade_session = None
        try:
            self.board_canvas.configure(cursor="")
        except tk.TclError:
            pass
        self._draw_trade_highlights()

    def _close_trade_session(self):
        """Cierra el diálogo de tratos si sigue abierto."""
        session = self.trade_session
        dialog = None if session is None else session.get("dialog")
        self._end_trade_session()
        if dialog is not None:
            try:
                dialog.destroy()
            except tk.TclError:
                pass

    def _find_trade_player(self, name):
        return next((p for p in self.game.players if p.name == name), None)

    def _select_trade_player(self, slot, player):
        """Fija un jugador en la mesa de tratos sin tocar las listas a mano."""
        session = self.trade_session
        if session is None or player is None:
            return
        var = session.get(f"player{slot}_var")
        if var is None:
            return
        try:
            var.set(player.name)
        except tk.TclError:
            pass

    def _set_trade_status(self, text):
        session = self.trade_session
        label = None if session is None else session.get("status")
        if label is None:
            return
        try:
            label.configure(text=text)
        except tk.TclError:
            pass

    def toggle_trade_property(self, position):
        """Marca o desmarca una propiedad del tablero para el trato abierto.

        Si la propiedad es de un jugador que aún no está en la mesa, su dueño
        pasa automáticamente a ser el rival del trato.
        """
        session = self.trade_session
        if session is None:
            return False
        prop = self.game.properties.get(position)
        if prop is None:
            return False
        if prop.owner is None:
            self._set_trade_status(
                f"{prop.name} no tiene dueño y no puede intercambiarse.")
            return False

        owner = prop.owner
        player1 = session["player1"]
        player2 = session["player2"]

        if owner is player1:
            bucket = session["vars1"]
        elif owner is player2:
            bucket = session["vars2"]
        elif owner is session.get("owner_player"):
            # El jugador que abrió la mesa recupera su lado del trato.
            self._select_trade_player(1, owner)
            bucket = session["vars1"]
        else:
            # Al clicar la propiedad de otro jugador, ese pasa a ser el rival.
            self._select_trade_player(2, owner)
            bucket = session["vars2"]

        player1 = session["player1"]
        player2 = session["player2"]
        if player1 is not None and player1 is player2:
            self._set_trade_status(
                "Elige dos jugadores distintos para intercambiar.")
            return False

        var = bucket.get(position)
        if var is None:
            self._set_trade_status(
                f"{prop.name} no aparece en la lista del trato.")
            return False
        var.set(not var.get())
        if var.get():
            self._set_trade_status(
                f"{prop.name}: {owner.name} la aporta al trato.")
        else:
            self._set_trade_status(f"{prop.name}: selección quitada.")
        self._draw_trade_highlights()
        return True

    def _draw_trade_highlights(self):
        self.board_canvas.delete("trade_mark")
        session = getattr(self, "trade_session", None)
        if session is None or not self.renderer.params:
            return
        for position, var in session["vars1"].items():
            if var.get():
                self._draw_trade_mark(position, BTN_GREEN, "1")
        for position, var in session["vars2"].items():
            if var.get():
                self._draw_trade_mark(position, GOLD, "2")

    def _draw_trade_mark(self, position, color, badge):
        x, y, w, h = self.renderer._square_coords(position)
        self.board_canvas.create_rectangle(
            x + 1, y + 1, x + w - 1, y + h - 1,
            outline=color, width=3, tags="trade_mark")
        if 1 <= position <= 9:
            bx, by = x + w - 10, y + h - 10
        elif 11 <= position <= 19:
            bx, by = x + 10, y + 10
        else:
            bx, by = x + w - 10, y + 10
        self.board_canvas.create_oval(
            bx - 7, by - 7, bx + 7, by + 7,
            fill=color, outline=PAPER, width=1, tags="trade_mark")
        self.board_canvas.create_text(
            bx, by, text=badge, fill=PAPER,
            font=("Arial", 7, "bold"), tags="trade_mark")

    def _notice_parent(self):
        """Devuelve la ventana modal activa o la raíz de la aplicación."""
        try:
            grabbed = self.root.grab_current()
        except tk.TclError:
            grabbed = None
        if grabbed is not None:
            try:
                if grabbed.winfo_exists():
                    return grabbed
            except tk.TclError:
                pass
        return self.root

    def _center_dialog(self, dialog, base_w, base_h, bottom_margin=94):
        """Centra una tarjeta teniendo en cuenta el escalado de Windows."""
        scale = ctk.ScalingTracker.get_window_scaling(dialog) or 1.0
        actual_w = round(base_w * scale)
        actual_h = round(base_h * scale)
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        dialog_x = max(0, (screen_w - actual_w) // 2)
        dialog_y = max(
            0, min((screen_h - actual_h) // 2,
                   screen_h - actual_h - bottom_margin))
        dialog.geometry(f"{base_w}x{base_h}+{dialog_x}+{dialog_y}")

    def _show_notice(self, title, message, kind="info", parent=None,
                     button_text="Aceptar"):
        """Sustituye los avisos nativos por una tarjeta de Monopoly."""
        parent = parent or self._notice_parent()
        try:
            previous_grab = self.root.grab_current()
        except tk.TclError:
            previous_grab = None

        accents = {
            "info": (GOLD_DARK, BTN_GOLD_HOVER, "i", "AVISO DE LA MESA"),
            "success": (BTN_GREEN, BTN_GREEN_HOVER, "✓",
                        "OPERACIÓN COMPLETADA"),
            "warning": (BTN_ORANGE, BTN_ORANGE_HOVER, "!",
                        "ATENCIÓN"),
            "error": (BTN_RED, BTN_RED_HOVER, "✕", "NO SE PUDO COMPLETAR"),
        }
        accent, hover, symbol, heading = accents.get(
            kind, accents["info"])

        dialog = ctk.CTkToplevel(parent)
        dialog.title(title)
        dialog.configure(fg_color=FELT_DEEP)
        dialog.transient(parent)
        dialog.grab_set()
        dialog.resizable(False, False)
        self._center_dialog(dialog, 540, 360)

        ctk.CTkLabel(
            dialog, text=heading,
            font=ctk.CTkFont(family=FONT_UI, size=9, weight="bold"),
            text_color=GOLD_LIGHT,
        ).pack(pady=(14, 2))

        card = ctk.CTkFrame(
            dialog, fg_color=PAPER, corner_radius=8,
            border_width=2, border_color=accent)
        card.pack(fill="both", expand=True, padx=36, pady=(0, 12))

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=18, pady=14)

        ctk.CTkLabel(
            inner, text=symbol, width=42, height=42, corner_radius=21,
            fg_color=accent, text_color=PAPER,
            font=ctk.CTkFont(family=FONT_UI, size=18, weight="bold"),
        ).pack(pady=(0, 6))

        ctk.CTkLabel(
            inner, text=title,
            font=ctk.CTkFont(family=FONT_DISPLAY, size=20, weight="bold"),
            text_color=INK, wraplength=420, justify="center",
        ).pack()

        ctk.CTkFrame(inner, fg_color=accent, height=2, width=90).pack(
            pady=(6, 8))

        ctk.CTkLabel(
            inner, text=message,
            font=ctk.CTkFont(family=FONT_UI, size=11),
            text_color=INK, wraplength=420, justify="left", anchor="w",
        ).pack(fill="both", expand=True, anchor="w")

        def close():
            try:
                dialog.destroy()
            finally:
                if previous_grab is not None:
                    try:
                        if previous_grab.winfo_exists():
                            previous_grab.grab_set()
                    except tk.TclError:
                        pass

        ctk.CTkButton(
            inner, text=button_text, command=close,
            fg_color=accent, hover_color=hover,
            font=ctk.CTkFont(family=FONT_UI, size=12, weight="bold"),
            height=38, corner_radius=6,
        ).pack(side="bottom", fill="x", pady=(10, 0))

        dialog.protocol("WM_DELETE_WINDOW", close)
        dialog.bind("<Return>", lambda _event: close())
        dialog.bind("<Escape>", lambda _event: close())
        dialog.wait_window()

    def _ask_confirm(self, title, message, kind="question", parent=None,
                     yes_text="Sí", no_text="Cancelar"):
        """Confirmación con tarjeta temática; devuelve True o False."""
        parent = parent or self._notice_parent()
        try:
            previous_grab = self.root.grab_current()
        except tk.TclError:
            previous_grab = None

        accent = BTN_GREEN if kind == "success" else GOLD_DARK
        hover = BTN_GREEN_HOVER if kind == "success" else BTN_GOLD_HOVER

        dialog = ctk.CTkToplevel(parent)
        dialog.title(title)
        dialog.configure(fg_color=FELT_DEEP)
        dialog.transient(parent)
        dialog.grab_set()
        dialog.resizable(False, False)
        self._center_dialog(dialog, 540, 340)

        ctk.CTkLabel(
            dialog, text="CONFIRMACIÓN",
            font=ctk.CTkFont(family=FONT_UI, size=9, weight="bold"),
            text_color=GOLD_LIGHT,
        ).pack(pady=(14, 2))

        card = ctk.CTkFrame(
            dialog, fg_color=PAPER, corner_radius=8,
            border_width=2, border_color=GOLD_DARK)
        card.pack(fill="both", expand=True, padx=36, pady=(0, 12))

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=18, pady=14)

        ctk.CTkLabel(
            inner, text="?", width=42, height=42, corner_radius=21,
            fg_color=GOLD_DARK, text_color=PAPER,
            font=ctk.CTkFont(family=FONT_UI, size=20, weight="bold"),
        ).pack(pady=(0, 6))

        ctk.CTkLabel(
            inner, text=title,
            font=ctk.CTkFont(family=FONT_DISPLAY, size=20, weight="bold"),
            text_color=INK, wraplength=420, justify="center",
        ).pack()

        ctk.CTkFrame(inner, fg_color=GOLD_DARK, height=2, width=90).pack(
            pady=(6, 8))

        ctk.CTkLabel(
            inner, text=message,
            font=ctk.CTkFont(family=FONT_UI, size=11),
            text_color=INK, wraplength=420, justify="left", anchor="w",
        ).pack(fill="both", expand=True, anchor="w")

        result = [False]

        def finish(value):
            result[0] = value
            try:
                dialog.destroy()
            finally:
                if previous_grab is not None:
                    try:
                        if previous_grab.winfo_exists():
                            previous_grab.grab_set()
                    except tk.TclError:
                        pass

        buttons = ctk.CTkFrame(inner, fg_color="transparent")
        buttons.pack(side="bottom", fill="x", pady=(12, 0))
        ctk.CTkButton(
            buttons, text=no_text, command=lambda: finish(False),
            fg_color=BTN_GRAY, hover_color=BTN_GRAY_HOVER,
            font=ctk.CTkFont(family=FONT_UI, size=12, weight="bold"),
            height=38, corner_radius=6,
        ).pack(side="left", fill="x", expand=True, padx=(0, 5))
        ctk.CTkButton(
            buttons, text=yes_text, command=lambda: finish(True),
            fg_color=accent, hover_color=hover,
            font=ctk.CTkFont(family=FONT_UI, size=12, weight="bold"),
            height=38, corner_radius=6,
        ).pack(side="right", fill="x", expand=True, padx=(5, 0))

        dialog.protocol("WM_DELETE_WINDOW", lambda: finish(False))
        dialog.bind("<Return>", lambda _event: finish(True))
        dialog.bind("<Escape>", lambda _event: finish(False))
        dialog.wait_window()
        return result[0]

    def new_game(self):
        """Reinicia la partida y deja la app lista para configurar otra."""
        if self._training_active:
            self._show_notice(
                "Entrenamiento en curso",
                "Detén el entrenamiento antes de iniciar una partida nueva.",
                "warning")
            return
        if self.trade_session is not None:
            self._close_trade_session()
        if self.game.game_started and self.game.players:
            if not self._ask_confirm(
                    "Nuevo Juego", "¿Reiniciar la partida actual?",
                    yes_text="Reiniciar"):
                return

        self._game_generation += 1
        self._game_over_shown = False
        self._agent_turn_scheduled = False
        self._agent_turn_active = False
        self._human_extra_roll = False
        self._agent_extra_roll = False
        self.last_dice_roll = (0, 0)
        self.game.reset()

        self.turn_label.configure(text="Configurando juego...")
        self.turn_cash_label.configure(text="")
        self.turn_status_label.configure(text="Configura una partida para comenzar")
        self.turn_dot.configure(text_color=GOLD_DARK)
        self._set_dice()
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
        dialog.title("Configuración de Jugadores y Agentes")
        dialog.geometry("760x600")
        dialog.configure(fg_color=FELT)
        dialog.transient(self.root)
        dialog.grab_set()

        ctk.CTkLabel(
            dialog, text="CONFIGURACIÓN DE JUGADORES",
            font=ctk.CTkFont(family=FONT_DISPLAY, size=22, weight="bold"),
            text_color=GOLD_LIGHT,
        ).pack(pady=(18, 0))
        ctk.CTkLabel(
            dialog, text="Elige nombres, fichas y quién juega como agente RL",
            font=ctk.CTkFont(family=FONT_UI, size=10),
            text_color=TEXT_DIM,
        ).pack(pady=(2, 12))

        # Frame para número de jugadores
        num_frame = ctk.CTkFrame(
            dialog, fg_color=BG_MID, corner_radius=8,
            border_width=1, border_color="#1D5A45")
        num_frame.pack(pady=4, padx=28, fill="x")

        ctk.CTkLabel(
            num_frame,
            text="Jugadores en la mesa",
            font=ctk.CTkFont(family=FONT_UI, size=12, weight="bold"),
            text_color=CREAM
        ).pack(side="left", padx=20, pady=10)

        num_players_var = tk.IntVar(
            value=max(2, min(10, int(self.settings.get("last_num_players", 2)))))
        num_spinbox = ctk.CTkOptionMenu(
            num_frame,
            values=["2", "3", "4", "5", "6", "7", "8", "9", "10"],
            variable=num_players_var,
            fg_color=GOLD,
            button_color=GOLD_DARK,
            button_hover_color=GOLD_LIGHT,
            text_color=INK,
            font=ctk.CTkFont(family=FONT_UI, size=12, weight="bold"),
            width=92
        )
        num_spinbox.pack(side="right", padx=16, pady=10)

        # Frame para nombres de jugadores
        names_frame = ctk.CTkScrollableFrame(
            dialog,
            fg_color=FELT,
            height=320,
            scrollbar_button_color=WOOD_LIGHT,
            scrollbar_button_hover_color=GOLD_DARK,
        )
        names_frame.pack(pady=6, padx=28, fill="both", expand=True)

        player_entries = []
        player_type_vars = []  # Para seleccionar humano/agente
        player_frames = []
        colors = ["red", "blue", "green", "yellow", "purple", "orange"]
        color_names = ["Rojo", "Azul", "Verde", "Amarillo",
                       "Púrpura", "Naranja"]

        # Tipos de jugador disponibles
        player_types = ["Humano", "Agente RL"]

        # Colores y nombres extendidos para más jugadores
        extended_colors = colors + ["pink", "brown", "cyan", "magenta"]
        extended_color_names = color_names + \
            ["Rosa", "Marrón", "Celeste", "Magenta"]

        for i in range(10):  # Aumentado a 10 jugadores
            player_frame = ctk.CTkFrame(
                names_frame, fg_color=CREAM, corner_radius=7,
                border_width=1, border_color=CREAM_DARK)
            player_frame._monopoly_player_row = i
            player_frames.append(player_frame)

            ctk.CTkFrame(
                player_frame, width=12, height=12, corner_radius=6,
                fg_color=player_hex(extended_colors[i]),
            ).pack(side="left", padx=(10, 6), pady=9)

            color_label = ctk.CTkLabel(
                player_frame,
                text=extended_color_names[i] if i < len(
                    extended_color_names) else f"Color {i+1}",
                font=ctk.CTkFont(family=FONT_UI, size=10, weight="bold"),
                text_color=INK,
                width=74, anchor="w",
            )
            color_label.pack(side="left", padx=(0, 4), pady=8)

            entry = ctk.CTkEntry(
                player_frame,
                placeholder_text=f"Jugador {i+1}",
                placeholder_text_color=INK_SOFT,
                font=ctk.CTkFont(family=FONT_UI, size=11),
                fg_color=PAPER, text_color=INK,
                border_color=CREAM_DARK, border_width=1,
                width=210, height=30,
            )
            entry.pack(side="left", padx=4, pady=6, fill="x", expand=True)
            player_entries.append(entry)

            # Tipo de jugador (Humano/Agente)
            type_var = tk.StringVar(value="Humano")
            type_combo = ctk.CTkComboBox(
                player_frame,
                values=player_types,
                variable=type_var,
                font=ctk.CTkFont(family=FONT_UI, size=10),
                fg_color=PAPER, text_color=INK,
                button_color=CREAM_DARK, button_hover_color=GOLD_LIGHT,
                dropdown_fg_color=CREAM, dropdown_text_color=INK,
                dropdown_hover_color=GOLD_LIGHT,
                border_color=CREAM_DARK, border_width=1,
                width=118, height=30,
                state="readonly"
            )
            type_combo.pack(side="right", padx=8, pady=6)
            player_type_vars.append(type_var)

        def update_player_rows(*_args):
            """Muestra únicamente las filas de los jugadores elegidos."""
            num = max(2, min(10, int(num_players_var.get())))
            for row in player_frames:
                row.pack_forget()
            for row in player_frames[:num]:
                row.pack(pady=4, padx=8, fill="x")
            try:
                names_frame._parent_canvas.yview_moveto(0)
            except AttributeError:
                pass

        num_players_var.trace_add("write", update_player_rows)
        update_player_rows()

        # Checkbox para animación de dados
        anim_var = tk.BooleanVar(value=self.animate_dice)
        anim_check = ctk.CTkCheckBox(
            dialog,
            text="Activar animación de dados",
            variable=anim_var,
            font=ctk.CTkFont(family=FONT_UI, size=11, weight="bold"),
            text_color=CREAM,
            fg_color=GOLD,
            hover_color=GOLD_LIGHT,
            checkmark_color=INK,
        )
        anim_check.pack(pady=10)

        # Frame para botones
        button_frame = ctk.CTkFrame(dialog, fg_color=FELT)
        button_frame.pack(pady=(2, 16))

        def on_start():
            num = int(num_players_var.get())
            self._game_generation += 1
            self._agent_turn_scheduled = False
            self._agent_turn_active = False
            self._game_over_shown = False
            self._human_extra_roll = False
            self._agent_extra_roll = False
            self.last_dice_roll = (0, 0)
            self.game.reset()
            self.game.players = []
            self._set_dice()
            self.turn_cash_label.configure(text="")
            self.turn_status_label.configure(
                text="Partida en curso · elige una acción")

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
                                state_size=STATE_SIZE, action_size=10)
                            model_warnings.append(
                                f"{name}: no hay modelo compatible con el "
                                f"estado rico de {STATE_SIZE} features, "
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

            self._start_game_with_roll()

            if model_warnings:
                self.root.after(
                    150,
                    lambda: self._show_notice(
                        "Agentes RL",
                        "\n".join(model_warnings[:6]),
                        "warning"))

        def on_cancel():
            dialog.destroy()

        start_button = ctk.CTkButton(
            button_frame,
            text="▶ Iniciar Juego",
            command=on_start,
            fg_color=GOLD,
            hover_color=BTN_GOLD_HOVER,
            text_color=INK,
            font=ctk.CTkFont(family=FONT_UI, size=13, weight="bold"),
            width=160,
            height=40,
            corner_radius=6,
        )
        start_button.pack(side="left", padx=10)

        cancel_button = ctk.CTkButton(
            button_frame,
            text="Cancelar",
            command=on_cancel,
            fg_color=BTN_RED,
            hover_color=BTN_RED_HOVER,
            font=ctk.CTkFont(family=FONT_UI, size=12, weight="bold"),
            width=120,
            height=40,
            corner_radius=6,
        )
        cancel_button.pack(side="right", padx=10)

        dialog.wait_window()

    def update_players_display(self):
        """Actualiza las tarjetas de jugador: ficha, efectivo y patrimonio."""
        if not hasattr(self, "_player_widgets"):
            self._player_widgets = []

        widgets = self._player_widgets
        if hasattr(self, "players_count_label"):
            self.players_count_label.configure(
                text=f"{len(self.game.players)} EN MESA")
        if hasattr(self, "players_empty_label"):
            if self.game.players:
                self.players_empty_label.pack_forget()
            else:
                self.players_empty_label.pack(fill=tk.X, padx=4, pady=8)

        while len(widgets) < len(self.game.players):
            pw = {'active': True}
            pw['frame'] = ctk.CTkFrame(
                self.scrollable_frame, fg_color=CREAM, corner_radius=8,
                border_width=1, border_color=CREAM_DARK)
            pw['frame'].pack(fill=tk.X, pady=2, padx=2)

            pw['stripe'] = ctk.CTkFrame(
                pw['frame'], width=6, height=1, corner_radius=3)
            pw['stripe'].pack(side=tk.LEFT, fill=tk.Y, padx=(5, 0), pady=5)

            content = ctk.CTkFrame(pw['frame'], fg_color="transparent")
            content.pack(side=tk.LEFT, fill=tk.BOTH, expand=True,
                         padx=(7, 9), pady=4)

            top = ctk.CTkFrame(content, fg_color="transparent")
            top.pack(fill=tk.X)
            pw['name'] = ctk.CTkLabel(
                top, font=ctk.CTkFont(family=FONT_DISPLAY, size=11,
                                      weight="bold"),
                text_color=INK, anchor="w", height=17)
            pw['name'].pack(side=tk.LEFT)
            pw['money'] = ctk.CTkLabel(
                top, font=ctk.CTkFont(family=FONT_DISPLAY, size=15,
                                      weight="bold"),
                text_color="#1F6B45", anchor="e", height=17)
            pw['money'].pack(side=tk.RIGHT)

            bottom = ctk.CTkFrame(content, fg_color="transparent")
            bottom.pack(fill=tk.X, pady=(0, 0))
            pw['detail'] = ctk.CTkLabel(
                bottom, font=ctk.CTkFont(family=FONT_UI, size=8),
                text_color=INK_SOFT, anchor="w", height=12)
            pw['detail'].pack(side=tk.LEFT, fill=tk.X, expand=True)
            pw['bills'] = tk.Canvas(
                bottom, width=38, height=16, bg=CREAM,
                highlightthickness=0, bd=0)
            pw['bills'].pack(side=tk.RIGHT, padx=(6, 0))
            widgets.append(pw)

        while len(widgets) > len(self.game.players):
            pw = widgets.pop()
            pw['frame'].destroy()

        for i, player in enumerate(self.game.players):
            pw = widgets[i]
            is_current = i == self.game.current_player_index
            bankrupt = bool(getattr(player, "bankrupt", False))
            if bankrupt:
                card_bg, border, name_color = "#D9D2C2", "#B8AE99", "#7A6F5C"
            elif is_current:
                card_bg, border, name_color = "#FBF3DF", GOLD, INK
            else:
                card_bg, border, name_color = CREAM, CREAM_DARK, INK

            pw['frame'].configure(
                fg_color=card_bg, border_color=border,
                border_width=2 if is_current else 1)
            pw['stripe'].configure(
                fg_color="#8C8577" if bankrupt else player_hex(player.color))

            marker = "► " if is_current and not bankrupt else ""
            status = "  ✕" if bankrupt else ("  · cárcel" if player.in_jail else "")
            pw['name'].configure(
                text=marker + player.name + status, text_color=name_color)

            draw_money_stack(pw['bills'], player.money, width=38, height=16,
                             background=card_bg)
            if bankrupt:
                money_color = "#8C8577"
            elif player.money <= 100:
                money_color = "#A61B29"
            else:
                money_color = "#1F6B45"
            pw['money'].configure(
                text=format_money(player.money), text_color=money_color)

            houses = sum(p.houses for p in player.properties)
            net_worth = self.game.get_net_worth(player)
            detail = (f"{len(player.properties)} props · {houses} casas · "
                      f"neto {format_money(net_worth)}")
            if bankrupt:
                detail = "BANCARROTA · " + detail
            pw['detail'].configure(
                text=detail, text_color="#8C8577" if bankrupt else INK_SOFT)

    def darken_color(self, color: str) -> str:
        """Oscurece un color para el efecto de turno actual"""
        color_map = {
            "red": "#8B0000",
            "blue": "#00008B",
            "green": "#1F6B45",
            "yellow": "#B8860B",
            "purple": "#4B0082",
            "orange": "#D97706"
        }
        return color_map.get(color, color)

    def update_turn_display(self):
        """Actualiza la tarjeta de turno: nombre, ficha, efectivo y estado."""
        if not self.game.players:
            return
        index = self.game.current_player_index
        if index >= len(self.game.players):
            return
        current_player = self.game.players[index]
        self.turn_dot.configure(
            text_color=player_hex(current_player.color))
        self.turn_label.configure(text=current_player.name)
        self.turn_cash_label.configure(
            text=f"{format_money(current_player.money)} en efectivo")

        if current_player.bankrupt:
            status = "Fuera de la partida"
        elif current_player.in_jail:
            status = f"En la cárcel · turno {current_player.jail_turns + 1}/3"
        elif getattr(current_player, "is_rl_agent", False) or \
                not current_player.is_human:
            status = "Agente RL · jugando su turno"
        else:
            status = "Tu turno · lanza los dados"
        self.turn_status_label.configure(text=status)

    def _start_game_with_roll(self):
        """Resuelve la tirada inicial que decide quién empieza la partida."""
        players = [p for p in self.game.players if not p.bankrupt]
        if not players:
            return
        self._disable_game_controls()
        if len(players) == 1:
            self._begin_first_turn(players[0])
            return
        winner, rounds = roll_for_first_player(players)
        self._show_first_roll_dialog(winner, rounds)

    def _begin_first_turn(self, winner):
        """Da el turno inicial al ganador de la tirada de dados."""
        if winner is None:
            return
        try:
            self.game.current_player_index = self.game.players.index(winner)
        except ValueError:
            return
        self.update_turn_display()
        self._set_dice()
        self.end_turn_button.configure(state="disabled")
        self.roll_button.configure(state="disabled")
        self.draw_players_on_board()
        self.update_players_display()
        if winner.is_human:
            self._enable_human_controls()
        else:
            self._disable_game_controls()
            self._schedule_agent_turn()

    def _show_first_roll_dialog(self, winner, rounds):
        """Anima la tirada inicial y arranca el turno del ganador."""
        if winner is None:
            return
        if not rounds:
            self._begin_first_turn(winner)
            return

        players = [p for p in self.game.players if not p.bankrupt]
        dialog = ctk.CTkToplevel(self.root)
        dialog.title("Tirada inicial")
        dialog.configure(fg_color=FELT)
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(False, False)
        dialog.protocol("WM_DELETE_WINDOW", lambda: None)

        width = 520
        height = min(720, 205 + 42 * len(players))
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        dialog.geometry(
            f"{width}x{height}+{max(0, (screen_w - width) // 2)}"
            f"+{max(0, (screen_h - height) // 2)}")

        ctk.CTkLabel(
            dialog, text="TIRADA INICIAL",
            font=ctk.CTkFont(family=FONT_DISPLAY, size=24, weight="bold"),
            text_color=GOLD_LIGHT,
        ).pack(pady=(18, 0))
        ctk.CTkLabel(
            dialog,
            text="Cada jugador lanza dos dados. Quien saque la suma más "
                 "alta empieza la partida.",
            font=ctk.CTkFont(family=FONT_UI, size=10),
            text_color=TEXT_DIM, wraplength=450, justify="center",
        ).pack(pady=(3, 10))

        table = ctk.CTkFrame(
            dialog, fg_color=BG_MID, corner_radius=10,
            border_width=1, border_color=WOOD_LIGHT)
        table.pack(padx=24, pady=(0, 8), fill="both", expand=True)

        rows = {}
        for player in players:
            row = ctk.CTkFrame(
                table, fg_color=CREAM, corner_radius=7,
                border_width=2, border_color=CREAM_DARK)
            row.pack(fill="x", padx=10, pady=3)

            ctk.CTkFrame(
                row, width=13, height=13, corner_radius=7,
                fg_color=player_hex(player.color),
            ).pack(side="left", padx=(10, 7), pady=9)

            name_label = ctk.CTkLabel(
                row, text=player.name, width=160, anchor="w",
                font=ctk.CTkFont(family=FONT_UI, size=11, weight="bold"),
                text_color=INK)
            name_label.pack(side="left")

            canvas = tk.Canvas(
                row, width=48, height=28, bg=CREAM, highlightthickness=0)
            canvas.pack(side="left", padx=6)
            draw_dice(canvas, 0, 0, size=16, gap=5, background=CREAM)

            total = ctk.CTkLabel(
                row, text="—", width=52,
                font=ctk.CTkFont(
                    family=FONT_DISPLAY, size=15, weight="bold"),
                text_color=INK_SOFT)
            total.pack(side="right", padx=12)

            rows[id(player)] = {
                "frame": row, "canvas": canvas, "total": total,
            }

        status = ctk.CTkLabel(
            dialog, text="Preparando la tirada…",
            font=ctk.CTkFont(family=FONT_UI, size=11, weight="bold"),
            text_color=CREAM, wraplength=450, justify="center",
        )
        status.pack(pady=(0, 14))

        generation = self._game_generation
        finished = {"value": False}

        def alive():
            if finished["value"] or generation != self._game_generation:
                return False
            try:
                return bool(dialog.winfo_exists())
            except tk.TclError:
                return False

        def highlight(player, active):
            row = rows.get(id(player))
            if row is None:
                return
            row["frame"].configure(
                border_color=GOLD if active else CREAM_DARK)

        def settle(player, dice1, dice2):
            row = rows.get(id(player))
            if row is None:
                return 0
            draw_dice(row["canvas"], dice1, dice2, size=16, gap=5,
                      background=CREAM)
            total = dice1 + dice2
            row["total"].configure(text=str(total))
            return total

        def finish():
            if finished["value"]:
                return
            finished["value"] = True
            try:
                dialog.grab_release()
            except tk.TclError:
                pass
            dialog.destroy()
            self._begin_first_turn(winner)

        def end_round(round_index):
            if not alive():
                return
            entries = rounds[round_index]
            best = max(dice1 + dice2 for _, dice1, dice2 in entries)
            leaders = [player for player, dice1, dice2 in entries
                       if dice1 + dice2 == best]
            if round_index == len(rounds) - 1 and len(leaders) == 1:
                champion = leaders[0]
                row = rows.get(id(champion))
                if row is not None:
                    row["frame"].configure(
                        fg_color=GOLD_LIGHT, border_color=GOLD_DARK)
                status.configure(
                    text=f"¡{champion.name} empieza la partida "
                         f"con {best}!")
                self.root.after(1400, finish)
                return
            if round_index == len(rounds) - 1:
                champion = (winner if any(p is winner for p in leaders)
                            else leaders[0])
                status.configure(
                    text=f"¡{champion.name} empieza la partida!")
                self.root.after(1400, finish)
                return
            names = " y ".join(player.name for player in leaders)
            status.configure(
                text=f"Empate a {best} entre {names}. Tiran de nuevo…")
            for player in leaders:
                row = rows.get(id(player))
                if row is None:
                    continue
                row["total"].configure(text="—")
                draw_dice(row["canvas"], 0, 0, size=16, gap=5,
                          background=CREAM)
                highlight(player, False)
            self.root.after(
                1000, lambda: play_entry(round_index + 1, 0))

        def play_entry(round_index, entry_index):
            if not alive():
                return
            entries = rounds[round_index]
            if entry_index >= len(entries):
                end_round(round_index)
                return
            player, dice1, dice2 = entries[entry_index]
            highlight(player, True)
            status.configure(text=f"{player.name} lanza los dados…")
            step = {"value": 0}

            def flicker():
                if not alive():
                    return
                if step["value"] < 4:
                    show1 = random.randint(1, 6)
                    show2 = random.randint(1, 6)
                    settle(player, show1, show2)
                    step["value"] += 1
                    self.root.after(55, flicker)
                    return
                total = settle(player, dice1, dice2)
                status.configure(
                    text=f"{player.name}: {dice1} + {dice2} = {total}")
                highlight(player, False)
                self.root.after(
                    240, lambda: play_entry(round_index, entry_index + 1))

            flicker()

        play_entry(0, 0)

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
        if self._game_over_shown:
            return
        if (self._agent_extra_roll and not player.in_jail
                and not player.bankrupt):
            self._agent_extra_roll = False
            self._agent_turn_active = True
            generation = self._game_generation
            index = self.game.current_player_index
            self.root.after(
                350, lambda: self._begin_agent_turn(generation, index))
            return
        self._agent_extra_roll = False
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
            target_contexts, target_properties = build_target_options(
                self.game, player, legal)
            legal = filter_actions_without_targets(legal, target_properties)
            action, _log_prob, decision_info = select_agent_action(
                model, state, legal,
                action_prior=getattr(model, "action_prior", None),
                target_options=target_contexts)
            target_index = (decision_info or {}).get("target_index", -1)
            candidates = target_properties.get(normalize_action(action), [])
            target_property = None
            if 0 <= int(target_index) < len(candidates):
                target_property = candidates[int(target_index)]
            success, description = apply_action(
                self.game, player, action, target_property=target_property)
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
        self._human_extra_roll = False
        self._agent_extra_roll = False
        self.game.reset_turn_doubles()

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
        self._set_dice()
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

        # En la cárcel se decide primero cómo salir y después se tira.
        if current_player.in_jail:
            self._start_jail_turn(current_player)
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

    def _start_jail_turn(self, player):
        """Resuelve la decisión de cárcel antes de lanzar los dados."""
        choice = self._ask_jail_choice(player)

        if choice in ("pay", "card"):
            success, msg = self.game.try_leave_jail(
                player, 0, 0,
                pay_fine=(choice == "pay"),
                use_card=(choice == "card"))
            if not success:
                self._show_notice("Cárcel", msg, "error")
                self.roll_button.configure(state="disabled")
                self.end_turn_button.configure(state="normal")
                return
            self._show_notice("Libre", msg, "success")
            self.update_players_display()
            self.update_turn_display()
            self.roll_button.configure(state="disabled")
            # Tras pagar o usar carta se mueve, pero los dobles no dan
            # otra tirada: solo se camina el resultado.
            if self.animate_dice:
                self.animate_dice_roll(player, allow_extra=False)
            else:
                dice1 = random.randint(1, 6)
                dice2 = random.randint(1, 6)
                self.process_dice_result(
                    player, dice1, dice2, allow_extra=False)
            return

        self.roll_button.configure(state="disabled")
        if self.animate_dice:
            self.animate_dice_roll(player)
        else:
            dice1 = random.randint(1, 6)
            dice2 = random.randint(1, 6)
            self.process_dice_result(player, dice1, dice2)

    def _ask_jail_choice(self, player):
        """Diálogo para elegir carta, multa o intentar dobles."""
        from .ui_theme import (BG_DARK,
                              BTN_GREEN, BTN_GREEN_HOVER, BTN_RED,
                              BTN_RED_HOVER, BTN_BLUE, BTN_BLUE_HOVER,
                              CREAM, CREAM_DARK, INK, FONT_DISPLAY, FONT_UI,
                              DIALOG_JAIL_SIZE)

        dialog = ctk.CTkToplevel(self.root)
        dialog.title("Cárcel")
        dialog.geometry(DIALOG_JAIL_SIZE)
        dialog.configure(fg_color=BG_DARK)
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(False, False)

        header_frame = ctk.CTkFrame(
            dialog, fg_color=CREAM, corner_radius=8,
            border_width=1, border_color=CREAM_DARK)
        header_frame.pack(pady=(15, 8), padx=20, fill="x")
        ctk.CTkLabel(
            header_frame, text="CÁRCEL",
            font=ctk.CTkFont(family=FONT_DISPLAY, size=20, weight="bold"),
            text_color=INK).pack(pady=(10, 2))

        message = (f"{player.name} está en la cárcel "
                   f"(turno {player.jail_turns + 1}/3)\n\n"
                   "¿Qué deseas hacer?")
        if player.jail_turns >= 2:
            message += ("\n\nTercer intento: si no sacas dobles, "
                        "pagarás $50 obligatoriamente.")
        ctk.CTkLabel(
            header_frame, text=message,
            font=ctk.CTkFont(family=FONT_UI, size=10),
            text_color=INK_SOFT, wraplength=380,
            justify="center").pack(pady=(2, 10))

        choice = tk.StringVar(value="dice")
        btn_frame = ctk.CTkFrame(dialog, fg_color=BG_DARK)
        btn_frame.pack(pady=10, padx=20, fill="x")

        options = [("Intentar dobles", "dice")]
        if player.money >= 50:
            options.append(("Pagar $50 y mover", "pay"))
        if player.get_out_of_jail_cards > 0:
            options.append(("Usar carta y mover", "card"))

        for text, val in options:
            fg = (BTN_GREEN if val == "dice"
                  else BTN_BLUE if val == "card" else BTN_RED)
            hov = (BTN_GREEN_HOVER if val == "dice"
                   else BTN_BLUE_HOVER if val == "card" else BTN_RED_HOVER)
            ctk.CTkButton(
                btn_frame, text=text,
                command=lambda v=val: (choice.set(v), dialog.destroy()),
                fg_color=fg, hover_color=hov,
                font=ctk.CTkFont(family=FONT_UI, size=10, weight="bold"),
                height=36, corner_radius=6,
            ).pack(pady=4, fill="x", padx=10)

        dialog.wait_window()
        return choice.get()

    def roll_dice_for_agent(self, player):
        if (self._training_active or self._game_over_shown
                or not self.game.players
                or self.game.players[self.game.current_player_index] is not player):
            return
        dice1 = random.randint(1, 6)
        dice2 = random.randint(1, 6)

        is_doubles = dice1 == dice2
        self._set_dice(
            dice1, dice2,
            f"{dice1} + {dice2} = {dice1 + dice2}"
            + (" · DOBLES" if is_doubles else ""))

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
            from models import STATE_SIZE, MonopolyAgent
            agent = MonopolyAgent(state_size=STATE_SIZE, action_size=10)
            return agent.get_state_representation(self.game, player)
        return None

    def animate_dice_roll(self, player, allow_extra=True):
        """Anima el lanzamiento de dados"""
        animation_steps = 15
        current_step = [0]

        def animate_step():
            if current_step[0] < animation_steps:
                # Generar números aleatorios para la animación
                d1 = random.randint(1, 6)
                d2 = random.randint(1, 6)
                self._set_dice(d1, d2, f"{d1} + {d2} = {d1 + d2}")
                current_step[0] += 1
                self.root.after(50, animate_step)
            else:
                # Resultado final
                dice1 = random.randint(1, 6)
                dice2 = random.randint(1, 6)
                self.process_dice_result(
                    player, dice1, dice2, allow_extra=allow_extra)

        animate_step()

    def process_dice_result(self, current_player, dice1, dice2,
                            allow_extra=True):
        """Procesa el resultado de los dados y mueve al jugador"""
        total = dice1 + dice2
        self.last_dice_roll = (dice1, dice2)

        is_doubles = dice1 == dice2
        self._set_dice(
            dice1, dice2,
            f"{dice1} + {dice2} = {total}"
            + (" · ¡DOBLES!" if is_doubles else ""))

        # Verificar si está en la cárcel
        if current_player.in_jail:
            self.handle_jail_turn(current_player, dice1, dice2)
            return

        self._human_extra_roll = False
        self._agent_extra_roll = False

        if allow_extra:
            roll_kind = self.game.register_doubles(dice1, dice2)
            if roll_kind == "jail":
                # El tercer doble consecutivo no se camina: va a la cárcel.
                self.game.send_to_jail(current_player)
                message = (f"{current_player.name} sacó 3 dobles seguidos: "
                           "va a la cárcel sin moverse")
                if current_player.is_human:
                    self._show_notice("Tres dobles", message, "warning")
                    self.update_players_display()
                    self.draw_players_on_board()
                    self.update_turn_display()
                    self.roll_button.configure(state="disabled")
                    self.end_turn_button.configure(state="normal")
                else:
                    self.append_training_log(message)
                    self.update_players_display()
                    self.draw_players_on_board()
                    self.update_turn_display()
                    self._advance_turn()
                return
            if roll_kind == "double":
                self._human_extra_roll = True
                self._agent_extra_roll = True
        else:
            # Salir de la cárcel y mover consume el turno: los dobles no
            # conceden otra tirada.
            self.game.reset_turn_doubles()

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
                self._show_notice(
                    "¡Salida!",
                    f"{player.name} pasó por la Salida y recibió $200",
                    "success")
            else:
                self.append_training_log(
                    f"{player.name}: PASA POR SALIDA +$200")

        # Verificar si cayó en "Ir a la Cárcel"
        if player.position == 30:
            self.game.send_to_jail(player)
            if player.is_human:
                self._show_notice(
                    "¡A la Cárcel!",
                    f"{player.name} fue enviado a la cárcel",
                    "warning")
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
            if (self._human_extra_roll and not player.in_jail
                    and not player.bankrupt):
                self.roll_button.configure(state="normal")
                self.end_turn_button.configure(state="disabled")
                self.turn_status_label.configure(
                    text=f"Dobles ({self.game.consecutive_doubles}/3) · "
                         "vuelve a lanzar")
            else:
                self.roll_button.configure(state="disabled")
                self.end_turn_button.configure(state="normal")
        else:
            self.root.after(350, lambda: self._finish_agent_turn(player))

    def process_landing(self, player: Player, dice_roll: int):
        """Procesa las acciones cuando un jugador cae en una casilla"""
        position = player.position

        if position == 30:
            self.game.send_to_jail(player)
            if player.is_human:
                self._show_notice(
                    "¡A la Cárcel!",
                    f"{player.name} fue enviado a la cárcel",
                    "warning")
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
                    action, _ = model.select_action(
                        state, legal,
                        action_prior=getattr(model, "action_prior", None))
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
        dialog.title("Comprar propiedad")
        dialog.geometry("440x660")
        dialog.configure(fg_color=FELT_DEEP)
        dialog.transient(self.root)
        dialog.grab_set()

        accent = property_accent(property_obj)
        top = ctk.CTkFrame(dialog, fg_color="transparent")
        top.pack(fill="x", padx=26, pady=(16, 4))
        ctk.CTkLabel(
            top, text="PROPIEDAD DISPONIBLE",
            font=ctk.CTkFont(family=FONT_UI, size=10, weight="bold"),
            text_color=GOLD_LIGHT,
        ).pack(side="left")
        ctk.CTkFrame(top, fg_color=accent, height=2, width=90).pack(
            side="right", pady=7)

        deed = build_deed_card(dialog, property_obj, width=368)
        deed.pack(pady=(6, 10))

        cash = ctk.CTkFrame(
            dialog, fg_color=CREAM, corner_radius=7,
            border_width=1, border_color=CREAM_DARK)
        cash.pack(fill="x", padx=30, pady=(0, 10))
        ctk.CTkLabel(
            cash, text=f"{player.name} · efectivo",
            font=ctk.CTkFont(family=FONT_UI, size=10),
            text_color=INK_SOFT,
        ).pack(side="left", padx=12, pady=7)
        ctk.CTkLabel(
            cash, text=format_money(player.money),
            font=ctk.CTkFont(family=FONT_DISPLAY, size=15, weight="bold"),
            text_color="#1F6B45" if player.money >= property_obj.price
            else "#A61B29",
        ).pack(side="right", padx=12, pady=7)

        result = [False]

        def buy():
            if (self.game.can_buy_property(player, property_obj.position)
                    and self.game.buy_property(player, property_obj.position)):
                self.update_players_display()
                self._draw_owner_indicators()
                result[0] = True
            dialog.destroy()

        def decline():
            result[0] = False
            dialog.destroy()

        btn_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        btn_frame.pack(pady=(0, 16))
        ctk.CTkButton(
            btn_frame, text="Comprar",
            command=buy,
            fg_color=BTN_GREEN, hover_color=BTN_GREEN_HOVER,
            font=ctk.CTkFont(family=FONT_UI, size=12, weight="bold"),
            width=150, height=40, corner_radius=6,
            state="normal" if player.money >= property_obj.price else "disabled",
        ).pack(side="left", padx=6)
        ctk.CTkButton(
            btn_frame, text="Subastar",
            command=decline,
            fg_color=BTN_GOLD, hover_color=BTN_GOLD_HOVER,
            text_color=INK,
            font=ctk.CTkFont(family=FONT_UI, size=12, weight="bold"),
            width=150, height=40, corner_radius=6,
        ).pack(side="right", padx=6)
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
            paid = 0
            if player.money >= rent:
                if self.game.pay_rent(player, property_obj, dice_roll,
                                      multiplier=multiplier):
                    paid = rent
            else:
                paid = max(0, player.money)
                self.game.bankrupt_player(player, property_obj.owner)
            self.update_players_display()
            self.draw_players_on_board()
            if paid > 0:
                self.animate_money_transfer(
                    player, property_obj.owner, paid)
            self.check_victory()
            return

        if rent > 0:
            from .ui_theme import DIALOG_RENT_SIZE

            dialog = ctk.CTkToplevel(self.root)
            dialog.title("Pago de alquiler")
            base_w, base_h = (int(part) for part in DIALOG_RENT_SIZE.split("x"))
            self._center_dialog(dialog, base_w, base_h)
            dialog.configure(fg_color=FELT_DEEP)
            dialog.transient(self.root)
            dialog.grab_set()
            dialog.resizable(False, False)

            accent = property_accent(property_obj)

            body = ctk.CTkFrame(dialog, fg_color=FELT_DEEP)
            body.pack(fill="both", expand=True, padx=20, pady=(16, 14))

            deed = build_deed_card(
                body, property_obj, owner=property_obj.owner,
                current_rent=rent, width=318)
            deed.pack(side="left", fill="y")

            side = ctk.CTkFrame(
                body, fg_color=CREAM, corner_radius=8,
                border_width=1, border_color=CREAM_DARK)
            side.pack(side="left", fill="both", expand=True, padx=(18, 0))

            inner = ctk.CTkFrame(side, fg_color="transparent")
            inner.pack(fill="both", expand=True, padx=16, pady=14)

            top = ctk.CTkFrame(inner, fg_color="transparent")
            top.pack(fill="x")
            ctk.CTkLabel(
                top, text="HAS CAÍDO EN UNA PROPIEDAD",
                font=ctk.CTkFont(family=FONT_UI, size=9, weight="bold"),
                text_color=GOLD_DARK,
            ).pack(anchor="w")
            ctk.CTkFrame(top, fg_color=accent, height=3, width=80).pack(
                anchor="w", pady=(4, 0))

            ctk.CTkLabel(
                inner, text="PAGO DE ALQUILER",
                font=ctk.CTkFont(family=FONT_DISPLAY, size=22,
                                 weight="bold"),
                text_color=INK,
            ).pack(anchor="w", pady=(12, 0))

            ctk.CTkLabel(
                inner, text=format_money(rent),
                font=ctk.CTkFont(family=FONT_DISPLAY, size=44,
                                 weight="bold"),
                text_color="#A61B29",
            ).pack(anchor="w", pady=(0, 4))

            ctk.CTkFrame(inner, height=1, fg_color=CREAM_DARK).pack(
                fill="x", pady=(4, 8))

            def detail(label, value, color=INK):
                row = ctk.CTkFrame(inner, fg_color="transparent")
                row.pack(fill="x", pady=2)
                ctk.CTkLabel(
                    row, text=label,
                    font=ctk.CTkFont(family=FONT_UI, size=10),
                    text_color=INK_SOFT,
                ).pack(side="left")
                ctk.CTkLabel(
                    row, text=value,
                    font=ctk.CTkFont(family=FONT_UI, size=10,
                                     weight="bold"),
                    text_color=color,
                ).pack(side="right")

            detail("Dueño", property_obj.owner.name)
            detail("Inquilino", player.name)

            remaining = player.money - rent
            ctk.CTkFrame(inner, height=1, fg_color=CREAM_DARK).pack(
                fill="x", pady=8)
            detail("Tu efectivo", format_money(player.money))
            detail("Quedarían", format_money(remaining),
                   "#1F6B45" if remaining >= 0 else "#A61B29")

            money_frame = ctk.CTkFrame(inner, fg_color="transparent")
            stack = tk.Canvas(
                money_frame, width=200, height=92, bg=CREAM,
                highlightthickness=0, bd=0)
            draw_money_stack(
                stack, rent, width=200, height=92, background=CREAM)
            stack.pack(expand=True)
            ctk.CTkLabel(
                money_frame, text="Pago en efectivo al propietario",
                font=ctk.CTkFont(family=FONT_UI, size=9),
                text_color=INK_SOFT,
            ).pack(pady=(4, 0))

            if player.money < rent:
                ctk.CTkLabel(
                    inner, text="Sin efectivo suficiente: bancarrota",
                    font=ctk.CTkFont(family=FONT_UI, size=10,
                                     weight="bold"),
                    text_color="#A61B29",
                ).pack(anchor="w", pady=(8, 0))

            def on_accept():
                dialog.destroy()

                # Realizar el pago una sola vez con las reglas del motor.
                paid = self.game.pay_rent(
                    player, property_obj, dice_roll, multiplier=multiplier)
                payout = 0
                if not paid:
                    payout = max(0, player.money)
                    self._show_notice(
                        "Bancarrota",
                        f"{player.name} no puede pagar el alquiler de "
                        f"{format_money(rent)}.\n¡Ha caído en bancarrota!",
                        "error")
                    self.game.bankrupt_player(player, property_obj.owner)
                self.update_players_display()
                self.draw_players_on_board()
                amount_paid = rent if paid else payout
                if amount_paid > 0:
                    self.animate_money_transfer(
                        player, property_obj.owner, amount_paid)
                self.check_victory()

            ctk.CTkButton(
                inner,
                text="Pagar alquiler",
                command=on_accept,
                fg_color=BTN_GREEN if player.money >= rent else BTN_RED,
                hover_color=(BTN_GREEN_HOVER if player.money >= rent
                             else BTN_RED_HOVER),
                font=ctk.CTkFont(family=FONT_UI, size=13, weight="bold"),
                width=220,
                height=44,
                corner_radius=6,
            ).pack(side="bottom", fill="x", pady=(12, 0))

            money_frame.pack(fill="both", expand=True, pady=(10, 0))

            dialog.wait_window()

    def _show_tax_dialog(self, player, tax_amount, concept):
        """Tarjeta de impuestos con el estilo de la mesa de tratos.

        El importe se descuenta al confirmar, no antes de abrir el diálogo.
        """
        from .ui_theme import DIALOG_TAX_SIZE

        dialog = ctk.CTkToplevel(self.root)
        dialog.title(f"{concept} — {player.name}")
        dialog.geometry(DIALOG_TAX_SIZE)
        dialog.configure(fg_color=FELT_DEEP)
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(False, False)

        # Centrar dentro del área visible: con escalado de Windows el
        # tamaño real puede superar el de la pantalla y tapar el botón.
        base_w, base_h = (int(part) for part in DIALOG_TAX_SIZE.split("x"))
        self._center_dialog(dialog, base_w, base_h)

        ctk.CTkLabel(
            dialog, text="HAS CAÍDO EN UNA CASILLA DE IMPUESTOS",
            font=ctk.CTkFont(family=FONT_UI, size=9, weight="bold"),
            text_color=GOLD_LIGHT,
        ).pack(pady=(14, 2))

        if player.is_human:
            player_label = f"{player.name} · jugador"
        elif getattr(player, "is_rl_agent", False):
            player_label = f"{player.name} · agente RL"
        else:
            player_label = f"{player.name} · agente"
        ctk.CTkLabel(
            dialog, text=player_label,
            font=ctk.CTkFont(family=FONT_UI, size=10),
            text_color=TEXT_DIM,
        ).pack(pady=(0, 8))

        card = ctk.CTkFrame(
            dialog, fg_color=PAPER, corner_radius=8,
            border_width=2, border_color=GOLD_DARK)
        card.pack(fill="both", expand=True, padx=42, pady=(0, 12))

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=16, pady=12)

        ctk.CTkLabel(
            inner, text=concept.upper(),
            font=ctk.CTkFont(family=FONT_DISPLAY, size=20, weight="bold"),
            text_color=INK, wraplength=430, justify="left",
        ).pack(anchor="w")
        ctk.CTkFrame(inner, fg_color="#A61B29", height=3, width=90).pack(
            anchor="w", pady=(4, 4))
        ctk.CTkLabel(
            inner, text=format_money(tax_amount),
            font=ctk.CTkFont(family=FONT_DISPLAY, size=38, weight="bold"),
            text_color="#A61B29",
        ).pack(anchor="w")

        def detail(label, value, color=INK):
            row = ctk.CTkFrame(inner, fg_color="transparent")
            row.pack(fill="x", pady=1)
            ctk.CTkLabel(
                row, text=label,
                font=ctk.CTkFont(family=FONT_UI, size=10),
                text_color=INK_SOFT,
            ).pack(side="left")
            ctk.CTkLabel(
                row, text=value,
                font=ctk.CTkFont(family=FONT_UI, size=10, weight="bold"),
                text_color=color,
            ).pack(side="right")

        ctk.CTkFrame(inner, height=1, fg_color=CREAM_DARK).pack(
            fill="x", pady=(4, 4))
        remaining = player.money - tax_amount
        detail("Jugador", player.name)
        detail("Efectivo actual", format_money(player.money))
        detail("Quedarían", format_money(remaining),
               "#1F6B45" if remaining >= 0 else "#A61B29")

        if remaining < 0:
            ctk.CTkLabel(
                inner, text="Sin efectivo suficiente: bancarrota",
                font=ctk.CTkFont(family=FONT_UI, size=10, weight="bold"),
                text_color="#A61B29",
            ).pack(anchor="w", pady=(4, 0))

        def on_pay():
            dialog.destroy()
            player.money -= tax_amount
            if player.money < 0:
                self.game.bankrupt_player(player, None)

        ctk.CTkButton(
            inner, text="Pagar impuestos", command=on_pay,
            fg_color=BTN_GREEN if remaining >= 0 else BTN_RED,
            hover_color=(BTN_GREEN_HOVER if remaining >= 0
                         else BTN_RED_HOVER),
            font=ctk.CTkFont(family=FONT_UI, size=13, weight="bold"),
            width=220, height=42, corner_radius=6,
        ).pack(side="bottom", fill="x", pady=(8, 0))

        money_frame = ctk.CTkFrame(inner, fg_color="transparent")
        money_frame.pack(fill="both", expand=True, pady=(4, 0))
        stack = tk.Canvas(
            money_frame, width=170, height=64, bg=PAPER,
            highlightthickness=0, bd=0)
        draw_money_stack(
            stack, tax_amount, width=170, height=64, background=PAPER)
        stack.pack(expand=True)
        ctk.CTkLabel(
            money_frame, text="Pago al banco",
            font=ctk.CTkFont(family=FONT_UI, size=9),
            text_color=INK_SOFT,
        ).pack(pady=(2, 0))

        # Cerrar la ventana equivale a pagar: no se puede evitar el impuesto.
        dialog.protocol("WM_DELETE_WINDOW", on_pay)
        dialog.bind("<Escape>", lambda _event: on_pay())
        dialog.wait_window()

    def process_special_square(self, player: Player, position: int):
        if position in BOARD_PROPERTIES:
            square_data = BOARD_PROPERTIES[position]
            square_type = square_data["type"]

            if square_type == "tax":
                tax_amount = square_data["amount"]
                if player.is_human:
                    self._show_tax_dialog(
                        player, tax_amount,
                        square_data.get("name", "Impuesto"))
                else:
                    player.money -= tax_amount
                    if player.money < 0:
                        self.game.bankrupt_player(player, None)
                self.update_players_display()
                self.draw_players_on_board()
                self.check_victory()

            elif square_type == "chance":
                card = self.game.draw_chance_card(player)
                old_pos = player.position
                message = self.game.process_card_action(player, card)
                self._show_card_dialog(player, "SUERTE", card, message)
                self._animate_card_money(player, card)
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
                self._animate_card_money(player, card)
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
        dialog = ctk.CTkToplevel(self.root)
        dialog.title(f"{card_type.title()} — {player.name}")
        self._center_dialog(dialog, 560, 480)
        dialog.configure(fg_color=FELT_DEEP)
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(False, False)

        color = "#B5651D" if card_type == "SUERTE" else "#2C5F9E"
        ctk.CTkLabel(
            dialog, text="CARTA DE " + card_type,
            font=ctk.CTkFont(family=FONT_UI, size=10, weight="bold"),
            text_color=GOLD_LIGHT,
        ).pack(pady=(18, 2))

        if player.is_human:
            player_label = f"{player.name} · jugador"
        elif getattr(player, "is_rl_agent", False):
            player_label = f"{player.name} · agente RL"
        else:
            player_label = f"{player.name} · agente"
        ctk.CTkLabel(
            dialog, text=player_label,
            font=ctk.CTkFont(family=FONT_UI, size=10),
            text_color=TEXT_DIM,
        ).pack(pady=(0, 8))

        card_face = ctk.CTkFrame(
            dialog, fg_color=PAPER, corner_radius=4,
            border_width=2, border_color=color)
        card_face.pack(fill="both", expand=True, padx=34, pady=(0, 12))

        inner = ctk.CTkFrame(
            card_face, fg_color=PAPER, corner_radius=2,
            border_width=1, border_color=CREAM_DARK)
        inner.pack(fill="both", expand=True, padx=7, pady=7)

        ctk.CTkLabel(
            inner, text=card_type,
            font=ctk.CTkFont(family=FONT_DISPLAY, size=24, weight="bold"),
            text_color=color,
        ).pack(pady=(18, 6))

        rule = ctk.CTkFrame(inner, fg_color=color, height=2, width=150)
        rule.pack(pady=(0, 14))

        ctk.CTkLabel(
            inner, text=message or card.get("text", ""),
            font=ctk.CTkFont(family=FONT_DISPLAY, size=15),
            text_color=INK, wraplength=390, justify="center",
        ).pack(padx=24, pady=(0, 12), fill="both", expand=True)

        ctk.CTkLabel(
            inner, text="MONIPOLIAGENT",
            font=ctk.CTkFont(family=FONT_UI, size=8, weight="bold"),
            text_color=GOLD_DARK,
        ).pack(pady=(0, 12))

        def on_close():
            dialog.destroy()

        ctk.CTkButton(
            dialog, text="Aceptar", command=on_close,
            fg_color=BTN_GOLD, hover_color=BTN_GOLD_HOVER,
            text_color=INK,
            font=ctk.CTkFont(family=FONT_UI, size=13, weight="bold"),
            width=150, height=38, corner_radius=6,
        ).pack(pady=(0, 16))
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

    def _animate_card_money(self, player, card):
        """Anima los pagos o cobros repartidos entre todos los jugadores."""
        action = card.get("action")
        if action not in ("pay_all_players", "collect_from_all"):
            return
        try:
            amount = int(card.get("amount", 0))
        except (TypeError, ValueError):
            return
        if amount <= 0:
            return
        others = [
            other for other in self.game.players
            if other is not player and not other.bankrupt
        ]
        if action == "pay_all_players":
            if player.bankrupt:
                return
            for other in others:
                self.animate_money_transfer(player, other, amount)
        else:
            for other in others:
                self.animate_money_transfer(other, player, amount)

    def draw_players_on_board(self):
        self.board_canvas.delete("house")
        for position, prop in self.game.properties.items():
            if prop.houses > 0:
                self.renderer.draw_houses(position, prop.houses)
        self.renderer.draw_players(
            self.game.players, get_color_fn=lambda p: player_hex(p.color))

    def get_board_position(self, position):
        cx, cy = self.renderer._get_center(position)
        return cx - 7, cy - 7

    def animate_money_transfer(self, payer, receiver, amount,
                               duration=900, on_done=None):
        """Lanza billetes del jugador que paga al que cobra."""
        try:
            amount = int(amount)
        except (TypeError, ValueError):
            return None
        if (amount <= 0 or payer is None or receiver is None
                or payer is receiver or not self.renderer.params):
            return None
        try:
            start_x, start_y = self.renderer._get_center(payer.position)
            end_x, end_y = self.renderer._get_center(receiver.position)
        except (KeyError, TypeError):
            return None

        self._money_anim_counter += 1
        tag = f"money_anim_{self._money_anim_counter}"
        colors = bill_colors(amount)
        mid_x = (start_x + end_x) / 2
        lift = max(26, min(90, 0.16 * abs(end_x - start_x)
                           + 0.10 * abs(end_y - start_y)))
        mid_y = (start_y + end_y) / 2 - lift

        spread = ((-10, 7), (8, 10), (-4, -6), (11, -2),
                  (0, 13), (-12, -4), (5, 2))
        bills = []
        for index, (ox, oy) in enumerate(spread):
            color = colors[index % len(colors)]
            rect = self.board_canvas.create_rectangle(
                0, 0, 0, 0, fill=color, outline="#3A2E1E", width=1,
                tags=(tag, "money_anim"))
            inner = self.board_canvas.create_rectangle(
                0, 0, 0, 0, outline="#FFF7E2", width=1,
                tags=(tag, "money_anim"))
            bills.append((rect, inner, ox, oy))

        badge = self.board_canvas.create_rectangle(
            0, 0, 0, 0, fill=CREAM, outline=GOLD_DARK, width=1,
            tags=(tag, "money_anim"))
        label = self.board_canvas.create_text(
            0, 0, text=f"+{format_money(amount)}", fill="#1F6B45",
            font=(FONT_DISPLAY, 11, "bold"), tags=(tag, "money_anim"))
        self.board_canvas.tag_raise(tag)

        frames = max(10, int(duration / 30))
        state = {"frame": 0}

        def ease(value):
            return value * value * (3 - 2 * value)

        def place(frame):
            t = ease(min(1.0, frame / frames))
            inv = 1 - t
            for rect, inner, ox, oy in bills:
                bx = (inv * inv * start_x + 2 * inv * t * mid_x
                      + t * t * end_x + ox)
                by = (inv * inv * start_y + 2 * inv * t * mid_y
                      + t * t * end_y + oy)
                self.board_canvas.coords(
                    rect, bx - 13, by - 8, bx + 13, by + 8)
                self.board_canvas.coords(
                    inner, bx - 10, by - 5, bx + 10, by + 5)
            lx = (inv * inv * start_x + 2 * inv * t * mid_x
                  + t * t * end_x)
            ly = (inv * inv * start_y + 2 * inv * t * mid_y
                  + t * t * end_y - 28)
            self.board_canvas.coords(label, lx, ly)
            bbox = self.board_canvas.bbox(label)
            if bbox:
                self.board_canvas.coords(
                    badge, bbox[0] - 6, bbox[1] - 3,
                    bbox[2] + 6, bbox[3] + 3)
            self.board_canvas.tag_raise(tag)

        def step():
            place(state["frame"])
            state["frame"] += 1
            if state["frame"] <= frames:
                self.root.after(30, step)
                return
            # Deja el importe visible un momento sobre el jugador que cobra.
            self.root.after(650, finish)

        def finish():
            self.board_canvas.delete(tag)
            if on_done is not None:
                on_done()

        step()
        return tag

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
        """Resuelve el intento de salir de la cárcel con los dados."""
        if not player.is_human:
            self._handle_agent_jail(player, dice1, dice2)
            return

        success, msg = self.game.try_leave_jail(player, dice1, dice2)

        if player.bankrupt:
            self._show_notice("Bancarrota", msg, "warning")
            self.update_players_display()
            self.draw_players_on_board()
            self.update_turn_display()
            self.check_victory()
            if not self._game_over_shown:
                self._advance_turn()
            return

        if not success:
            self._show_notice("Aún en la cárcel", msg, "warning")
            self.update_players_display()
            self.draw_players_on_board()
            self.update_turn_display()
            self.roll_button.configure(state="disabled")
            self.end_turn_button.configure(state="normal")
            return

        self._show_notice("¡Libre!", msg, "success")
        old_position = player.position
        new_position = (old_position + dice1 + dice2) % 40
        player.position = new_position
        # Salir con dobles consume el turno: solo se camina.
        self._human_extra_roll = False
        self._agent_extra_roll = False
        self.game.reset_turn_doubles()
        self.finish_player_movement(player, old_position, new_position)

    def build_house_dialog(self):
        """Diálogo para construir casas/hoteles"""
        from .ui_theme import (BG_DARK, BG_MID, TEXT_GOLD,
                              BTN_PURPLE, BTN_PURPLE_HOVER, BTN_RED,
                              BTN_RED_HOVER, CREAM, CREAM_DARK, INK,
                              FONT_DISPLAY, FONT_UI, DIALOG_BUILD_SIZE)

        current_player = self.game.players[self.game.current_player_index]

        buildable = [p for p in current_player.properties
                     if self.game.can_build_house(current_player, p)]

        if not buildable:
            self._show_notice(
                "Construir",
                "No tienes propiedades donde puedas construir.\n\n"
                "Necesitas poseer todos los terrenos de un grupo de color.",
                "info")
            return

        dialog = ctk.CTkToplevel(self.root)
        dialog.title("Construir Casa/Hotel")
        dialog.geometry(DIALOG_BUILD_SIZE)
        dialog.configure(fg_color=BG_DARK)
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(False, False)

        header_frame = ctk.CTkFrame(
            dialog, fg_color=CREAM, corner_radius=8,
            border_width=1, border_color=CREAM_DARK)
        header_frame.pack(pady=(12, 8), padx=15, fill="x")
        ctk.CTkLabel(header_frame, text="CONSTRUIR CASA / HOTEL",
                     font=ctk.CTkFont(family=FONT_DISPLAY, size=18,
                                      weight="bold"),
                     text_color=INK).pack(pady=(8, 0))
        ctk.CTkLabel(header_frame, text="Selecciona una propiedad para construir",
                     font=ctk.CTkFont(family=FONT_UI, size=10),
                     text_color=INK_SOFT).pack(pady=(2, 8))

        scroll = ctk.CTkScrollableFrame(
            dialog, fg_color=BG_DARK,
            scrollbar_button_color=BG_MID,
            scrollbar_button_hover_color=TEXT_GOLD)
        scroll.pack(pady=5, padx=15, fill="both", expand=True)

        for prop in buildable:
            house_text = "HOTEL" if prop.houses == 4 else f"casa #{prop.houses}"
            next_text = "HOTEL" if prop.houses == 4 else "Casa"

            prop_frame = ctk.CTkFrame(
                scroll, fg_color=CREAM, corner_radius=6,
                border_width=1, border_color=CREAM_DARK)
            prop_frame.pack(fill="x", padx=5, pady=4)

            info_text = f"{prop.name}  ·  {house_text}  ·  Costo: ${prop.house_cost}"
            ctk.CTkLabel(prop_frame, text=info_text,
                         font=ctk.CTkFont(family=FONT_UI, size=10),
                         text_color=INK, anchor="w").pack(side="left", padx=10, pady=8, fill="x", expand=True)

            ctk.CTkButton(prop_frame, text=f"Construir {next_text}",
                          command=lambda p=prop, d=dialog: self.build_house_action(p, d),
                          fg_color=BTN_PURPLE, hover_color=BTN_PURPLE_HOVER,
                          font=ctk.CTkFont(family=FONT_UI, size=9, weight="bold"),
                          width=110, height=28, corner_radius=5).pack(side="right", padx=8)

        btn_frame = ctk.CTkFrame(dialog, fg_color=BG_DARK)
        btn_frame.pack(pady=10)
        ctk.CTkButton(btn_frame, text="Cerrar", command=dialog.destroy,
                      fg_color=BTN_RED, hover_color=BTN_RED_HOVER,
                      font=ctk.CTkFont(family=FONT_UI, size=11, weight="bold"),
                      width=120, height=34, corner_radius=6).pack()

    def build_house_action(self, property_obj: Property, dialog):
        """Acción de construir una casa"""
        current_player = self.game.players[self.game.current_player_index]

        if self.game.build_house(current_player, property_obj):
            house_text = "HOTEL" if property_obj.houses == 5 else f"casa #{property_obj.houses}"
            self._show_notice(
                "¡Construcción exitosa!",
                f"Construiste una {house_text} en {property_obj.name}",
                "success")
            self.update_players_display()
            self.draw_players_on_board()
            self._draw_owner_indicators()
            dialog.destroy()
        else:
            self._show_notice("Error", "No se pudo construir", "error")

    def sell_house_dialog(self):
        """Diálogo para vender casas/hoteles."""
        from .ui_theme import (BG_DARK, BG_MID, TEXT_GOLD,
                               BTN_GREEN, BTN_GREEN_HOVER, BTN_RED,
                               BTN_RED_HOVER, CREAM, CREAM_DARK, INK,
                               FONT_DISPLAY, FONT_UI, DIALOG_BUILD_SIZE)

        current_player = self.game.players[self.game.current_player_index]
        sellable = [p for p in current_player.properties
                    if self.game.can_sell_house(current_player, p)]

        if not sellable:
            self._show_notice(
                "Vender casas",
                "No tienes casas u hoteles que puedas vender.",
                "info")
            return

        dialog = ctk.CTkToplevel(self.root)
        dialog.title("Vender Casa/Hotel")
        dialog.geometry(DIALOG_BUILD_SIZE)
        dialog.configure(fg_color=BG_DARK)
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(False, False)

        header_frame = ctk.CTkFrame(
            dialog, fg_color=CREAM, corner_radius=8,
            border_width=1, border_color=CREAM_DARK)
        header_frame.pack(pady=(12, 8), padx=15, fill="x")
        ctk.CTkLabel(header_frame, text="VENDER CASA / HOTEL",
                     font=ctk.CTkFont(family=FONT_DISPLAY, size=18,
                                      weight="bold"),
                     text_color=INK).pack(pady=(8, 0))
        ctk.CTkLabel(header_frame, text="Recibes la mitad del costo de la casa",
                     font=ctk.CTkFont(family=FONT_UI, size=10),
                     text_color=INK_SOFT).pack(pady=(2, 8))

        scroll = ctk.CTkScrollableFrame(
            dialog, fg_color=BG_DARK,
            scrollbar_button_color=BG_MID,
            scrollbar_button_hover_color=TEXT_GOLD)
        scroll.pack(pady=5, padx=15, fill="both", expand=True)

        for prop in sellable:
            house_text = "HOTEL" if prop.houses == 5 else f"{prop.houses} casa(s)"
            refund = prop.house_cost // 2
            prop_frame = ctk.CTkFrame(
                scroll, fg_color=CREAM, corner_radius=6,
                border_width=1, border_color=CREAM_DARK)
            prop_frame.pack(fill="x", padx=5, pady=4)
            ctk.CTkLabel(
                prop_frame,
                text=f"{prop.name}  ·  {house_text}  ·  Recibes: ${refund}",
                font=ctk.CTkFont(family=FONT_UI, size=10), text_color=INK,
                anchor="w").pack(side="left", padx=10, pady=8,
                                 fill="x", expand=True)
            ctk.CTkButton(
                prop_frame, text="Vender",
                command=lambda p=prop, d=dialog: self.sell_house_action(p, d),
                fg_color=BTN_GREEN, hover_color=BTN_GREEN_HOVER,
                font=ctk.CTkFont(family=FONT_UI, size=9, weight="bold"),
                width=90, height=28, corner_radius=5).pack(side="right", padx=8)

        btn_frame = ctk.CTkFrame(dialog, fg_color=BG_DARK)
        btn_frame.pack(pady=10)
        ctk.CTkButton(btn_frame, text="Cerrar", command=dialog.destroy,
                      fg_color=BTN_RED, hover_color=BTN_RED_HOVER,
                      font=ctk.CTkFont(family=FONT_UI, size=11, weight="bold"),
                      width=120, height=34, corner_radius=6).pack()

    def sell_house_action(self, property_obj: Property, dialog):
        """Vende una casa/hotel y actualiza el tablero."""
        current_player = self.game.players[self.game.current_player_index]
        if self.game.sell_house(current_player, property_obj):
            self._show_notice(
                "Venta realizada",
                f"Vendiste una casa en {property_obj.name} por "
                f"${property_obj.house_cost // 2}",
                "success")
            self.update_players_display()
            self.draw_players_on_board()
            self._draw_owner_indicators()
            dialog.destroy()
            self.sell_house_dialog()
        else:
            self._show_notice("Error", "No se pudo vender la casa", "error")

    def mortgage_dialog(self):
        """Diálogo para gestionar hipotecas"""
        from .ui_theme import (BG_DARK, BG_MID, TEXT_GOLD,
                               BTN_GREEN, BTN_GREEN_HOVER,
                               BTN_ORANGE, BTN_ORANGE_HOVER,
                               BTN_RED, BTN_RED_HOVER,
                               CREAM, CREAM_DARK, INK, FONT_DISPLAY, FONT_UI,
                               DIALOG_MORTGAGE_SIZE)

        current_player = self.game.players[self.game.current_player_index]

        if not current_player.properties:
            self._show_notice("Hipotecas", "No tienes propiedades", "info")
            return

        dialog = ctk.CTkToplevel(self.root)
        dialog.title("Gestionar Hipotecas")
        dialog.geometry(DIALOG_MORTGAGE_SIZE)
        dialog.configure(fg_color=BG_DARK)
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(False, False)

        header_frame = ctk.CTkFrame(
            dialog, fg_color=CREAM, corner_radius=8,
            border_width=1, border_color=CREAM_DARK)
        header_frame.pack(pady=(12, 8), padx=15, fill="x")
        ctk.CTkLabel(header_frame, text="GESTIONAR HIPOTECAS",
                     font=ctk.CTkFont(family=FONT_DISPLAY, size=18,
                                      weight="bold"),
                     text_color=INK).pack(pady=(8, 0))
        ctk.CTkLabel(header_frame, text="Administra las hipotecas de tus propiedades",
                     font=ctk.CTkFont(family=FONT_UI, size=10),
                     text_color=INK_SOFT).pack(pady=(2, 8))

        scroll = ctk.CTkScrollableFrame(
            dialog, fg_color=BG_DARK,
            scrollbar_button_color=BG_MID,
            scrollbar_button_hover_color=TEXT_GOLD)
        scroll.pack(pady=5, padx=15, fill="both", expand=True)

        for prop in current_player.properties:
            status = "HIPOTECADA" if prop.mortgaged else "Normal"
            houses_text = f" ({prop.houses} casas)" if prop.houses > 0 else ""
            value = self.game.mortgage_value(prop)
            lift_cost = self.game.unmortgage_cost(prop)
            info_text = (f"{prop.name}{houses_text}  ·  {status}  ·  "
                         f"Hipoteca: ${value}  ·  Levantar: ${lift_cost} "
                         f"(+10%)")

            prop_frame = ctk.CTkFrame(
                scroll, fg_color=CREAM, corner_radius=6,
                border_width=1, border_color=CREAM_DARK)
            prop_frame.pack(fill="x", padx=5, pady=4)

            ctk.CTkLabel(prop_frame, text=info_text,
                         font=ctk.CTkFont(family=FONT_UI, size=10),
                         text_color=INK, anchor="w").pack(side="left", padx=10, pady=8, fill="x", expand=True)

            if prop.mortgaged:
                cost = self.game.unmortgage_cost(prop)
                ctk.CTkButton(prop_frame, text=f"Quitar hipoteca (${cost})",
                              command=lambda p=prop, d=dialog: self.unmortgage_action(p, d),
                              fg_color=BTN_GREEN, hover_color=BTN_GREEN_HOVER,
                              font=ctk.CTkFont(family=FONT_UI, size=9,
                                               weight="bold"),
                              width=140, height=28, corner_radius=5).pack(side="right", padx=8)
            elif prop.houses == 0:
                ctk.CTkButton(prop_frame, text=f"Hipotecar (+${self.game.mortgage_value(prop)})",
                              command=lambda p=prop, d=dialog: self.mortgage_action(p, d),
                              fg_color=BTN_ORANGE, hover_color=BTN_ORANGE_HOVER,
                              font=ctk.CTkFont(family=FONT_UI, size=9,
                                               weight="bold"),
                              width=140, height=28, corner_radius=5).pack(side="right", padx=8)
            else:
                ctk.CTkLabel(prop_frame, text="Vende las casas primero",
                             font=ctk.CTkFont(family=FONT_UI, size=9),
                             text_color=INK_SOFT).pack(side="right", padx=10)

        btn_frame = ctk.CTkFrame(dialog, fg_color=BG_DARK)
        btn_frame.pack(pady=10)
        ctk.CTkButton(btn_frame, text="Cerrar", command=dialog.destroy,
                      fg_color=BTN_RED, hover_color=BTN_RED_HOVER,
                      font=ctk.CTkFont(family=FONT_UI, size=11, weight="bold"),
                      width=120, height=34, corner_radius=6).pack()

    def mortgage_action(self, property_obj: Property, dialog):
        """Acción de hipotecar"""
        current_player = self.game.players[self.game.current_player_index]

        if self.game.mortgage_property(current_player, property_obj):
            self._show_notice(
                "¡Hipoteca exitosa!",
                f"Hipotecaste {property_obj.name} y recibiste "
                f"${self.game.mortgage_value(property_obj)}",
                "success")
            self.update_players_display()
            self.draw_players_on_board()
            self._draw_owner_indicators()
            dialog.destroy()
            self.mortgage_dialog()  # Reabrir para mostrar cambios
        else:
            self._show_notice("Error", "No se pudo hipotecar", "error")

    def unmortgage_action(self, property_obj: Property, dialog):
        """Acción de quitar hipoteca"""
        current_player = self.game.players[self.game.current_player_index]
        cost = self.game.unmortgage_cost(property_obj)

        if current_player.money < cost:
            self._show_notice(
                "Sin dinero",
                f"Necesitas ${cost} para quitar la hipoteca "
                f"(valor + 10% de interés)",
                "warning")
            return

        if self.game.unmortgage_property(current_player, property_obj):
            self._show_notice(
                "¡Hipoteca pagada!",
                f"Quitaste la hipoteca de {property_obj.name} por ${cost}",
                "success")
            self.update_players_display()
            self.draw_players_on_board()
            self._draw_owner_indicators()
            dialog.destroy()
            self.mortgage_dialog()  # Reabrir para mostrar cambios
        else:
            self._show_notice(
                "Error", "No se pudo quitar la hipoteca", "error")

    def _complete_auction(self, property_obj, winner, winning_bid,
                          notify=True):
        """Aplica el resultado de una subasta una sola vez."""
        if winner is not None and winning_bid > 0:
            if self.game.apply_auction_result(property_obj, winner, winning_bid):
                self.update_players_display()
                self._draw_owner_indicators()
                self.draw_players_on_board()
                msg = (f"¡{winner.name} ganó la subasta de "
                       f"{property_obj.name} por ${winning_bid}!")
                if winner.is_human:
                    self._show_notice("Subasta completada", msg, "success")
                else:
                    self.append_training_log(msg)
                return

        if notify:
            self._show_notice(
                "Subasta", f"Nadie compró {property_obj.name}", "info")

    def _start_auction(self, property_obj):
        """Subasta por rondas con cierre temporizado tras la mejor puja."""
        if property_obj.owner is not None:
            return

        active = [p for p in self.game.players
                  if not p.bankrupt and p.money > 0]
        if not active:
            return

        agent_bidders = [p for p in active if not p.is_human]
        human_players = [p for p in active if p.is_human]

        # Primera oferta de los agentes. A partir de aquí, las rondas del
        # diálogo permiten que humanos y agentes se superen mutuamente.
        winner, winning_bid = (None, 0)
        if agent_bidders:
            winner, winning_bid = self.game.auction_property(
                property_obj, bidders=agent_bidders)

        if not human_players:
            self._complete_auction(property_obj, winner, winning_bid,
                                   notify=False)
            return

        wait_seconds = max(1, int(getattr(self, "auction_wait_seconds", 25)))
        tick_ms = 250
        total_ticks = max(1, int(wait_seconds * 1000 / tick_ms))

        dialog = ctk.CTkToplevel(self.root)
        dialog.title("Subasta")
        dialog.configure(fg_color=FELT_DEEP)
        dialog.transient(self.root)
        dialog.grab_set()
        self._center_dialog(dialog, 620, 560)

        ctk.CTkLabel(
            dialog, text="SUBASTA DE PROPIEDAD",
            font=ctk.CTkFont(family=FONT_UI, size=10, weight="bold"),
            text_color=GOLD_LIGHT,
        ).pack(pady=(18, 4))
        ctk.CTkLabel(
            dialog, text=property_obj.name,
            font=ctk.CTkFont(family=FONT_DISPLAY, size=22, weight="bold"),
            text_color=CREAM,
        ).pack(pady=(0, 2))
        ctk.CTkLabel(
            dialog, text=f"Precio base: {format_money(property_obj.price)}",
            font=ctk.CTkFont(family=FONT_UI, size=10),
            text_color=TEXT_DIM,
        ).pack(pady=(0, 8))

        status_var = tk.StringVar()
        countdown_var = tk.StringVar()
        hint_var = tk.StringVar(value="Puedes superar la oferta en cualquier momento.")

        status_card = ctk.CTkFrame(
            dialog, fg_color=CREAM, corner_radius=8,
            border_width=1, border_color=CREAM_DARK)
        status_card.pack(fill="x", padx=28, pady=(0, 8))
        ctk.CTkLabel(
            status_card, textvariable=status_var,
            font=ctk.CTkFont(family=FONT_DISPLAY, size=15, weight="bold"),
            text_color=INK,
        ).pack(anchor="w", padx=14, pady=(8, 0))
        ctk.CTkLabel(
            status_card, textvariable=countdown_var,
            font=ctk.CTkFont(family=FONT_UI, size=10, weight="bold"),
            text_color=BTN_RED,
        ).pack(anchor="w", padx=14, pady=(0, 8))

        frame = ctk.CTkScrollableFrame(
            dialog, fg_color=CREAM, corner_radius=8, height=170,
            border_width=1, border_color=CREAM_DARK,
            scrollbar_button_color=CREAM_DARK,
            scrollbar_button_hover_color=GOLD_DARK)
        frame.pack(pady=(0, 10), padx=28, fill="both", expand=True)

        ctk.CTkLabel(
            frame, text="TU PUJA",
            font=ctk.CTkFont(family=FONT_UI, size=9, weight="bold"),
            text_color=GOLD_DARK,
        ).pack(anchor="w", padx=16, pady=(10, 0))

        bid_vars = {}
        bid_entries = {}

        def set_bid(var, player, value):
            try:
                value = int(value)
            except (TypeError, ValueError):
                value = 0
            var.set(max(0, min(value, int(player.money))))

        def next_multiple(var, player, step):
            try:
                current = int(var.get())
            except (tk.TclError, ValueError):
                current = 0
            base = max(current, winning_bid)
            set_bid(var, player, ((base // step) + 1) * step)
            reset_countdown()

        for p in human_players:
            pf = ctk.CTkFrame(frame, fg_color=PAPER, corner_radius=6,
                              border_width=1, border_color=CREAM_DARK)
            pf.pack(pady=5, padx=12, fill="x")
            left = ctk.CTkFrame(pf, fg_color="transparent")
            left.pack(side="left", padx=10, pady=8)
            ctk.CTkLabel(
                left, text=p.name,
                font=ctk.CTkFont(family=FONT_DISPLAY, size=14,
                                 weight="bold"),
                text_color=INK, height=18,
            ).pack(anchor="w")
            ctk.CTkLabel(
                left, text=f"Efectivo {format_money(p.money)}",
                font=ctk.CTkFont(family=FONT_UI, size=9),
                text_color=INK_SOFT, height=13,
            ).pack(anchor="w")

            right = ctk.CTkFrame(pf, fg_color="transparent")
            right.pack(side="right", padx=10, pady=8)
            money_row = ctk.CTkFrame(right, fg_color="transparent")
            money_row.pack(anchor="e")
            ctk.CTkLabel(
                money_row, text="$",
                font=ctk.CTkFont(family=FONT_DISPLAY, size=16,
                                 weight="bold"),
                text_color=INK_SOFT,
            ).pack(side="left", padx=(0, 4))
            var = tk.IntVar(value=0)
            bid_vars[p.name] = var
            entry = ctk.CTkEntry(
                money_row, textvariable=var, width=110, height=30,
                font=ctk.CTkFont(family=FONT_UI, size=12),
                fg_color=PAPER, text_color=INK,
                border_color=GOLD_DARK,
            )
            entry.pack(side="left")
            bid_entries[p.name] = entry
            entry.bind("<KeyRelease>", lambda _event: reset_countdown())
            entry.bind("<FocusIn>", lambda _event: reset_countdown())

            quick = ctk.CTkFrame(right, fg_color="transparent")
            quick.pack(anchor="e", pady=(4, 0))
            for text, step in (("Siguiente 10", 10),
                               ("Siguiente 100", 100)):
                ctk.CTkButton(
                    quick, text=text, width=88, height=24,
                    fg_color=CREAM_DARK, hover_color=GOLD,
                    text_color=INK, corner_radius=5,
                    font=ctk.CTkFont(family=FONT_UI, size=8,
                                     weight="bold"),
                    command=lambda step=step, var=var, player=p:
                    next_multiple(var, player, step),
                ).pack(side="left", padx=(0, 4))

        ctk.CTkLabel(
            frame, text="La puja más alta gana la propiedad. El tiempo se "
                        "reinicia al escribir; usa los botones para redondear.",
            font=ctk.CTkFont(family=FONT_UI, size=9),
            text_color=INK_SOFT, wraplength=520, justify="left",
        ).pack(anchor="w", padx=16, pady=(2, 6))
        ctk.CTkLabel(
            frame, textvariable=hint_var,
            font=ctk.CTkFont(family=FONT_UI, size=9),
            text_color=GOLD_DARK, wraplength=500, justify="left",
        ).pack(anchor="w", padx=16, pady=(0, 10))

        closed = [False]
        countdown_after_id = [None]
        agent_after_id = [None]
        ticks_left = [total_ticks]

        def update_best_text():
            if winner is not None and winning_bid > 0:
                status_var.set(
                    f"Mejor puja: {winner.name} · "
                    f"{format_money(winning_bid)}")
            else:
                status_var.set("Aún no hay pujas")

        def cancel_timer():
            if countdown_after_id[0] is not None:
                try:
                    dialog.after_cancel(countdown_after_id[0])
                except tk.TclError:
                    pass
                countdown_after_id[0] = None

        def cancel_agent():
            if agent_after_id[0] is not None:
                try:
                    dialog.after_cancel(agent_after_id[0])
                except tk.TclError:
                    pass
                agent_after_id[0] = None

        def finalize(consider_entries=True):
            if closed[0]:
                return
            if consider_entries:
                place_human_bids(schedule_response=False)
            closed[0] = True
            cancel_timer()
            cancel_agent()
            try:
                dialog.destroy()
            except tk.TclError:
                pass

        def tick():
            countdown_after_id[0] = None
            if closed[0]:
                return
            ticks_left[0] -= 1
            if ticks_left[0] <= 0:
                countdown_var.set("Cerrando subasta...")
                finalize(consider_entries=False)
                return
            countdown_var.set(
                f"Cierre automático en "
                f"{ticks_left[0] * tick_ms / 1000:.1f} s")
            countdown_after_id[0] = dialog.after(tick_ms, tick)

        def reset_countdown():
            if closed[0]:
                return
            cancel_timer()
            ticks_left[0] = total_ticks
            countdown_var.set(
                f"Cierre automático en "
                f"{ticks_left[0] * tick_ms / 1000:.1f} s")
            countdown_after_id[0] = dialog.after(tick_ms, tick)

        def schedule_agent_response(delay_ms=900):
            if closed[0] or not agent_bidders:
                return
            cancel_agent()
            agent_after_id[0] = dialog.after(delay_ms, agent_round)

        def agent_round():
            nonlocal winner, winning_bid
            agent_after_id[0] = None
            if closed[0]:
                return
            candidates = [
                p for p in agent_bidders
                if p is not winner
                and self.game.auction_bid_limit(property_obj, p) > winning_bid
            ]
            random.shuffle(candidates)
            for bidder in candidates:
                limit = self.game.auction_bid_limit(property_obj, bidder)
                step = max(5, int(property_obj.price * 0.1))
                base = (int(property_obj.price * 0.5) if winner is None
                        else winning_bid + step)
                bid = min(limit, max(base, winning_bid + 1))
                if bid <= winning_bid:
                    continue
                winner, winning_bid = bidder, bid
                update_best_text()
                reset_countdown()
                hint_var.set("Un agente ha superado la oferta.")
                schedule_agent_response()
                return

        def place_human_bids(schedule_response=True):
            nonlocal winner, winning_bid
            best_player = None
            best_value = winning_bid
            for p in human_players:
                try:
                    bid = int(bid_vars[p.name].get())
                except (tk.TclError, ValueError):
                    continue
                if 0 < bid <= p.money and bid > best_value:
                    best_player, best_value = p, bid
            if best_player is None:
                return False
            winner, winning_bid = best_player, best_value
            update_best_text()
            reset_countdown()
            if schedule_response:
                schedule_agent_response()
            return True

        def on_bid():
            if closed[0]:
                return
            if place_human_bids():
                hint_var.set("Puja registrada. Esperando respuestas...")
            else:
                hint_var.set(
                    "Introduce una puja mayor que la mejor oferta "
                    "y dentro de tu efectivo.")

        button_row = ctk.CTkFrame(dialog, fg_color=FELT_DEEP)
        button_row.pack(pady=(0, 14))
        ctk.CTkButton(
            button_row, text="Pujar", command=on_bid,
            fg_color=BTN_GREEN, hover_color=BTN_GREEN_HOVER,
            font=ctk.CTkFont(family=FONT_UI, size=13, weight="bold"),
            width=140, height=40, corner_radius=6,
        ).pack(side="left", padx=6)
        ctk.CTkButton(
            button_row, text="Cerrar Subasta",
            command=lambda: finalize(consider_entries=True),
            fg_color=BTN_GOLD, hover_color=BTN_GOLD_HOVER,
            text_color=INK,
            font=ctk.CTkFont(family=FONT_UI, size=13, weight="bold"),
            width=190, height=40, corner_radius=6,
        ).pack(side="left", padx=6)

        dialog.protocol("WM_DELETE_WINDOW",
                        lambda: finalize(consider_entries=False))
        update_best_text()
        reset_countdown()
        schedule_agent_response(delay_ms=1200)
        dialog.wait_window()

        self._complete_auction(property_obj, winner, winning_bid,
                               notify=True)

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
                self._show_notice(
                    "Fin del juego", "Todos los jugadores quebraron.",
                    "warning")
            return

        winner = active_players[0]
        total_value = self.game.get_net_worth(winner)
        message = (f"¡{winner.name} ha ganado el juego!\n\n"
                   f"Dinero: ${winner.money}\n"
                   f"Propiedades: {len(winner.properties)}\n"
                   f"Valor total: ${total_value}")
        if not self._training_active:
            self._show_notice("¡VICTORIA!", message, "success")
        else:
            self.append_training_log(f"GANADOR: {winner.name} (${total_value})")

    def show_options(self):
        """Muestra el menú de opciones y ajustes"""
        from .ui_theme import DIALOG_OPTIONS_SIZE

        dialog = ctk.CTkToplevel(self.root)
        dialog.title("Opciones y ajustes")
        dialog.geometry(DIALOG_OPTIONS_SIZE)
        dialog.configure(fg_color=FELT_DEEP)
        dialog.transient(self.root)
        dialog.grab_set()

        # Título
        ctk.CTkLabel(
            dialog,
            text="MESA Y AGENTES",
            font=ctk.CTkFont(family=FONT_UI, size=9, weight="bold"),
            text_color=GOLD_LIGHT,
        ).pack(pady=(16, 0))
        ctk.CTkLabel(
            dialog,
            text="Opciones y ajustes",
            font=ctk.CTkFont(family=FONT_DISPLAY, size=22, weight="bold"),
            text_color=CREAM,
        ).pack(pady=(0, 10))

        # Frame principal
        scroll_frame = ctk.CTkScrollableFrame(
            dialog, fg_color="transparent",
            scrollbar_button_color=FELT_LIGHT,
            scrollbar_button_hover_color=GOLD_DARK,
        )
        scroll_frame.pack(pady=(0, 6), padx=26, fill="both", expand=True)

        # Animación de dados
        anim_frame = ctk.CTkFrame(
            scroll_frame, fg_color=CREAM, corner_radius=8,
            border_width=1, border_color=CREAM_DARK)
        anim_frame.pack(pady=5, padx=4, fill="x")

        anim_label = ctk.CTkLabel(
            anim_frame,
            text="Animación de dados",
            font=ctk.CTkFont(family=FONT_UI, size=11, weight="bold"),
            text_color=INK,
            height=16,
        )
        anim_label.pack(side="left", padx=14, pady=9)

        anim_var = tk.BooleanVar(value=self.animate_dice)
        anim_switch = ctk.CTkSwitch(
            anim_frame,
            text="Activada" if self.animate_dice else "Desactivada",
            variable=anim_var,
            fg_color=CREAM_DARK,
            progress_color=BTN_GREEN,
            text_color=INK_SOFT,
            font=ctk.CTkFont(family=FONT_UI, size=9),
            command=lambda: anim_switch.configure(
                text="Activada" if anim_var.get() else "Desactivada")
        )
        anim_switch.pack(side="right", padx=14, pady=9)

        # Velocidad de movimiento
        speed_frame = ctk.CTkFrame(
            scroll_frame, fg_color=CREAM, corner_radius=8,
            border_width=1, border_color=CREAM_DARK)
        speed_frame.pack(pady=5, padx=4, fill="x")

        speed_label = ctk.CTkLabel(
            speed_frame,
            text="Velocidad de movimiento",
            font=ctk.CTkFont(family=FONT_UI, size=11, weight="bold"),
            text_color=INK,
            height=16,
        )
        speed_label.pack(side="left", padx=14, pady=9)

        speed_var = tk.IntVar(value=self.animation_speed)
        speed_value_label = ctk.CTkLabel(
            speed_frame,
            text=f"{self.animation_speed} ms",
            font=ctk.CTkFont(family=FONT_UI, size=9, weight="bold"),
            text_color=GOLD_DARK,
            height=16,
        )
        speed_value_label.pack(side="right", padx=14, pady=9)

        def update_speed(value):
            speed_value_label.configure(text=f"{int(value)} ms")

        speed_slider = ctk.CTkSlider(
            scroll_frame,
            from_=50,
            to=500,
            number_of_steps=45,
            variable=speed_var,
            command=update_speed,
            fg_color=CREAM_DARK,
            progress_color=BTN_GREEN,
            button_color=GOLD,
            button_hover_color=GOLD_DARK,
        )
        speed_slider.pack(pady=(2, 0), padx=12, fill="x")

        # Labels de velocidad
        speed_labels_frame = ctk.CTkFrame(
            scroll_frame, fg_color="transparent")
        speed_labels_frame.pack(fill="x", padx=16, pady=(0, 6))

        ctk.CTkLabel(
            speed_labels_frame,
            text="Rápido",
            font=ctk.CTkFont(family=FONT_UI, size=8),
            text_color=TEXT_DIM,
        ).pack(side="left")

        ctk.CTkLabel(
            speed_labels_frame,
            text="Lento",
            font=ctk.CTkFont(family=FONT_UI, size=8),
            text_color=TEXT_DIM,
        ).pack(side="right")

        # Carpeta de modelos
        models_frame = ctk.CTkFrame(
            scroll_frame, fg_color=CREAM, corner_radius=8,
            border_width=1, border_color=CREAM_DARK)
        models_frame.pack(pady=5, padx=4, fill="x")

        ctk.CTkLabel(
            models_frame,
            text="Carpeta de modelos",
            font=ctk.CTkFont(family=FONT_UI, size=11, weight="bold"),
            text_color=INK,
            height=16,
        ).pack(anchor="w", padx=14, pady=(9, 2))

        model_var = tk.StringVar(value=self.model_dir)
        model_row = ctk.CTkFrame(models_frame, fg_color="transparent")
        model_row.pack(fill="x", padx=14, pady=(0, 10))

        def browse_models():
            from tkinter import filedialog
            initial = model_var.get().strip()
            options = {"initialdir": initial} if initial else {}
            directory = filedialog.askdirectory(**options)
            if directory:
                model_var.set(directory)

        ctk.CTkButton(
            model_row, text="Examinar", command=browse_models,
            fg_color=BTN_GREEN, hover_color=BTN_GREEN_HOVER,
            font=ctk.CTkFont(family=FONT_UI, size=9, weight="bold"),
            width=90, height=30, corner_radius=5,
        ).pack(side="right")
        ctk.CTkEntry(
            model_row, textvariable=model_var,
            font=ctk.CTkFont(family=FONT_UI, size=10),
            fg_color=PAPER, text_color=INK, border_color=GOLD_DARK,
        ).pack(side="left", fill="x", expand=True, padx=(0, 8))

        # Información del tablero
        info_frame = ctk.CTkFrame(
            scroll_frame, fg_color="transparent")
        info_frame.pack(pady=(4, 2), padx=8, fill="x")

        ctk.CTkLabel(
            info_frame,
            text=f"Tablero de {self.board_size} × {self.board_size} px",
            font=ctk.CTkFont(family=FONT_UI, size=9),
            text_color=TEXT_DIM,
        ).pack(anchor="w", pady=2)

        # Botones
        button_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        button_frame.pack(pady=(2, 14))

        def on_save():
            self.animate_dice = bool(anim_var.get())
            self.animation_speed = int(speed_var.get())
            self.model_dir = model_var.get().strip()
            self.settings.set("animate_dice", self.animate_dice)
            self.settings.set("animation_speed", self.animation_speed)
            self.settings.set("model_dir", self.model_dir)
            self.settings.save()
            self._show_notice(
                "Configuración guardada",
                "Los ajustes se guardaron correctamente.",
                "success", parent=dialog)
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
            speed_value_label.configure(text=f"{self.animation_speed} ms")

        def on_cancel():
            dialog.destroy()

        save_btn = ctk.CTkButton(
            button_frame,
            text="Guardar",
            command=on_save,
            fg_color=BTN_GREEN,
            hover_color=BTN_GREEN_HOVER,
            font=ctk.CTkFont(family=FONT_UI, size=12, weight="bold"),
            width=120, height=36, corner_radius=6,
        )
        save_btn.pack(side="left", padx=6)

        reset_btn = ctk.CTkButton(
            button_frame,
            text="Restablecer",
            command=on_reset,
            fg_color=BTN_GRAY,
            hover_color=BTN_GRAY_HOVER,
            font=ctk.CTkFont(family=FONT_UI, size=11, weight="bold"),
            width=120, height=36, corner_radius=6,
        )
        reset_btn.pack(side="left", padx=6)

        cancel_btn = ctk.CTkButton(
            button_frame,
            text="Cancelar",
            command=on_cancel,
            fg_color=BTN_RED,
            hover_color=BTN_RED_HOVER,
            font=ctk.CTkFont(family=FONT_UI, size=12, weight="bold"),
            width=120, height=36, corner_radius=6,
        )
        cancel_btn.pack(side="right", padx=6)

        dialog.wait_window()

    def trade_dialog(self):
        """Mesa de tratos con selección de propiedades por clic en el tablero."""
        if not self.game.game_started or len(self.game.players) < 2:
            self._show_notice(
                "Advertencia",
                "Se necesitan al menos 2 jugadores para intercambiar",
                "warning")
            return

        active_session = getattr(self, "trade_session", None)
        if active_session is not None and active_session.get("dialog") is not None:
            try:
                active_session["dialog"].lift()
                active_session["dialog"].focus_force()
                return
            except tk.TclError:
                self._end_trade_session()

        dialog = ctk.CTkToplevel(self.root)
        dialog.title("Intercambiar propiedades")
        dialog.configure(fg_color=FELT_DEEP)
        dialog.transient(self.root)
        # Sin grab_set: el tablero debe seguir recibiendo clics.

        # Colocar la mesa a la derecha para dejar el tablero a la vista.
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        dialog_w = min(700, max(560, screen_width - 40))
        dialog_h = min(760, max(540, screen_height - 160))
        root_w = self.root.winfo_width()
        if root_w <= 1:
            root_w = min(1500, max(1000, screen_width - 60))
        dialog_x = min(
            max(0, self.root.winfo_rootx() + root_w - dialog_w),
            max(0, screen_width - dialog_w))
        # Deja hueco para la barra de tareas: el borde inferior no debe
        # quedar tapado aunque la ventana esté maximizada.
        dialog_y = min(
            max(0, self.root.winfo_rooty() + 30),
            max(0, screen_height - dialog_h - 56))
        # CTkToplevel multiplica el tamaño por la escala de Windows (125 %
        # en muchos portátiles); se compensa para que la mesa no se salga
        # de la pantalla ni deje los botones bajo la barra de tareas.
        window_scale = ctk.ScalingTracker.get_window_scaling(dialog) or 1.0
        dialog.geometry(
            f"{round(dialog_w / window_scale)}x"
            f"{round(dialog_h / window_scale)}+{dialog_x}+{dialog_y}")

        trade_players = [p for p in self.game.players if not p.bankrupt]
        current = None
        if 0 <= self.game.current_player_index < len(self.game.players):
            candidate = self.game.players[self.game.current_player_index]
            if candidate in trade_players:
                current = candidate
        if current is None:
            current = trade_players[0]

        session = self._new_trade_session(owner_player=current)
        session["dialog"] = dialog

        # Título
        ctk.CTkLabel(
            dialog,
            text="Mesa de tratos",
            font=ctk.CTkFont(family=FONT_DISPLAY, size=22, weight="bold"),
            text_color=CREAM,
        ).pack(pady=(12, 2))
        ctk.CTkLabel(
            dialog,
            text=("Clica tus propiedades (verde) y las del rival (dorado). "
                  "Al clicar una del rival, ese jugador pasa al trato."),
            font=ctk.CTkFont(family=FONT_UI, size=10),
            text_color=TEXT_DIM,
            wraplength=max(320, dialog_w - 60),
            justify="center",
        ).pack(pady=(0, 6))

        # La barra de acciones se reserva antes que el cuerpo: así el botón
        # de proponer el trato siempre queda dentro de la ventana.
        button_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        button_frame.pack(side="bottom", pady=(6, 12))

        status = ctk.CTkLabel(
            dialog, text="",
            font=ctk.CTkFont(family=FONT_UI, size=9),
            text_color=TEXT_DIM, wraplength=max(300, dialog_w - 60),
            justify="center",
        )
        status.pack(side="bottom", pady=(2, 4), padx=20)
        session["status"] = status

        legend = ctk.CTkLabel(
            dialog, text="",
            font=ctk.CTkFont(family=FONT_UI, size=10, weight="bold"),
            text_color=CREAM,
        )
        legend.pack(side="bottom", pady=(4, 0))
        session["legend"] = legend

        # Frame principal con dos columnas
        scroll_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        scroll_frame.pack(pady=(0, 4), padx=20, fill="both", expand=True)

        # Jugador 1
        left_frame = ctk.CTkFrame(
            scroll_frame, fg_color=CREAM, corner_radius=8,
            border_width=1, border_color=CREAM_DARK)
        left_frame.pack(side="left", padx=6, pady=4,
                        fill="both", expand=True)

        ctk.CTkLabel(
            left_frame,
            text="JUGADOR 1",
            font=ctk.CTkFont(family=FONT_UI, size=10, weight="bold"),
            text_color=GOLD_DARK,
        ).pack(pady=(10, 2))

        player1_var = tk.StringVar()
        player1_combo = ctk.CTkComboBox(
            left_frame,
            values=[p.name for p in trade_players],
            variable=player1_var,
            font=ctk.CTkFont(family=FONT_UI, size=12),
            state="readonly",
            fg_color=PAPER, border_color=GOLD_DARK,
            button_color=CREAM_DARK, button_hover_color=GOLD,
            text_color=INK, dropdown_fg_color=PAPER,
            dropdown_text_color=INK,
        )
        player1_combo.pack(pady=5, padx=10, fill="x")
        session["player1_var"] = player1_var

        ctk.CTkLabel(
            left_frame,
            text="Propiedades",
            font=ctk.CTkFont(family=FONT_UI, size=10, weight="bold"),
            text_color=INK,
        ).pack(pady=(6, 2))

        prop1_frame = ctk.CTkScrollableFrame(
            left_frame, fg_color=PAPER, height=120,
            border_width=1, border_color=CREAM_DARK,
            scrollbar_button_color=CREAM_DARK,
            scrollbar_button_hover_color=GOLD,
        )
        prop1_frame.pack(pady=5, padx=10, fill="both", expand=True)
        # La barra interna pide 250 px por defecto y estira la columna.
        # Se limita para que la mesa quepa en pantallas de 768-900 px.
        if getattr(prop1_frame, "_scrollbar", None) is not None:
            prop1_frame._scrollbar.configure(height=100)

        def refresh_trade_hint():
            player1 = session["player1"]
            player2 = session["player2"]
            if player1 is not None and player2 is None:
                text = (f"Verde (1): aporta {player1.name}   ·   "
                        "clica una propiedad del rival")
            elif player1 is None or player2 is None:
                text = "Elige los dos jugadores del trato."
            elif player1 is player2:
                text = "Elige dos jugadores distintos."
            else:
                text = (f"Verde (1): aporta {player1.name}   ·   "
                        f"Dorado (2): aporta {player2.name}")
            if session["legend"] is not None:
                session["legend"].configure(text=text)
            if player1 is not None and player2 is None:
                self._set_trade_status(
                    "Clica en el tablero una propiedad del jugador con el "
                    "que quieres comerciar.")
                return
            if player1 is None or player2 is None or player1 is player2:
                self._set_trade_status(text)
                return
            self._set_trade_status(
                "Haz clic en una propiedad del tablero o en la lista.")

        def update_player1_props(*args):
            for widget in prop1_frame.winfo_children():
                widget.destroy()
            session["vars1"] = {}
            player = self._find_trade_player(player1_var.get())
            session["player1"] = player
            if player and player.properties:
                for prop in sorted(
                        player.properties, key=lambda item: item.position):
                    var = tk.BooleanVar()
                    session["vars1"][prop.position] = var
                    cb = ctk.CTkCheckBox(
                        prop1_frame,
                        text=f"{prop.name} (${prop.price})",
                        variable=var,
                        command=self._draw_trade_highlights,
                        font=ctk.CTkFont(family=FONT_UI, size=10),
                        text_color=INK,
                        fg_color=BTN_GREEN,
                        hover_color=BTN_GREEN_HOVER,
                        border_color=GOLD_DARK,
                    )
                    cb.pack(anchor="w", pady=2, padx=5)
            refresh_trade_hint()
            self._draw_trade_highlights()

        player1_var.trace('w', update_player1_props)

        # Dinero de jugador 1
        ctk.CTkLabel(
            left_frame,
            text="Dinero a ofrecer",
            font=ctk.CTkFont(family=FONT_UI, size=10, weight="bold"),
            text_color=INK,
        ).pack(pady=(6, 2))

        money1_var = tk.IntVar(value=0)
        money1_entry = ctk.CTkEntry(
            left_frame,
            textvariable=money1_var,
            font=ctk.CTkFont(family=FONT_UI, size=12),
            width=120,
            fg_color=PAPER, text_color=INK, border_color=GOLD_DARK,
        )
        money1_entry.pack(pady=(2, 10))

        # Jugador 2
        right_frame = ctk.CTkFrame(
            scroll_frame, fg_color=CREAM, corner_radius=8,
            border_width=1, border_color=CREAM_DARK)
        right_frame.pack(side="right", padx=6, pady=4,
                         fill="both", expand=True)

        ctk.CTkLabel(
            right_frame,
            text="JUGADOR 2",
            font=ctk.CTkFont(family=FONT_UI, size=10, weight="bold"),
            text_color=GOLD_DARK,
        ).pack(pady=(10, 2))

        player2_var = tk.StringVar()
        player2_combo = ctk.CTkComboBox(
            right_frame,
            values=[p.name for p in trade_players],
            variable=player2_var,
            font=ctk.CTkFont(family=FONT_UI, size=12),
            state="readonly",
            fg_color=PAPER, border_color=GOLD_DARK,
            button_color=CREAM_DARK, button_hover_color=GOLD,
            text_color=INK, dropdown_fg_color=PAPER,
            dropdown_text_color=INK,
        )
        player2_combo.pack(pady=5, padx=10, fill="x")
        session["player2_var"] = player2_var

        ctk.CTkLabel(
            right_frame,
            text="Propiedades",
            font=ctk.CTkFont(family=FONT_UI, size=10, weight="bold"),
            text_color=INK,
        ).pack(pady=(6, 2))

        prop2_frame = ctk.CTkScrollableFrame(
            right_frame, fg_color=PAPER, height=120,
            border_width=1, border_color=CREAM_DARK,
            scrollbar_button_color=CREAM_DARK,
            scrollbar_button_hover_color=GOLD,
        )
        prop2_frame.pack(pady=5, padx=10, fill="both", expand=True)
        if getattr(prop2_frame, "_scrollbar", None) is not None:
            prop2_frame._scrollbar.configure(height=100)

        def update_player2_props(*args):
            for widget in prop2_frame.winfo_children():
                widget.destroy()
            session["vars2"] = {}
            player = self._find_trade_player(player2_var.get())
            session["player2"] = player
            if player and player.properties:
                for prop in sorted(
                        player.properties, key=lambda item: item.position):
                    var = tk.BooleanVar()
                    session["vars2"][prop.position] = var
                    cb = ctk.CTkCheckBox(
                        prop2_frame,
                        text=f"{prop.name} (${prop.price})",
                        variable=var,
                        command=self._draw_trade_highlights,
                        font=ctk.CTkFont(family=FONT_UI, size=10),
                        text_color=INK,
                        fg_color=BTN_GREEN,
                        hover_color=BTN_GREEN_HOVER,
                        border_color=GOLD_DARK,
                    )
                    cb.pack(anchor="w", pady=2, padx=5)
            refresh_trade_hint()
            self._draw_trade_highlights()

        player2_var.trace('w', update_player2_props)

        # Dinero de jugador 2
        ctk.CTkLabel(
            right_frame,
            text="Dinero a ofrecer",
            font=ctk.CTkFont(family=FONT_UI, size=10, weight="bold"),
            text_color=INK,
        ).pack(pady=(6, 2))

        money2_var = tk.IntVar(value=0)
        money2_entry = ctk.CTkEntry(
            right_frame,
            textvariable=money2_var,
            font=ctk.CTkFont(family=FONT_UI, size=12),
            width=120,
            fg_color=PAPER, text_color=INK, border_color=GOLD_DARK,
        )
        money2_entry.pack(pady=(2, 10))

        # El jugador actual queda fijado; el rival se elige con un clic.
        player1_var.set(current.name)
        refresh_trade_hint()

        def on_trade():
            player1 = session["player1"]
            player2 = session["player2"]

            if player1 is None or player2 is None:
                self._show_notice(
                    "Advertencia", "Selecciona ambos jugadores",
                    "warning", parent=dialog)
                return
            if player1 is player2:
                self._show_notice(
                    "Advertencia", "Selecciona dos jugadores distintos",
                    "warning", parent=dialog)
                return

            # Propiedades seleccionadas desde la lista o desde el tablero.
            props1 = [
                self.game.properties[position]
                for position, var in session["vars1"].items() if var.get()
            ]
            props2 = [
                self.game.properties[position]
                for position, var in session["vars2"].items() if var.get()
            ]

            try:
                money1 = money1_var.get()
                money2 = money2_var.get()
            except tk.TclError:
                self._show_notice(
                    "Error", "El dinero debe ser un número entero",
                    "error", parent=dialog)
                return

            try:
                execute_trade(
                    self.game, player1, player2,
                    props1, props2, money1, money2)
            except TradeError as exc:
                self._show_notice(
                    "Error", str(exc), "error", parent=dialog)
                return

            # Actualizar visualización
            self._end_trade_session()
            self.update_players_display()
            self.draw_board()
            self.draw_players_on_board()

            self._show_notice(
                "Intercambio exitoso",
                f"Intercambio completado entre {player1.name} y {player2.name}",
                "success", parent=dialog)
            if money1 > 0:
                self.animate_money_transfer(player1, player2, money1)
            if money2 > 0:
                self.animate_money_transfer(player2, player1, money2)
            dialog.destroy()

        def on_cancel():
            self._end_trade_session()
            dialog.destroy()

        dialog.protocol("WM_DELETE_WINDOW", on_cancel)

        trade_btn = ctk.CTkButton(
            button_frame,
            text="Proponer intercambio",
            command=on_trade,
            fg_color=BTN_GREEN,
            hover_color=BTN_GREEN_HOVER,
            font=ctk.CTkFont(family=FONT_UI, size=12, weight="bold"),
            width=190, height=38, corner_radius=6,
        )
        trade_btn.pack(side="left", padx=10)

        cancel_btn = ctk.CTkButton(
            button_frame,
            text="Cancelar",
            command=on_cancel,
            fg_color=BTN_RED,
            hover_color=BTN_RED_HOVER,
            font=ctk.CTkFont(family=FONT_UI, size=12, weight="bold"),
            width=120, height=38, corner_radius=6,
        )
        cancel_btn.pack(side="right", padx=10)

        dialog.wait_window()
        self._end_trade_session()

    def launch_training_visualizer(self):
        """Lanza entrenamiento directo en el tablero principal"""
        if not TRAINING_AVAILABLE:
            self._show_notice(
                "Error",
                "El visualizador de entrenamiento no está disponible.\n"
                "Asegúrate de que todos los módulos necesarios estén "
                "instalados.",
                "error")
            return

        try:
            trainer = TrainingVisualizer(self)
            (episodes, speed, num_agents, personality, load_existing,
             max_turns, personalities,
             termination_mode, skills, save_every,
             exploration, build_exploration) = self._ask_episodes_dialog(
                 trainer)
            if episodes is not None:
                self.training_visualization_enabled = True
                trainer.main_board_visualization = True
                trainer.training_speed = speed
                started = trainer.start_training_on_main_board(
                    episodes, num_agents, personality, load_existing,
                    max_turns=max_turns, personalities=personalities,
                    termination_mode=termination_mode,
                    skills=skills,
                    trade_every=(skills or {}).get("trade_every", 15),
                    save_every=save_every,
                    exploration=exploration,
                    build_exploration=build_exploration)
                if started:
                    trainer.create_stats_window()
                    self._add_training_pause_button(trainer)
                    self._add_training_stop_button(trainer)
                    self._add_training_progress_button(trainer)
        except Exception as e:
            self._show_notice(
                "Error",
                f"No se pudo iniciar el entrenamiento:\n{str(e)}",
                "error")

    def _ask_episodes_dialog(self, trainer):
        BG_DARK = "#072A20"
        BG_MID = "#103F30"
        ACCENT = "#2F7D5B"
        ACCENT_HOVER = "#276A4D"
        GOLD = "#E7C66B"
        RED = "#A61B29"
        TEXT = "white"
        TEXT_DIM = "#B9AE93"

        dialog = ctk.CTkToplevel(self.root)
        dialog.title("Configurar Entrenamiento")
        dialog.geometry("500x700")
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

        turns_var = tk.IntVar(value=2000)

        ctk.CTkLabel(
            scroll_frame, text="TURNOS POR EPISODIO",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=GOLD
        ).pack(pady=(8, 2))

        ctk.CTkEntry(
            scroll_frame, textvariable=turns_var, width=150, height=32,
            font=ctk.CTkFont(size=13),
            fg_color=BG_MID, text_color=TEXT,
            border_color=ACCENT
        ).pack(pady=(2, 4))

        ctk.CTkLabel(
            scroll_frame, text="0 = sin límite · amplía el máximo anterior de 500",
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
        from models.model_store import COLOR_TO_NAME
        from .training_env import (
            PERSONALITY_NAMES,
            TERMINATION_FIRST_PLAYER,
            TERMINATION_LABELS,
            TERMINATION_TOTAL_MINUS_ONE,
        )

        agents_menu = ctk.CTkOptionMenu(
            agent_row, values=["2", "3", "4", "5", "6",
                               "7", "8", "9", "10"],
            variable=agents_var,
            fg_color=ACCENT, button_color=ACCENT_HOVER,
            font=ctk.CTkFont(size=12), width=60)
        agents_menu.pack(side="left", padx=4)

        ctk.CTkFrame(scroll_frame, height=2, fg_color=BG_DARK).pack(pady=5, padx=20, fill="x")

        ctk.CTkLabel(scroll_frame, text="PERSONALIDAD POR AGENTE",
                     font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=GOLD
        ).pack(pady=(8, 2))

        personality_frame = ctk.CTkFrame(
            scroll_frame, fg_color=BG_MID, corner_radius=6)
        personality_frame.pack(pady=(2, 10), padx=20, fill="x")
        personality_vars = {}

        def render_personality_rows(num_agents):
            for child in personality_frame.winfo_children():
                child.destroy()
            colors = list(COLOR_TO_NAME.keys())[:int(num_agents)]
            for index, color in enumerate(colors, 1):
                name = f"Agente_{COLOR_TO_NAME[color]}"
                var = personality_vars.get(name)
                if var is None:
                    var = tk.StringVar(value="Balanceado")
                    personality_vars[name] = var
                row = ctk.CTkFrame(personality_frame, fg_color=BG_MID)
                row.pack(fill="x", padx=4, pady=1)
                ctk.CTkLabel(
                    row, text=f"{index}. {COLOR_TO_NAME[color]}",
                    font=ctk.CTkFont(size=11, weight="bold"),
                    text_color=TEXT, width=110, anchor="w").pack(
                        side="left", padx=(6, 4))
                ctk.CTkOptionMenu(
                    row, values=list(PERSONALITY_NAMES), variable=var,
                    fg_color=ACCENT, button_color=ACCENT_HOVER,
                    font=ctk.CTkFont(size=11), width=150,
                    dynamic_resizing=False).pack(
                        side="right", padx=(4, 6), pady=2)

        def on_agents_change(*_):
            render_personality_rows(agents_var.get())

        agents_var.trace_add("write", on_agents_change)
        render_personality_rows(agents_var.get())

        ctk.CTkLabel(
            scroll_frame,
            text="Cada agente puede entrenar con una personalidad distinta.",
            font=ctk.CTkFont(size=9), text_color=TEXT_DIM,
            wraplength=350).pack(pady=(0, 10))

        ctk.CTkFrame(scroll_frame, height=2, fg_color=BG_DARK).pack(pady=5, padx=20, fill="x")

        ctk.CTkLabel(scroll_frame, text="FIN DEL EPISODIO",
                     font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=GOLD
        ).pack(pady=(8, 2))

        termination_labels = [
            TERMINATION_LABELS[TERMINATION_TOTAL_MINUS_ONE],
            TERMINATION_LABELS[TERMINATION_FIRST_PLAYER],
        ]
        termination_var = tk.StringVar(value=termination_labels[0])
        ctk.CTkOptionMenu(
            scroll_frame, values=termination_labels,
            variable=termination_var,
            fg_color=ACCENT, button_color=ACCENT_HOVER,
            font=ctk.CTkFont(size=11)).pack(
                pady=(2, 4), padx=20, fill="x")
        ctk.CTkLabel(
            scroll_frame,
            text="Total - 1: entrena hasta que quede un jugador activo.\n"
                 "Primer jugador: termina cuando quiebra el jugador 1.",
            font=ctk.CTkFont(size=9), text_color=TEXT_DIM,
            justify="left", wraplength=350).pack(pady=(0, 10))

        ctk.CTkFrame(scroll_frame, height=2, fg_color=BG_DARK).pack(pady=5, padx=20, fill="x")

        ctk.CTkLabel(scroll_frame, text="HABILIDADES DE NEGOCIACION",
                     font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=GOLD
        ).pack(pady=(8, 2))

        skills_frame = ctk.CTkFrame(scroll_frame, fg_color=BG_MID,
                                    corner_radius=6)
        skills_frame.pack(pady=(2, 6), padx=20, fill="x")
        skills_vars = {}
        for key, text in (
                ("auctions", "Subastas"),
                ("trading", "Comercio"),
                ("fund_management", "Gestion de fondos")):
            var = tk.BooleanVar(value=True)
            skills_vars[key] = var
            ctk.CTkCheckBox(
                skills_frame, text=text, variable=var,
                fg_color=ACCENT, hover_color=ACCENT_HOVER,
                text_color=TEXT,
                font=ctk.CTkFont(size=11)).pack(
                    anchor="w", padx=10, pady=2)

        trade_row = ctk.CTkFrame(skills_frame, fg_color=BG_MID)
        trade_row.pack(fill="x", padx=10, pady=(0, 6))
        ctk.CTkLabel(
            trade_row, text="Intentar trato cada",
            font=ctk.CTkFont(size=10), text_color=TEXT_DIM).pack(
                side="left")
        trade_every_var = tk.IntVar(value=15)
        ctk.CTkEntry(
            trade_row, textvariable=trade_every_var, width=50,
            font=ctk.CTkFont(size=10),
            fg_color=BG_DARK, text_color=TEXT,
            border_color=ACCENT).pack(side="left", padx=4)
        ctk.CTkLabel(
            trade_row, text="turnos",
            font=ctk.CTkFont(size=10), text_color=TEXT_DIM).pack(
                side="left")
        ctk.CTkLabel(
            scroll_frame,
            text="Subastas: pujan sin gastar todo su efectivo.\n"
                 "Comercio: ofrecen tratos para completar colores.\n"
                 "Fondos: venden casas o hipotecan antes de quebrar.",
            font=ctk.CTkFont(size=9), text_color=TEXT_DIM,
            justify="left", wraplength=350).pack(pady=(0, 10))

        ctk.CTkFrame(scroll_frame, height=2, fg_color=BG_DARK).pack(pady=5, padx=20, fill="x")

        ctk.CTkLabel(scroll_frame, text="OPCIONES AVANZADAS",
                     font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=GOLD
        ).pack(pady=(8, 2))

        advanced_frame = ctk.CTkFrame(scroll_frame, fg_color=BG_MID,
                                     corner_radius=6)
        advanced_frame.pack(pady=(2, 6), padx=20, fill="x")

        save_row = ctk.CTkFrame(advanced_frame, fg_color=BG_MID)
        save_row.pack(fill="x", padx=10, pady=(6, 2))
        ctk.CTkLabel(save_row, text="Autoguardado cada",
                     font=ctk.CTkFont(size=10), text_color=TEXT_DIM).pack(
                         side="left")
        save_every_var = tk.IntVar(value=100)
        ctk.CTkEntry(
            save_row, textvariable=save_every_var, width=50,
            font=ctk.CTkFont(size=10),
            fg_color=BG_DARK, text_color=TEXT,
            border_color=ACCENT).pack(side="left", padx=4)
        ctk.CTkLabel(save_row, text="episodios (0 = solo al final)",
                     font=ctk.CTkFont(size=10), text_color=TEXT_DIM).pack(
                         side="left")

        exploration_row = ctk.CTkFrame(advanced_frame, fg_color=BG_MID)
        exploration_row.pack(fill="x", padx=10, pady=(2, 6))
        ctk.CTkLabel(exploration_row, text="Exploracion al azar",
                     font=ctk.CTkFont(size=10), text_color=TEXT_DIM).pack(
                         side="left")
        exploration_var = tk.IntVar(value=0)
        ctk.CTkEntry(
            exploration_row, textvariable=exploration_var, width=50,
            font=ctk.CTkFont(size=10),
            fg_color=BG_DARK, text_color=TEXT,
            border_color=ACCENT).pack(side="left", padx=4)
        ctk.CTkLabel(exploration_row, text="% (0 = sin exploracion)",
                     font=ctk.CTkFont(size=10), text_color=TEXT_DIM).pack(
                         side="left")

        build_exploration_row = ctk.CTkFrame(
            advanced_frame, fg_color=BG_MID)
        build_exploration_row.pack(fill="x", padx=10, pady=(2, 6))
        ctk.CTkLabel(
            build_exploration_row, text="Exploracion construccion",
            font=ctk.CTkFont(size=10), text_color=TEXT_DIM).pack(
                side="left")
        build_exploration_var = tk.IntVar(value=0)
        ctk.CTkEntry(
            build_exploration_row, textvariable=build_exploration_var,
            width=50, font=ctk.CTkFont(size=10),
            fg_color=BG_DARK, text_color=TEXT,
            border_color=ACCENT).pack(side="left", padx=4)
        ctk.CTkLabel(
            build_exploration_row, text="% (0 = sin forzar casas)",
            font=ctk.CTkFont(size=10), text_color=TEXT_DIM).pack(
                side="left")

        ctk.CTkLabel(
            scroll_frame,
            text="La exploracion prueba acciones legales al azar para "
                 "descubrir conductas nuevas. La exploracion de construccion "
                 "fuerza construir cuando es legal para acelerar el "
                 "aprendizaje de casas y alquileres.",
            font=ctk.CTkFont(size=9), text_color=TEXT_DIM,
            justify="left", wraplength=350).pack(pady=(0, 10))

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

        result = [None] * 12

        def on_ok():
            selected_names = [
                f"Agente_{COLOR_TO_NAME[color]}"
                for color in list(COLOR_TO_NAME.keys())[:agents_var.get()]]
            personalities = {
                name: personality_vars[name].get()
                for name in selected_names if name in personality_vars}
            termination_by_label = {
                TERMINATION_LABELS[TERMINATION_TOTAL_MINUS_ONE]:
                    TERMINATION_TOTAL_MINUS_ONE,
                TERMINATION_LABELS[TERMINATION_FIRST_PLAYER]:
                    TERMINATION_FIRST_PLAYER,
            }
            result[0] = episodes_var.get()
            result[1] = speed_var.get()
            result[2] = agents_var.get()
            result[3] = personalities.get(selected_names[0], "Balanceado")
            result[4] = load_existing_var.get()
            result[5] = turns_var.get()
            result[6] = personalities
            result[7] = termination_by_label.get(
                termination_var.get(), TERMINATION_TOTAL_MINUS_ONE)
            result[8] = {
                key: var.get() for key, var in skills_vars.items()}
            result[8]["trade_every"] = max(
                1, int(trade_every_var.get() or 1))
            result[9] = max(0, int(save_every_var.get() or 0))
            result[10] = max(
                0.0, min(1.0, float(exploration_var.get() or 0) / 100.0))
            result[11] = max(
                0.0,
                min(1.0, float(build_exploration_var.get() or 0) / 100.0))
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
            fg_color=RED, hover_color="#871520",
            font=ctk.CTkFont(size=14, weight="bold"),
            width=120, height=40, corner_radius=8
        ).pack(side="right", padx=8)

        dialog.wait_window()
        return (result[0], result[1], result[2], result[3], result[4],
                result[5], result[6], result[7], result[8], result[9],
                result[10], result[11])

    def _add_training_pause_button(self, trainer):
        self._trainer = trainer
        self.training_pause_btn = ctk.CTkButton(
            self.control_frame,
            text="Pausar Entrenamiento",
            command=lambda: self._toggle_training_pause(trainer),
            fg_color="#B7791F",
            hover_color="#9C6517",
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.training_pause_btn.pack(pady=5, padx=10, fill=tk.X)

    def _add_training_stop_button(self, trainer):
        self.training_stop_btn = ctk.CTkButton(
            self.control_frame,
            text="Detener Entrenamiento",
            command=self._stop_training_action,
            fg_color="#A61B29",
            hover_color="#871520",
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.training_stop_btn.pack(pady=5, padx=10, fill=tk.X)

    def _add_training_progress_button(self, trainer):
        self.training_progress_btn = ctk.CTkButton(
            self.control_frame,
            text="Ver Progreso",
            command=trainer.create_stats_window,
            fg_color=BTN_BLUE,
            hover_color=BTN_BLUE_HOVER,
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.training_progress_btn.pack(pady=5, padx=10, fill=tk.X)

    def _remove_training_controls(self):
        """Elimina los botones temporales de pausa/detener/progreso."""
        for name in ("training_pause_btn", "training_stop_btn",
                     "training_progress_btn"):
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
            self.training_pause_btn.configure(text="Pausar Entrenamiento")
        else:
            trainer.pause_training()
            self.training_pause_btn.configure(text="Reanudar Entrenamiento")

    def _toggle_log_panel(self):
        self.log_visible = not self.log_visible
        if self.log_visible:
            self.log_frame.pack(
                side=tk.LEFT, fill=tk.BOTH, expand=True,
                padx=(10, 0), before=self.control_frame)
            self.log_toggle_btn.configure(text="Ocultar registro")
        else:
            self.log_frame.pack_forget()
            self.log_toggle_btn.configure(text="Mostrar registro")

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
