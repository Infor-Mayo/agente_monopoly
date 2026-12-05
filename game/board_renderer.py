import tkinter as tk

from .data import BOARD_PROPERTIES, PROPERTY_COLORS
from .ui_theme import (
    BG_BOARD,
    BG_CARD_CHANCE,
    BG_CARD_COMMUNITY,
    BG_CARD_TAX,
    BG_PARCHMENT,
    BG_RAILROAD,
    BG_UTILITY,
    BG_WHITE,
    TEXT_DARK,
    TEXT_DARK_GREEN,
)


class BoardRenderer:
    def __init__(self, canvas, board_size=750):
        self.canvas = canvas
        self.board_size = board_size
        self.params = {}
        self.players_data = []

    def draw_board(self):
        self.canvas.delete("all")
        MARGIN = 10
        BOARD = self.board_size - 2 * MARGIN
        CORNER = int(BOARD * 0.15)
        SIDE = BOARD - 2 * CORNER
        PW = SIDE / 9

        self.params = {
            'margin': MARGIN, 'board': BOARD,
            'corner': CORNER, 'pw': PW
        }

        self.canvas.create_rectangle(
            MARGIN, MARGIN, MARGIN + BOARD, MARGIN + BOARD,
            outline="#1a5c2a", width=4, fill=BG_PARCHMENT
        )

        self._draw_squares()
        self._draw_center()

    def _square_coords(self, pos):
        M = self.params['margin']
        B = self.params['board']
        C = self.params['corner']
        P = self.params['pw']
        if pos == 0:
            return M + B - C, M + B - C, C, C
        if 1 <= pos <= 9:
            return M + C + (9 - pos) * P, M + B - C, P, C
        if pos == 10:
            return M, M + B - C, C, C
        if 11 <= pos <= 19:
            return M, M + C + (9 - (pos - 10)) * P, C, P
        if pos == 20:
            return M, M, C, C
        if 21 <= pos <= 29:
            return M + C + (pos - 21) * P, M, P, C
        if pos == 30:
            return M + B - C, M, C, C
        if 31 <= pos <= 39:
            return M + B - C, M + C + (pos - 31) * P, C, P
        return M, M, C, C

    def _get_center(self, pos):
        x, y, w, h = self._square_coords(pos)
        return x + w / 2, y + h / 2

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
        fill = BG_PARCHMENT
        self.canvas.create_rectangle(
            x, y, x + w, y + h, fill=fill, outline="black", width=3
        )

        cx, cy = x + w / 2, y + h / 2

        if pos == 0:
            triangle = [
                cx, y + h - 10,
                cx - w / 3, y + 10,
                cx + w / 3, y + 10
            ]
            self.canvas.create_polygon(
                triangle, fill="#FF4444", outline="darkred", width=2
            )
            self.canvas.create_text(
                cx, cy + h * 0.15, text="SALIDA",
                font=("Arial", 10, "bold"), fill="black"
            )
            self.canvas.create_text(
                cx, cy + h * 0.30, text="$200",
                font=("Arial", 9), fill="#006400"
            )

        elif pos == 10:
            self.canvas.create_rectangle(
                x + 5, y + 5, x + w - 5, y + h - 5,
                outline="#444", width=2, fill=None
            )
            self.canvas.create_line(
                x + w / 3, y + 10, x + w / 3, y + h - 10, fill="#444", width=2
            )
            self.canvas.create_line(
                x + 2 * w / 3, y + 10, x + 2 * w / 3, y + h - 10,
                fill="#444", width=2
            )
            self.canvas.create_text(
                cx, cy, text="🔒",
                font=("Arial", 14), fill="black"
            )
            self.canvas.create_text(
                cx + w / 3, cy, text="CÁRCEL",
                font=("Arial", 8, "bold"), fill="black"
            )
            self.canvas.create_text(
                cx - w / 3, cy, text="VISITA",
                font=("Arial", 7), fill="#555"
            )

        elif pos == 20:
            self.canvas.create_text(
                cx, cy - 20, text="🅿️",
                font=("Arial", 18), fill="black"
            )
            self.canvas.create_text(
                cx, cy, text="PARKING",
                font=("Arial", 10, "bold"), fill="black"
            )
            self.canvas.create_text(
                cx, cy + 15, text="GRATUITO",
                font=("Arial", 8), fill="#006400"
            )

        elif pos == 30:
            self.canvas.create_text(
                cx, cy - h * 0.25, text="⛓️",
                font=("Arial", 14), fill="black"
            )
            self.canvas.create_text(
                cx, cy - h * 0.10, text="IR A",
                font=("Arial", 9, "bold"), fill="black"
            )
            self.canvas.create_text(
                cx, cy + h * 0.05, text="LA",
                font=("Arial", 9, "bold"), fill="black"
            )
            self.canvas.create_text(
                cx, cy + h * 0.20, text="CÁRCEL",
                font=("Arial", 9, "bold"), fill="#CC0000"
            )

    def _draw_property_square(self, pos, x, y, w, h, data):
        fill = BG_WHITE
        self.canvas.create_rectangle(
            x, y, x + w, y + h, fill=fill, outline="black", width=1
        )

        stype = data["type"]
        color_bar = 15
        bar_fill = None
        if stype == "street":
            bar_fill = PROPERTY_COLORS.get(data.get("color", "white"), "#CCC")
            self._draw_color_bar(pos, x, y, w, h, bar_fill, color_bar)
        elif stype == "railroad":
            self.canvas.create_rectangle(
                x, y, x + w, y + h, fill=BG_BOARD, outline="black", width=1
            )
            self._draw_color_bar(pos, x, y, w, h, BG_RAILROAD, color_bar)
        elif stype == "utility":
            self._draw_color_bar(pos, x, y, w, h, BG_UTILITY, color_bar)
        elif stype == "chance":
            self.canvas.create_rectangle(
                x, y, x + w, y + h, fill=BG_CARD_CHANCE, outline="black", width=1
            )
            cx, cy = self._get_center(pos)
            self.canvas.create_text(
                cx, cy, text="❓",
                font=("Arial", 14), fill="white"
            )
            return
        elif stype == "community_chest":
            self.canvas.create_rectangle(
                x, y, x + w, y + h, fill=BG_CARD_COMMUNITY, outline="black", width=1
            )
            cx, cy = self._get_center(pos)
            self.canvas.create_text(
                cx, cy, text="📦",
                font=("Arial", 14), fill="white"
            )
            return
        elif stype == "tax":
            fill = BG_CARD_TAX
            self.canvas.create_rectangle(
                x, y, x + w, y + h, fill=fill, outline="black", width=1
            )

        self._draw_square_label(pos, x, y, w, h, data)
        self._draw_special_icon(pos, x, y, w, h, data)

    def _draw_color_bar(self, pos, x, y, w, h, color, bar_w):
        tag = f"color_bar_{pos}"
        if 1 <= pos <= 9:
            self.canvas.create_rectangle(
                x, y, x + w, y + bar_w,
                fill=color, outline="black", width=1,
                tags=tag
            )
        elif 11 <= pos <= 19:
            self.canvas.create_rectangle(
                x + w - bar_w, y, x + w, y + h,
                fill=color, outline="black", width=1,
                tags=tag
            )
        elif 21 <= pos <= 29:
            self.canvas.create_rectangle(
                x, y + h - bar_w, x + w, y + h,
                fill=color, outline="black", width=1,
                tags=tag
            )
        elif 31 <= pos <= 39:
            self.canvas.create_rectangle(
                x, y, x + bar_w, y + h,
                fill=color, outline="black", width=1,
                tags=tag
            )

    def _draw_square_label(self, pos, x, y, w, h, data):
        stype = data["type"]
        name = data["name"]
        cb = 15

        if 1 <= pos <= 9:
            tx, ty = x + w / 2, y + cb + (h - cb) / 2
            angle, tw = 0, w - 4
        elif 11 <= pos <= 19:
            tx, ty = x + (w - cb) / 2, y + h / 2
            angle, tw = 270, h - 4
        elif 21 <= pos <= 29:
            tx, ty = x + w / 2, y + (h - cb) / 2
            angle, tw = 180, w - 4
        elif 31 <= pos <= 39:
            tx, ty = x + cb + (w - cb) / 2, y + h / 2
            angle, tw = 90, h - 4
        else:
            return

        label = self._format_name(name)
        fs = 8 if stype == "street" else 7

        self.canvas.create_text(
            tx, ty, text=label,
            font=("Arial", fs, "bold"),
            width=tw, justify=tk.CENTER, angle=angle
        )

        if "price" in data and stype in ("street", "railroad", "utility"):
            price = data["price"]
            if 1 <= pos <= 9:
                px, py, pa = x + w / 2, y + h - 8, 0
            elif 11 <= pos <= 19:
                px, py, pa = x + w - 8, y + h / 2, 270
            elif 21 <= pos <= 29:
                px, py, pa = x + w / 2, y + 8, 180
            elif 31 <= pos <= 39:
                px, py, pa = x + 8, y + h / 2, 90
            else:
                return
            self.canvas.create_text(
                px, py, text=f"${price}",
                font=("Arial", 6, "bold"), fill=TEXT_DARK, angle=pa
            )

    def _draw_special_icon(self, pos, x, y, w, h, data):
        stype = data["type"]
        if stype not in ("railroad", "utility"):
            return

        icon = "🚂" if stype == "railroad" else "💡"
        # El icono va en la franja de color, en el borde opuesto al precio,
        # para no superponerse con el nombre de la casilla.
        if 1 <= pos <= 9:
            cx, cy = x + w / 2, y + 10
        elif 11 <= pos <= 19:
            cx, cy = x + 10, y + h / 2
        elif 21 <= pos <= 29:
            cx, cy = x + w / 2, y + h - 10
        elif 31 <= pos <= 39:
            cx, cy = x + w - 10, y + h / 2
        else:
            return

        self.canvas.create_text(
            cx, cy, text=icon,
            font=("Arial", 13), angle=0,
            tags=f"icon_{pos}"
        )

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
        if name in parts:
            return parts[name]
        return name.upper()

    def _draw_center(self):
        M = self.params['margin']
        B = self.params['board']
        cx, cy = M + B / 2, M + B / 2

        outer = min(B, B) * 0.58
        self.canvas.create_rectangle(
            cx - outer / 2, cy - outer / 2,
            cx + outer / 2, cy + outer / 2,
            fill=BG_PARCHMENT, outline="black", width=3
        )

        inner = outer * 0.85
        self.canvas.create_rectangle(
            cx - inner / 2, cy - inner / 2,
            cx + inner / 2, cy + inner / 2,
            fill=BG_WHITE, outline="black", width=2
        )

        self.canvas.create_text(
            cx, cy - 55, text="MONOPOLY",
            font=("Arial", 28, "bold"), fill="#CC0000"
        )

        self.canvas.create_text(
            cx, cy - 20, text="MONIPOLIAGENT",
            font=("Arial", 10, "bold"), fill=TEXT_DARK
        )

        self.canvas.create_line(
            cx - 60, cy - 5, cx + 60, cy - 5, fill="black", width=1
        )

        self.canvas.create_text(
            cx, cy + 10, text="¡EL JUEGO DE LA",
            font=("Arial", 9, "italic"), fill="#555"
        )
        self.canvas.create_text(
            cx, cy + 25, text="FORTUNA Y LA IA!",
            font=("Arial", 9, "italic"), fill="#555"
        )

        self.canvas.create_line(
            cx - 60, cy + 35, cx + 60, cy + 35, fill="black", width=1
        )

        self.canvas.create_text(
            cx, cy + 55, text="$200",
            font=("Arial", 14, "bold"), fill=TEXT_DARK_GREEN
        )

    def draw_players(self, players, get_color_fn=None, get_jail_fn=None):
        self.canvas.delete("player")
        active = [player for player in players
                  if not getattr(player, 'bankrupt', False)]
        count = len(active)
        if count == 0:
            return

        size = 15 if count <= 6 else 11
        cols = count if count <= 2 else (2 if count <= 4 else 3)
        rows = (count + cols - 1) // cols
        step = size + 2

        for index, player in enumerate(active):
            x, y = self._get_center(player.position)
            row, col = divmod(index, cols)
            off_x = (col - (cols - 1) / 2) * step - size / 2
            off_y = (row - (rows - 1) / 2) * step - size / 2
            left, top = x + off_x, y + off_y
            color = get_color_fn(player) if get_color_fn else getattr(
                player, 'color', 'blue')
            in_jail = get_jail_fn(player) if get_jail_fn else getattr(
                player, 'in_jail', False)

            self.canvas.create_oval(
                left + 2, top + 2,
                left + size + 2, top + size + 2,
                fill="#666", outline="", tags="player"
            )
            self.canvas.create_oval(
                left, top,
                left + size, top + size,
                fill=color, outline="black", width=2, tags="player"
            )
            if in_jail:
                self.canvas.create_text(
                    left + size / 2, top + size / 2, text="J",
                    font=("Arial", 7, "bold"), fill="white", tags="player"
                )

    def draw_houses(self, position, houses):
        x, y, w, h = self._square_coords(position)
        if houses == 5:
            self._draw_single_house(position, x, y, w, h, hotel=True)
        else:
            for i in range(houses):
                self._draw_single_house(position, x, y, w, h, i)

    def _draw_single_house(self, pos, x, y, w, h, idx=None, hotel=False):
        if 1 <= pos <= 9:
            px, py = x + 3 + (idx or 0) * 8, y + 2
        elif 11 <= pos <= 19:
            px, py = x + w - 10, y + 3 + (idx or 0) * 8
        elif 21 <= pos <= 29:
            px, py = x + 3 + (idx or 0) * 8, y + h - 10
        elif 31 <= pos <= 39:
            px, py = x + 2, y + 3 + (idx or 0) * 8
        else:
            return

        if hotel:
            self.canvas.create_rectangle(
                px, py, px + 14, py + 14,
                fill="#FF0000", outline="#8B0000", width=2, tags="house"
            )
            self.canvas.create_text(
                px + 7, py + 7, text="H",
                font=("Arial", 9, "bold"), fill="white", tags="house"
            )
        else:
            self.canvas.create_rectangle(
                px, py, px + 6, py + 6,
                fill="#00AA00", outline="#006600", width=1, tags="house"
            )

    def draw_owner_indicator(self, position, owner_color):
        x, y, w, h = self._square_coords(position)
        if 1 <= position <= 9:
            cx, cy = x + w / 2, y + 18
        elif 11 <= position <= 19:
            cx, cy = x + w - 18, y + h / 2
        elif 21 <= position <= 29:
            cx, cy = x + w / 2, y + h - 18
        elif 31 <= position <= 39:
            cx, cy = x + 18, y + h / 2
        else:
            return
        r = 6
        self.canvas.delete(f"owner_{position}")
        self.canvas.create_oval(
            cx - r, cy - r, cx + r, cy + r,
            fill=owner_color, outline="white", width=2,
            tags=f"owner_{position}"
        )
