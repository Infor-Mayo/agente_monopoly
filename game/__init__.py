"""
Paquete game - Módulos del juego Monopoly refactorizados.

Las dependencias opcionales (CustomTkinter, PyTorch) se importan de forma
tolerante para que el motor y los tests funcionen sin la interfaz completa.
"""

from .engine import MonopolyGame, Player, Property, PropertyType
from .data import (
    BOARD_PROPERTIES,
    PROPERTY_COLORS,
    CHANCE_CARDS,
    COMMUNITY_CHEST_CARDS,
    GAME_CONFIG,
)
from .board_renderer import BoardRenderer
from .rewards import RewardControllers, calculate_reward, PERSONALITIES
from .settings import Settings
from .trading import TradeError, execute_trade, validate_trade
from .actions import (
    ACTION_BUY,
    ACTION_PASS,
    ACTION_BUILD,
    ACTION_MORTGAGE,
    ACTION_UNMORTGAGE,
    ACTION_SELL_HOUSE,
    apply_action,
    get_legal_actions,
)

try:
    from .gui import MonopolyGUI
except ImportError:
    MonopolyGUI = None

try:
    from .training_visualizer import TrainingVisualizer
except ImportError:
    TrainingVisualizer = None

__all__ = [
    'MonopolyGame', 'Player', 'Property', 'PropertyType',
    'BOARD_PROPERTIES', 'PROPERTY_COLORS',
    'CHANCE_CARDS', 'COMMUNITY_CHEST_CARDS', 'GAME_CONFIG',
    'BoardRenderer',
    'MonopolyGUI',
    'TrainingVisualizer',
    'RewardControllers', 'calculate_reward', 'PERSONALITIES',
    'Settings',
    'TradeError', 'execute_trade', 'validate_trade',
    'ACTION_BUY', 'ACTION_PASS', 'ACTION_BUILD', 'ACTION_MORTGAGE',
    'ACTION_UNMORTGAGE', 'ACTION_SELL_HOUSE',
    'apply_action', 'get_legal_actions',
]
