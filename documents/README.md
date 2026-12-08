# Documentación histórica

Los archivos de esta carpeta son notas de desarrollo de versiones anteriores.
Se conservan como referencia, pero **no describen necesariamente el código
actual**.

La guía vigente está en el [`README.md`](../README.md) de la raíz.

Referencias obsoletas habituales en estos documentos:

- `game_gui.py`, `monopoly_game.py`, `game_data.py`: sustituidos por el
  paquete `game/` (`gui.py`, `engine.py`, `data.py`).
- `models/example_usage.py`: eliminado.
- `game/dialogs.py`, `game/ui_controls.py`, `game/player_manager.py`:
  eliminados; su funcionalidad vive en `game/gui.py`.
- Modelos con claves `network.0.weight`: incompatibles con la arquitectura
  actual (`lstm_ppo_v3`, `state_size=80`, `action_size=10`).
