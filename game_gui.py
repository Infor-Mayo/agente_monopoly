#!/usr/bin/env python3
"""
Interfaz gráfica para el juego Monopoly
"""

import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk
import random
from monopoly_game import MonopolyGame, Player, Property, PropertyType
from game_data import BOARD_PROPERTIES, PROPERTY_COLORS

# Intentar importar modelos de agentes RL
try:
    from models import MonopolyAgent
    RL_AGENT_AVAILABLE = True
except ImportError:
    RL_AGENT_AVAILABLE = False
    print("Advertencia: No se pudieron cargar los modelos de agentes RL")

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
        self.board_size = 850  # Tablero más grande: 850x850
        self.last_dice_roll = (0, 0)
        self.animate_dice = True  # Opción para activar/desactivar animación de dados
        self.animation_speed = 200  # Velocidad de movimiento (ms por casilla)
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
            bg="#F0F8FF"
        )
        self.board_canvas.pack(padx=5, pady=5)

        # Frame de controles (derecha)
        control_frame = tk.Frame(main_frame, bg="#2E8B57")
        control_frame.pack(side=tk.RIGHT, fill=tk.Y)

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
        """Dibuja el tablero del Monopoly"""
        self.board_canvas.delete("all")

        # ✅ PRINCIPIO: Definir dimensiones exactas del tablero
        # Tablero total: 750x750 con margen de 10px
        CANVAS_SIZE = self.board_size
        MARGIN = 10
        BOARD_SIZE = CANVAS_SIZE - (2 * MARGIN)  # 730px disponibles

        # ✅ PRINCIPIO: Dividir el tablero en proporciones exactas
        # Esquinas: 15% del tablero cada una
        # Lados: 85% dividido entre 9 casillas
        CORNER_PERCENT = 0.15
        CORNER_SIZE = int(BOARD_SIZE * CORNER_PERCENT)  # 109px

        # Espacio restante para las 9 casillas de cada lado
        SIDE_SPACE = BOARD_SIZE - (2 * CORNER_SIZE)  # 512px
        PROPERTY_WIDTH = SIDE_SPACE / 9  # 56.89px exacto por casilla

        # Guardar para uso en otros métodos
        self.board_params = {
            'canvas_size': CANVAS_SIZE,
            'margin': MARGIN,
            'board_size': BOARD_SIZE,
            'corner_size': CORNER_SIZE,
            'property_width': PROPERTY_WIDTH
        }

        # Dibujar borde del tablero
        self.board_canvas.create_rectangle(
            MARGIN, MARGIN,
            MARGIN + BOARD_SIZE, MARGIN + BOARD_SIZE,
            outline="black", width=3, fill="#F5F5DC"
        )

        # Dibujar casillas con fórmulas matemáticas
        self.draw_board_squares_precise()

        # Dibujar centro del tablero
        center_x = MARGIN + BOARD_SIZE // 2
        center_y = MARGIN + BOARD_SIZE // 2
        center_size = 200

        self.board_canvas.create_rectangle(
            center_x - center_size//2, center_y - center_size//2,
            center_x + center_size//2, center_y + center_size//2,
            fill="#FFD700", outline="black", width=2
        )

        self.board_canvas.create_text(
            center_x, center_y - 20,
            text="MONOPOLY",
            font=("Arial", 24, "bold"),
            fill="red"
        )

        self.board_canvas.create_text(
            center_x, center_y + 20,
            text="¡El juego de la fortuna!",
            font=("Arial", 12),
            fill="black"
        )

    def draw_board_squares_precise(self):
        """Dibuja las casillas del tablero usando fórmulas matemáticas exactas - SIN SOLAPAMIENTO"""

        params = self.board_params
        M = params['margin']
        B = params['board_size']
        C = params['corner_size']
        P = params['property_width']

        # ✅ PRINCIPIO: Cada casilla tiene coordenadas calculadas con fórmula
        for position in range(40):
            # Calcular coordenadas exactas según la posición
            if position == 0:  # SALIDA - Esquina inferior derecha
                x, y, w, h = M + B - C, M + B - C, C, C

            elif 1 <= position <= 9:  # LADO INFERIOR (derecha a izquierda)
                # FÓRMULA: x = margen + esquina_izq + (9-pos)*ancho_propiedad
                x = M + C + (9 - position) * P
                y = M + B - C
                w, h = P, C

            elif position == 10:  # CÁRCEL - Esquina inferior izquierda
                x, y, w, h = M, M + B - C, C, C

            elif 11 <= position <= 19:  # LADO IZQUIERDO (abajo a arriba)
                # FÓRMULA: y = margen + esquina_sup + (9-(pos-10))*ancho_propiedad
                x = M
                y = M + C + (9 - (position - 10)) * P
                w, h = C, P

            elif position == 20:  # PARKING - Esquina superior izquierda
                x, y, w, h = M, M, C, C

            elif 21 <= position <= 29:  # LADO SUPERIOR (izquierda a derecha)
                # FÓRMULA CORREGIDA: Mover una posición a la izquierda (restar 1)
                # Cambiado de (position - 20) a (position - 21)
                x = M + C + (position - 21) * P
                y = M
                w, h = P, C

            elif position == 30:  # IR A CÁRCEL - Esquina superior derecha
                x, y, w, h = M + B - C, M, C, C

            elif 31 <= position <= 39:  # LADO DERECHO (arriba a abajo)
                # FÓRMULA CORREGIDA: Mover una posición hacia arriba (restar 1)
                x = M + B - C
                # Cambiado de (position - 30) a (position - 31)
                y = M + C + (position - 31) * P
                w, h = C, P

            else:
                continue

            # Dibujar la casilla con las coordenadas exactas
            self.draw_single_square(position, x, y, w, h)

    def draw_single_square(self, position, x, y, w, h):
        """Dibuja una casilla individual con su contenido"""

        # Obtener datos de la casilla
        if position not in BOARD_PROPERTIES:
            return

        square_data = BOARD_PROPERTIES[position]
        name = square_data["name"]
        square_type = square_data["type"]

        # Determinar color según el tipo
        if square_type == "street":
            color = PROPERTY_COLORS.get(
                square_data.get("color", "white"), "#FFFFFF")
        elif square_type == "railroad":
            color = "#D3D3D3"  # Gris claro para ferrocarriles
        elif square_type == "utility":
            color = "#E0F2F1"  # Azul muy claro para servicios públicos
        elif square_type == "chance":
            color = "#FF6347"
        elif square_type == "community_chest":
            color = "#87CEEB"
        elif square_type == "tax":
            color = "#FFD700"
        else:
            color = "#90EE90"

        # Crear rectángulo base (fondo blanco)
        self.board_canvas.create_rectangle(
            x, y, x + w, y + h,
            fill="white", outline="black", width=2,
            tags=f"square_{position}"
        )

        # Agregar barra de color para propiedades
        if square_type == "street":
            color_bar = 15  # Aumentado de 12 a 15 para mejor visibilidad

            if 1 <= position <= 9:  # Lado inferior - barra superior
                self.board_canvas.create_rectangle(
                    x, y, x + w, y + color_bar,
                    fill=color, outline="black", width=1,
                    tags=f"colorbar_{position}"
                )
            elif 11 <= position <= 19:  # Lado izquierdo - barra derecha
                self.board_canvas.create_rectangle(
                    x + w - color_bar, y, x + w, y + h,
                    fill=color, outline="black", width=1,
                    tags=f"colorbar_{position}"
                )
            elif 21 <= position <= 29:  # Lado superior - barra inferior
                self.board_canvas.create_rectangle(
                    x, y + h - color_bar, x + w, y + h,
                    fill=color, outline="black", width=1,
                    tags=f"colorbar_{position}"
                )
            elif 31 <= position <= 39:  # Lado derecho - barra izquierda
                self.board_canvas.create_rectangle(
                    x, y, x + color_bar, y + h,
                    fill=color, outline="black", width=1,
                    tags=f"colorbar_{position}"
                )

        elif square_type == "railroad":
            # Ferrocarriles con fondo gris y icono de tren
            color_bar = 20
            if 1 <= position <= 9:
                self.board_canvas.create_rectangle(
                    x, y, x + w, y + color_bar,
                    fill="#2C3E50", outline="black", width=1,
                    tags=f"colorbar_{position}"
                )
            elif 11 <= position <= 19:
                self.board_canvas.create_rectangle(
                    x + w - color_bar, y, x + w, y + h,
                    fill="#2C3E50", outline="black", width=1,
                    tags=f"colorbar_{position}"
                )
            elif 21 <= position <= 29:
                self.board_canvas.create_rectangle(
                    x, y + h - color_bar, x + w, y + h,
                    fill="#2C3E50", outline="black", width=1,
                    tags=f"colorbar_{position}"
                )
            elif 31 <= position <= 39:
                self.board_canvas.create_rectangle(
                    x, y, x + color_bar, y + h,
                    fill="#2C3E50", outline="black", width=1,
                    tags=f"colorbar_{position}"
                )
        
        elif square_type == "utility":
            # Servicios públicos con icono
            color_bar = 20
            if 1 <= position <= 9:
                self.board_canvas.create_rectangle(
                    x, y, x + w, y + color_bar,
                    fill="#00838F", outline="black", width=1,
                    tags=f"colorbar_{position}"
                )
            elif 11 <= position <= 19:
                self.board_canvas.create_rectangle(
                    x + w - color_bar, y, x + w, y + h,
                    fill="#00838F", outline="black", width=1,
                    tags=f"colorbar_{position}"
                )
            elif 21 <= position <= 29:
                self.board_canvas.create_rectangle(
                    x, y + h - color_bar, x + w, y + h,
                    fill="#00838F", outline="black", width=1,
                    tags=f"colorbar_{position}"
                )
            elif 31 <= position <= 39:
                self.board_canvas.create_rectangle(
                    x, y, x + color_bar, y + h,
                    fill="#00838F", outline="black", width=1,
                    tags=f"colorbar_{position}"
                )

        elif square_type in ["chance", "community_chest", "tax"]:
            # Llenar toda la casilla con color
            self.board_canvas.create_rectangle(
                x, y, x + w, y + h,
                fill=color, outline="black", width=2,
                tags=f"square_{position}"
            )

        elif position in [0, 10, 20, 30]:
            # Esquinas con borde grueso
            self.board_canvas.create_rectangle(
                x, y, x + w, y + h,
                fill=color, outline="black", width=3,
                tags=f"square_{position}"
            )

        # Dibujar texto
        display_text = self.format_property_name(name, w, h)
        text_x = x + w / 2
        text_y = y + h / 2

        # Ajustar posición del texto si hay barra de color
        if square_type == "street":
            color_bar = 15
            if 1 <= position <= 9:
                text_y = y + color_bar + (h - color_bar) / 2
            elif 11 <= position <= 19:
                text_x = x + (w - color_bar) / 2
            elif 21 <= position <= 29:
                text_y = y + (h - color_bar) / 2
            elif 31 <= position <= 39:
                text_x = x + color_bar + (w - color_bar) / 2
        elif square_type in ["railroad", "utility"]:
            color_bar = 20
            if 1 <= position <= 9:
                text_y = y + color_bar + (h - color_bar) / 2
            elif 11 <= position <= 19:
                text_x = x + (w - color_bar) / 2
            elif 21 <= position <= 29:
                text_y = y + (h - color_bar) / 2
            elif 31 <= position <= 39:
                text_x = x + color_bar + (w - color_bar) / 2

        # Tamaño de fuente (mejorado para mejor legibilidad)
        font_size = min(9, max(6, int(min(w, h) / 12)))

        # Rotar texto según posición
        if 1 <= position <= 9:
            angle = 180
            text_width = w - 4
        elif 11 <= position <= 19:
            angle = 270
            text_width = h - 4
        elif 21 <= position <= 29:
            angle = 0
            text_width = w - 4
        elif 31 <= position <= 39:
            angle = 90
            text_width = h - 4
        else:
            angle = 0
            text_width = min(w, h) - 4

        self.board_canvas.create_text(
            text_x, text_y, text=display_text,
            font=("Arial", font_size, "bold"),
            width=text_width, justify=tk.CENTER, angle=angle,
            tags=f"text_{position}"
        )

        # Agregar precio si es propiedad comprable
        if square_type in ["street", "railroad", "utility"] and "price" in square_data:
            price_text = f"${square_data['price']}"

            if 1 <= position <= 9:
                price_x, price_y = x + w / 2, y + h - 10
                price_angle = 180
            elif 11 <= position <= 19:
                price_x, price_y = x + w - 10, y + h / 2
                price_angle = 270
            elif 21 <= position <= 29:
                price_x, price_y = x + w / 2, y + 10
                price_angle = 0
            elif 31 <= position <= 39:
                price_x, price_y = x + 10, y + h / 2
                price_angle = 90
            else:
                return

            self.board_canvas.create_text(
                price_x, price_y, text=price_text,
                font=("Arial", 6), fill="black", angle=price_angle,
                tags=f"price_{position}"
            )

        # Agregar indicador de propietario si la propiedad tiene dueño
        if square_type in ["street", "railroad", "utility"]:
            property_obj = self.game.get_property_at_position(position)
            if property_obj and property_obj.owner:
                # Dibujar círculo pequeño con el color del propietario
                owner_color = property_obj.owner.color
                circle_size = 8

                if 1 <= position <= 9:
                    cx, cy = x + w / 2, y + h - 20
                elif 11 <= position <= 19:
                    cx, cy = x + w - 20, y + h / 2
                elif 21 <= position <= 29:
                    cx, cy = x + w / 2, y + 20
                elif 31 <= position <= 39:
                    cx, cy = x + 20, y + h / 2
                else:
                    cx, cy = x + w / 2, y + h / 2

                self.board_canvas.create_oval(
                    cx - circle_size, cy - circle_size,
                    cx + circle_size, cy + circle_size,
                    fill=owner_color, outline="white", width=2,
                    tags=f"owner_{position}"
                )

    def format_property_name(self, name, width, height):
        """Formatea el nombre de la propiedad para que quepa en la casilla"""

        # Nombres especiales cortos
        special_names = {
            "SALIDA": "SALIDA\n$200",
            "CÁRCEL / DE VISITA": "CÁRCEL\nVISITA",
            "PARKING GRATUITO": "PARKING\nGRATUITO",
            "IR A LA CÁRCEL": "IR A LA\nCÁRCEL",
            "Impuesto sobre la Renta": "IMPUESTO\nRENTA\n$200",
            "Impuesto de Lujo": "IMPUESTO\nLUJO\n$100",
            "Compañía Eléctrica": "COMPAÑÍA\nELÉCTRICA",
            "Compañía de Agua": "COMPAÑÍA\nDE AGUA",
            "Caja de Comunidad": "CAJA DE\nCOMUNIDAD",
            "Suerte": "SUERTE"
        }

        if name in special_names:
            return special_names[name]

        # Abreviaciones específicas para propiedades
        property_abbreviations = {
            "Avenida Mediterráneo": "AVENIDA\nMEDITERRÁNEO",
            "Avenida Báltico": "AVENIDA\nBÁLTICO",
            "Avenida Oriental": "AVENIDA\nORIENTAL",
            "Avenida Vermont": "AVENIDA\nVERMONT",
            "Avenida Connecticut": "AVENIDA\nCONNECTICUT",
            "Avenida San Carlos": "AVENIDA\nSAN CARLOS",
            "Avenida Estados": "AVENIDA\nESTADOS",
            "Avenida Virginia": "AVENIDA\nVIRGINIA",
            "Avenida Santiago": "AVENIDA\nSANTIAGO",
            "Avenida Tennessee": "AVENIDA\nTENNESSEE",
            "Avenida Nueva York": "AVENIDA\nNUEVA YORK",
            "Avenida Kentucky": "AVENIDA\nKENTUCKY",
            "Avenida Indiana": "AVENIDA\nINDIANA",
            "Avenida Illinois": "AVENIDA\nILLINOIS",
            "Avenida Atlántico": "AVENIDA\nATLÁNTICO",
            "Avenida Ventnor": "AVENIDA\nVENTNOR",
            "Avenida Marvin Gardens": "MARVIN\nGARDENS",
            "Avenida Pacífico": "AVENIDA\nPACÍFICO",
            "Avenida Carolina del Norte": "CAROLINA\nDEL NORTE",
            "Avenida Pennsylvania": "AVENIDA\nPENNSYLVANIA",
            "Ferrocarril Reading": "FERROCARRIL\nREADING",
            "Ferrocarril Pennsylvania": "FERROCARRIL\nPENNSYLVANIA",
            "Ferrocarril B&O": "FERROCARRIL\nB&O",
            "Ferrocarril Short Line": "FERROCARRIL\nSHORT LINE",
            "Park Place": "PARK\nPLACE",
            "Boardwalk": "BOARDWALK"
        }

        if name in property_abbreviations:
            return property_abbreviations[name]

        # Para nombres no definidos, formato automático
        if len(name) > 12:
            words = name.split()
            if len(words) >= 2:
                return f"{words[0]}\n{' '.join(words[1:])}"

        return name.upper()

    def setup_players(self):
        """Configura los jugadores del juego con interfaz mejorada"""
        # Crear ventana de diálogo personalizada
        dialog = ctk.CTkToplevel(self.root)
        dialog.title("⚽ Configuración de Jugadores y Agentes")
        dialog.geometry("700x600")  # Aumentado para acomodar mejor los controles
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
            text="Número de jugadores (2-6):",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="white"
        ).pack(side="left", padx=20, pady=10)
            
        num_players_var = tk.IntVar(value=2)
        num_spinbox = ctk.CTkOptionMenu(
            num_frame,
            values=["2", "3", "4", "5", "6"],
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
        color_names = ["Rojo 🔴", "Azul 🔵", "Verde 🟢", "Amarillo 🟡", "Púrpura 🟣", "Naranja 🟠"]
            
        # Tipos de jugador disponibles
        player_types = ["Humano", "Agente Simple", "Agente RL"]
            
        for i in range(6):
            player_frame = ctk.CTkFrame(names_frame, fg_color="#2d7a56")
            player_frame.pack(pady=8, padx=10, fill="x")  # Aumentado pady para mejor espaciado
                
            # Color y nombre
            color_label = ctk.CTkLabel(
                player_frame,
                text=color_names[i],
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
                    
                player = Player(name=name, color=colors[i], is_human=is_human)
                    
                # Si es agente RL, cargar modelo
                if is_rl_agent:
                    try:
                        from models import MonopolyAgent
                        # Crear agente RL (esto sería mejorado en una implementación completa)
                        player.is_rl_agent = True
                    except ImportError:
                        messagebox.showwarning("Advertencia", f"No se pudo cargar el agente RL para {name}")
                        player.is_human = True  # Fallback a humano
                    
                self.game.players.append(player)
                
            self.animate_dice = anim_var.get()
            self.game.game_started = True
            self.update_players_display()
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
        """Actualiza la visualización de los jugadores"""
        # Limpiar frame de jugadores
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()

        for i, player in enumerate(self.game.players):
            # Color de fondo más oscuro si es el turno actual
            is_current = i == self.game.current_player_index
            bg_color = player.color if not is_current else self.darken_color(
                player.color)

            player_frame = tk.Frame(
                self.scrollable_frame, bg=bg_color, relief=tk.RAISED, bd=3 if is_current else 2)
            player_frame.pack(fill=tk.X, pady=3, padx=5)

            # Indicador de turno
            turn_indicator = "► " if is_current else "  "

            name_label = tk.Label(player_frame, text=turn_indicator + player.name,
                                  bg=bg_color, fg="white", font=("Arial", 11, "bold"))
            name_label.pack()

            # Dinero con color según cantidad
            money_color = "#00FF00" if player.money > 500 else "#FFD700" if player.money > 200 else "#FF6B6B"
            money_label = tk.Label(player_frame, text=f"💰 Dinero: ${player.money}",
                                   bg=bg_color, fg=money_color, font=("Arial", 10, "bold"))
            money_label.pack()

            # Posición
            pos_name = BOARD_PROPERTIES.get(player.position, {}).get(
                "name", f"Casilla {player.position}")
            pos_label = tk.Label(player_frame, text=f"📍 {pos_name}",
                                 bg=bg_color, fg="white", font=("Arial", 9))
            pos_label.pack()

            # Mostrar propiedades del jugador
            if player.properties:
                props_text = f"🏠 Propiedades: {len(player.properties)}"
                total_houses = sum(p.houses for p in player.properties)
                if total_houses > 0:
                    props_text += f" | 🏘️ Casas/Hoteles: {total_houses}"

                props_label = tk.Label(player_frame, text=props_text,
                                       bg=bg_color, fg="white", font=("Arial", 9))
                props_label.pack()

                # Mostrar grupos de monopolio
                monopolies = set()
                for prop in player.properties:
                    if prop.color_group != "none" and self.game.owns_color_group(player, prop.color_group):
                        monopolies.add(prop.color_group)

                if monopolies:
                    mono_label = tk.Label(player_frame, text=f"⭐ Monopolios: {len(monopolies)}",
                                          bg=bg_color, fg="#FFD700", font=("Arial", 9, "bold"))
                    mono_label.pack()

            # Estado especial
            if player.in_jail:
                jail_label = tk.Label(player_frame, text=f"🔒 EN CÁRCEL (Turno {player.jail_turns}/3)",
                                      bg="#FF0000", fg="white", font=("Arial", 9, "bold"))
                jail_label.pack(fill=tk.X)

            if player.get_out_of_jail_cards > 0:
                card_label = tk.Label(player_frame, text=f"🎫 Cartas de salir: {player.get_out_of_jail_cards}",
                                      bg=bg_color, fg="#FFD700", font=("Arial", 8))
                card_label.pack()

            # Indicador si está en bancarrota
            if player.bankrupt:
                bankrupt_label = tk.Label(player_frame, text="💀 ¡BANCARROTA!",
                                          bg="#8B0000", fg="white", font=("Arial", 10, "bold"))
                bankrupt_label.pack(fill=tk.X)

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
        """Lanza dados automáticamente para un agente"""
        # Si es un agente RL y los modelos están disponibles, usar modelo
        if player.is_rl_agent and RL_AGENT_AVAILABLE:
            try:
                # Crear representación del estado (esto sería mejorado en una implementación completa)
                state = self._get_state_for_agent(player)
                # En una implementación real, aquí se usaría el modelo para tomar decisiones
                # Por ahora, solo lanzamos dados como ejemplo
                pass
            except Exception as e:
                print(f"Error usando agente RL: {e}")
        
        # Para agentes simples o si hay error con RL, lanzar dados directamente
        dice1 = random.randint(1, 6)
        dice2 = random.randint(1, 6)
        
        # Mostrar resultado en la interfaz
        is_doubles = dice1 == dice2
        self.dice_label.configure(
            text=f"🎲 Dados: {dice1} + {dice2} = {dice1 + dice2}" + (" (¡DOBLES!)" if is_doubles else ""))
        
        # Deshabilitar botón durante el movimiento
        self.roll_button.configure(state="disabled")
        
        # Procesar resultado
        self.process_dice_result(player, dice1, dice2)
    
    def _get_state_for_agent(self, player):
        """Obtiene la representación del estado para un agente"""
        # Esta es una implementación básica, en una versión completa se conectaría con el modelo
        if RL_AGENT_AVAILABLE:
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
        """Ofrece la compra de una propiedad al jugador"""
        if not self.game.can_buy_property(player, property_obj.position):
            return

        message = (f"¿Quieres comprar {property_obj.name}?\n"
                   f"Precio: ${property_obj.price}\n"
                   f"Tu dinero: ${player.money}")

        result = messagebox.askyesno("Comprar Propiedad", message)

        if result:
            if self.game.buy_property(player, property_obj.position):
                messagebox.showinfo("¡Compra exitosa!",
                                    f"{player.name} compró {property_obj.name} por ${property_obj.price}")
            else:
                messagebox.showerror("Error", "No se pudo completar la compra")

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
        """Procesa las casillas especiales del tablero"""
        if position in BOARD_PROPERTIES:
            square_data = BOARD_PROPERTIES[position]
            square_type = square_data["type"]

            if square_type == "tax":
                tax_amount = square_data["amount"]
                player.money -= tax_amount
                messagebox.showinfo("Impuesto",
                                    f"{player.name} paga ${tax_amount} de impuestos")

            elif square_type == "chance":
                card = self.game.draw_chance_card(player)
                message = self.game.process_card_action(player, card)
                messagebox.showinfo("Suerte", message)
                self.update_players_display()
                self.draw_players_on_board()

            elif square_type == "community_chest":
                card = self.game.draw_community_chest_card(player)
                message = self.game.process_card_action(player, card)
                messagebox.showinfo("Caja de Comunidad", message)
                self.update_players_display()
                self.draw_players_on_board()

    def draw_players_on_board(self):
        """Dibuja los jugadores en el tablero"""
        # Eliminar jugadores y casas anteriores
        self.board_canvas.delete("player")
        self.board_canvas.delete("house")

        # Dibujar casas/hoteles en propiedades
        for position, property_obj in self.game.properties.items():
            if property_obj.houses > 0:
                self.draw_houses(position, property_obj.houses)

        for i, player in enumerate(self.game.players):
            if player.bankrupt:
                continue

            # Calcular posición en el tablero
            x, y = self.get_board_position(player.position)

            # Dibujar jugador como círculo
            offset = i * 8  # Separar jugadores si están en la misma casilla

            # Sombra del jugador
            self.board_canvas.create_oval(
                x + offset + 2, y + offset + 2, x + offset + 17, y + offset + 17,
                fill="#666666", outline="", tags="player"
            )

            # Jugador
            self.board_canvas.create_oval(
                x + offset, y + offset, x + offset + 15, y + offset + 15,
                fill=player.color, outline="black", width=2, tags="player"
            )

            # Indicador si está en la cárcel
            if player.in_jail:
                self.board_canvas.create_text(
                    x + offset + 7, y + offset + 7, text="🔒",
                    font=("Arial", 8), tags="player"
                )

    def draw_houses(self, position: int, houses: int):
        """Dibuja las casas/hoteles en una propiedad usando coordenadas precisas"""
        params = self.board_params
        M = params['margin']
        B = params['board_size']
        C = params['corner_size']
        P = params['property_width']

        # Calcular coordenadas exactas de la casilla usando las mismas fórmulas
        if 1 <= position <= 9:
            x = M + C + (9 - position) * P
            y = M + B - C
            w, h = P, C
        elif 11 <= position <= 19:
            x = M
            y = M + C + (9 - (position - 10)) * P
            w, h = C, P
        elif 21 <= position <= 29:
            # FÓRMULA CORREGIDA: Misma corrección que en draw_board_squares_precise
            # Cambiado de (position - 20) a (position - 21)
            x = M + C + (position - 21) * P
            y = M
            w, h = P, C
        elif 31 <= position <= 39:
            # FÓRMULA CORREGIDA: Misma corrección que en draw_board_squares_precise
            x = M + B - C
            # Cambiado de (position - 30) a (position - 31)
            y = M + C + (position - 31) * P
            w, h = C, P
        else:
            return  # No dibujar en esquinas

        # Si es hotel (5 casas), dibujar hotel
        if houses == 5:
            if 1 <= position <= 9:
                hx, hy = x + w / 2 - 8, y + 5
            elif 11 <= position <= 19:
                hx, hy = x + w - 18, y + h / 2 - 8
            elif 21 <= position <= 29:
                hx, hy = x + w / 2 - 8, y + h - 18
            else:  # 31-39
                hx, hy = x + 5, y + h / 2 - 8

            self.board_canvas.create_rectangle(
                hx, hy, hx + 16, hy + 16,
                fill="#FF0000", outline="#8B0000", width=2, tags="house"
            )
            self.board_canvas.create_text(
                hx + 8, hy + 8, text="H", fill="white",
                font=("Arial", 10, "bold"), tags="house"
            )
        else:
            # Dibujar casas individuales
            house_size = 6
            spacing = 2

            for i in range(houses):
                if 1 <= position <= 9:
                    hx = x + 5 + i * (house_size + spacing)
                    hy = y + 5
                elif 11 <= position <= 19:
                    hx = x + w - 13
                    hy = y + 5 + i * (house_size + spacing)
                elif 21 <= position <= 29:
                    hx = x + 5 + i * (house_size + spacing)
                    hy = y + h - 13
                else:  # 31-39
                    hx = x + 5
                    hy = y + 5 + i * (house_size + spacing)

                self.board_canvas.create_rectangle(
                    hx, hy, hx + house_size, hy + house_size,
                    fill="#00AA00", outline="#006600", width=1, tags="house"
                )

    def get_board_position(self, position):
        """Convierte la posición del juego a coordenadas del canvas para colocar jugadores"""
        params = self.board_params
        M = params['margin']
        B = params['board_size']
        C = params['corner_size']
        P = params['property_width']

        # Calcular coordenadas usando las mismas fórmulas exactas
        if position == 0:
            x, y, w, h = M + B - C, M + B - C, C, C
        elif 1 <= position <= 9:
            x = M + C + (9 - position) * P
            y = M + B - C
            w, h = P, C
        elif position == 10:
            x, y, w, h = M, M + B - C, C, C
        elif 11 <= position <= 19:
            x = M
            y = M + C + (9 - (position - 10)) * P
            w, h = C, P
        elif position == 20:
            x, y, w, h = M, M, C, C
        elif 21 <= position <= 29:
            # FÓRMULA CORREGIDA: Misma corrección que en draw_board_squares_precise
            # Cambiado de (position - 20) a (position - 21)
            x = M + C + (position - 21) * P
            y = M
            w, h = P, C
        elif position == 30:
            x, y, w, h = M + B - C, M, C, C
        elif 31 <= position <= 39:
            # FÓRMULA CORREGIDA: Misma corrección que en draw_board_squares_precise
            x = M + B - C
            # Cambiado de (position - 30) a (position - 31)
            y = M + C + (position - 31) * P
            w, h = C, P
        else:
            x, y, w, h = M, M, C, C

        # Devolver el centro de la casilla para colocar al jugador
        center_x = x + w / 2 - 7
        center_y = y + h / 2 - 7

        return center_x, center_y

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

            # Realizar intercambio
            # Transferir propiedades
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

    def run(self):
        """Ejecuta el juego"""
        self.root.mainloop()


if __name__ == "__main__":
    game_gui = MonopolyGUI()
    game_gui.run()
