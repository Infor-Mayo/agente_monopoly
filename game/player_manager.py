"""
Módulo para gestionar jugadores y su visualización
"""

import tkinter as tk


class PlayerManager:
    """Clase responsable de gestionar jugadores en el tablero"""
    
    def __init__(self, canvas, board_renderer):
        self.canvas = canvas
        self.board_renderer = board_renderer
        self.players = []
    
    def draw_players_on_board(self, players, game_properties):
        """Dibuja todos los jugadores en el tablero"""
        # Eliminar jugadores y casas anteriores
        self.canvas.delete("player")
        self.canvas.delete("house")
        
        # Dibujar casas/hoteles en propiedades
        for position, property_obj in game_properties.items():
            if property_obj.houses > 0:
                self.board_renderer.draw_houses(position, property_obj.houses)
            
            # Dibujar indicador de propietario
            if property_obj.owner:
                self.board_renderer.draw_owner_indicator(position, property_obj.owner.color)
        
        # Dibujar jugadores
        for i, player in enumerate(players):
            if player.bankrupt:
                continue
            
            # Obtener posición en el tablero
            x, y = self.board_renderer.get_board_position(player.position)
            
            # Offset para separar jugadores en la misma casilla
            offset = i * 8
            
            # Sombra del jugador
            self.canvas.create_oval(
                x + offset + 2, y + offset + 2, x + offset + 17, y + offset + 17,
                fill="#666666", outline="", tags="player"
            )
            
            # Jugador
            self.canvas.create_oval(
                x + offset, y + offset, x + offset + 15, y + offset + 15,
                fill=player.color, outline="black", width=2, tags="player"
            )
            
            # Indicador si está en la cárcel
            if player.in_jail:
                self.canvas.create_text(
                    x + offset + 7, y + offset + 7, text="🔒",
                    font=("Arial", 8), tags="player"
                )
    
    def format_player_info(self, player, is_current):
        """Formatea la información de un jugador para mostrar"""
        # Color del dinero según cantidad
        if player.money >= 1000:
            money_color = "#4CAF50"  # Verde
        elif player.money >= 500:
            money_color = "#FFD700"  # Dorado
        else:
            money_color = "#FF6B6B"  # Rojo
        
        # Contadores
        monopoly_count = 0
        property_count = len(player.properties)
        
        # Indicador de turno
        turn_indicator = "► " if is_current else "   "
        
        return {
            'turn_indicator': turn_indicator,
            'name': player.name,
            'color': player.color,
            'money': player.money,
            'money_color': money_color,
            'position': player.position,
            'properties': property_count,
            'monopolies': monopoly_count,
            'houses': sum(p.houses for p in player.properties),
            'in_jail': player.in_jail,
            'jail_cards': player.get_out_of_jail_cards,
            'bankrupt': player.bankrupt
        }
