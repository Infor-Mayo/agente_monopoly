"""Paleta y tokens visuales de MonipoliAgent.

La interfaz imita una mesa de juego de los años 30: fieltro verde profundo,
madera oscura, papel marfil y detalles en latón.  Los nombres antiguos se
mantienen para no romper los módulos que ya los importan.
"""

# ---------------------------------------------------------------------------
# Mesa, madera y papel
# ---------------------------------------------------------------------------
FELT = "#0C3B2E"
FELT_DEEP = "#072A20"
FELT_SOFT = "#124C3A"
FELT_LIGHT = "#175540"
WOOD = "#2E1B12"
WOOD_LIGHT = "#4A2E1E"
WOOD_DARK = "#1B0F09"

GOLD = "#C9A227"
GOLD_LIGHT = "#E7C66B"
GOLD_DARK = "#8C6B14"

CREAM = "#F3E9D0"
CREAM_DARK = "#E4D5B4"
PAPER = "#FAF4E4"
PAPER_ALT = "#F6EDD8"
INK = "#241C14"
INK_SOFT = "#5C5140"

# ---------------------------------------------------------------------------
# Alias históricos
# ---------------------------------------------------------------------------
BG_PRIMARY = FELT
BG_SECONDARY = FELT_SOFT
BG_TERTIARY = "#0F4535"
BG_DARK = FELT_DEEP
BG_DARKER = "#041C15"
BG_MID = "#103F30"
BG_LIGHT = FELT_LIGHT
BG_PARCHMENT = CREAM
BG_CARD_CHANCE = "#D97706"
BG_CARD_COMMUNITY = "#2C5F9E"
BG_CARD_TAX = "#D4A017"
BG_RAILROAD = "#2C3E50"
BG_UTILITY = "#0E7490"
BG_WHITE = "#FFFDF6"
BG_BOARD = PAPER
BG_CREAM = CREAM
BG_FELT = FELT

TEXT_WHITE = "#FFFDF6"
TEXT_GOLD = GOLD_LIGHT
TEXT_DIM = "#B9AE93"
TEXT_DARK = INK
TEXT_BLACK = "#111111"
TEXT_LOG = "#8BE28B"
TEXT_GREEN_BRIGHT = "#7FE0A0"
TEXT_GREEN_LIGHT = "#B7E4C7"
TEXT_RED = "#E05B5B"
TEXT_RED_LIGHT = "#FF8A8A"
TEXT_DARK_GREEN = "#1F6B45"
TEXT_GRAY = "#7A6F5C"
TEXT_GRAY_LIGHT = "#A79A83"

# ---------------------------------------------------------------------------
# Botones
# ---------------------------------------------------------------------------
BTN_GREEN = "#2F7D5B"
BTN_GREEN_HOVER = "#276A4D"
BTN_GOLD = GOLD
BTN_GOLD_HOVER = "#B08A1C"
BTN_ORANGE = "#B7791F"
BTN_ORANGE_HOVER = "#9C6517"
BTN_RED = "#A61B29"
BTN_RED_HOVER = "#871520"
BTN_PURPLE = "#6B3F8C"
BTN_PURPLE_HOVER = "#583272"
BTN_BLUE_GRAY = "#4A5D63"
BTN_BLUE_GRAY_HOVER = "#3B4A4F"
BTN_GRAY = "#6B6252"
BTN_GRAY_HOVER = "#575044"
BTN_BLUE = "#2C5F9E"
BTN_BLUE_HOVER = "#234C80"
BTN_RED_INTENSE = "#C0392B"
BORDER_RED = "#7A111C"
BORDER_GREEN = "#1F5C43"

PLAYER_COLORS = ["red", "blue", "green", "yellow", "purple", "orange",
                 "pink", "brown", "cyan", "magenta"]

# Colores de ficha más ricos que los nombres básicos de Tk.
PLAYER_HEX = {
    "red": "#B83232",
    "blue": "#285C9E",
    "green": "#1E7A4A",
    "yellow": "#C99A12",
    "purple": "#6D3C8C",
    "orange": "#C25E1A",
    "pink": "#B83A73",
    "brown": "#7A5230",
    "cyan": "#167C8C",
    "magenta": "#96308C",
}

# Billetes clásicos: valor y color de la denominación.
MONEY_BILLS = [
    (500, "#E67E22"),
    (100, "#C9A227"),
    (50, "#2C5F9E"),
    (20, "#2E7D5B"),
    (10, "#D4A017"),
    (5, "#C2185B"),
    (1, "#F5EFE0"),
]

# ---------------------------------------------------------------------------
# Tipografía
# ---------------------------------------------------------------------------
FONT_DISPLAY = "Georgia"
FONT_UI = "Segoe UI"
FONT_MONO = "Consolas"
FONT_SYMBOL = "Segoe UI Symbol"

# ---------------------------------------------------------------------------
# Tamaños
# ---------------------------------------------------------------------------
WINDOW_SIZE = "1500x960"
BOARD_SIZE = 800
TRAINING_WINDOW_SIZE = "900x800"
DIALOG_SETUP_SIZE = "760x640"
DIALOG_TRADE_SIZE = "760x620"
DIALOG_AUCTION_SIZE = "580x520"
DIALOG_CARD_SIZE = "520x380"
DIALOG_OPTIONS_SIZE = "540x500"
DIALOG_TRAINING_CONFIG_SIZE = "450x480"
DIALOG_JAIL_SIZE = "470x320"
DIALOG_BUILD_SIZE = "620x500"
DIALOG_MORTGAGE_SIZE = "620x500"
DIALOG_PURCHASE_SIZE = "760x560"
DIALOG_RENT_SIZE = "760x560"
DIALOG_TAX_SIZE = "580x500"
DIALOG_DEED_SIZE = "420x560"


def player_hex(color: str) -> str:
    """Devuelve un color de ficha legible a partir del nombre del jugador."""
    return PLAYER_HEX.get(str(color).lower(), color)


def format_money(amount: int) -> str:
    """Formatea dinero al estilo español: $1.500."""
    amount = int(amount)
    sign = "-" if amount < 0 else ""
    return f"{sign}${abs(amount):,}".replace(",", ".")


def bill_colors(amount: int) -> list:
    """Colores de los billetes más altos que componen ``amount``."""
    remaining = max(0, int(amount))
    colors = []
    for value, color in MONEY_BILLS:
        if remaining >= value:
            colors.append(color)
            remaining %= value
        if len(colors) == 3:
            break
    return colors or [MONEY_BILLS[-1][1]]
