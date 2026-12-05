"""Componentes visuales reutilizables: títulos de propiedad, billetes y dados."""

import customtkinter as ctk

from .data import PROPERTY_COLORS
from .ui_theme import (
    BG_RAILROAD,
    BG_UTILITY,
    CREAM,
    CREAM_DARK,
    FONT_DISPLAY,
    FONT_UI,
    GOLD,
    GOLD_LIGHT,
    INK,
    INK_SOFT,
    PAPER,
    bill_colors,
    format_money,
)


def _font(size, weight="normal", family=FONT_UI):
    return ctk.CTkFont(family=family, size=size, weight=weight)


def property_accent(prop) -> str:
    """Color identificativo de una propiedad (grupo, tren o servicio)."""
    kind = getattr(prop.property_type, "value", str(prop.property_type))
    if kind == "street":
        return PROPERTY_COLORS.get(getattr(prop, "color_group", ""), GOLD)
    if kind == "railroad":
        return BG_RAILROAD
    if kind == "utility":
        return BG_UTILITY
    return GOLD


def _accent_text_color(accent: str) -> str:
    """Texto oscuro sobre fondos claros y claro sobre los oscuros."""
    value = accent.lstrip("#")
    if len(value) != 6:
        return "#FFFDF6"
    try:
        r, g, b = (int(value[i:i + 2], 16) for i in (0, 2, 4))
    except ValueError:
        return "#FFFDF6"
    luminance = 0.299 * r + 0.587 * g + 0.114 * b
    return INK if luminance > 160 else "#FFFDF6"


def deed_rows(prop, owner=None):
    """Filas de alquiler de un título, con la fila activa marcada."""
    kind = getattr(prop.property_type, "value", str(prop.property_type))
    rows = []
    highlight = None

    if kind == "street":
        labels = ["Alquiler", "Con 1 casa", "Con 2 casas", "Con 3 casas",
                  "Con 4 casas", "HOTEL"]
        for index, value in enumerate(prop.rent[:6]):
            rows.append((labels[index], format_money(value)))
        highlight = min(getattr(prop, "houses", 0), 5)
    elif kind == "railroad":
        labels = ["1 ferrocarril", "2 ferrocarriles", "3 ferrocarriles",
                  "4 ferrocarriles"]
        for index, value in enumerate(prop.rent[:4]):
            rows.append((labels[index], format_money(value)))
        if owner is not None:
            owned = sum(1 for item in owner.properties
                        if getattr(item.property_type, "value", "") == "railroad")
            highlight = max(0, min(owned - 1, 3))
    elif kind == "utility":
        rows = [("1 compañía", "4 × dados"), ("2 compañías", "10 × dados")]
        if owner is not None:
            owned = sum(1 for item in owner.properties
                        if getattr(item.property_type, "value", "") == "utility")
            highlight = 0 if owned <= 1 else 1
    return rows, highlight


def build_deed_card(parent, prop, owner=None, current_rent=None,
                    width=330):
    """Construye una tarjeta de propiedad al estilo Monopoly clásico."""
    accent = property_accent(prop)
    accent_text = _accent_text_color(accent)
    kind = getattr(prop.property_type, "value", str(prop.property_type))

    card = ctk.CTkFrame(
        parent, fg_color=CREAM, corner_radius=6, border_width=2,
        border_color=INK, width=width)

    inner = ctk.CTkFrame(card, fg_color=CREAM, corner_radius=0)
    inner.pack(fill="both", expand=True, padx=6, pady=6)

    header = ctk.CTkFrame(inner, fg_color=accent, corner_radius=2)
    header.pack(fill="x")
    ctk.CTkLabel(
        header, text="TÍTULO DE PROPIEDAD",
        font=_font(8, "bold"), text_color=accent_text,
    ).pack(pady=(8, 0))
    ctk.CTkLabel(
        header, text=prop.name.upper(),
        font=_font(17, "bold", FONT_DISPLAY), text_color=accent_text,
        wraplength=width - 50, justify="center",
    ).pack(pady=(4, 8), padx=8)

    price_row = ctk.CTkFrame(inner, fg_color=CREAM_DARK, corner_radius=2)
    price_row.pack(fill="x", pady=(6, 8))
    ctk.CTkLabel(
        price_row, text="PRECIO",
        font=_font(9, "bold"), text_color=INK_SOFT,
    ).pack(side="left", padx=9, pady=4)
    ctk.CTkLabel(
        price_row, text=format_money(prop.price),
        font=_font(16, "bold", FONT_DISPLAY), text_color=INK,
    ).pack(side="right", padx=9, pady=2)

    rows, highlight = deed_rows(prop, owner)
    for index, (label, value) in enumerate(rows):
        active = current_rent is not None and value == format_money(current_rent)
        if current_rent is None and highlight is not None:
            active = index == highlight
        row_bg = GOLD_LIGHT if active else PAPER
        row = ctk.CTkFrame(inner, fg_color=row_bg, corner_radius=1)
        row.pack(fill="x", pady=1)
        ctk.CTkLabel(
            row, text=label, font=_font(10, "bold" if active else "normal"),
            text_color=INK if active else INK_SOFT, anchor="w",
        ).pack(side="left", padx=9, pady=4)
        ctk.CTkLabel(
            row, text=value, font=_font(10, "bold"),
            text_color=INK, anchor="e",
        ).pack(side="right", padx=9, pady=4)

    ctk.CTkFrame(inner, height=1, fg_color=INK).pack(fill="x", pady=(8, 5))

    if kind in ("street", "railroad", "utility"):
        mortgage = prop.price // 2
        lift = mortgage + int(mortgage * 0.10)
        ctk.CTkLabel(
            inner,
            text=(f"Valor hipotecario: {format_money(mortgage)}  ·  "
                  f"Levantar: {format_money(lift)}"),
            font=_font(9), text_color=INK_SOFT,
            wraplength=width - 32, justify="left",
        ).pack(anchor="w", padx=2)
    if kind == "street":
        ctk.CTkLabel(
            inner,
            text=(f"Casa: {format_money(prop.house_cost)}  ·  "
                  f"Hotel: {format_money(prop.house_cost)} + 4 casas"),
            font=_font(9), text_color=INK_SOFT, wraplength=width - 32,
            justify="left",
        ).pack(anchor="w", padx=2, pady=(1, 0))

    if getattr(prop, "mortgaged", False):
        ctk.CTkLabel(
            inner, text="HIPOTECADA",
            font=_font(10, "bold"), text_color="#A61B29",
        ).pack(pady=(5, 0))

    ctk.CTkLabel(
        inner, text=f"CASILLA {prop.position}",
        font=_font(8), text_color=INK_SOFT,
    ).pack(side="bottom", pady=(6, 0))

    return card


