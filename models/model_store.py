"""
Descubrimiento, registro y carga de checkpoints de agentes.

Los modelos se guardan en ``agents/`` con nombres del estilo:
    Agente_Rojo_ep100_Balanceado_20260608_180552.pth
    Agente_Azul_final_Balanceado_20260608_180553.pth

Además se mantiene ``agents/index.json`` con el mejor checkpoint, el último
guardado y sus métricas. Si el índice no existe o está corrupto, la carga
funciona igualmente escaneando los nombres de archivo.
"""

import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

from .monopoly_agent import MonopolyAgent
from .observation import STATE_SIZE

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
INDEX_FILENAME = "index.json"
MAX_MODELS_PER_AGENT = 3


def project_root():
    """Directorio del proyecto o del ejecutable empaquetado."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[1]


def default_model_dir():
    return project_root() / "agents"


def _model_dir(model_dir=None):
    directory = Path(model_dir) if model_dir else default_model_dir()
    if not directory.is_absolute():
        # Las rutas relativas (por defecto "agents") se resuelven contra la
        # raíz del proyecto o del ejecutable, no contra el directorio actual.
        directory = project_root() / directory
    return directory


def index_path(model_dir=None):
    return _model_dir(model_dir) / INDEX_FILENAME


def _empty_index():
    return {"version": 1, "updated_at": None, "agents": {}}


def load_index(model_dir=None):
    """Carga el índice; devuelve uno vacío si no existe o está corrupto."""
    path = index_path(model_dir)
    try:
        with path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return _empty_index()

    if not isinstance(data, dict) or not isinstance(data.get("agents"), dict):
        return _empty_index()
    data.setdefault("version", 1)
    data.setdefault("updated_at", None)
    return data


def save_index(index, model_dir=None):
    """Guarda el índice de forma atómica."""
    path = index_path(model_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = dict(index)
    data["version"] = 1
    data["updated_at"] = datetime.now().isoformat(timespec="seconds")
    data.setdefault("agents", {})

    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)
    os.replace(temporary, path)
    return path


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


def _entry_map(index):
    entries = {}
    for agent_data in index.get("agents", {}).values():
        for entry in agent_data.get("models", []):
            filename = entry.get("file")
            if filename:
                entries[filename] = entry
    return entries


def list_models(model_dir=None):
    directory = _model_dir(model_dir)
    if not directory.is_dir():
        return []
    registered = _entry_map(load_index(directory))
    models = []
    for entry in directory.iterdir():
        if entry.suffix.lower() != ".pth":
            continue
        parsed = parse_model_filename(entry)
        if parsed:
            parsed["mtime"] = entry.stat().st_mtime
            metadata = registered.get(entry.name)
            if metadata:
                parsed["registered"] = True
                for key in ("win_rate", "avg_net_worth", "avg_reward"):
                    if key in metadata:
                        parsed[key] = metadata[key]
            else:
                parsed["registered"] = False
            models.append(parsed)
    models.sort(key=lambda m: (m["episode"], m["timestamp"], m["mtime"]),
                reverse=True)
    return models


def _score(entry):
    """Métrica para elegir el mejor checkpoint de un agente."""
    return (
        float(entry.get("win_rate") or 0.0),
        float(entry.get("avg_net_worth") or 0.0),
        float(entry.get("avg_reward") or 0.0),
        int(entry.get("episode") or 0),
        str(entry.get("saved_at") or ""),
    )


def _recency(entry):
    return (
        str(entry.get("saved_at") or ""),
        int(entry.get("episode") or 0),
        str(entry.get("file") or ""),
    )


def _make_entry(path, metadata, parsed):
    metadata = dict(metadata or {})
    if parsed:
        episode = parsed["episode"]
        episode_label = parsed["episode_label"]
        personality = metadata.get(
            "personality", parsed["personality"])
    else:
        episode = int(metadata.get("episodes") or 0)
        episode_label = str(metadata.get("episodes") or "final")
        personality = metadata.get("personality", "")

    return {
        "file": Path(path).name,
        "episode": int(episode),
        "episode_label": str(episode_label),
        "personality": str(personality),
        "win_rate": round(float(metadata.get("win_rate") or 0.0), 6),
        "avg_net_worth": round(
            float(metadata.get("avg_net_worth") or 0.0), 3),
        "avg_reward": round(float(metadata.get("avg_reward") or 0.0), 6),
        "saved_at": metadata.get("saved_at")
        or datetime.now().isoformat(timespec="seconds"),
    }


def _agent_key(parsed, metadata):
    if metadata.get("agent"):
        return str(metadata["agent"])
    if parsed:
        return f"Agente_{parsed['color_name']}"
    return ""


def _agent_color(parsed, metadata):
    if metadata.get("color"):
        return str(metadata["color"])
    return parsed["color"] if parsed else ""


def _find_agent(index, color):
    for name, data in index.get("agents", {}).items():
        if data.get("color") == color:
            return name, data
    return None, None


def _entry_by_file(agent_data, filename):
    for entry in agent_data.get("models", []):
        if entry.get("file") == filename:
            return entry
    return None


def _ordered_files(agent_data):
    """Archivos del índice: mejor primero, luego el resto por métrica."""
    ordered = []
    best = agent_data.get("best")
    if best:
        ordered.append(best)
    for entry in sorted(agent_data.get("models", []),
                        key=_score, reverse=True):
        filename = entry.get("file")
        if filename and filename not in ordered:
            ordered.append(filename)
    latest = agent_data.get("latest")
    if latest and latest not in ordered:
        ordered.append(latest)
    return ordered


def register_model(path, metadata=None, model_dir=None,
                   max_models=MAX_MODELS_PER_AGENT):
    """Registra un checkpoint y aplica la política de retención.

    Solo se eliminan archivos registrados en el índice. Los checkpoints
    antiguos que nunca pasaron por el registro se conservan intactos.
    Devuelve un resumen con el agente, el mejor modelo y el último guardado.
    """
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(path)

    directory = _model_dir(model_dir) if model_dir else path.parent
    parsed = parse_model_filename(path)
    metadata = dict(metadata or {})
    agent_name = _agent_key(parsed, metadata)
    color = _agent_color(parsed, metadata)
    if not agent_name:
        raise ValueError(
            f"No se puede registrar {path.name}: falta el nombre del agente")

    index = load_index(directory)
    agents = index.setdefault("agents", {})
    agent_data = agents.setdefault(
        agent_name, {"color": color, "models": [], "best": None,
                     "latest": None})
    if color:
        agent_data["color"] = color

    filename = path.name
    entries = [entry for entry in agent_data.get("models", [])
               if entry.get("file") != filename]
    entry = _make_entry(path, metadata, parsed)
    entries.append(entry)

    limit = max(2, int(max_models))
    keep_files = []
    candidates = [entry, max(entries, key=_score)]
    candidates.extend(sorted(entries, key=_recency, reverse=True))
    for candidate in candidates:
        name = candidate.get("file")
        if name and name not in keep_files:
            keep_files.append(name)
        if len(keep_files) >= limit:
            break

    kept_entries = []
    removed = []
    for old in entries:
        name = old.get("file")
        if not name:
            continue
        if name in keep_files:
            kept_entries.append(old)
            continue
        old_path = directory / name
        try:
            old_path.unlink()
        except FileNotFoundError:
            continue
        except OSError:
            # Si no se puede borrar, conservamos el registro y el archivo.
            kept_entries.append(old)
            continue
        removed.append(name)

    kept_entries.sort(key=_score, reverse=True)
    agent_data["models"] = kept_entries
    agent_data["best"] = (
        max(kept_entries, key=_score)["file"] if kept_entries else None)
    agent_data["latest"] = (
        entry["file"] if any(item["file"] == entry["file"]
                             for item in kept_entries)
        else max(kept_entries, key=_recency)["file"])

    save_index(index, directory)
    return {
        "agent": agent_name,
        "best": agent_data["best"],
        "latest": agent_data["latest"],
        "removed": removed,
    }


def find_best_model(color, model_dir=None):
    directory = _model_dir(model_dir)
    index = load_index(directory)
    _name, agent_data = _find_agent(index, color)
    if agent_data:
        for filename in _ordered_files(agent_data):
            path = directory / filename
            if not path.is_file():
                continue
            parsed = parse_model_filename(path)
            if not parsed:
                continue
            entry = _entry_by_file(agent_data, filename)
            if entry:
                parsed["registered"] = True
                for key in ("win_rate", "avg_net_worth", "avg_reward"):
                    if key in entry:
                        parsed[key] = entry[key]
            else:
                parsed["registered"] = False
            return parsed

    candidates = [m for m in list_models(directory) if m["color"] == color]
    return candidates[0] if candidates else None


def load_agent_for_color(color, model_dir=None, state_size=STATE_SIZE,
                         action_size=10):
    """Carga el mejor checkpoint compatible para un color.

    Prioriza ``index.json`` y cae de vuelta al escaneo por nombre de archivo.
    Devuelve ``(agent, path)`` o ``(None, None)`` si no hay ninguno válido.
    """
    directory = _model_dir(model_dir)
    index = load_index(directory)
    _name, agent_data = _find_agent(index, color)

    candidates = []
    if agent_data:
        for filename in _ordered_files(agent_data):
            path = directory / filename
            if path.is_file() and path not in candidates:
                candidates.append(path)
    for model in list_models(directory):
        if model["color"] == color and model["path"] not in candidates:
            candidates.append(model["path"])

    for path in candidates:
        agent = MonopolyAgent(state_size=state_size, action_size=action_size)
        if agent.load_model(path):
            return agent, path
    return None, None


def find_latest_model(color, model_dir=None):
    """Devuelve el checkpoint más reciente de un color (para reanudar)."""
    directory = _model_dir(model_dir)
    index = load_index(directory)
    _name, agent_data = _find_agent(index, color)
    if agent_data and agent_data.get("latest"):
        path = directory / agent_data["latest"]
        if path.is_file():
            parsed = parse_model_filename(path)
            if parsed:
                entry = _entry_by_file(agent_data, path.name)
                if entry:
                    parsed["registered"] = True
                    for key in ("win_rate", "avg_net_worth", "avg_reward"):
                        if key in entry:
                            parsed[key] = entry[key]
                else:
                    parsed["registered"] = False
                return parsed

    candidates = [m for m in list_models(directory) if m["color"] == color]
    if not candidates:
        return None
    candidates.sort(
        key=lambda m: (m.get("mtime", 0.0), m["timestamp"], m["episode"]),
        reverse=True)
    return candidates[0]


def load_latest_agent_for_color(color, model_dir=None,
                                state_size=STATE_SIZE, action_size=10):
    """Carga el checkpoint más reciente de un color para continuar entrenando.

    A diferencia de :func:`load_agent_for_color`, no prioriza el mejor modelo
    por win rate: usa el último guardado, que es el que refleja el progreso
    real de la sesión interrumpida.
    """
    directory = _model_dir(model_dir)
    latest = find_latest_model(color, directory)
    if latest is not None:
        agent = MonopolyAgent(state_size=state_size, action_size=action_size)
        if agent.load_model(latest["path"]):
            return agent, latest["path"]

    candidates = [m for m in list_models(directory) if m["color"] == color]
    candidates.sort(
        key=lambda m: (m.get("mtime", 0.0), m["timestamp"], m["episode"]),
        reverse=True)
    for model in candidates:
        if latest is not None and model["path"] == latest["path"]:
            continue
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
        detail = ""
        if model.get("registered"):
            detail = (f", win_rate={model.get('win_rate', 0):.2%}"
                      f", reward={model.get('avg_reward', 0):.2f}")
        lines.append(
            f"  {model['path'].name}  "
            f"(color={model['color']}, episodio={model['episode_label']}"
            f"{detail})")
    if len(models) > 20:
        lines.append(f"  ... y {len(models) - 20} más")
    return "\n".join(lines)


def model_filename(agent_name, episode_label, personality, timestamp):
    safe_name = agent_name.replace(" ", "_")
    safe_personality = personality.replace(" ", "_")
    return (f"{safe_name}_ep{episode_label}_{safe_personality}_"
            f"{timestamp}.pth")


def ensure_model_dir(model_dir=None):
    directory = _model_dir(model_dir)
    os.makedirs(directory, exist_ok=True)
    return directory
