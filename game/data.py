#!/usr/bin/env python3
"""
Datos del juego Monopoly - Propiedades, cartas y configuraciones
"""

# Datos completos de las propiedades del Monopoly
BOARD_PROPERTIES = {
    0: {"name": "SALIDA", "type": "special", "action": "collect_200"},
    1: {"name": "Avenida Mediterráneo", "type": "street", "price": 60, "rent": [2, 10, 30, 90, 160, 250], "house_cost": 50, "color": "brown"},
    2: {"name": "Caja de Comunidad", "type": "community_chest"},
    3: {"name": "Avenida Báltico", "type": "street", "price": 60, "rent": [4, 20, 60, 180, 320, 450], "house_cost": 50, "color": "brown"},
    4: {"name": "Impuesto sobre la Renta", "type": "tax", "amount": 200},
    5: {"name": "Ferrocarril Reading", "type": "railroad", "price": 200, "rent": [25, 50, 100, 200]},
    6: {"name": "Avenida Oriental", "type": "street", "price": 100, "rent": [6, 30, 90, 270, 400, 550], "house_cost": 50, "color": "lightblue"},
    7: {"name": "Suerte", "type": "chance"},
    8: {"name": "Avenida Vermont", "type": "street", "price": 100, "rent": [6, 30, 90, 270, 400, 550], "house_cost": 50, "color": "lightblue"},
    9: {"name": "Avenida Connecticut", "type": "street", "price": 120, "rent": [8, 40, 100, 300, 450, 600], "house_cost": 50, "color": "lightblue"},
    10: {"name": "CÁRCEL / DE VISITA", "type": "special"},
    11: {"name": "Avenida San Carlos", "type": "street", "price": 140, "rent": [10, 50, 150, 450, 625, 750], "house_cost": 100, "color": "pink"},
    12: {"name": "Compañía Eléctrica", "type": "utility", "price": 150},
    13: {"name": "Avenida Estados", "type": "street", "price": 140, "rent": [10, 50, 150, 450, 625, 750], "house_cost": 100, "color": "pink"},
    14: {"name": "Avenida Virginia", "type": "street", "price": 160, "rent": [12, 60, 180, 500, 700, 900], "house_cost": 100, "color": "pink"},
    15: {"name": "Ferrocarril Pennsylvania", "type": "railroad", "price": 200, "rent": [25, 50, 100, 200]},
    16: {"name": "Avenida Santiago", "type": "street", "price": 180, "rent": [14, 70, 200, 550, 750, 950], "house_cost": 100, "color": "orange"},
    17: {"name": "Caja de Comunidad", "type": "community_chest"},
    18: {"name": "Avenida Tennessee", "type": "street", "price": 180, "rent": [14, 70, 200, 550, 750, 950], "house_cost": 100, "color": "orange"},
    19: {"name": "Avenida Nueva York", "type": "street", "price": 200, "rent": [16, 80, 220, 600, 800, 1000], "house_cost": 100, "color": "orange"},
    20: {"name": "PARKING GRATUITO", "type": "special"},
    21: {"name": "Avenida Kentucky", "type": "street", "price": 220, "rent": [18, 90, 250, 700, 875, 1050], "house_cost": 150, "color": "red"},
    22: {"name": "Suerte", "type": "chance"},
    23: {"name": "Avenida Indiana", "type": "street", "price": 220, "rent": [18, 90, 250, 700, 875, 1050], "house_cost": 150, "color": "red"},
    24: {"name": "Avenida Illinois", "type": "street", "price": 240, "rent": [20, 100, 300, 750, 925, 1100], "house_cost": 150, "color": "red"},
    25: {"name": "Ferrocarril B&O", "type": "railroad", "price": 200, "rent": [25, 50, 100, 200]},
    26: {"name": "Avenida Atlántico", "type": "street", "price": 260, "rent": [22, 110, 330, 800, 975, 1150], "house_cost": 150, "color": "yellow"},
    27: {"name": "Avenida Ventnor", "type": "street", "price": 260, "rent": [22, 110, 330, 800, 975, 1150], "house_cost": 150, "color": "yellow"},
    28: {"name": "Compañía de Agua", "type": "utility", "price": 150},
    29: {"name": "Avenida Marvin Gardens", "type": "street", "price": 280, "rent": [24, 120, 360, 850, 1025, 1200], "house_cost": 150, "color": "yellow"},
    30: {"name": "IR A LA CÁRCEL", "type": "special", "action": "go_to_jail"},
    31: {"name": "Avenida Pacífico", "type": "street", "price": 300, "rent": [26, 130, 390, 900, 1100, 1275], "house_cost": 200, "color": "green"},
    32: {"name": "Avenida Carolina del Norte", "type": "street", "price": 300, "rent": [26, 130, 390, 900, 1100, 1275], "house_cost": 200, "color": "green"},
    33: {"name": "Caja de Comunidad", "type": "community_chest"},
    34: {"name": "Avenida Pennsylvania", "type": "street", "price": 320, "rent": [28, 150, 450, 1000, 1200, 1400], "house_cost": 200, "color": "green"},
    35: {"name": "Ferrocarril Short Line", "type": "railroad", "price": 200, "rent": [25, 50, 100, 200]},
    36: {"name": "Suerte", "type": "chance"},
    37: {"name": "Park Place", "type": "street", "price": 350, "rent": [35, 175, 500, 1100, 1300, 1500], "house_cost": 200, "color": "darkblue"},
    38: {"name": "Impuesto de Lujo", "type": "tax", "amount": 100},
    39: {"name": "Boardwalk", "type": "street", "price": 400, "rent": [50, 200, 600, 1400, 1700, 2000], "house_cost": 200, "color": "darkblue"}
}

