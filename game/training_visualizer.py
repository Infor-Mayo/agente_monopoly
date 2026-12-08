import customtkinter as ctk
import tkinter as tk
import queue
import threading
import time
import os

from .negotiation import normalize_skills
from .rewards import RewardControllers
from .engine import Player
from .training_checkpoint import (
    latest_training_episode,
    load_training_state,
    save_training_state,
)
from .training_env import (
    PERSONALITY_NAMES,
    TERMINATION_FIRST_PLAYER,
    TERMINATION_LABELS,
    TERMINATION_TOTAL_MINUS_ONE,
    run_training_episode,
)
from models.monopoly_agent import MonopolyAgent
from models.observation import STATE_SIZE
from models.model_store import (
    COLOR_TO_NAME,
    ensure_model_dir,
    load_agent_for_color,
    load_latest_agent_for_color,
    model_filename,
    parse_model_filename,
    register_model,
)

TERMINATION_MENU_VALUES = [
    TERMINATION_LABELS[TERMINATION_TOTAL_MINUS_ONE],
    TERMINATION_LABELS[TERMINATION_FIRST_PLAYER],
]
TERMINATION_LABEL_TO_MODE = {
    label: mode for mode, label in TERMINATION_LABELS.items()}


class TrainingVisualizer:
    def __init__(self, parent_gui):
        self.parent_gui = parent_gui
        self.model_dir = getattr(parent_gui, "model_dir", None) or None
        self.training_running = False
        self.training_thread = None
        self.episode_count = 0
        self.episode_offset = 0
        self.save_every = 100
        self.max_episodes = 100
        self.training_speed = 50
        self.agents = {}
        self.max_turns = 2000
        self.training_stats = {
            'episodes_completed': 0,
            'wins': {},
            'rewards': [],
            'losses': [],
            'agent_rewards': {},
            'net_worths': {},
            'property_counts': {},
            'house_counts': {},
            'monopolies': {},
            'strategies': {},
            'action_counts': {},
            'terminations': {},
            'skill_metrics': {},
        }
        self.action_log = []
        self.main_board_players = []
        self.main_board_integration = True
        self.main_board_visualization = False
        self.training_paused = False
        self._turn_counter = 0
        self.personality = "Balanceado"
        self.personalities = {}
        self.personality_vars = {}
        self.termination_mode = TERMINATION_TOTAL_MINUS_ONE
        self.skills = normalize_skills()
        self.trade_every = 15
        self.exploration = 0.0
        self.build_exploration = 0.0
        self.skills_vars = {}
        self.controllers = RewardControllers()

        self._ui_queue = queue.Queue()
        self._ui_polling = False
        self._stop_event = threading.Event()
        self._last_ui_update = 0
        self._ui_update_pending = False
        self._window_alive = False

    # ------------------------------------------------------------------
    # Ventana de entrenamiento
    # ------------------------------------------------------------------
    def create_training_window(self):
        from .ui_theme import (BG_DARKER, BG_MID, BG_LIGHT, TEXT_GOLD, TEXT_DIM,
                               TEXT_WHITE, BTN_GREEN, BTN_GREEN_HOVER, BTN_RED,
                               BTN_RED_HOVER, BTN_ORANGE, BTN_ORANGE_HOVER,
                               TRAINING_WINDOW_SIZE)

        self.training_window = ctk.CTkToplevel(self.parent_gui.root)
        self.training_window.title("Entrenamiento de Agentes RL")
        self.training_window.geometry(TRAINING_WINDOW_SIZE)
        self.training_window.configure(fg_color=BG_DARKER)
        self.training_window.protocol("WM_DELETE_WINDOW", self._on_close_window)
        self._window_alive = True

        header = ctk.CTkFrame(self.training_window, fg_color=BG_MID,
                              corner_radius=12)
        header.pack(pady=(12, 4), padx=15, fill="x")
        ctk.CTkLabel(header, text="ENTRENAMIENTO DE AGENTES RL",
                     font=ctk.CTkFont(size=22, weight="bold"),
                     text_color=TEXT_GOLD).pack(pady=(12, 4))
        ctk.CTkLabel(header, text="Aprendizaje por Refuerzo con LSTM",
                     font=ctk.CTkFont(size=12),
                     text_color=TEXT_DIM).pack(pady=(0, 10))

        main_frame = ctk.CTkFrame(self.training_window, fg_color=BG_MID,
                                  corner_radius=10)
        main_frame.pack(pady=4, padx=15, fill="both", expand=True)

        config_frame = ctk.CTkFrame(main_frame, fg_color=BG_LIGHT,
                                    corner_radius=8)
        config_frame.pack(pady=6, padx=10, fill="x")

        ctk.CTkLabel(config_frame, text="CONFIGURACION",
                     font=ctk.CTkFont(size=13, weight="bold"),
                     text_color=TEXT_GOLD).pack(pady=(8, 4))

        row1 = ctk.CTkFrame(config_frame, fg_color=BG_MID, corner_radius=6)
        row1.pack(pady=3, padx=10, fill="x")
        ctk.CTkLabel(row1, text="Episodios:",
                     font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=TEXT_WHITE, width=120,
                     anchor="w").pack(side="left", padx=(8, 4))
        self.episodes_var = tk.IntVar(value=100)
        ctk.CTkEntry(row1, textvariable=self.episodes_var,
                     font=ctk.CTkFont(size=12), width=100,
                     fg_color=BG_DARKER,
                     border_color=BTN_GREEN).pack(side="left", padx=4)
        ctk.CTkLabel(row1, text="(0 = infinito)",
                     font=ctk.CTkFont(size=10),
                     text_color=TEXT_DIM).pack(side="left", padx=4)

        row_turns = ctk.CTkFrame(config_frame, fg_color=BG_MID, corner_radius=6)
        row_turns.pack(pady=3, padx=10, fill="x")
        ctk.CTkLabel(row_turns, text="Turnos/episodio:",
                     font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=TEXT_WHITE, width=120,
                     anchor="w").pack(side="left", padx=(8, 4))
        self.max_turns_var = tk.IntVar(value=2000)
        ctk.CTkEntry(row_turns, textvariable=self.max_turns_var,
                     font=ctk.CTkFont(size=12), width=100,
                     fg_color=BG_DARKER,
                     border_color=BTN_GREEN).pack(side="left", padx=4)
        ctk.CTkLabel(row_turns, text="(0 = sin limite)",
                     font=ctk.CTkFont(size=10),
                     text_color=TEXT_DIM).pack(side="left", padx=4)

        row2 = ctk.CTkFrame(config_frame, fg_color=BG_MID, corner_radius=6)
        row2.pack(pady=3, padx=10, fill="x")
        ctk.CTkLabel(row2, text="Velocidad:",
                     font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=TEXT_WHITE, width=120,
                     anchor="w").pack(side="left", padx=(8, 4))
        self.speed_var = tk.IntVar(value=50)
        s = ctk.CTkSlider(row2, from_=1, to=200, variable=self.speed_var,
                          fg_color=BTN_GREEN, progress_color=BTN_GREEN_HOVER)
        s.pack(side="left", padx=4, fill="x", expand=True)
        self.speed_label = ctk.CTkLabel(row2, text="50ms",
                                        font=ctk.CTkFont(size=12, weight="bold"),
                                        text_color=BTN_GREEN)
        self.speed_label.pack(side="right", padx=8)
        s.configure(command=lambda v: self.speed_label.configure(text=f"{int(v)}ms"))

        row3 = ctk.CTkFrame(config_frame, fg_color=BG_MID, corner_radius=6)
        row3.pack(pady=3, padx=10, fill="x")
        ctk.CTkLabel(row3, text="Agentes RL:",
                     font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=TEXT_WHITE, width=120,
                     anchor="w").pack(side="left", padx=(8, 4))
        self.num_agents_var = tk.IntVar(value=4)
        ctk.CTkOptionMenu(
            row3, values=[str(n) for n in range(2, 11)],
            variable=self.num_agents_var, command=self._on_num_agents_change,
            fg_color=BTN_GREEN, button_color=BTN_GREEN_HOVER,
            font=ctk.CTkFont(size=12),
            width=60).pack(side="left", padx=4)

        row_term = ctk.CTkFrame(config_frame, fg_color=BG_MID,
                                corner_radius=6)
        row_term.pack(pady=3, padx=10, fill="x")
        ctk.CTkLabel(row_term, text="Fin del episodio:",
                     font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=TEXT_WHITE, width=120,
                     anchor="w").pack(side="left", padx=(8, 4))
        self.termination_var = tk.StringVar(
            value=TERMINATION_LABELS[TERMINATION_TOTAL_MINUS_ONE])
        ctk.CTkOptionMenu(
            row_term, values=TERMINATION_MENU_VALUES,
            variable=self.termination_var,
            fg_color=BTN_GREEN, button_color=BTN_GREEN_HOVER,
            font=ctk.CTkFont(size=11),
            width=240).pack(side="left", padx=4, fill="x", expand=True)

        skills_frame = ctk.CTkFrame(
            config_frame, fg_color=BG_MID, corner_radius=6)
        skills_frame.pack(pady=3, padx=10, fill="x")
        ctk.CTkLabel(
            skills_frame, text="HABILIDADES DE NEGOCIACION",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=TEXT_GOLD).pack(pady=(4, 2))
        skills_row = ctk.CTkFrame(skills_frame, fg_color=BG_MID)
        skills_row.pack(fill="x", padx=6, pady=(0, 4))
        self.skills_vars = {}
        for key, label in (
                ("auctions", "Subastas"),
                ("trading", "Comercio"),
                ("fund_management", "Fondos")):
            var = tk.BooleanVar(value=True)
            self.skills_vars[key] = var
            ctk.CTkCheckBox(
                skills_row, text=label, variable=var,
                fg_color=BTN_GREEN, hover_color=BTN_GREEN_HOVER,
                text_color=TEXT_WHITE,
                font=ctk.CTkFont(size=10)).pack(
                    side="left", padx=4, expand=True)
        self.trade_every_var = tk.IntVar(value=15)
        ctk.CTkLabel(
            skills_row, text="Trato cada",
            font=ctk.CTkFont(size=10),
            text_color=TEXT_DIM).pack(side="left", padx=(8, 2))
        ctk.CTkEntry(
            skills_row, textvariable=self.trade_every_var,
            font=ctk.CTkFont(size=10), width=42,
            fg_color=BG_DARKER,
            border_color=BTN_GREEN).pack(side="left", padx=(0, 4))
        ctk.CTkLabel(
            skills_row, text="turnos",
            font=ctk.CTkFont(size=10),
            text_color=TEXT_DIM).pack(side="left", padx=(0, 4))

        advanced_row = ctk.CTkFrame(
            config_frame, fg_color=BG_MID, corner_radius=6)
        advanced_row.pack(pady=3, padx=10, fill="x")
        ctk.CTkLabel(
            advanced_row, text="Autoguardado:",
            font=ctk.CTkFont(size=10),
            text_color=TEXT_DIM).pack(side="left", padx=(8, 2))
        self.save_every_var = tk.IntVar(value=self.save_every)
        ctk.CTkEntry(
            advanced_row, textvariable=self.save_every_var,
            font=ctk.CTkFont(size=10), width=42,
            fg_color=BG_DARKER,
            border_color=BTN_GREEN).pack(side="left", padx=(0, 2))
        ctk.CTkLabel(
            advanced_row, text="episodios",
            font=ctk.CTkFont(size=10),
            text_color=TEXT_DIM).pack(side="left", padx=(0, 6))
        ctk.CTkLabel(
            advanced_row, text="Exploracion:",
            font=ctk.CTkFont(size=10),
            text_color=TEXT_DIM).pack(side="left", padx=(6, 2))
        self.exploration_var = tk.IntVar(value=0)
        ctk.CTkEntry(
            advanced_row, textvariable=self.exploration_var,
            font=ctk.CTkFont(size=10), width=38,
            fg_color=BG_DARKER,
            border_color=BTN_GREEN).pack(side="left", padx=(0, 2))
        ctk.CTkLabel(
            advanced_row, text="% (0 = ninguna)",
            font=ctk.CTkFont(size=10),
            text_color=TEXT_DIM).pack(side="left", padx=(0, 4))

        build_row = ctk.CTkFrame(
            config_frame, fg_color=BG_MID, corner_radius=6)
        build_row.pack(pady=3, padx=10, fill="x")
        ctk.CTkLabel(
            build_row, text="Exploracion construccion:",
            font=ctk.CTkFont(size=10),
            text_color=TEXT_DIM).pack(side="left", padx=(8, 2))
        self.build_exploration_var = tk.IntVar(value=0)
        ctk.CTkEntry(
            build_row, textvariable=self.build_exploration_var,
            font=ctk.CTkFont(size=10), width=38,
            fg_color=BG_DARKER,
            border_color=BTN_GREEN).pack(side="left", padx=(0, 2))
        ctk.CTkLabel(
            build_row, text="% (0 = ninguna)",
            font=ctk.CTkFont(size=10),
            text_color=TEXT_DIM).pack(side="left", padx=(0, 4))

        personality_frame = ctk.CTkFrame(
            config_frame, fg_color=BG_MID, corner_radius=6)
        personality_frame.pack(pady=(3, 8), padx=10, fill="x")
        ctk.CTkLabel(
            personality_frame, text="PERSONALIDAD POR AGENTE",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=TEXT_GOLD).pack(pady=(4, 2))
        self.personalities_frame = ctk.CTkFrame(
            personality_frame, fg_color=BG_MID)
        self.personalities_frame.pack(fill="x", padx=4, pady=(0, 4))
        self.personalities_frame.grid_columnconfigure(0, weight=1)
        self.personalities_frame.grid_columnconfigure(1, weight=1)
        self._build_personality_rows(4)

        ctrl_frame = ctk.CTkFrame(main_frame, fg_color=BG_LIGHT,
                                  corner_radius=8)
        ctrl_frame.pack(pady=6, padx=10, fill="x")

        btn_frame = ctk.CTkFrame(ctrl_frame, fg_color=BG_LIGHT)
        btn_frame.pack(pady=8)

        self.start_btn = ctk.CTkButton(
            btn_frame, text="INICIAR ENTRENAMIENTO",
            command=self.start_training,
            fg_color=BTN_GREEN, hover_color=BTN_GREEN_HOVER,
            font=ctk.CTkFont(size=14, weight="bold"),
            width=220, height=40, corner_radius=8)
        self.start_btn.pack(side="left", padx=8)

        self.pause_btn = ctk.CTkButton(
            btn_frame, text="PAUSAR", command=self.toggle_pause,
            fg_color=BTN_ORANGE, hover_color=BTN_ORANGE_HOVER,
            font=ctk.CTkFont(size=13, weight="bold"),
            width=120, height=40, corner_radius=8, state="disabled")
        self.pause_btn.pack(side="left", padx=8)

        self.stop_btn = ctk.CTkButton(
            btn_frame, text="DETENER", command=self.stop_training,
            fg_color=BTN_RED, hover_color=BTN_RED_HOVER,
            font=ctk.CTkFont(size=14, weight="bold"),
            width=140, height=40, corner_radius=8, state="disabled")
        self.stop_btn.pack(side="left", padx=8)

        self.status_label = ctk.CTkLabel(
            ctrl_frame, text="Listo para entrenar",
            font=ctk.CTkFont(size=11), text_color=TEXT_DIM)
        self.status_label.pack(pady=(0, 8))

        self.progress_bar = ctk.CTkProgressBar(
            main_frame, fg_color=BG_DARKER, progress_color=BTN_GREEN,
            height=8)
        self.progress_bar.pack(pady=(2, 4), padx=15, fill="x")
        self.progress_bar.set(0)

        stats_frame = ctk.CTkFrame(main_frame, fg_color=BG_LIGHT,
                                   corner_radius=8)
        stats_frame.pack(pady=6, padx=10, fill="both", expand=True)

        self.tabview = ctk.CTkTabview(
            stats_frame, fg_color=BG_MID,
            segmented_button_fg_color=BG_DARKER,
            segmented_button_selected_color=BTN_GREEN,
            segmented_button_unselected_color=BG_MID)
        self.tabview.pack(pady=6, padx=8, fill="both", expand=True)

        tab_stats = self.tabview.add("Estadisticas")
        tab_log = self.tabview.add("Log de Acciones")

        self.stats_text = ctk.CTkTextbox(
            tab_stats, font=ctk.CTkFont(size=11),
            fg_color=BG_DARKER, text_color=TEXT_WHITE)
        self.stats_text.pack(fill="both", expand=True)
        self.stats_text.insert(
            "1.0", "Configura los parametros y presiona INICIAR ENTRENAMIENTO\n\n")
        self.stats_text.insert(
            "end", "Sugerencia: 100+ episodios para resultados significativos\n")

        self.log_text = ctk.CTkTextbox(
            tab_log, font=ctk.CTkFont(family="Consolas", size=10),
            fg_color=BG_DARKER, text_color="#00ff88")
        self.log_text.pack(fill="both", expand=True)
        self.log_text.insert(
            "1.0", "El log de acciones aparecera aqui durante el entrenamiento...\n")

        self.stats_text.configure(state="disabled")
        self.log_text.configure(state="disabled")

    def create_stats_window(self):
        """Ventana compacta con métricas del entrenamiento en el tablero."""
        existing = getattr(self, 'stats_window', None)
        if existing is not None:
            try:
                existing.deiconify()
                existing.lift()
                return
            except tk.TclError:
                self.stats_window = None

        from .ui_theme import (BG_DARKER, BG_MID, TEXT_GOLD, TEXT_DIM,
                               TEXT_WHITE, BTN_GREEN)

        window = ctk.CTkToplevel(self.parent_gui.root)
        self.stats_window = window
        window.title("Progreso del entrenamiento")
        window.geometry("640x620")
        window.configure(fg_color=BG_DARKER)
        window.protocol("WM_DELETE_WINDOW", window.iconify)

        header = ctk.CTkFrame(window, fg_color=BG_MID, corner_radius=10)
        header.pack(pady=(12, 4), padx=14, fill="x")
        ctk.CTkLabel(
            header, text="PROGRESO DEL ENTRENAMIENTO",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=TEXT_GOLD).pack(pady=(10, 2))
        ctk.CTkLabel(
            header, text="Se actualiza al terminar cada episodio",
            font=ctk.CTkFont(size=11),
            text_color=TEXT_DIM).pack(pady=(0, 8))

        self.status_label = ctk.CTkLabel(
            window, text="Iniciando...",
            font=ctk.CTkFont(size=11), text_color=TEXT_DIM)
        self.status_label.pack(pady=(2, 2))
        self.progress_bar = ctk.CTkProgressBar(
            window, fg_color=BG_MID, progress_color=BTN_GREEN, height=8)
        self.progress_bar.pack(pady=(0, 6), padx=16, fill="x")
        self.progress_bar.set(0)

        self.stats_text = ctk.CTkTextbox(
            window, font=ctk.CTkFont(family="Consolas", size=11),
            fg_color=BG_MID, text_color=TEXT_WHITE)
        self.stats_text.pack(pady=(0, 12), padx=14, fill="both", expand=True)
        self.stats_text.insert(
            "1.0", "Esperando el primer episodio...\n")
        self.stats_text.configure(state="disabled")
        window.lift()

    # ------------------------------------------------------------------
    # Comunicación segura worker -> UI
    # ------------------------------------------------------------------
    def _post_ui(self, callback):
        self._ui_queue.put(callback)

    def _start_ui_polling(self):
        if self._ui_polling:
            return
        self._ui_polling = True
        self.parent_gui.root.after(50, self._poll_ui_queue)

    def _poll_ui_queue(self):
        if not self._ui_polling:
            return
        try:
            while True:
                callback = self._ui_queue.get_nowait()
                try:
                    callback()
                except tk.TclError:
                    pass
        except queue.Empty:
            pass
        if self._ui_polling:
            try:
                self.parent_gui.root.after(50, self._poll_ui_queue)
            except tk.TclError:
                self._ui_polling = False

    def _on_close_window(self):
        self.training_running = False
        self._stop_event.set()
        self._ui_polling = False
        self._window_alive = False
        thread = self.training_thread
        if thread is not None and thread.is_alive():
            thread.join(timeout=2.0)
        try:
            self.training_window.destroy()
        except tk.TclError:
            pass
        gui = self.parent_gui
        if hasattr(gui, '_restore_game_controls'):
            gui._restore_game_controls(after_training=True)
        if hasattr(gui, '_remove_training_controls'):
            gui._remove_training_controls()

    # ------------------------------------------------------------------
    # Control del entrenamiento
    # ------------------------------------------------------------------
    def _on_num_agents_change(self, value):
        self._build_personality_rows(int(value))

    def _build_personality_rows(self, num_agents):
        """Reconstruye los selectores de personalidad de cada agente."""
        from .ui_theme import (BG_DARKER, BTN_GREEN, BTN_GREEN_HOVER,
                               TEXT_WHITE)

        frame = getattr(self, "personalities_frame", None)
        if frame is None:
            return
        for child in frame.winfo_children():
            child.destroy()

        colors = list(COLOR_TO_NAME.keys())
        count = max(2, min(int(num_agents), len(colors)))
        for index, color in enumerate(colors[:count]):
            name = f"Agente_{COLOR_TO_NAME[color]}"
            var = self.personality_vars.get(name)
            if var is None:
                var = tk.StringVar(value="Balanceado")
                self.personality_vars[name] = var
            cell = ctk.CTkFrame(frame, fg_color=BG_DARKER, corner_radius=4)
            cell.grid(row=index // 2, column=index % 2,
                      sticky="ew", padx=2, pady=1)
            ctk.CTkLabel(
                cell, text=COLOR_TO_NAME[color],
                font=ctk.CTkFont(size=10, weight="bold"),
                text_color=TEXT_WHITE, width=58, anchor="w").pack(
                    side="left", padx=(6, 2))
            ctk.CTkOptionMenu(
                cell, values=list(PERSONALITY_NAMES), variable=var,
                fg_color=BTN_GREEN, button_color=BTN_GREEN_HOVER,
                font=ctk.CTkFont(size=10), width=110,
                dynamic_resizing=False).pack(
                    side="left", padx=(0, 4), fill="x", expand=True)

    def _total_episodes(self):
        return self.episode_offset + self.episode_count

    def _load_state(self):
        return load_training_state(self.model_dir)

    def _resume_episode(self, state):
        """Episodio desde el que continuar; el estado manda sobre el escaneo."""
        stored = int(state.get('episode') or 0)
        if stored > 0:
            return stored
        return latest_training_episode(self.model_dir)

    def _save_state(self):
        if not self.agents:
            return None
        return save_training_state({
            'episode': self._total_episodes(),
            'num_agents': len(self.agents),
            'wins': dict(self.training_stats.get('wins', {})),
            'agent_rewards': dict(
                self.training_stats.get('agent_rewards', {})),
            'personalities': {
                name: info.get('personality') or self.personality
                for name, info in self.agents.items()},
            'termination_mode': self.termination_mode,
            'save_every': self.save_every,
            'skills': dict(self.skills),
            'trade_every': self.trade_every,
            'exploration': self.exploration,
            'build_exploration': self.build_exploration,
            'skill_metrics': {
                name: dict(metrics)
                for name, metrics in
                self.training_stats.get('skill_metrics', {}).items()},
        }, model_dir=self.model_dir)

    def _restore_state(self, state):
        wins = state.get('wins') or {}
        rewards = state.get('agent_rewards') or {}
        for name in self.agents:
            self.training_stats['wins'][name] = int(wins.get(name, 0))
            self.training_stats['agent_rewards'][name] = float(
                rewards.get(name, 0.0))
            self.training_stats['skill_metrics'].setdefault(name, {})
        saved_skills = state.get('skill_metrics') or {}
        for name, metrics in saved_skills.items():
            if name not in self.training_stats['skill_metrics']:
                continue
            target = self.training_stats['skill_metrics'][name]
            for key, value in (metrics or {}).items():
                if key == 'cash':
                    target[key] = value
                else:
                    target[key] = target.get(key, 0) + value
        self.training_stats['episodes_completed'] = self._total_episodes()

    def _apply_saved_personalities(self, state):
        """Mantiene la personalidad previa si el selector sigue por defecto."""
        saved = state.get('personalities') or {}
        for name, value in saved.items():
            if name not in self.agents:
                continue
            if self.personalities.get(name, 'Balanceado') == 'Balanceado':
                self.personalities[name] = value

    def _create_agents(self, num_agents, load_latest=False):
        colors = list(COLOR_TO_NAME.keys())
        names = [COLOR_TO_NAME[c] for c in colors]
        self.agents = {}
        for i in range(min(num_agents, len(colors))):
            name = f"Agente_{names[i]}"
            agent = None
            path = None
            if load_latest:
                agent, path = load_latest_agent_for_color(
                    colors[i], self.model_dir)
            if agent is None:
                agent = MonopolyAgent(state_size=STATE_SIZE, action_size=10)
            personality = self.personalities.get(name, self.personality)
            if path is not None and name not in self.personalities:
                parsed = parse_model_filename(path)
                if parsed and parsed.get('personality'):
                    personality = parsed['personality']
                    self.personalities[name] = personality
            self.agents[name] = {
                'agent': agent,
                'color': colors[i],
                'is_rl': True,
                'personality': personality,
                'model_path': str(path) if path is not None else None,
            }

    def start_training(self):
        if self.training_running or (self.training_thread is not None
                                     and self.training_thread.is_alive()):
            return
        self.max_episodes = self.episodes_var.get()
        self.max_turns = self.max_turns_var.get() or None
        self.training_speed = self.speed_var.get()
        num_agents = self.num_agents_var.get()
        self.personalities = {
            name: var.get() for name, var in self.personality_vars.items()}
        self.termination_mode = TERMINATION_LABEL_TO_MODE.get(
            self.termination_var.get(), TERMINATION_TOTAL_MINUS_ONE)
        self.skills = normalize_skills({
            key: var.get() for key, var in self.skills_vars.items()})
        self.trade_every = max(1, int(self.trade_every_var.get() or 1))
        self.save_every = max(0, int(self.save_every_var.get() or 0))
        self.exploration = max(
            0.0, min(1.0, float(self.exploration_var.get() or 0) / 100.0))
        self.build_exploration = max(
            0.0, min(1.0,
                     float(self.build_exploration_var.get() or 0) / 100.0))
        colors = list(COLOR_TO_NAME.keys())
        requested_names = [
            f"Agente_{COLOR_TO_NAME[color]}"
            for color in colors[:int(num_agents)]]
        self.personality = next(
            (self.personalities[name] for name in requested_names
             if name in self.personalities), "Balanceado")

        state = self._load_state()
        if state:
            self._apply_saved_personalities(state)
        self._create_agents(num_agents, load_latest=True)
        loaded_any = any(
            info.get('model_path') for info in self.agents.values())
        if state and not loaded_any:
            state = {}
        self.episode_offset = 0
        if state:
            self.episode_offset = self._resume_episode(state)
        self._reset_stats()
        if state and self.episode_offset:
            self._restore_state(state)
        self._prepare_stats_text()

        self.start_btn.configure(state="disabled")
        self.pause_btn.configure(state="normal", text="PAUSAR")
        self.stop_btn.configure(state="normal")
        self.status_label.configure(text="Entrenando...", text_color="#FFD700")
        self.progress_bar.set(0)
        self.training_running = True
        self.training_paused = False
        self._stop_event.clear()
        self._start_ui_polling()

        gui = self.parent_gui
        if hasattr(gui, '_training_active'):
            gui._training_active = True
        if hasattr(gui, '_disable_game_controls'):
            gui._disable_game_controls()

        self.training_thread = threading.Thread(target=self._run, daemon=True)
        self.training_thread.start()

    def _reset_stats(self):
        self.episode_count = 0
        self.training_stats = {
            'episodes_completed': 0,
            'wins': {name: 0 for name in self.agents},
            'rewards': [],
            'losses': [],
            'agent_rewards': {name: 0.0 for name in self.agents},
            'net_worths': {name: [] for name in self.agents},
            'property_counts': {name: [] for name in self.agents},
            'house_counts': {name: [] for name in self.agents},
            'monopolies': {name: [] for name in self.agents},
            'strategies': {name: {} for name in self.agents},
            'action_counts': {name: {} for name in self.agents},
            'terminations': {},
            'skill_metrics': {name: {} for name in self.agents},
        }
        self.action_log = []
        self._turn_counter = 0

    def _prepare_stats_text(self):
        self.stats_text.configure(state="normal")
        self.stats_text.delete("1.0", tk.END)
        self.stats_text.insert(
            "1.0", f"Agentes: {', '.join(self.agents.keys())}\n")
        total = "infinito" if self.max_episodes == 0 else str(self.max_episodes)
        if self.episode_offset:
            self.stats_text.insert(
                "end", f"Reanudando desde el episodio {self.episode_offset}; "
                       f"esta sesion: {total} episodios...\n")
        else:
            self.stats_text.insert("end", f"Iniciando {total} episodios...\n")
        self.stats_text.configure(state="disabled")
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", tk.END)
        self.log_text.configure(state="disabled")

    def stop_training(self):
        self.training_running = False
        self._stop_event.set()
        if hasattr(self, 'start_btn'):
            self.start_btn.configure(state="normal")
        if hasattr(self, 'pause_btn'):
            self.pause_btn.configure(state="disabled")
        if hasattr(self, 'stop_btn'):
            self.stop_btn.configure(state="disabled")
        if hasattr(self, 'status_label'):
            self.status_label.configure(
                text="Detenido", text_color="#F44336")
        self._append_stats("\nEntrenamiento detenido por el usuario\n")

        thread = self.training_thread
        if thread is not None and thread.is_alive():
            thread.join(timeout=2.0)

        gui = self.parent_gui
        if hasattr(gui, '_restore_game_controls'):
            gui._restore_game_controls(after_training=True)
        if hasattr(gui, '_remove_training_controls'):
            gui._remove_training_controls()

    def toggle_pause(self):
        if self.training_paused:
            self.resume_training()
            self.pause_btn.configure(text="PAUSAR")
            self.status_label.configure(text="Entrenando...",
                                        text_color="#FFD700")
        else:
            self.pause_training()
            self.pause_btn.configure(text="REANUDAR")
            self.status_label.configure(text="PAUSADO", text_color="#FF9800")

    def pause_training(self):
        self.training_paused = True
        self._append_stats("\nEntrenamiento PAUSADO\n")

    def resume_training(self):
        self.training_paused = False
        self._append_stats("\nEntrenamiento REANUDADO\n")

    # ------------------------------------------------------------------
    # Bucle de entrenamiento
    # ------------------------------------------------------------------
    def _run(self):
        try:
            infinite = self.max_episodes == 0
            while ((infinite or self.episode_count < self.max_episodes)
                   and self.training_running
                   and not self._stop_event.is_set()):
                result = self._run_episode()
                if result is None:
                    break
                self.episode_count += 1
                self.training_stats['episodes_completed'] = (
                    self._total_episodes())
                if result['winner'] in self.training_stats['wins']:
                    self.training_stats['wins'][result['winner']] += 1
                self.training_stats['rewards'].extend(result['rewards'])
                self.training_stats['losses'].extend(result['losses'])
                self._accumulate_episode_metrics(result)
                self.action_log.extend(result['action_log'])
                self._update_display()

                if (self.save_every
                        and self.episode_count % self.save_every == 0):
                    total = self._total_episodes()
                    self._append_stats(
                        f"\nAutoguardado en el episodio {total}...\n")
                    self._save_models(episode=total)
                    self._save_state()

                if self.main_board_visualization:
                    self._reset_main_board_after_episode()
                    for _ in range(10):
                        if not self.training_running:
                            break
                        time.sleep(0.1)
                else:
                    time.sleep(self.training_speed / 1000.0)
        except Exception as exc:
            self._append_stats(f"Error: {exc}\n")
        finally:
            self._save_models()
            self._save_state()
            self._finish()

    def _accumulate_episode_metrics(self, result):
        """Guarda métricas por agente para medir aprendizaje y estrategia."""
        stats = self.training_stats
        reason = result.get('termination_reason', 'fin')
        terminations = stats.setdefault('terminations', {})
        terminations[reason] = terminations.get(reason, 0) + 1
        for name in self.agents:
            stats['agent_rewards'][name] = (
                stats['agent_rewards'].get(name, 0.0)
                + result.get('agent_rewards', {}).get(name, 0.0))
            for key in ('net_worths', 'property_counts', 'house_counts',
                        'monopolies'):
                value = result.get(key, {}).get(name)
                if value is not None:
                    stats[key].setdefault(name, []).append(value)

            strategy = result.get('strategies', {}).get(name)
            if strategy:
                strategies = stats['strategies'].setdefault(name, {})
                strategies[strategy] = strategies.get(strategy, 0) + 1

            counts = stats['action_counts'].setdefault(name, {})
            for action, count in result.get(
                    'action_counts', {}).get(name, {}).items():
                counts[action] = counts.get(action, 0) + count

            skills = stats['skill_metrics'].setdefault(name, {})
            for key, value in result.get(
                    'skill_metrics', {}).get(name, {}).items():
                if key == 'cash':
                    skills[key] = value
                else:
                    skills[key] = skills.get(key, 0) + value

    def _run_episode(self):
        if not self.agents:
            return None

        def turn_callback(game, dice1, dice2, last_action):
            if self.main_board_visualization:
                self._sync_turn_to_gui(game, dice1, dice2, last_action)
                time.sleep(max(1, self.training_speed) / 1000.0)

        result = run_training_episode(
            self.agents,
            personality=self.personality,
            max_turns=self.max_turns,
            stop_check=lambda: (not self.training_running
                                or self._stop_event.is_set()),
            pause_check=lambda: self.training_paused,
            turn_callback=turn_callback,
            termination_mode=self.termination_mode,
            skills=self.skills,
            trade_every=self.trade_every,
            exploration=self.exploration,
            build_exploration=self.build_exploration,
            seed=self._total_episodes(),
        )
        return result

    def _sync_turn_to_gui(self, episode_game, dice1, dice2, last_action=""):
        if not self.main_board_visualization:
            return
        self._turn_counter += 1
        if self._turn_counter % 4 != 0:
            return
        if self._ui_update_pending:
            return
        now = time.time()
        if now - self._last_ui_update < 0.4:
            return
        self._ui_update_pending = True

        def update(la=last_action):
            self._ui_update_pending = False
            self._last_ui_update = time.time()
            self._turn_counter = 0
            gui = self.parent_gui
            if not hasattr(gui, 'game') or not gui.game.players:
                return
            for i, p in enumerate(episode_game.players):
                if i < len(gui.game.players):
                    gp = gui.game.players[i]
                    gp.position = p.position
                    gp.money = p.money
                    gp.in_jail = p.in_jail
                    gp.bankrupt = p.bankrupt
            for pos, eprop in episode_game.properties.items():
                if pos not in gui.game.properties:
                    continue
                gprop = gui.game.properties[pos]
                if eprop.owner is not None:
                    owner_idx = episode_game.players.index(eprop.owner)
                    if owner_idx < len(gui.game.players):
                        gprop.owner = gui.game.players[owner_idx]
                    gprop.houses = eprop.houses
                else:
                    gprop.owner = None
                    gprop.houses = 0
            total = dice1 + dice2
            is_doubles = dice1 == dice2
            gui.dice_label.configure(
                text=f"Dados: {dice1} + {dice2} = {total}"
                     + (" (DOBLES!)" if is_doubles else ""))
            gui.renderer.draw_players(
                gui.game.players,
                get_color_fn=lambda p: p.color,
                get_jail_fn=lambda p: p.in_jail)
            gui._draw_owner_indicators()
            gui.update_players_display()
            if la:
                gui.append_training_log(la)

        self._post_ui(update)

    def _reset_main_board_after_episode(self):
        def ui():
            gui = self.parent_gui
            if not hasattr(gui, 'game'):
                return
            for p in gui.game.players:
                p.position = 0
                p.money = 1500
                p.in_jail = False
                p.jail_turns = 0
                p.bankrupt = False
                p.properties = []
                p.get_out_of_jail_cards = 0
            for pos in list(gui.game.properties.keys()):
                gui.game.properties[pos].owner = None
                gui.game.properties[pos].houses = 0
                gui.game.properties[pos].mortgaged = False
            gui.game.current_player_index = 0
            gui.renderer.draw_board()
            gui.renderer.draw_players(
                gui.game.players,
                get_color_fn=lambda p: p.color,
                get_jail_fn=lambda p: p.in_jail)
            gui.update_players_display()
            gui.update_turn_display()

        self._post_ui(ui)

    # ------------------------------------------------------------------
    # Estadísticas y cierre
    # ------------------------------------------------------------------
    def _format_stats_text(self, final=False):
        """Construye el panel de métricas de aprendizaje y estrategias."""
        stats = self.training_stats
        completed = stats.get('episodes_completed', 0)
        total = "∞" if self.max_episodes == 0 else str(self.max_episodes)
        if final:
            title = "ENTRENAMIENTO COMPLETADO"
        elif self.episode_offset:
            title = (f"EPISODIO {completed} "
                     f"(esta sesion: {self.episode_count}/{total})")
        else:
            title = f"EPISODIO {completed}/{total}"
        lines = [title]
        if self.agents:
            lines.append("Personalidades: " + ", ".join(
                f"{name.replace('Agente_', '')}="
                f"{info.get('personality', self.personality)}"
                for name, info in self.agents.items()))
        lines.extend(["", "VICTORIAS"])
        sorted_wins = sorted(stats.get('wins', {}).items(),
                             key=lambda item: -item[1])
        for name, wins in sorted_wins:
            pct = wins / max(completed, 1) * 100
            bar = "█" * int(pct / 5) + "░" * (20 - int(pct / 5))
            lines.append(f"  {name}: {wins} ({pct:.1f}%) {bar}")
        if not sorted_wins:
            lines.append("  (sin datos todavía)")

        lines.extend(["", "APRENDIZAJE POR AGENTE"])
        for name in self.agents:
            wins = stats.get('wins', {}).get(name, 0)
            win_rate = wins / max(completed, 1) * 100
            total_reward = stats.get('agent_rewards', {}).get(name, 0.0)
            avg_reward = total_reward / max(completed, 1)
            worths = stats.get('net_worths', {}).get(name, [])
            latest_worth = worths[-1] if worths else 0
            trend = ""
            if len(worths) >= 2:
                half = max(1, len(worths) // 2)
                early = sum(worths[:half]) / len(worths[:half])
                late = sum(worths[half:]) / len(worths[half:])
                trend = f" · tendencia {late - early:+.0f}"
            lines.append(
                f"  {name}: win {win_rate:.1f}% · "
                f"recompensa/ep {avg_reward:+.1f} · "
                f"patrimonio {latest_worth}{trend}")

            strategies = stats.get('strategies', {}).get(name, {})
            if strategies:
                top = sorted(strategies.items(), key=lambda item: -item[1])[:2]
                lines.append("    Estrategia: " + ", ".join(
                    f"{strategy} ({count})" for strategy, count in top))
            actions = stats.get('action_counts', {}).get(name, {})
            if actions:
                top_actions = sorted(actions.items(),
                                     key=lambda item: -item[1])[:4]
                lines.append("    Acciones: " + ", ".join(
                    f"{action} {count}" for action, count in top_actions))
            skills = stats.get('skill_metrics', {}).get(name, {})
            if skills.get('auctions_entered') \
                    or skills.get('trades_proposed'):
                lines.append(
                    "    Negociacion: subastas "
                    f"{skills.get('auctions_won', 0)}/"
                    f"{skills.get('auctions_entered', 0)}, "
                    f"tratos {skills.get('trades_accepted', 0)}/"
                    f"{skills.get('trades_proposed', 0)} "
                    f"(recibidos {skills.get('trades_received', 0)}), "
                    "colores por trato "
                    f"{skills.get('monopolies_via_trade', 0)}, "
                    f"fondos ${skills.get('funds_raised', 0)}")

        lines.append("")
        terminations = stats.get('terminations', {})
        if terminations:
            labels = {
                'victoria': 'victoria',
                'bancarrota_primer_jugador': 'bancarrota del primer jugador',
                'limite_turnos': 'límite de turnos',
                'detenido': 'detenido',
                'fin': 'fin',
            }
            lines.append("Cierres de episodio: " + ", ".join(
                f"{labels.get(reason, reason)} {count}"
                for reason, count in sorted(terminations.items())))
        if stats.get('losses'):
            avg_loss = sum(stats['losses']) / len(stats['losses'])
            lines.append(f"Pérdida promedio: {avg_loss:.6f}")
        if stats.get('rewards'):
            avg_turn = sum(stats['rewards']) / len(stats['rewards'])
            lines.append(f"Recompensa media por turno: {avg_turn:.2f}")
        if getattr(self, 'max_turns', None):
            lines.append(f"Límite de turnos por episodio: {self.max_turns}")
        else:
            lines.append("Turnos por episodio: sin límite")
        lines.append("Fin del episodio: " + TERMINATION_LABELS.get(
            self.termination_mode, self.termination_mode))
        return "\n".join(lines) + "\n"

    def _update_display(self):
        def ui():
            completed = self.training_stats['episodes_completed']
            text = self._format_stats_text(final=False)

            if hasattr(self, 'stats_text'):
                self.stats_text.configure(state="normal")
                self.stats_text.delete("1.0", tk.END)
                self.stats_text.insert("1.0", text)
                self.stats_text.configure(state="disabled")

            if hasattr(self, 'log_text') and self.action_log:
                self.log_text.configure(state="normal")
                self.log_text.delete("1.0", tk.END)
                for entry in self.action_log[-50:]:
                    self.log_text.insert("end", f"{entry}\n")
                self.log_text.configure(state="disabled")

            if hasattr(self, 'progress_bar') and self.max_episodes > 0:
                self.progress_bar.set(
                    min(1.0, completed / self.max_episodes))

            if hasattr(self, 'status_label'):
                self.status_label.configure(
                    text=f"Episodio {completed} completado",
                    text_color="#4CAF50")

        self._post_ui(ui)

    def _append_stats(self, text):
        def ui():
            if hasattr(self, 'stats_text'):
                self.stats_text.configure(state="normal")
                self.stats_text.insert("end", text)
                self.stats_text.configure(state="disabled")

        self._post_ui(ui)

    def _finish(self):
        def ui():
            self.training_running = False
            self._ui_polling = False
            if hasattr(self, 'start_btn'):
                self.start_btn.configure(state="normal")
            if hasattr(self, 'stop_btn'):
                self.stop_btn.configure(state="disabled")
            if hasattr(self, 'pause_btn'):
                self.pause_btn.configure(state="disabled")
            if hasattr(self, 'progress_bar'):
                self.progress_bar.set(1.0)
            if hasattr(self, 'status_label'):
                self.status_label.configure(
                    text="Entrenamiento completado", text_color="#FFD700")

            text = "\n" + self._format_stats_text(final=True)

            if hasattr(self, 'stats_text'):
                self.stats_text.configure(state="normal")
                self.stats_text.insert("end", text)
                self.stats_text.configure(state="disabled")
            if hasattr(self, 'log_text') and self.action_log:
                self.log_text.configure(state="normal")
                self.log_text.insert("end", "\n--- FIN DEL ENTRENAMIENTO ---\n")
                self.log_text.insert(
                    "end", f"Total de acciones registradas: {len(self.action_log)}\n")
                self.log_text.configure(state="disabled")

            gui = self.parent_gui
            if hasattr(gui, '_restore_game_controls'):
                gui._restore_game_controls(after_training=True)
            if hasattr(gui, '_remove_training_controls'):
                gui._remove_training_controls()
            if hasattr(gui, '_training_active'):
                gui._training_active = False
            self._ui_polling = False

        self._post_ui(ui)

    def _save_models(self, episode=None):
        save_dir = ensure_model_dir(self.model_dir)
        total = self._total_episodes()
        ep_label = str(episode) if episode is not None else "final"
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        rewards = self.training_stats.get('rewards', [])
        avg_reward = sum(rewards) / max(len(rewards), 1)
        for name, info in self.agents.items():
            if not info.get('is_rl'):
                continue
            try:
                personality = info.get('personality') or self.personality
                fname = os.path.join(
                    save_dir,
                    model_filename(name, ep_label, personality, timestamp),
                )
                win_rate = (self.training_stats['wins'].get(name, 0)
                            / max(total, 1))
                info['agent'].save_model(
                    fname,
                    episodes=total,
                    personality=personality,
                    win_rate=win_rate,
                    avg_reward=avg_reward,
                )
                register_model(
                    fname,
                    {
                        'agent': name,
                        'color': info.get('color'),
                        'episodes': total,
                        'personality': personality,
                        'win_rate': win_rate,
                        'avg_reward': avg_reward,
                    },
                    model_dir=save_dir,
                )
                self._append_stats(
                    f"Modelo guardado: {os.path.basename(fname)}\n")
            except Exception as exc:
                self._append_stats(f"Error guardando {name}: {exc}\n")

    def load_saved_agents(self, model_dir=None):
        """Carga el mejor modelo compatible de cada color."""
        model_dir = model_dir or self.model_dir
        colors = list(COLOR_TO_NAME.keys())
        loaded = {}
        for color in colors:
            agent, path = load_agent_for_color(color, model_dir)
            if agent is not None:
                loaded[f"Agente_{COLOR_TO_NAME[color]}"] = {
                    'agent': agent,
                    'color': color,
                    'is_rl': True,
                    'model_path': str(path),
                }
        if not loaded:
            return False
        self.agents = loaded
        return True

    def start_training_on_main_board(self, episodes=1, num_agents=4,
                                     personality="Balanceado",
                                     load_existing=False, max_turns=2000,
                                     personalities=None,
                                     termination_mode=TERMINATION_TOTAL_MINUS_ONE,
                                     skills=None, trade_every=15,
                                     save_every=100, exploration=0.0,
                                     build_exploration=0.0):
        if self.training_running or (self.training_thread is not None
                                     and self.training_thread.is_alive()):
            return False
        self.personality = personality
        self.personalities = dict(personalities or {})
        self.termination_mode = termination_mode
        self.skills = normalize_skills(skills)
        self.trade_every = max(1, int(trade_every or 1))
        self.save_every = max(0, int(save_every or 0))
        self.exploration = max(0.0, min(1.0, float(exploration or 0.0)))
        self.build_exploration = max(
            0.0, min(1.0, float(build_exploration or 0.0)))
        self.max_episodes = episodes
        self.max_turns = max_turns or None
        self.training_paused = False
        self._stop_event.clear()

        colors = list(COLOR_TO_NAME.keys())
        requested = min(int(num_agents), len(colors))
        resume = not load_existing
        state = self._load_state() if resume else {}
        if state:
            self._apply_saved_personalities(state)

        self.agents = {}
        for color in colors[:requested]:
            agent = None
            path = None
            if load_existing:
                agent, path = load_agent_for_color(color, self.model_dir)
            elif resume:
                agent, path = load_latest_agent_for_color(
                    color, self.model_dir)
            if agent is None:
                agent = MonopolyAgent(state_size=STATE_SIZE, action_size=10)
            name = f"Agente_{COLOR_TO_NAME[color]}"
            self.agents[name] = {
                'agent': agent,
                'color': color,
                'is_rl': True,
                'model_path': str(path) if path is not None else None,
            }

        loaded_any = any(
            info.get('model_path') for info in self.agents.values())
        if resume and state and not loaded_any:
            state = {}
        self.episode_offset = 0
        if resume:
            self.episode_offset = self._resume_episode(state)

        for name, info in self.agents.items():
            info['personality'] = self.personalities.get(
                name, info.get('personality') or personality)

        self._reset_stats()
        if state and self.episode_offset:
            self._restore_state(state)
        gui = self.parent_gui
        gui.game.reset()
        gui.game.game_started = True
        gui.game.current_player_index = 0
        gui._game_generation = getattr(gui, '_game_generation', 0) + 1
        gui._game_over_shown = False
        gui._agent_turn_scheduled = False
        gui._agent_turn_active = False
        gui.last_dice_roll = (0, 0)
        for name, info in self.agents.items():
            player = Player(name=name, color=info['color'],
                            is_human=False, is_rl_agent=info['is_rl'])
            gui.game.players.append(player)

        def draw_initial():
            gui.dice_label.configure(text="Dados: - -")
            gui.draw_board()
            gui.draw_players_on_board()
            gui.update_players_display()
            gui.update_turn_display()

        gui.root.after(0, draw_initial)
        self.training_running = True
        self._start_ui_polling()
        if hasattr(gui, 'training_visualization_enabled'):
            gui.training_visualization_enabled = True
        if hasattr(gui, '_training_active'):
            gui._training_active = True
        if hasattr(gui, '_disable_game_controls'):
            gui._disable_game_controls()

        self.training_thread = threading.Thread(target=self._run, daemon=True)
        self.training_thread.start()
        return True
