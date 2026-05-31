"""
Paquete de agentes para el juego Monopoly
"""

from .simple_agent import SimpleMonopolyAgent
from .rl_agent import RLMonopolyAgent

__all__ = [
    'SimpleMonopolyAgent',
    'RLMonopolyAgent'
]