# Cartas de Suerte
CHANCE_CARDS = [
    {"text": "Avanza hasta la Salida (Cobra $200)", "action": "move_to", "position": 0},
    {"text": "Avanza hasta Illinois Ave. Si pasas por la Salida, cobra $200", "action": "move_to", "position": 24},
    {"text": "Avanza hasta San Carlos. Si pasas por la Salida, cobra $200", "action": "move_to", "position": 11},
    {"text": "Avanza al ferrocarril más cercano y paga al dueño el doble del alquiler", "action": "move_to_nearest", "type": "railroad", "multiplier": 2},
    {"text": "Avanza a la compañía de servicios más cercana", "action": "move_to_nearest", "type": "utility"},
    {"text": "El banco te paga un dividendo de $50", "action": "money", "amount": 50},
    {"text": "Sal libre de la cárcel. Esta carta se puede conservar hasta usarla", "action": "jail_free"},
    {"text": "Retrocede 3 espacios", "action": "move_relative", "spaces": -3},
    {"text": "Ve a la cárcel directamente. No pases por la Salida, no cobres $200", "action": "go_to_jail"},
    {"text": "Haz reparaciones generales en todas tus propiedades: $25 por casa, $100 por hotel", "action": "pay_repairs", "house_cost": 25, "hotel_cost": 100},
    {"text": "Multa por exceso de velocidad $15", "action": "money", "amount": -15},
    {"text": "Has sido elegido presidente del consejo. Paga $50 a cada jugador", "action": "pay_all_players", "amount": 50},
    {"text": "Tu préstamo de construcción vence. Cobra $150", "action": "money", "amount": 150},
    {"text": "Has ganado un concurso de crucigramas. Cobra $100", "action": "money", "amount": 100},
    {"text": "Avanza hasta Boardwalk", "action": "move_to", "position": 39},
    {"text": "Avanza hasta Reading Railroad. Si pasas por la Salida, cobra $200", "action": "move_to", "position": 5}
]

# Cartas de Caja de Comunidad
COMMUNITY_CHEST_CARDS = [
    {"text": "Avanza hasta la Salida (Cobra $200)", "action": "move_to", "position": 0},
    {"text": "Error del banco a tu favor. Cobra $200", "action": "money", "amount": 200},
    {"text": "Multa del médico. Paga $50", "action": "money", "amount": -50},
    {"text": "De la venta de acciones obtienes $50", "action": "money", "amount": 50},
    {"text": "Sal libre de la cárcel. Esta carta se puede conservar hasta usarla", "action": "jail_free"},
    {"text": "Ve a la cárcel directamente. No pases por la Salida, no cobres $200", "action": "go_to_jail"},
    {"text": "Operación de gran éxito. Cobra $50 de cada jugador", "action": "collect_from_all", "amount": 50},
    {"text": "Multa por exceso de velocidad. Paga $15", "action": "money", "amount": -15},
    {"text": "Es tu cumpleaños. Cobra $10 de cada jugador", "action": "collect_from_all", "amount": 10},
    {"text": "Seguro de vida vence. Cobra $100", "action": "money", "amount": 100},
    {"text": "Multa del hospital. Paga $100", "action": "money", "amount": -100},
    {"text": "Multa escolar. Paga $50", "action": "money", "amount": -50},
    {"text": "Cobra $25 por servicios de consultoría", "action": "money", "amount": 25},
    {"text": "Reparaciones de la calle: $40 por casa, $115 por hotel", "action": "pay_repairs", "house_cost": 40, "hotel_cost": 115},
    {"text": "Has ganado el segundo premio en un concurso de belleza. Cobra $10", "action": "money", "amount": 10},
    {"text": "Herencia. Cobra $100", "action": "money", "amount": 100}
]

# Colores de las propiedades para la interfaz
PROPERTY_COLORS = {
    "brown": "#8B4513",
    "lightblue": "#87CEEB", 
    "pink": "#FF69B4",
    "orange": "#FFA500",
    "red": "#FF0000",
    "yellow": "#FFFF00",
    "green": "#008000",
    "darkblue": "#000080",
    "railroad": "#000000",
    "utility": "#FFFFFF"
}

# Configuración del juego
GAME_CONFIG = {
    "starting_money": 1500,
    "salary": 200,  # Dinero por pasar por la Salida
    "jail_fine": 50,
    "max_jail_turns": 3,
    "house_limit": 32,
    "hotel_limit": 12,
    "max_houses_per_property": 4
}
