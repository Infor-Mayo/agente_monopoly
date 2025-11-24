"""
Paquete models - Modelos de agentes para jugar Monopoly
"""

from .monopoly_agent import MonopolyAgent, SimpleMonopolyAgent, MonopolyPolicyNetwork

__all__ = [
    'MonopolyAgent',
    'SimpleMonopolyAgent',
    'MonopolyPolicyNetwork'
]
