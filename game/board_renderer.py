"""
Módulo para renderizar el tablero de Monopoly
"""

import tkinter as tk
from game_data import BOARD_PROPERTIES, PROPERTY_COLORS


class BoardRenderer:
    """Clase responsable de dibujar el tablero y sus elementos"""
    
    def __init__(self, canvas, board_size=850):
        self.canvas = canvas
        self.board_size = board_size
        self.board_params = {}
    
    def draw_board(self):
        """Dibuja el tablero completo del Monopoly"""
        self.canvas.delete("all")
        
        # Definir dimensiones exactas del tablero
        CANVAS_SIZE = self.board_size
        MARGIN = 10
        BOARD_SIZE = CANVAS_SIZE - (2 * MARGIN)
        
        # Dividir el tablero en proporciones exactas
        CORNER_PERCENT = 0.15
        CORNER_SIZE = int(BOARD_SIZE * CORNER_PERCENT)
        
        # Espacio restante para las 9 casillas de cada lado
        SIDE_SPACE = BOARD_SIZE - (2 * CORNER_SIZE)
        PROPERTY_WIDTH = SIDE_SPACE / 9
        
        # Guardar parámetros
        self.board_params = {
            'canvas_size': CANVAS_SIZE,
            'margin': MARGIN,
            'board_size': BOARD_SIZE,
            'corner_size': CORNER_SIZE,
            'property_width': PROPERTY_WIDTH
        }
        
        # Dibujar borde del tablero
        self.canvas.create_rectangle(
            MARGIN, MARGIN,
            MARGIN + BOARD_SIZE, MARGIN + BOARD_SIZE,
            outline="black", width=3, fill="#F5F5DC"
        )
        
        # Dibujar casillas
        self._draw_board_squares()
        
        # Dibujar centro del tablero
        self._draw_center()
    
    def _draw_center(self):
        """Dibuja el centro del tablero"""
        params = self.board_params
        MARGIN = params['margin']
        BOARD_SIZE = params['board_size']
        
        center_x = MARGIN + BOARD_SIZE // 2
        center_y = MARGIN + BOARD_SIZE // 2
        center_size = 200
        
        self.canvas.create_rectangle(
            center_x - center_size//2, center_y - center_size//2,
            center_x + center_size//2, center_y + center_size//2,
            fill="#FFD700", outline="black", width=2
        )
        
        self.canvas.create_text(
            center_x, center_y - 20,
            text="MONOPOLY",
            font=("Arial", 24, "bold"),
            fill="red"
        )
        
        self.canvas.create_text(
            center_x, center_y + 20,
            text="¡El juego de la fortuna!",
            font=("Arial", 12),
            fill="black"
        )
    
    def _draw_board_squares(self):
        """Dibuja las casillas del tablero usando fórmulas matemáticas exactas"""
        params = self.board_params
        M = params['margin']
        B = params['board_size']
        C = params['corner_size']
        P = params['property_width']
        
        for position in range(40):
            # Calcular coordenadas exactas según la posición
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
                x = M + C + (position - 21) * P
                y = M
                w, h = P, C
            elif position == 30:
                x, y, w, h = M + B - C, M, C, C
            elif 31 <= position <= 39:
                x = M + B - C
                y = M + C + (position - 31) * P
                w, h = C, P
            else:
                continue
            
            # Dibujar la casilla
            self._draw_single_square(position, x, y, w, h)
    
    def _draw_single_square(self, position, x, y, w, h):
        """Dibuja una casilla individual con su contenido"""
        if position not in BOARD_PROPERTIES:
            return
        
        square_data = BOARD_PROPERTIES[position]
        name = square_data["name"]
        square_type = square_data["type"]
        
        # Determinar color según el tipo
        if square_type == "street":
            color = PROPERTY_COLORS.get(square_data.get("color", "white"), "#FFFFFF")
        elif square_type == "railroad":
            color = "#D3D3D3"
        elif square_type == "utility":
            color = "#E0F2F1"
        elif square_type == "chance":
            color = "#FF6347"
        elif square_type == "community_chest":
            color = "#87CEEB"
        elif square_type == "tax":
            color = "#FFD700"
        else:
            color = "#90EE90"
        
        # Crear rectángulo base
        self.canvas.create_rectangle(
            x, y, x + w, y + h,
            fill="white", outline="black", width=2,
            tags=f"square_{position}"
        )
        
        # Agregar barra de color
        self._draw_color_bar(square_type, x, y, w, h, color, position)
        
        # Dibujar texto
        self._draw_square_text(square_type, name, x, y, w, h, position, square_data)
    
    def _draw_color_bar(self, square_type, x, y, w, h, color, position):
        """Dibuja la barra de color según el tipo de casilla"""
        if square_type == "street":
            color_bar = 15
            if 1 <= position <= 9:
                self.canvas.create_rectangle(
                    x, y, x + w, y + color_bar,
                    fill=color, outline="black", width=1,
                    tags=f"colorbar_{position}"
                )
            elif 11 <= position <= 19:
                self.canvas.create_rectangle(
                    x + w - color_bar, y, x + w, y + h,
                    fill=color, outline="black", width=1,
                    tags=f"colorbar_{position}"
                )
            elif 21 <= position <= 29:
                self.canvas.create_rectangle(
                    x, y + h - color_bar, x + w, y + h,
                    fill=color, outline="black", width=1,
                    tags=f"colorbar_{position}"
                )
            elif 31 <= position <= 39:
                self.canvas.create_rectangle(
                    x, y, x + color_bar, y + h,
                    fill=color, outline="black", width=1,
                    tags=f"colorbar_{position}"
                )
        
        elif square_type == "railroad":
            color_bar = 20
            bar_color = "#2C3E50"
            if 1 <= position <= 9:
                self.canvas.create_rectangle(
                    x, y, x + w, y + color_bar,
                    fill=bar_color, outline="black", width=1,
                    tags=f"colorbar_{position}"
                )
            elif 11 <= position <= 19:
                self.canvas.create_rectangle(
                    x + w - color_bar, y, x + w, y + h,
                    fill=bar_color, outline="black", width=1,
                    tags=f"colorbar_{position}"
                )
            elif 21 <= position <= 29:
                self.canvas.create_rectangle(
                    x, y + h - color_bar, x + w, y + h,
                    fill=bar_color, outline="black", width=1,
                    tags=f"colorbar_{position}"
                )
            elif 31 <= position <= 39:
                self.canvas.create_rectangle(
                    x, y, x + color_bar, y + h,
                    fill=bar_color, outline="black", width=1,
                    tags=f"colorbar_{position}"
                )
        
        elif square_type == "utility":
            color_bar = 20
            bar_color = "#00838F"
            if 1 <= position <= 9:
                self.canvas.create_rectangle(
                    x, y, x + w, y + color_bar,
                    fill=bar_color, outline="black", width=1,
                    tags=f"colorbar_{position}"
                )
            elif 11 <= position <= 19:
                self.canvas.create_rectangle(
                    x + w - color_bar, y, x + w, y + h,
                    fill=bar_color, outline="black", width=1,
                    tags=f"colorbar_{position}"
                )
            elif 21 <= position <= 29:
                self.canvas.create_rectangle(
                    x, y + h - color_bar, x + w, y + h,
                    fill=bar_color, outline="black", width=1,
                    tags=f"colorbar_{position}"
                )
            elif 31 <= position <= 39:
                self.canvas.create_rectangle(
                    x, y, x + color_bar, y + h,
                    fill=bar_color, outline="black", width=1,
                    tags=f"colorbar_{position}"
                )
        
        elif square_type in ["chance", "community_chest", "tax"]:
            self.canvas.create_rectangle(
                x, y, x + w, y + h,
                fill=color, outline="black", width=2,
                tags=f"square_{position}"
            )
        
        elif position in [0, 10, 20, 30]:
            self.canvas.create_rectangle(
                x, y, x + w, y + h,
                fill=color, outline="black", width=3,
                tags=f"square_{position}"
            )
    
    def _draw_square_text(self, square_type, name, x, y, w, h, position, square_data):
        """Dibuja el texto de la casilla"""
        display_text = self._format_property_name(name, w, h)
        text_x = x + w / 2
        text_y = y + h / 2
        
        # Ajustar posición del texto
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
        
        # Tamaño de fuente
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
        
        self.canvas.create_text(
            text_x, text_y, text=display_text,
            font=("Arial", font_size, "bold"),
            width=text_width, justify=tk.CENTER, angle=angle,
            tags=f"text_{position}"
        )
        
        # Agregar precio
        if square_type in ["street", "railroad", "utility"] and "price" in square_data:
            self._draw_price(position, x, y, w, h, square_data['price'])
    
    def _draw_price(self, position, x, y, w, h, price):
        """Dibuja el precio de la propiedad"""
        price_text = f"${price}"
        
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
        
        self.canvas.create_text(
            price_x, price_y, text=price_text,
            font=("Arial", 7, "bold"), fill="black", angle=price_angle,
            tags=f"price_{position}"
        )
    
    def _format_property_name(self, name, width, height):
        """Formatea el nombre de la propiedad"""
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
        
        # Simplificar nombres largos
        if len(name) > 15:
            words = name.split()
            if len(words) > 1:
                return "\n".join(words)
        
        return name.upper()
    
    def draw_houses(self, position, houses):
        """Dibuja casas/hoteles en una propiedad"""
        params = self.board_params
        M = params['margin']
        B = params['board_size']
        C = params['corner_size']
        P = params['property_width']
        
        # Calcular coordenadas
        if 1 <= position <= 9:
            x = M + C + (9 - position) * P
            y = M + B - C
            w, h = P, C
        elif 11 <= position <= 19:
            x = M
            y = M + C + (9 - (position - 10)) * P
            w, h = C, P
        elif 21 <= position <= 29:
            x = M + C + (position - 21) * P
            y = M
            w, h = P, C
        elif 31 <= position <= 39:
            x = M + B - C
            y = M + C + (position - 31) * P
            w, h = C, P
        else:
            return
        
        # Dibujar hotel o casas
        if houses == 5:
            self._draw_hotel(position, x, y, w, h)
        else:
            self._draw_individual_houses(position, x, y, w, h, houses)
    
    def _draw_hotel(self, position, x, y, w, h):
        """Dibuja un hotel"""
        if 1 <= position <= 9:
            hx, hy = x + w / 2 - 8, y + 5
        elif 11 <= position <= 19:
            hx, hy = x + w - 18, y + h / 2 - 8
        elif 21 <= position <= 29:
            hx, hy = x + w / 2 - 8, y + h - 18
        else:
            hx, hy = x + 5, y + h / 2 - 8
        
        self.canvas.create_rectangle(
            hx, hy, hx + 16, hy + 16,
            fill="#FF0000", outline="#8B0000", width=2, tags="house"
        )
        self.canvas.create_text(
            hx + 8, hy + 8, text="H", fill="white",
            font=("Arial", 10, "bold"), tags="house"
        )
    
    def _draw_individual_houses(self, position, x, y, w, h, houses):
        """Dibuja casas individuales"""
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
            else:
                hx = x + 5
                hy = y + 5 + i * (house_size + spacing)
            
            self.canvas.create_rectangle(
                hx, hy, hx + house_size, hy + house_size,
                fill="#00AA00", outline="#006600", width=1, tags="house"
            )
    
    def draw_owner_indicator(self, position, owner_color):
        """Dibuja indicador de propietario en una casilla"""
        params = self.board_params
        M = params['margin']
        B = params['board_size']
        C = params['corner_size']
        P = params['property_width']
        
        # Calcular coordenadas
        if 1 <= position <= 9:
            x = M + C + (9 - position) * P
            y = M + B - C
            w, h = P, C
            cx, cy = x + w / 2, y + h - 20
        elif 11 <= position <= 19:
            x = M
            y = M + C + (9 - (position - 10)) * P
            w, h = C, P
            cx, cy = x + w - 20, y + h / 2
        elif 21 <= position <= 29:
            x = M + C + (position - 21) * P
            y = M
            w, h = P, C
            cx, cy = x + w / 2, y + 20
        elif 31 <= position <= 39:
            x = M + B - C
            y = M + C + (position - 31) * P
            w, h = C, P
            cx, cy = x + 20, y + h / 2
        else:
            return
        
        circle_size = 8
        self.canvas.create_oval(
            cx - circle_size, cy - circle_size,
            cx + circle_size, cy + circle_size,
            fill=owner_color, outline="white", width=2,
            tags=f"owner_{position}"
        )
    
    def get_board_position(self, position):
        """Convierte posición del juego a coordenadas del canvas"""
        params = self.board_params
        M = params['margin']
        B = params['board_size']
        C = params['corner_size']
        P = params['property_width']
        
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
            x = M + C + (position - 21) * P
            y = M
            w, h = P, C
        elif position == 30:
            x, y, w, h = M + B - C, M, C, C
        elif 31 <= position <= 39:
            x = M + B - C
            y = M + C + (position - 31) * P
            w, h = C, P
        else:
            x, y, w, h = M, M, C, C
        
        center_x = x + w / 2 - 7
        center_y = y + h / 2 - 7
        
        return center_x, center_y
