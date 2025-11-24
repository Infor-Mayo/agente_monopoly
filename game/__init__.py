"""
Paquete game - Módulos del juego Monopoly refactorizados
"""

from .board_renderer import BoardRenderer
from .ui_controls import UIControls
from .dialogs import GameDialogs
from .player_manager import PlayerManager

__all__ = [
    'BoardRenderer',
    'UIControls',
    'GameDialogs',
    'PlayerManager'
]
