#!/usr/bin/env python3
"""
Interfaz gráfica para el juego Monopoly
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import math
from monopoly_game import MonopolyGame, Player, Property, PropertyType
from game_data import BOARD_PROPERTIES, PROPERTY_COLORS
import random

class MonopolyGUI:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Monopoly - Juego de Mesa")
        self.root.geometry("1200x800")
        self.root.configure(bg="#2E8B57")
        
        self.game = MonopolyGame()
        self.board_size = 600
        self.setup_ui()
        
    def setup_ui(self):
        """Configura la interfaz de usuario"""
        # Frame principal
        main_frame = tk.Frame(self.root, bg="#2E8B57")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Frame del tablero (izquierda)
        self.board_frame = tk.Frame(main_frame, bg="white", relief=tk.RAISED, bd=2)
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
        info_frame = tk.LabelFrame(parent, text="Información del Juego", bg="#2E8B57", fg="white")
        info_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.turn_label = tk.Label(info_frame, text="Turno: Configurando juego...", 
                                  bg="#2E8B57", fg="white", font=("Arial", 12, "bold"))
        self.turn_label.pack(pady=5)
        
        self.dice_label = tk.Label(info_frame, text="Dados: - -", 
                                  bg="#2E8B57", fg="white", font=("Arial", 10))
        self.dice_label.pack(pady=2)
        
    def setup_control_panel(self, parent):
        """Configura el panel de controles"""
        control_frame = tk.LabelFrame(parent, text="Controles", bg="#2E8B57", fg="white")
        control_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Botón para configurar jugadores
        self.setup_button = tk.Button(
            control_frame, 
            text="Configurar Jugadores",
            command=self.setup_players,
            bg="#4CAF50", 
            fg="white",
            font=("Arial", 10, "bold")
        )
        self.setup_button.pack(pady=5, fill=tk.X)
        
        # Botón para lanzar dados
        self.roll_button = tk.Button(
            control_frame,
            text="Lanzar Dados",
            command=self.roll_dice,
            bg="#FF9800",
            fg="white",
            font=("Arial", 10, "bold"),
            state=tk.DISABLED
        )
        self.roll_button.pack(pady=5, fill=tk.X)
        
        # Botón para terminar turno
        self.end_turn_button = tk.Button(
            control_frame,
            text="Terminar Turno",
            command=self.end_turn,
            bg="#F44336",
            fg="white",
            font=("Arial", 10, "bold"),
            state=tk.DISABLED
        )
        self.end_turn_button.pack(pady=5, fill=tk.X)
        
    def setup_players_panel(self, parent):
        """Configura el panel de información de jugadores"""
        self.players_frame = tk.LabelFrame(parent, text="Jugadores", bg="#2E8B57", fg="white")
        self.players_frame.pack(fill=tk.BOTH, expand=True)
        
        # Scrollable frame para jugadores
        canvas = tk.Canvas(self.players_frame, bg="#2E8B57")
        scrollbar = ttk.Scrollbar(self.players_frame, orient="vertical", command=canvas.yview)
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
        
        # Dimensiones del tablero - AJUSTAR PARA EVITAR SOLAPAMIENTO
        board_size = self.board_size - 20
        corner_size = 80
        side_width = (board_size - 2 * corner_size) // 9
        
        # VERIFICAR QUE NO HAY SOLAPAMIENTO
        total_width_needed = corner_size * 2 + side_width * 9
        if total_width_needed > board_size:
            # Ajustar tamaños si es necesario
            available_space = board_size - corner_size * 2
            side_width = available_space // 9
        
        # Dibujar borde del tablero
        self.board_canvas.create_rectangle(10, 10, board_size + 10, board_size + 10, 
                                         outline="black", width=3, fill="#F5F5DC")
        
        # Dibujar casillas
        self.draw_board_squares(board_size, corner_size, side_width)
        
        # Dibujar centro del tablero
        center_x = board_size // 2 + 10
        center_y = board_size // 2 + 10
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
        
    def draw_board_squares(self, board_size, corner_size, side_width):
        """Dibuja las casillas del tablero con nombres reales y sin solapamiento"""
        
        # Calcular posiciones exactas para evitar solapamiento
        margin = 10
        
        # Dibujar cada casilla individualmente con su posición correcta
        for position in range(40):
            x, y, w, h = self.get_square_coordinates_fixed(position, board_size, corner_size, side_width, margin)
            
            # Obtener datos de la casilla
            if position in BOARD_PROPERTIES:
                square_data = BOARD_PROPERTIES[position]
                name = square_data["name"]
                square_type = square_data["type"]
                
                # Determinar color según el tipo
                if square_type == "street":
                    color = PROPERTY_COLORS.get(square_data.get("color", "white"), "#FFFFFF")
                elif square_type == "railroad":
                    color = "#000000"
                elif square_type == "utility":
                    color = "#FFFFFF"
                elif square_type == "chance":
                    color = "#FF6347"
                elif square_type == "community_chest":
                    color = "#87CEEB"
                elif square_type == "tax":
                    color = "#FFD700"
                else:
                    color = "#90EE90"  # Casillas especiales
            else:
                name = f"Casilla {position}"
                color = "#FFFFFF"
            
            # Crear rectángulo base de la casilla (fondo blanco)
            self.board_canvas.create_rectangle(x, y, x + w, y + h, 
                                             fill="white", outline="black", width=2,
                                             tags=f"square_{position}")
            
            # Agregar barra de color para propiedades (como en el diseño)
            if square_type == "street":
                color_bar_height = 12
                if w > h:  # Casilla horizontal
                    self.board_canvas.create_rectangle(x, y, x + w, y + color_bar_height, 
                                                     fill=color, outline="black", width=1,
                                                     tags=f"colorbar_{position}")
                else:  # Casilla vertical
                    self.board_canvas.create_rectangle(x, y, x + color_bar_height, y + h, 
                                                     fill=color, outline="black", width=1,
                                                     tags=f"colorbar_{position}")
            elif square_type in ["railroad", "utility"]:
                # Para ferrocarriles y servicios, llenar toda la casilla con color
                self.board_canvas.create_rectangle(x, y, x + w, y + h, 
                                                 fill=color, outline="black", width=2,
                                                 tags=f"square_{position}")
            elif square_type in ["chance", "community_chest", "tax"]:
                # Para casillas especiales, usar color de fondo
                self.board_canvas.create_rectangle(x, y, x + w, y + h, 
                                                 fill=color, outline="black", width=2,
                                                 tags=f"square_{position}")
            elif position in [0, 10, 20, 30]:
                # Esquinas especiales
                self.board_canvas.create_rectangle(x, y, x + w, y + h, 
                                                 fill=color, outline="black", width=3,
                                                 tags=f"square_{position}")
            
            # Preparar texto para mostrar
            display_text = self.format_property_name(name, w, h)
            
            # Calcular posición del texto (ajustar si hay barra de color)
            text_x = x + w // 2
            text_y = y + h // 2
            
            if square_type == "street":
                if w > h:  # Casilla horizontal
                    text_y = y + h // 2 + 6  # Mover texto hacia abajo
                else:  # Casilla vertical
                    text_x = x + w // 2 + 6  # Mover texto hacia la derecha
            
            # Ajustar el texto según el tamaño de la casilla Y LA DIRECCIÓN DE LA FLECHA
            font_size = min(7, max(5, min(w, h) // 15))
            
            # ROTAR TEXTO SEGÚN LA DIRECCIÓN DE MOVIMIENTO
            if 1 <= position <= 9:  # Lado inferior - texto normal (flecha hacia izquierda)
                self.board_canvas.create_text(text_x, text_y, text=display_text, 
                                            font=("Arial", font_size, "bold"), 
                                            width=w-4, justify=tk.CENTER,
                                            tags=f"text_{position}")
            
            elif 11 <= position <= 19:  # Lado izquierdo - rotar 90° (flecha hacia arriba)
                self.board_canvas.create_text(text_x, text_y, text=display_text, 
                                            font=("Arial", font_size, "bold"), 
                                            width=h-4, justify=tk.CENTER, angle=90,
                                            tags=f"text_{position}")
            
            elif 21 <= position <= 29:  # Lado superior - rotar 180° (flecha hacia derecha)
                self.board_canvas.create_text(text_x, text_y, text=display_text, 
                                            font=("Arial", font_size, "bold"), 
                                            width=w-4, justify=tk.CENTER, angle=180,
                                            tags=f"text_{position}")
            
            elif 31 <= position <= 39:  # Lado derecho - rotar 270° (flecha hacia abajo)
                self.board_canvas.create_text(text_x, text_y, text=display_text, 
                                            font=("Arial", font_size, "bold"), 
                                            width=h-4, justify=tk.CENTER, angle=270,
                                            tags=f"text_{position}")
            
            else:  # Esquinas - texto normal
                self.board_canvas.create_text(text_x, text_y, text=display_text, 
                                            font=("Arial", font_size, "bold"), 
                                            width=min(w,h)-4, justify=tk.CENTER,
                                            tags=f"text_{position}")
            
            # Agregar precio para propiedades comprables
            if square_type in ["street", "railroad", "utility"] and "price" in square_data:
                price_text = f"${square_data['price']}"
                if w > h:  # Casilla horizontal
                    price_y = y + h - 8
                    price_x = x + w // 2
                    self.board_canvas.create_text(price_x, price_y, text=price_text, 
                                                font=("Arial", 5), fill="black",
                                                tags=f"price_{position}")
                else:  # Casilla vertical
                    price_y = y + h // 2
                    price_x = x + w - 8
                    self.board_canvas.create_text(price_x, price_y, text=price_text, 
                                                font=("Arial", 5), fill="black", angle=90,
                                                tags=f"price_{position}")
    
    def get_square_coordinates_fixed(self, position, board_size, corner_size, side_width, margin):
        """Obtiene las coordenadas exactas de una casilla sin solapamiento y con espaciado correcto"""
        
        if position == 0:  # Salida (esquina inferior derecha)
            return (board_size - corner_size + margin, board_size - corner_size + margin, 
                   corner_size, corner_size)
        
        elif 1 <= position <= 9:  # Lado inferior (de derecha a izquierda)
            # Espaciado correcto para evitar solapamiento
            x = board_size - corner_size - position * side_width + margin
            return (x, board_size - corner_size + margin, side_width, corner_size)
        
        elif position == 10:  # Cárcel (esquina inferior izquierda) - MOVER SEGÚN IMAGEN
            return (margin, board_size - corner_size + margin, corner_size, corner_size)
        
        elif 11 <= position <= 19:  # Lado izquierdo (de abajo hacia arriba)
            # Espaciado correcto
            y = board_size - corner_size - (position - 10) * side_width + margin
            return (margin, y, corner_size, side_width)
        
        elif position == 20:  # Parking Gratuito (esquina superior izquierda)
            return (margin, margin, corner_size, corner_size)
        
        elif 21 <= position <= 29:  # Lado superior (de izquierda a derecha)
            # CORREGIR SOLAPAMIENTO - Ajustar espaciado
            x = corner_size + (position - 20) * side_width + margin
            return (x, margin, side_width, corner_size)
        
        elif position == 30:  # Ir a la Cárcel (esquina superior derecha)
            return (board_size - corner_size + margin, margin, corner_size, corner_size)
        
        elif 31 <= position <= 39:  # Lado derecho (de arriba hacia abajo)
            # CORREGIR SOLAPAMIENTO - Ajustar espaciado
            y = corner_size + (position - 30) * side_width + margin
            return (board_size - corner_size + margin, y, corner_size, side_width)
        
        return (margin, margin, corner_size, corner_size)  # Por defecto
    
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
        """Configura los jugadores del juego"""
        num_players = simpledialog.askinteger("Jugadores", "¿Cuántos jugadores? (2-6)", 
                                            minvalue=2, maxvalue=6)
        if not num_players:
            return
        
        colors = ["red", "blue", "green", "yellow", "purple", "orange"]
        self.game.players = []
        
        for i in range(num_players):
            name = simpledialog.askstring("Jugador", f"Nombre del jugador {i+1}:")
            if not name:
                name = f"Jugador {i+1}"
            
            player = Player(name=name, color=colors[i])
            self.game.players.append(player)
        
        self.game.game_started = True
        self.update_players_display()
        self.update_turn_display()
        
        # Habilitar controles
        self.roll_button.config(state=tk.NORMAL)
        self.setup_button.config(state=tk.DISABLED)
        
    def update_players_display(self):
        """Actualiza la visualización de los jugadores"""
        # Limpiar frame de jugadores
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()
        
        for i, player in enumerate(self.game.players):
            player_frame = tk.Frame(self.scrollable_frame, bg=player.color, relief=tk.RAISED, bd=2)
            player_frame.pack(fill=tk.X, pady=2, padx=5)
            
            name_label = tk.Label(player_frame, text=player.name, 
                                bg=player.color, fg="white", font=("Arial", 10, "bold"))
            name_label.pack()
            
            money_label = tk.Label(player_frame, text=f"Dinero: ${player.money}", 
                                 bg=player.color, fg="white")
            money_label.pack()
            
            pos_label = tk.Label(player_frame, text=f"Posición: {player.position}", 
                               bg=player.color, fg="white")
            pos_label.pack()
            
            # Mostrar propiedades del jugador
            if player.properties:
                props_label = tk.Label(player_frame, text=f"Propiedades: {len(player.properties)}", 
                                     bg=player.color, fg="white", font=("Arial", 8))
                props_label.pack()
                
                # Mostrar nombres de las propiedades (máximo 3)
                prop_names = [prop.name[:15] + "..." if len(prop.name) > 15 else prop.name 
                             for prop in player.properties[:3]]
                if len(player.properties) > 3:
                    prop_names.append(f"... y {len(player.properties) - 3} más")
                
                for prop_name in prop_names:
                    prop_label = tk.Label(player_frame, text=f"• {prop_name}", 
                                        bg=player.color, fg="white", font=("Arial", 7))
                    prop_label.pack()
            
            # Indicador si está en bancarrota
            if player.bankrupt:
                bankrupt_label = tk.Label(player_frame, text="¡BANCARROTA!", 
                                        bg="red", fg="white", font=("Arial", 8, "bold"))
                bankrupt_label.pack()
    
    def update_turn_display(self):
        """Actualiza la visualización del turno actual"""
        if self.game.players:
            current_player = self.game.players[self.game.current_player_index]
            self.turn_label.config(text=f"Turno: {current_player.name}")
    
    def roll_dice(self):
        """Lanza los dados y mueve al jugador"""
        dice1 = random.randint(1, 6)
        dice2 = random.randint(1, 6)
        total = dice1 + dice2
        
        self.dice_label.config(text=f"Dados: {dice1} + {dice2} = {total}")
        
        # Mover jugador
        current_player = self.game.players[self.game.current_player_index]
        old_position = current_player.position
        current_player.position = (current_player.position + total) % 40
        
        # Verificar si pasó por la Salida
        if current_player.position < old_position:
            current_player.money += 200
            messagebox.showinfo("¡Salida!", f"{current_player.name} pasó por la Salida y recibió $200")
        
        # Procesar la casilla donde cayó
        self.process_landing(current_player, total)
        
        self.update_players_display()
        self.draw_players_on_board()
        
        # Habilitar botón de terminar turno
        self.end_turn_button.config(state=tk.NORMAL)
        self.roll_button.config(state=tk.DISABLED)
    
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
        """Paga el alquiler al dueño de la propiedad"""
        rent = self.game.calculate_rent(property_obj)
        
        if property_obj.property_type == PropertyType.UTILITY:
            rent *= dice_roll
        
        if rent > 0:
            message = (f"{player.name} debe pagar ${rent} de alquiler a {property_obj.owner.name}\n"
                      f"Propiedad: {property_obj.name}")
            
            messagebox.showinfo("Pago de Alquiler", message)
            
            if not self.game.pay_rent(player, property_obj, dice_roll):
                messagebox.showerror("Bancarrota", 
                                   f"{player.name} no puede pagar el alquiler. ¡Bancarrota!")
                player.bankrupt = True
    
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
                messagebox.showinfo("Suerte", "¡Toma una carta de Suerte!")
                # TODO: Implementar cartas de Suerte
            
            elif square_type == "community_chest":
                messagebox.showinfo("Caja de Comunidad", "¡Toma una carta de Caja de Comunidad!")
                # TODO: Implementar cartas de Caja de Comunidad
    
    def draw_players_on_board(self):
        """Dibuja los jugadores en el tablero"""
        # Eliminar jugadores anteriores
        self.board_canvas.delete("player")
        
        for i, player in enumerate(self.game.players):
            # Calcular posición en el tablero
            x, y = self.get_board_position(player.position)
            
            # Dibujar jugador como círculo
            offset = i * 8  # Separar jugadores si están en la misma casilla
            self.board_canvas.create_oval(
                x + offset, y + offset, x + offset + 15, y + offset + 15,
                fill=player.color, outline="black", width=2, tags="player"
            )
    
    def get_board_position(self, position):
        """Convierte la posición del juego a coordenadas del canvas para colocar jugadores"""
        board_size = self.board_size - 20
        corner_size = 80
        side_width = (board_size - 2 * corner_size) // 9
        margin = 10
        
        # Usar el mismo método que para dibujar casillas pero obtener el centro
        x, y, w, h = self.get_square_coordinates_fixed(position, board_size, corner_size, side_width, margin)
        
        # Devolver el centro de la casilla para colocar al jugador
        center_x = x + w // 2 - 7  # Ajustar para centrar el círculo del jugador
        center_y = y + h // 2 - 7
        
        return center_x, center_y
    
    def end_turn(self):
        """Termina el turno del jugador actual"""
        self.game.current_player_index = (self.game.current_player_index + 1) % len(self.game.players)
        self.update_turn_display()
        
        # Resetear controles
        self.roll_button.config(state=tk.NORMAL)
        self.end_turn_button.config(state=tk.DISABLED)
        self.dice_label.config(text="Dados: - -")
    
    def run(self):
        """Ejecuta el juego"""
        self.root.mainloop()

if __name__ == "__main__":
    game_gui = MonopolyGUI()
    game_gui.run()
