"""
Módulo para gestionar los controles de la interfaz de usuario
"""

import tkinter as tk
import customtkinter as ctk


class UIControls:
    """Clase responsable de crear y gestionar los controles de la UI"""
    
    def __init__(self, parent, gui_instance):
        self.parent = parent
        self.gui = gui_instance
        self.controls = {}
    
    def setup_main_ui(self):
        """Configura la interfaz principal"""
        # Frame principal
        main_frame = ctk.CTkFrame(self.parent)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Dividir en dos partes: tablero (izquierda) y controles (derecha)
        board_frame = ctk.CTkFrame(main_frame)
        board_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        
        controls_frame = ctk.CTkFrame(main_frame, width=300)
        controls_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=(5, 0))
        controls_frame.pack_propagate(False)
        
        # Configurar tablero
        self._setup_board(board_frame)
        
        # Configurar controles
        self._setup_controls(controls_frame)
        
        # Configurar panel de jugadores
        self._setup_players_panel(controls_frame)
        
        return main_frame
    
    def _setup_board(self, parent):
        """Configura el canvas del tablero"""
        # Canvas para el tablero
        self.controls['board_canvas'] = tk.Canvas(
            parent, bg="#F5F5DC", highlightthickness=0)
        self.controls['board_canvas'].pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    def _setup_controls(self, parent):
        """Configura los controles del juego"""
        # Frame de controles
        control_frame = ctk.CTkFrame(parent)
        control_frame.pack(fill=tk.X, padx=10, pady=10)
        
        # Etiqueta de dados
        self.controls['dice_label'] = ctk.CTkLabel(
            control_frame,
            text="Dados: - -",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="white"
        )
        self.controls['dice_label'].pack(pady=10)
        
        # Botón para lanzar dados
        self.controls['roll_button'] = ctk.CTkButton(
            control_frame,
            text="🎲 Lanzar Dados",
            command=self.gui.roll_dice,
            fg_color="#4CAF50",
            hover_color="#45a049",
            font=ctk.CTkFont(size=12, weight="bold"),
            state="disabled"
        )
        self.controls['roll_button'].pack(pady=5, padx=10, fill=tk.X)
        
        # Botón para terminar turno
        self.controls['end_turn_button'] = ctk.CTkButton(
            control_frame,
            text="⏹ Terminar Turno",
            command=self.gui.end_turn,
            fg_color="#2196F3",
            hover_color="#1976D2",
            font=ctk.CTkFont(size=12, weight="bold"),
            state="disabled"
        )
        self.controls['end_turn_button'].pack(pady=5, padx=10, fill=tk.X)
        
        # Botón para configurar jugadores
        self.controls['setup_button'] = ctk.CTkButton(
            control_frame,
            text="👥 Configurar Jugadores",
            command=self.gui.setup_players,
            fg_color="#FF5722",
            hover_color="#E64A19",
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.controls['setup_button'].pack(pady=5, padx=10, fill=tk.X)
        
        # Botón para construir
        self.controls['build_button'] = ctk.CTkButton(
            control_frame,
            text="🏗 Construir Casas",
            command=self.gui.build_dialog,
            fg_color="#9C27B0",
            hover_color="#7B1FA2",
            font=ctk.CTkFont(size=12, weight="bold"),
            state="disabled"
        )
        self.controls['build_button'].pack(pady=5, padx=10, fill=tk.X)
        
        # Botón para hipotecar
        self.controls['mortgage_button'] = ctk.CTkButton(
            control_frame,
            text="🏦 Gestionar Hipotecas",
            command=self.gui.mortgage_dialog,
            fg_color="#607D8B",
            hover_color="#455A64",
            font=ctk.CTkFont(size=12, weight="bold"),
            state="disabled"
        )
        self.controls['mortgage_button'].pack(pady=5, padx=10, fill=tk.X)
        
        # Botón para intercambiar propiedades
        self.controls['trade_button'] = ctk.CTkButton(
            control_frame,
            text="🔄 Intercambiar Propiedades",
            command=self.gui.trade_dialog,
            fg_color="#FF9800",
            hover_color="#e68900",
            font=ctk.CTkFont(size=12, weight="bold"),
            state="disabled"
        )
        self.controls['trade_button'].pack(pady=5, padx=10, fill=tk.X)
        
        # Botón de Opciones/Ajustes
        self.controls['options_button'] = ctk.CTkButton(
            control_frame,
            text="⚙️ Opciones",
            command=self.gui.show_options,
            fg_color="#9E9E9E",
            hover_color="#757575",
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.controls['options_button'].pack(pady=5, padx=10, fill=tk.X)
    
    def _setup_players_panel(self, parent):
        """Configura el panel de información de jugadores"""
        self.controls['players_frame'] = tk.LabelFrame(
            parent, text="Jugadores", bg="#2E8B57", fg="white")
        self.controls['players_frame'].pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        
        # Scrollable frame para jugadores
        canvas = tk.Canvas(self.controls['players_frame'], bg="#2E8B57")
        scrollbar = ttk.Scrollbar(
            self.controls['players_frame'], orient="vertical", command=canvas.yview)
        self.controls['scrollable_frame'] = tk.Frame(canvas, bg="#2E8B57")
        
        self.controls['scrollable_frame'].bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=self.controls['scrollable_frame'], anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
    
    def update_control_state(self, control_name, state):
        """Actualiza el estado de un control"""
        if control_name in self.controls:
            self.controls[control_name].configure(state=state)
    
    def update_dice_label(self, text):
        """Actualiza el texto del dado"""
        if 'dice_label' in self.controls:
            self.controls['dice_label'].configure(text=text)