def _shade(color: str, factor: float) -> str:
    color = color.lstrip("#")
    r, g, b = (int(color[i:i + 2], 16) for i in (0, 2, 4))
    r = max(0, min(255, int(r * factor)))
    g = max(0, min(255, int(g * factor)))
    b = max(0, min(255, int(b * factor)))
    return f"#{r:02X}{g:02X}{b:02X}"


def draw_money_stack(canvas, amount, width=78, height=40,
                     background=CREAM):
    """Dibuja una pila de billetes con los colores del Monopoly clásico."""
    canvas.configure(width=width, height=height, bg=background,
                     highlightthickness=0)
    canvas.delete("all")
    colors = bill_colors(amount)
    while len(colors) < 3:
        colors.append(_shade(colors[-1], 1.10))

    bill_w = width * 0.78
    bill_h = height * 0.54
    offsets = ((width * 0.22, 0), (width * 0.11, height * 0.17),
               (0, height * 0.34))
    for index, ((ox, oy), color) in enumerate(zip(offsets, colors)):
        canvas.create_rectangle(
            ox + 1, oy + 2, ox + bill_w + 1, oy + bill_h + 2,
            fill="#2B2419", outline="", width=0,
        )
        canvas.create_rectangle(
            ox, oy, ox + bill_w, oy + bill_h,
            fill=color, outline="#3A2E1E", width=1,
        )
        if bill_h > 8:
            canvas.create_rectangle(
                ox + 3, oy + 2, ox + bill_w - 3, oy + bill_h - 2,
                outline="#FFF7E2", width=1,
            )
        if index == 2 and bill_w > 18 and bill_h > 8:
            canvas.create_text(
                ox + bill_w / 2, oy + bill_h / 2,
                text="$", font=(FONT_DISPLAY, max(6, int(bill_h * 0.55)),
                                "bold"),
                fill=INK if color.upper() in ("#F5EFE0", "#D4A017")
                else "#FFFDF6",
            )


_PIPS = {
    1: ((0.50, 0.50),),
    2: ((0.29, 0.29), (0.71, 0.71)),
    3: ((0.29, 0.29), (0.50, 0.50), (0.71, 0.71)),
    4: ((0.29, 0.29), (0.71, 0.29), (0.29, 0.71), (0.71, 0.71)),
    5: ((0.29, 0.29), (0.71, 0.29), (0.50, 0.50),
        (0.29, 0.71), (0.71, 0.71)),
    6: ((0.29, 0.23), (0.71, 0.23), (0.29, 0.50),
        (0.71, 0.50), (0.29, 0.77), (0.71, 0.77)),
}


def draw_dice(canvas, dice1=0, dice2=0, size=30, gap=9,
              background="#072A20"):
    """Dibuja dos dados con puntos; 0 muestra un signo de interrogación."""
    canvas.configure(bg=background, highlightthickness=0,
                     width=size * 2 + gap + 8, height=size + 8)
    canvas.delete("all")

    shadow = 2
    for index, value in enumerate((dice1, dice2)):
        x = 4 + index * (size + gap)
        y = 2
        canvas.create_rectangle(
            x + shadow, y + shadow, x + size + shadow, y + size + shadow,
            fill="#03110D", outline="",
        )
        canvas.create_rectangle(
            x, y, x + size, y + size,
            fill="#FFFDF2", outline="#1B1208", width=2,
        )
        if not value:
            canvas.create_text(
                x + size / 2, y + size / 2, text="?",
                font=(FONT_DISPLAY, int(size * 0.52), "bold"),
                fill="#B9AE93",
            )
            continue
        radius = max(1.7, size * 0.072)
        for px, py in _PIPS.get(value, ()):
            cx = x + 4 + px * (size - 8)
            cy = y + 4 + py * (size - 8)
            canvas.create_oval(
                cx - radius, cy - radius, cx + radius, cy + radius,
                fill="#241C14", outline="",
            )
