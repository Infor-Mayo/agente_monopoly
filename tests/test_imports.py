"""Comprobaciones de importación de todos los módulos principales."""

import importlib
import subprocess
import sys
from pathlib import Path


MODULES = [
    "game",
    "game.actions",
    "game.board_renderer",
    "game.data",
    "game.engine",
    "game.rewards",
    "game.settings",
    "game.trading",
    "game.training_env",
    "game.ui_theme",
    "models",
    "models.model_store",
    "models.monopoly_agent",
]


def test_imports():
    for module in MODULES:
        importlib.import_module(module)


def test_game_package_exports_core_symbols():
    import game
    assert game.MonopolyGame is not None
    assert game.Player is not None
    assert game.ACTION_BUY == 0
    assert game.ACTION_PASS == 1
    assert callable(game.execute_trade)
    assert issubclass(game.TradeError, ValueError)


def test_game_imports_without_torch():
    """El paquete game debe importarse aunque PyTorch no esté disponible."""
    root = Path(__file__).resolve().parents[1]
    code = """
import sys

class BlockTorch:
    def find_spec(self, name, path=None, target=None):
        if name == 'torch' or name.startswith('torch.'):
            raise ImportError('torch bloqueado para esta prueba')
        return None

sys.meta_path.insert(0, BlockTorch())
import game
assert game.MonopolyGame is not None
assert game.MonopolyGUI is not None
gui = game.MonopolyGUI()
gui.root.withdraw()
gui.root.update_idletasks()
gui.root.destroy()
print('ok')
"""
    result = subprocess.run(
        [sys.executable, "-c", code], cwd=root,
        capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stderr
    assert "ok" in result.stdout
