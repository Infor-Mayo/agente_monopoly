"""Configuración común de pytest."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


@pytest.fixture
def game():
    from game.engine import MonopolyGame
    return MonopolyGame()


@pytest.fixture
def two_players(game):
    from game.engine import Player
    p1 = Player(name="Ana", color="red")
    p2 = Player(name="Beto", color="blue")
    game.players = [p1, p2]
    game.game_started = True
    return game, p1, p2
