import tkinter as tk

from .data import BOARD_PROPERTIES, PROPERTY_COLORS
from .ui_theme import (
    BG_RAILROAD,
    BG_UTILITY,
    CREAM,
    CREAM_DARK,
    GOLD_DARK,
    GOLD_LIGHT,
    INK,
    INK_SOFT,
    MONEY_BILLS,
    PAPER,
    TEXT_DARK_GREEN,
    WOOD,
    WOOD_DARK,
    WOOD_LIGHT,
    player_hex,
)


class BoardRenderer:
    """Dibuja el tablero con estética de juego de mesa clásico."""

    def __init__(self, canvas, board_size=800):
        self.canvas = canvas
        self.board_size = board_size
        self.params = {}
        self.players_data = []

    # ------------------------------------------------------------------
    # Estructura del tablero
    # ------------------------------------------------------------------
    def draw_board(self):
        self.canvas.delete("all")
        self.canvas.configure(bg=WOOD_DARK)

        margin = max(12, int(self.board_size * 0.018))
        board = self.board_size - 2 * margin
        corner = int(round(board * 0.145))
        side = board - 2 * corner
        square = side / 9

        self.params = {
            "margin": margin, "board": board,
            "corner": corner, "pw": square,
        }

        self._draw_wood_frame(margin, board)
        self._draw_paper(margin, board)
        self._draw_squares()
        self._draw_center()
        self.canvas.create_rectangle(
            margin, margin, margin + board, margin + board,
            outline=INK, width=2,
        )

    def _draw_wood_frame(self, margin, board):
        size = self.board_size
        self.canvas.create_rectangle(
            0, 0, size, size, fill=WOOD_DARK, outline="")
        self.canvas.create_rectangle(
            4, 4, size - 4, size - 4, fill=WOOD, outline=WOOD_LIGHT, width=2)
        self.canvas.create_rectangle(
            9, 9, size - 9, size - 9, fill=WOOD_DARK, outline="#0D0705",
            width=1)
        self.canvas.create_rectangle(
            margin - 4, margin - 4, margin + board + 4, margin + board + 4,
            outline=GOLD_DARK, width=1)

    def _draw_paper(self, margin, board):
        # Sombra y hoja de papel.
        self.canvas.create_rectangle(
            margin + 5, margin + 5, margin + board + 5, margin + board + 5,
            fill="#120A06", outline="")
        self.canvas.create_rectangle(
            margin, margin, margin + board, margin + board,
            fill=PAPER, outline=INK, width=2)
        self.canvas.create_rectangle(
            margin + 4, margin + 4, margin + board - 4, margin + board - 4,
            outline=CREAM_DARK, width=1)

    def _square_coords(self, pos):
        m = self.params["margin"]
        b = self.params["board"]
        c = self.params["corner"]
        p = self.params["pw"]
        if pos == 0:
            return m + b - c, m + b - c, c, c
        if 1 <= pos <= 9:
            return m + c + (9 - pos) * p, m + b - c, p, c
        if pos == 10:
            return m, m + b - c, c, c
        if 11 <= pos <= 19:
            return m, m + c + (9 - (pos - 10)) * p, c, p
        if pos == 20:
            return m, m, c, c
        if 21 <= pos <= 29:
            return m + c + (pos - 21) * p, m, p, c
        if pos == 30:
            return m + b - c, m, c, c
        if 31 <= pos <= 39:
            return m + b - c, m + c + (pos - 31) * p, c, p
        return m, m, c, c

    def _get_center(self, pos):
        x, y, w, h = self._square_coords(pos)
        return x + w / 2, y + h / 2

    def position_at(self, x, y):
        """Devuelve la casilla que contiene el punto (x, y), o ``None``."""
        if not self.params:
            return None
        for pos in range(40):
            px, py, pw, ph = self._square_coords(pos)
            if px <= x < px + pw and py <= y < py + ph:
                return pos
        return None

    def _side_angle(self, pos):
        if 1 <= pos <= 9:
            return 0
        if 11 <= pos <= 19:
            return 270
        if 21 <= pos <= 29:
            return 180
        if 31 <= pos <= 39:
            return 90
        return 0

    def _outer_label_pos(self, pos, x, y, w, h, margin=11):
        if 1 <= pos <= 9:
            return x + w / 2, y + h - margin, 0
        if 11 <= pos <= 19:
            return x + margin, y + h / 2, 270
        if 21 <= pos <= 29:
            return x + w / 2, y + margin, 180
        if 31 <= pos <= 39:
            return x + w - margin, y + h / 2, 90
        return x + w / 2, y + h - margin, 0

    # ------------------------------------------------------------------
    # Casillas
    # ------------------------------------------------------------------
    def _draw_squares(self):
        for pos in range(40):
            if pos not in BOARD_PROPERTIES:
                continue
            data = BOARD_PROPERTIES[pos]
            x, y, w, h = self._square_coords(pos)
            if pos in (0, 10, 20, 30):
                self._draw_corner(pos, x, y, w, h, data)
            else:
                self._draw_property_square(pos, x, y, w, h, data)

    def _draw_corner(self, pos, x, y, w, h, data):
        self.canvas.create_rectangle(
            x, y, x + w, y + h, fill=PAPER, outline=INK, width=2)
        self.canvas.create_rectangle(
            x + 4, y + 4, x + w - 4, y + h - 4,
            outline=INK, width=1)
        cx, cy = x + w / 2, y + h / 2

        if pos == 0:
            self.canvas.create_text(
                cx, y + 14, text="SALIDA",
                font=("Georgia", 11, "bold"), fill="#B01E28")
            self.canvas.create_text(
                cx, y + 28, text="$200",
                font=("Georgia", 8, "bold"), fill=TEXT_DARK_GREEN)
            # Flecha roja hacia el tablero.
            self.canvas.create_polygon(
                x + 10, y + h - 23, x + 40, y + h - 34,
                x + 40, y + h - 28, x + 56, y + h - 28,
                x + 56, y + h - 18, x + 40, y + h - 18,
                x + 40, y + h - 12,
                fill="#C0392B", outline="#7A111C", width=1)


        elif pos == 10:
            # Celda de la cárcel.
            cell_x1, cell_y1 = x + 9, y + 20
            cell_x2, cell_y2 = x + w * 0.56, y + h - 10
            self.canvas.create_rectangle(
                cell_x1, cell_y1, cell_x2, cell_y2,
                fill="#E9DFC6", outline=INK, width=1)
            for i in range(1, 4):
                bx = cell_x1 + (cell_x2 - cell_x1) * i / 4
                self.canvas.create_line(
                    bx, cell_y1 + 2, bx, cell_y2 - 2, fill="#5C5140", width=1)
            self.canvas.create_text(
                (cell_x1 + cell_x2) / 2, y + 11, text="CÁRCEL",
                font=("Georgia", 8, "bold"), fill=INK)
            self.canvas.create_text(
                x + w * 0.78, cy - 7, text="SOLO",
                font=("Arial", 7, "bold"), fill=INK_SOFT)
            self.canvas.create_text(
                x + w * 0.78, cy + 6, text="VISITA",
                font=("Arial", 7, "bold"), fill=INK_SOFT)

        elif pos == 20:
            # Coche clásico en miniatura.
            car_x, car_y = cx - 24, cy + 2
            self.canvas.create_polygon(
                car_x + 6, car_y, car_x + 32, car_y,
                car_x + 39, car_y + 12, car_x + 46, car_y + 14,
                car_x + 46, car_y + 25, car_x + 2, car_y + 25,
                car_x + 2, car_y + 14, car_x + 9, car_y + 12,
                fill="#2F7D5B", outline=INK, width=1)
            for wheel_x in (car_x + 12, car_x + 36):
                self.canvas.create_oval(
                    wheel_x - 4, car_y + 21, wheel_x + 4, car_y + 29,
                    fill="#241C14", outline=INK)
            self.canvas.create_text(
                cx, cy - 28, text="PARKING",
                font=("Georgia", 10, "bold"), fill=INK)
            self.canvas.create_text(
                cx, cy + 40, text="GRATUITO",
                font=("Arial", 7, "bold"), fill=TEXT_DARK_GREEN)

        elif pos == 30:
            # Esposas.
            self.canvas.create_oval(
                cx - 24, cy - 12, cx - 4, cy + 8,
                outline="#9E9E9E", width=4)
            self.canvas.create_oval(
                cx + 4, cy - 12, cx + 24, cy + 8,
                outline="#9E9E9E", width=4)
            self.canvas.create_line(
                cx - 4, cy - 2, cx + 4, cy - 2,
                fill="#9E9E9E", width=4)
            self.canvas.create_text(
                cx, cy - 32, text="IR A",
                font=("Georgia", 9, "bold"), fill="#B01E28")
            self.canvas.create_text(
                cx, cy + 24, text="LA CÁRCEL",
                font=("Georgia", 9, "bold"), fill="#B01E28")

    def _draw_property_square(self, pos, x, y, w, h, data):
        stype = data["type"]
        self.canvas.create_rectangle(
            x, y, x + w, y + h, fill=PAPER, outline=INK, width=1)

        bar = max(14, int(min(w, h) * 0.20))
        if stype == "street":
            color = PROPERTY_COLORS.get(data.get("color", "white"), "#CCC")
            self._draw_color_bar(pos, x, y, w, h, color, bar)
            self._draw_special_icon(pos, x, y, w, h, data, bar)
            self._draw_square_label(pos, x, y, w, h, data, bar)
        elif stype == "railroad":
            self._draw_color_bar(pos, x, y, w, h, BG_RAILROAD, bar)
            self._draw_special_icon(pos, x, y, w, h, data, bar)
            self._draw_square_label(pos, x, y, w, h, data, bar)
        elif stype == "utility":
            self._draw_color_bar(pos, x, y, w, h, BG_UTILITY, bar)
            self._draw_special_icon(pos, x, y, w, h, data, bar)
            self._draw_square_label(pos, x, y, w, h, data, bar)
        elif stype == "chance":
            self._draw_card_square(pos, x, y, w, h, "SUERTE", "?",
                                   "#D97706", "#FDF3E3")
        elif stype == "community_chest":
            self._draw_chest_square(pos, x, y, w, h)
        elif stype == "tax":
            self._draw_tax_square(pos, x, y, w, h, data)

    def _draw_color_bar(self, pos, x, y, w, h, color, bar):
        tag = f"color_bar_{pos}"
        if 1 <= pos <= 9:
            coords = (x, y, x + w, y + bar)
        elif 11 <= pos <= 19:
            coords = (x + w - bar, y, x + w, y + h)
        elif 21 <= pos <= 29:
            coords = (x, y + h - bar, x + w, y + h)
        elif 31 <= pos <= 39:
            coords = (x, y, x + bar, y + h)
        else:
            return
        self.canvas.create_rectangle(
            *coords, fill=color, outline=INK, width=1, tags=tag)
        # Brillo interior del color.
        if 1 <= pos <= 9:
            self.canvas.create_line(
                coords[0] + 2, coords[1] + 2, coords[2] - 2, coords[1] + 2,
                fill="#FFFFFF", width=1, stipple="gray50")
        elif 21 <= pos <= 29:
            self.canvas.create_line(
                coords[0] + 2, coords[3] - 2, coords[2] - 2, coords[3] - 2,
                fill="#FFFFFF", width=1, stipple="gray50")

    def _draw_card_square(self, pos, x, y, w, h, label, symbol, color, tint):
        self.canvas.create_rectangle(
            x + 3, y + 3, x + w - 3, y + h - 3,
            fill=tint, outline=color, width=1)
        cx, cy = x + w / 2, y + h / 2
        self.canvas.create_oval(
            cx - 13, cy - 18, cx + 13, cy + 8,
            outline=color, width=1)
        angle = self._side_angle(pos)
        self.canvas.create_text(
            cx, cy - 5, text=symbol, angle=angle,
            font=("Georgia", 17, "bold"), fill=color, tags=f"icon_{pos}")
        lx, ly, langle = self._outer_label_pos(pos, x, y, w, h, 10)
        self.canvas.create_text(
            lx, ly, text=label, angle=langle,
            font=("Arial", 6, "bold"), fill=color)

    def _draw_chest_square(self, pos, x, y, w, h):
        color = "#2C5F9E"
        self.canvas.create_rectangle(
            x + 3, y + 3, x + w - 3, y + h - 3,
            fill="#EEF3FA", outline=color, width=1)
        cx, cy = x + w / 2, y + h / 2
        # Baúl.
        self.canvas.create_rectangle(
            cx - 14, cy - 11, cx + 14, cy + 10,
            fill="#4A7FBC", outline=INK, width=1, tags=f"icon_{pos}")
        self.canvas.create_rectangle(
            cx - 14, cy - 11, cx + 14, cy - 4,
            fill="#2C5F9E", outline=INK, width=1, tags=f"icon_{pos}")
        self.canvas.create_rectangle(
            cx - 3, cy - 6, cx + 3, cy + 2,
            fill=GOLD_LIGHT, outline=INK, width=1, tags=f"icon_{pos}")
        lx, ly, langle = self._outer_label_pos(pos, x, y, w, h, 10)
        self.canvas.create_text(
            lx, ly, text="CAJA", angle=langle,
            font=("Arial", 6, "bold"), fill=color)

    def _draw_tax_square(self, pos, x, y, w, h, data):
        name = self._format_name(data["name"])
        cx, cy = x + w / 2, y + h / 2
        self.canvas.create_oval(
            cx - 12, cy - 18, cx + 12, cy + 6,
            fill=GOLD_LIGHT, outline=GOLD_DARK, width=2, tags=f"icon_{pos}")
        angle = self._side_angle(pos)
        self.canvas.create_text(
            cx, cy - 6, text="$", angle=angle,
            font=("Georgia", 14, "bold"), fill=INK, tags=f"icon_{pos}")
        lx, ly, langle = self._outer_label_pos(pos, x, y, w, h, 10)
        self.canvas.create_text(
            lx, ly, text=name, angle=langle,
            font=("Arial", 6, "bold"), fill=INK, width=w - 6,
            justify=tk.CENTER)

    def _draw_square_label(self, pos, x, y, w, h, data, bar):
        stype = data["type"]
        label = self._format_name(data["name"])

        if 1 <= pos <= 9:
            tx, ty = x + w / 2, y + bar + (h - bar) / 2 - 4
            angle, tw = 0, w - 4
        elif 11 <= pos <= 19:
            tx, ty = x + (w - bar) / 2, y + h / 2
            angle, tw = 270, h - 4
        elif 21 <= pos <= 29:
            tx, ty = x + w / 2, y + (h - bar) / 2 + 4
            angle, tw = 180, w - 4
        elif 31 <= pos <= 39:
            tx, ty = x + bar + (w - bar) / 2, y + h / 2
            angle, tw = 90, h - 4
        else:
            return

        font_size = 7 if stype == "street" else 7
        self.canvas.create_text(
            tx, ty, text=label,
            font=("Arial", font_size, "bold"),
            fill=INK, width=tw, justify=tk.CENTER, angle=angle)

        if "price" in data and stype in ("street", "railroad", "utility"):
            price = data["price"]
            if 1 <= pos <= 9:
                px, py, pa = x + w / 2, y + h - 8, 0
            elif 11 <= pos <= 19:
                px, py, pa = x + 8, y + h / 2, 270
            elif 21 <= pos <= 29:
                px, py, pa = x + w / 2, y + 8, 180
            else:
                px, py, pa = x + w - 8, y + h / 2, 90
            self.canvas.create_text(
                px, py, text=f"${price}",
                font=("Arial", 6, "bold"), fill=TEXT_DARK_GREEN, angle=pa)

    def _draw_special_icon(self, pos, x, y, w, h, data, bar):
        stype = data["type"]
        if stype not in ("railroad", "utility"):
            return
        if 1 <= pos <= 9:
            cx, cy = x + w / 2, y + bar / 2
        elif 11 <= pos <= 19:
            cx, cy = x + w - bar / 2, y + h / 2
        elif 21 <= pos <= 29:
            cx, cy = x + w / 2, y + h - bar / 2
        else:
            cx, cy = x + bar / 2, y + h / 2

        tag = f"icon_{pos}"
        if stype == "railroad":
            self.canvas.create_rectangle(
                cx - 7, cy - 2, cx + 5, cy + 3,
                fill="#E8D9B0", outline=INK, width=1, tags=tag)
            self.canvas.create_rectangle(
                cx + 1, cy - 5, cx + 6, cy - 1,
                fill="#E8D9B0", outline=INK, width=1, tags=tag)
            self.canvas.create_rectangle(
                cx - 4, cy - 5, cx - 2, cy - 2,
                fill=INK, outline=INK, width=1, tags=tag)
            self.canvas.create_oval(
                cx - 5, cy + 2, cx - 1, cy + 6,
                fill=INK, outline=INK, tags=tag)
            self.canvas.create_oval(
                cx + 1, cy + 2, cx + 5, cy + 6,
                fill=INK, outline=INK, tags=tag)
        else:
            self.canvas.create_oval(
                cx - 4, cy - 6, cx + 4, cy + 1,
                fill="#FFF3C4", outline=INK, width=1, tags=tag)
            self.canvas.create_rectangle(
                cx - 3, cy + 1, cx + 3, cy + 4,
                fill="#C9A227", outline=INK, width=1, tags=tag)
            self.canvas.create_rectangle(
                cx - 2, cy + 4, cx + 2, cy + 6,
                fill=INK, outline=INK, width=1, tags=tag)

    def _format_name(self, name):
        parts = {
            "Avenida Mediterráneo": "MEDITERRÁNEO",
            "Avenida Báltico": "BÁLTICO",
            "Avenida Oriental": "ORIENTAL",
            "Avenida Vermont": "VERMONT",
            "Avenida Connecticut": "CONNECTICUT",
            "Avenida San Carlos": "SAN\nCARLOS",
            "Avenida Estados": "ESTADOS",
            "Avenida Virginia": "VIRGINIA",
            "Avenida Santiago": "SANTIAGO",
            "Avenida Tennessee": "TENNESSEE",
            "Avenida Nueva York": "NUEVA\nYORK",
            "Avenida Kentucky": "KENTUCKY",
            "Avenida Indiana": "INDIANA",
            "Avenida Illinois": "ILLINOIS",
            "Avenida Atlántico": "ATLÁNTICO",
            "Avenida Ventnor": "VENTNOR",
            "Avenida Marvin Gardens": "MARVIN\nGARDENS",
            "Avenida Pacífico": "PACÍFICO",
            "Avenida Carolina del Norte": "CAROLINA\nNORTE",
            "Avenida Pennsylvania": "PENNSYLVANIA",
            "Park Place": "PARK\nPLACE",
            "Boardwalk": "BOARDWALK",
            "Ferrocarril Reading": "READING\nRR",
            "Ferrocarril Pennsylvania": "PENN\nRR",
            "Ferrocarril B&O": "B&O\nRR",
            "Ferrocarril Short Line": "SHORT\nLINE",
            "Compañía Eléctrica": "ELÉCTRICA",
            "Compañía de Agua": "AGUA",
            "Impuesto sobre la Renta": "RENTA\n$200",
            "Impuesto de Lujo": "LUJO\n$100",
        }
        return parts.get(name, name.upper())

    # ------------------------------------------------------------------
    # Centro del tablero
    # ------------------------------------------------------------------
    def _draw_center(self):
        m = self.params["margin"]
        b = self.params["board"]
        cx, cy = m + b / 2, m + b / 2

        outer = b * 0.62
        self.canvas.create_rectangle(
            cx - outer / 2, cy - outer / 2,
            cx + outer / 2, cy + outer / 2,
            fill=CREAM, outline=INK, width=3)
        self.canvas.create_rectangle(
            cx - outer / 2 + 7, cy - outer / 2 + 7,
            cx + outer / 2 - 7, cy + outer / 2 - 7,
            fill=PAPER, outline=GOLD_DARK, width=1)
        self.canvas.create_rectangle(
            cx - outer / 2 + 11, cy - outer / 2 + 11,
            cx + outer / 2 - 11, cy + outer / 2 - 11,
            outline=CREAM_DARK, width=1)

        # Logotipo con sombra dorada.
        title_y = cy - outer * 0.27
        self.canvas.create_text(
            cx + 2, title_y + 2, text="MONOPOLY",
            font=("Georgia", 36, "bold"), fill=GOLD_DARK)
        self.canvas.create_text(
            cx, title_y, text="MONOPOLY",
            font=("Georgia", 36, "bold"), fill="#B01E28")
        self.canvas.create_text(
            cx, title_y + 31, text="M O N I P O L I A G E N T",
            font=("Georgia", 8, "bold"), fill=INK)

        self.canvas.create_line(
            cx - 104, title_y + 46, cx - 14, title_y + 46,
            fill=GOLD_DARK, width=1)
        self.canvas.create_line(
            cx + 14, title_y + 46, cx + 104, title_y + 46,
            fill=GOLD_DARK, width=1)
        self.canvas.create_polygon(
            cx, title_y + 41, cx + 5, title_y + 46, cx, title_y + 51,
            cx - 5, title_y + 46, fill=GOLD_DARK, outline="")

        self.canvas.create_text(
            cx, title_y + 62, text="EL JUEGO DE LA FORTUNA Y LA IA",
            font=("Georgia", 8, "italic"), fill=INK_SOFT)

        self._draw_decks(cx, cy + outer * 0.04, outer)
        self._draw_money_legend(cx, cy + outer * 0.34)

    def _draw_decks(self, cx, cy, outer):
        deck_w, deck_h = 64, 88
        gap = 46
        for index, (label, symbol, color, tint) in enumerate((
            ("SUERTE", "?", "#D97706", "#FDF3E3"),
            ("CAJA DE\nCOMUNIDAD", "▣", "#2C5F9E", "#EEF3FA"),
        )):
            x = cx - deck_w - gap / 2 + index * (deck_w + gap)
            for offset in (6, 4, 2):
                self.canvas.create_rectangle(
                    x + offset, cy + offset,
                    x + deck_w + offset, cy + deck_h + offset,
                    fill=color, outline=INK, width=1)
            self.canvas.create_rectangle(
                x, cy, x + deck_w, cy + deck_h,
                fill=tint, outline=INK, width=1)
            self.canvas.create_text(
                x + deck_w / 2, cy + 27, text=symbol,
                font=("Georgia", 24, "bold"), fill=color)
            self.canvas.create_text(
                x + deck_w / 2, cy + 58, text=label,
                font=("Arial", 6, "bold"), fill=color,
                width=deck_w - 6, justify=tk.CENTER)

    def _draw_money_legend(self, cx, cy):
        self.canvas.create_text(
            cx, cy - 12, text="BILLETES DEL BANCO",
            font=("Georgia", 7, "bold"), fill=INK_SOFT)
        bill_w, bill_h, gap = 36, 16, 5
        total = len(MONEY_BILLS) * bill_w + (len(MONEY_BILLS) - 1) * gap
        left = cx - total / 2
        for index, (value, color) in enumerate(MONEY_BILLS):
            x = left + index * (bill_w + gap)
            self.canvas.create_rectangle(
                x, cy, x + bill_w, cy + bill_h,
                fill=color, outline=INK, width=1)
            self.canvas.create_rectangle(
                x + 3, cy + 3, x + bill_w - 3, cy + bill_h - 3,
                outline="#FFFDF6", width=1)
            text_color = INK if value in (1, 10, 100) else "#FFFDF6"
            self.canvas.create_text(
                x + bill_w / 2, cy + bill_h / 2, text=f"${value}",
                font=("Arial", 6, "bold"), fill=text_color)

    # ------------------------------------------------------------------
    # Fichas, casas y propietarios
    # ------------------------------------------------------------------
    def draw_players(self, players, get_color_fn=None, get_jail_fn=None):
        self.canvas.delete("player")
        self.canvas.delete("player_label")
        active = [p for p in players if not getattr(p, "bankrupt", False)]
        count = len(active)
        if count == 0:
            return

        if count == 1:
            size, cols = 22, 1
        elif count <= 4:
            size, cols = 19, 2
        elif count <= 6:
            size, cols = 16, 3
        else:
            size, cols = 12, 4
        rows = (count + cols - 1) // cols
        step = size + 2

        for index, player in enumerate(active):
            sq_x, sq_y, sq_w, sq_h = self._square_coords(player.position)
            cx, cy = self._get_center(player.position)
            row, col = divmod(index, cols)
            off_x = (col - (cols - 1) / 2) * step - size / 2
            off_y = (row - (rows - 1) / 2) * step - size / 2
            left = min(max(cx + off_x, sq_x + 2), sq_x + sq_w - size - 2)
            top = min(max(cy + off_y, sq_y + 2), sq_y + sq_h - size - 2)
            color = get_color_fn(player) if get_color_fn else player_hex(
                getattr(player, "color", "blue"))
            in_jail = get_jail_fn(player) if get_jail_fn else getattr(
                player, "in_jail", False)

            # Ficha tipo corona de juego: aro de color, centro marfil.
            self.canvas.create_oval(
                left + 1.5, top + 2, left + size + 1.5, top + size + 2,
                fill="#2B2419", outline="", tags="player")
            self.canvas.create_oval(
                left, top, left + size, top + size,
                fill=color, outline="#FFF8E7", width=2, tags="player")
            inset = size * 0.26
            self.canvas.create_oval(
                left + inset, top + inset,
                left + size - inset, top + size - inset,
                fill=CREAM, outline="", tags="player_label")
            initial = (getattr(player, "name", "?") or "?")[0].upper()
            label = "J" if in_jail else initial
            self.canvas.create_text(
                left + size / 2, top + size / 2 + 0.5,
                text=label,
                font=("Arial", max(6, int(size * 0.46)), "bold"),
                fill=INK, tags="player_label")

    def draw_houses(self, position, houses):
        x, y, w, h = self._square_coords(position)
        bar = max(14, int(min(w, h) * 0.20))
        if houses >= 5:
            self._draw_hotel(position, x, y, w, h, bar)
        else:
            for index in range(houses):
                self._draw_house(position, x, y, w, h, bar, index)

    def _house_origin(self, pos, x, y, w, h, bar, index):
        if 1 <= pos <= 9:
            return x + 4 + index * 10, y + 3
        if 11 <= pos <= 19:
            return x + w - bar + 3, y + 4 + index * 10
        if 21 <= pos <= 29:
            return x + 4 + index * 10, y + h - bar + 3
        return x + 3, y + 4 + index * 10

    def _draw_house(self, pos, x, y, w, h, bar, index):
        px, py = self._house_origin(pos, x, y, w, h, bar, index)
        self.canvas.create_rectangle(
            px, py + 4, px + 7, py + 10,
            fill="#1E7A4A", outline="#0B3B2E", width=1, tags="house")
        self.canvas.create_polygon(
            px - 1, py + 5, px + 3.5, py, px + 8, py + 5,
            fill="#2F9E62", outline="#0B3B2E", width=1, tags="house")

    def _draw_hotel(self, pos, x, y, w, h, bar):
        px, py = self._house_origin(pos, x, y, w, h, bar, 0)
        self.canvas.create_rectangle(
            px, py + 4, px + 13, py + 12,
            fill="#B01E28", outline="#6E1018", width=1, tags="house")
        self.canvas.create_polygon(
            px - 1, py + 5, px + 6.5, py - 1, px + 14, py + 5,
            fill="#D64545", outline="#6E1018", width=1, tags="house")
        self.canvas.create_rectangle(
            px + 5, py + 8, px + 8, py + 12,
            fill=GOLD_LIGHT, outline="#6E1018", width=1, tags="house")

    def draw_owner_indicator(self, position, owner_color):
        x, y, w, h = self._square_coords(position)
        tag = f"owner_{position}"
        self.canvas.delete(tag)
        self.canvas.create_rectangle(
            x + 2, y + 2, x + w - 2, y + h - 2,
            outline=owner_color, width=2, tags=(tag, "owner_mark"))

        # Ficha de "vendido" en la esquina exterior de la casilla.
        if 1 <= position <= 9:
            dot_x, dot_y = x + w - 8, y + h - 8
        elif 11 <= position <= 19:
            dot_x, dot_y = x + 8, y + h - 8
        elif 21 <= position <= 29:
            dot_x, dot_y = x + 8, y + 8
        elif 31 <= position <= 39:
            dot_x, dot_y = x + w - 8, y + 8
        else:
            return
        self.canvas.create_oval(
            dot_x - 4, dot_y - 4, dot_x + 4, dot_y + 4,
            fill=owner_color, outline="#FFF8E7", width=1,
            tags=(tag, "owner_mark"))
