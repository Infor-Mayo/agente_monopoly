"""
Descubrimiento y carga de checkpoints de agentes.

Los modelos se guardan en ``agents/`` con nombres del estilo:
    Agente_Rojo_ep100_Balanceado_20260608_180552.pth
    Agente_Azul_final_Balanceado_20260608_180553.pth
"""

import os
import re
import sys
from pathlib import Path

from .monopoly_agent import MonopolyAgent

COLOR_TO_NAME = {
    "red": "Rojo",
    "blue": "Azul",
    "green": "Verde",
    "yellow": "Amarillo",
    "purple": "Morado",
    "orange": "Naranja",
    "pink": "Rosa",
    "brown": "Marron",
    "cyan": "Celeste",
    "magenta": "Magenta",
}

NAME_TO_COLOR = {name.lower(): color for color, name in COLOR_TO_NAME.items()}

MODEL_PATTERN = re.compile(
    r"^Agente_(?P<color>[A-Za-z]+)_"
    r"(?:ep(?P<episode>\d+)|(?:ep)?(?P<final>final))_"
    r"(?P<personality>.+)_"
    r"(?P<timestamp>\d{8}_\d{6})\.pth$"
)

FINAL_EPISODE = 10 ** 9


def project_root():
    """Directorio del proyecto o del ejecutable empaquetado."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[1]


def default_model_dir():
    return project_root() / "agents"


def parse_model_filename(path):
    match = MODEL_PATTERN.match(Path(path).name)
    if not match:
        return None
    color_name = match.group("color")
    color = NAME_TO_COLOR.get(color_name.lower())
    if color is None:
        return None
    episode_text = match.group("episode")
    if episode_text is None:
        episode_text = "final"
    episode = FINAL_EPISODE if episode_text == "final" else int(episode_text)
    return {
        "path": Path(path),
        "color": color,
        "color_name": color_name,
        "episode": episode,
        "episode_label": episode_text,
        "personality": match.group("personality"),
        "timestamp": match.group("timestamp"),
    }


def list_models(model_dir=None):
    directory = Path(model_dir) if model_dir else default_model_dir()
    if not directory.is_dir():
        return []
    models = []
    for entry in directory.iterdir():
        if entry.suffix.lower() != ".pth":
            continue
        parsed = parse_model_filename(entry)
        if parsed:
            parsed["mtime"] = entry.stat().st_mtime
            models.append(parsed)
    models.sort(key=lambda m: (m["episode"], m["timestamp"], m["mtime"]),
                reverse=True)
    return models


def find_best_model(color, model_dir=None):
    candidates = [m for m in list_models(model_dir) if m["color"] == color]
    return candidates[0] if candidates else None


def load_agent_for_color(color, model_dir=None, state_size=20,
                         action_size=10):
    """Carga el mejor checkpoint compatible para un color.

    Devuelve ``(agent, path)`` o ``(None, None)`` si no hay ninguno válido.
    """
    candidates = [m for m in list_models(model_dir) if m["color"] == color]
    for model in candidates:
        agent = MonopolyAgent(state_size=state_size, action_size=action_size)
        if agent.load_model(model["path"]):
            return agent, model["path"]
    return None, None


def describe_models(model_dir=None):
    models = list_models(model_dir)
    if not models:
        return "No hay modelos compatibles en la carpeta agents/."
    lines = ["Modelos encontrados (más reciente primero):"]
    for model in models[:20]:
        lines.append(
            f"  {model['path'].name}  "
            f"(color={model['color']}, episodio={model['episode_label']})")
    if len(models) > 20:
        lines.append(f"  ... y {len(models) - 20} más")
    return "\n".join(lines)


def model_filename(agent_name, episode_label, personality, timestamp):
    safe_name = agent_name.replace(" ", "_")
    safe_personality = personality.replace(" ", "_")
    return (f"{safe_name}_ep{episode_label}_{safe_personality}_"
            f"{timestamp}.pth")


def ensure_model_dir(model_dir=None):
    directory = Path(model_dir) if model_dir else default_model_dir()
    os.makedirs(directory, exist_ok=True)
    return directory
