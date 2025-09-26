#!/usr/bin/env python3
"""
Monopoly Game - Aplicación de escritorio
Recreación completa del juego clásico Monopoly
"""

import tkinter as tk
from tkinter import ttk, messagebox
import random
import json
from typing import List, Dict, Optional
from dataclasses import dataclass, field
from enum import Enum
from game_data import BOARD_PROPERTIES, CHANCE_CARDS, COMMUNITY_CHEST_CARDS, GAME_CONFIG

class PropertyType(Enum):
    STREET = "street"
    RAILROAD = "railroad"
    UTILITY = "utility"
    SPECIAL = "special"

class CardType(Enum):
    CHANCE = "chance"
    COMMUNITY_CHEST = "community_chest"

@dataclass
class Property:
    name: str
    price: int
    rent: List[int]
    house_cost: int
    property_type: PropertyType
    color_group: str
    position: int
    owner: Optional['Player'] = None
    houses: int = 0
    mortgaged: bool = False

@dataclass
class Player:
    name: str
    color: str
    money: int = GAME_CONFIG["starting_money"]
    position: int = 0
    properties: List[Property] = field(default_factory=list)
    in_jail: bool = False
    jail_turns: int = 0
    get_out_of_jail_cards: int = 0
    bankrupt: bool = False

class MonopolyGame:
    def __init__(self):
        self.players: List[Player] = []
        self.current_player_index = 0
        self.properties = self.initialize_properties()
        self.chance_cards = self.initialize_chance_cards()
        self.community_chest_cards = self.initialize_community_chest_cards()
        self.game_started = False
        
    def initialize_properties(self) -> Dict[int, Property]:
        """Inicializa todas las propiedades del tablero"""
        properties = {}
        
        for position, prop_data in BOARD_PROPERTIES.items():
            if prop_data["type"] in ["street", "railroad", "utility"]:
                properties[position] = Property(
                    name=prop_data["name"],
                    price=prop_data["price"],
                    rent=prop_data.get("rent", [0]),
                    house_cost=prop_data.get("house_cost", 0),
                    property_type=PropertyType.STREET if prop_data["type"] == "street" else 
                                 PropertyType.RAILROAD if prop_data["type"] == "railroad" else PropertyType.UTILITY,
                    color_group=prop_data.get("color", "none"),
                    position=position
                )
        
        return properties
    
    def initialize_chance_cards(self) -> List[Dict]:
        """Inicializa las cartas de Suerte"""
        return CHANCE_CARDS.copy()
    
    def initialize_community_chest_cards(self) -> List[Dict]:
        """Inicializa las cartas de Caja de Comunidad"""
        return COMMUNITY_CHEST_CARDS.copy()
    
    def can_buy_property(self, player: Player, position: int) -> bool:
        """Verifica si un jugador puede comprar una propiedad"""
        if position not in self.properties:
            return False
        
        property_obj = self.properties[position]
        return (property_obj.owner is None and 
                player.money >= property_obj.price and
                not property_obj.mortgaged)
    
    def buy_property(self, player: Player, position: int) -> bool:
        """Compra una propiedad para un jugador"""
        if not self.can_buy_property(player, position):
            return False
        
        property_obj = self.properties[position]
        player.money -= property_obj.price
        property_obj.owner = player
        player.properties.append(property_obj)
        return True
    
    def calculate_rent(self, property_obj: Property) -> int:
        """Calcula el alquiler de una propiedad"""
        if property_obj.mortgaged or property_obj.owner is None:
            return 0
        
        if property_obj.property_type == PropertyType.STREET:
            # Alquiler base más casas/hoteles
            rent_index = min(property_obj.houses, len(property_obj.rent) - 1)
            return property_obj.rent[rent_index]
        
        elif property_obj.property_type == PropertyType.RAILROAD:
            # Contar ferrocarriles del dueño
            railroads_owned = sum(1 for prop in property_obj.owner.properties 
                                if prop.property_type == PropertyType.RAILROAD)
            return property_obj.rent[min(railroads_owned - 1, len(property_obj.rent) - 1)]
        
        elif property_obj.property_type == PropertyType.UTILITY:
            # Para servicios públicos, se necesita el valor de los dados
            utilities_owned = sum(1 for prop in property_obj.owner.properties 
                                if prop.property_type == PropertyType.UTILITY)
            multiplier = 4 if utilities_owned == 1 else 10
            return multiplier  # Se multiplicará por el valor de los dados
        
        return 0
    
    def pay_rent(self, player: Player, property_obj: Property, dice_roll: int = 0) -> bool:
        """Paga el alquiler de una propiedad"""
        if property_obj.owner == player or property_obj.owner is None:
            return True
        
        rent = self.calculate_rent(property_obj)
        
        # Para servicios públicos, multiplicar por dados
        if property_obj.property_type == PropertyType.UTILITY:
            rent *= dice_roll
        
        if player.money >= rent:
            player.money -= rent
            property_obj.owner.money += rent
            return True
        else:
            # El jugador no puede pagar (bancarrota)
            return False
    
    def get_property_at_position(self, position: int) -> Optional[Property]:
        """Obtiene la propiedad en una posición específica"""
        return self.properties.get(position)
    
    def owns_color_group(self, player: Player, color_group: str) -> bool:
        """Verifica si un jugador posee todo un grupo de color"""
        if color_group == "none":
            return False
        
        # Contar propiedades del grupo de color
        total_in_group = sum(1 for prop in self.properties.values() 
                           if prop.color_group == color_group)
        
        owned_in_group = sum(1 for prop in player.properties 
                           if prop.color_group == color_group)
        
        return total_in_group == owned_in_group

if __name__ == "__main__":
    # Inicializar el juego
    game = MonopolyGame()
    print("Monopoly Game iniciado correctamente!")
