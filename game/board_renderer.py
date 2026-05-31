import tkinter as tk
from game_data import BOARD_PROPERTIES, PROPERTY_COLORS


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
            outline="#1a5c2a", width=4, fill="#e8e0c8"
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
        name = data["name"]
        fill = "#e8e0c8"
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
                2 * x + w / 3, y + 10, 2 * x + w / 3, y + h - 10,
                fill="#444", width=2
            )
            self.canvas.create_text(
                cx + w / 4, cy, text="CÁRCEL",
                font=("Arial", 8, "bold"), fill="black"
            )
            self.canvas.create_text(
                cx - w / 4, cy, text="VISITA",
                font=("Arial", 8), fill="#555"
            )

        elif pos == 20:
            self.canvas.create_text(
                cx, cy - 10, text="PARKING",
                font=("Arial", 10, "bold"), fill="black"
            )
            self.canvas.create_text(
                cx, cy + 10, text="GRATUITO",
                font=("Arial", 8), fill="#006400"
            )

        elif pos == 30:
            self.canvas.create_text(
                cx, cy - h * 0.20, text="IR A",
                font=("Arial", 9, "bold"), fill="black"
            )
            self.canvas.create_text(
                cx, cy, text="LA",
                font=("Arial", 9, "bold"), fill="black"
            )
            self.canvas.create_text(
                cx, cy + h * 0.20, text="CÁRCEL",
                font=("Arial", 9, "bold"), fill="#CC0000"
            )

    def _draw_property_square(self, pos, x, y, w, h, data):
        fill = "white"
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
                x, y, x + w, y + h, fill="#F5F5F5", outline="black", width=1
            )
            self._draw_color_bar(pos, x, y, w, h, "#2C3E50", color_bar)
        elif stype == "utility":
            self._draw_color_bar(pos, x, y, w, h, "#00838F", color_bar)
        elif stype == "chance":
            self.canvas.create_rectangle(
                x, y, x + w, y + h, fill="#FF8C00", outline="black", width=1
            )
            self.canvas.create_text(
                x + w / 2, y + h / 2, text="?",
                font=("Arial", 14, "bold"), fill="white"
            )
            return
        elif stype == "community_chest":
            self.canvas.create_rectangle(
                x, y, x + w, y + h, fill="#4A90D9", outline="black", width=1
            )
            self.canvas.create_text(
                x + w / 2, y + h / 2, text="$$",
                font=("Arial", 12, "bold"), fill="white"
            )
            return
        elif stype == "tax":
            fill = "#FFD700"
            self.canvas.create_rectangle(
                x, y, x + w, y + h, fill=fill, outline="black", width=1
            )

        self._draw_square_label(pos, x, y, w, h, data)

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
            angle, tw = 90, h - 4
        elif 21 <= pos <= 29:
            tx, ty = x + w / 2, y + (h - cb) / 2
            angle, tw = 180, w - 4
        elif 31 <= pos <= 39:
            tx, ty = x + cb + (w - cb) / 2, y + h / 2
            angle, tw = 270, h - 4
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
                px, py, pa = x + w - 8, y + h / 2, 90
            elif 21 <= pos <= 29:
                px, py, pa = x + w / 2, y + 8, 180
            elif 31 <= pos <= 39:
                px, py, pa = x + 8, y + h / 2, 270
            else:
                return
            self.canvas.create_text(
                px, py, text=f"${price}",
                font=("Arial", 6, "bold"), fill="#333", angle=pa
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
            fill="#e8e0c8", outline="black", width=3
        )

        inner = outer * 0.85
        self.canvas.create_rectangle(
            cx - inner / 2, cy - inner / 2,
            cx + inner / 2, cy + inner / 2,
            fill="white", outline="black", width=2
        )

        self.canvas.create_text(
            cx, cy - 55, text="MONOPOLY",
            font=("Arial", 28, "bold"), fill="#CC0000"
        )

        self.canvas.create_text(
            cx, cy - 20, text="MONIPOLIAGENT",
            font=("Arial", 10, "bold"), fill="#333"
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
            font=("Arial", 14, "bold"), fill="#006400"
        )

    def draw_players(self, players, get_color_fn=None, get_jail_fn=None):
        self.canvas.delete("player")
        for i, player in enumerate(players):
            if getattr(player, 'bankrupt', False):
                continue
            x, y = self._get_center(player.position)
            off = i * 8
            color = get_color_fn(player) if get_color_fn else getattr(
                player, 'color', 'blue')
            in_jail = get_jail_fn(player) if get_jail_fn else getattr(
                player, 'in_jail', False)

            self.canvas.create_oval(
                x + off + 2, y + off + 2,
                x + off + 17, y + off + 17,
                fill="#666", outline="", tags="player"
            )
            self.canvas.create_oval(
                x + off, y + off,
                x + off + 15, y + off + 15,
                fill=color, outline="black", width=2, tags="player"
            )
            if in_jail:
                self.canvas.create_text(
                    x + off + 7, y + off + 7, text="J",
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
            cx, cy = x + w / 2, y + h - 18
        elif 11 <= position <= 19:
            cx, cy = x + w - 18, y + h / 2
        elif 21 <= position <= 29:
            cx, cy = x + w / 2, y + 18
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
        self.canvas.itemconfig(f"color_bar_{position}", fill=owner_color)
