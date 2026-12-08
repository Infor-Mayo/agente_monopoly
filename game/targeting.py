"""Propiedades candidatas para las acciones con objetivo.

El espacio de acciones sigue teniendo 10 salidas. Cuando la politica elige
construir, hipotecar, deshipotecar o vender una casa, este modulo construye
las opciones legales y su contexto de 16 features; la cabeza de objetivos del
agente puntua cada candidata y elige una.
"""

import inspect

import numpy as np

from .actions import TARGET_ACTIONS, get_action_targets, normalize_action


def build_target_options(game, player, legal_actions=None,
                         min_cash_reserve=0):
    """Devuelve ``(contextos, propiedades)`` por accion con objetivo.

    Ambos diccionarios comparten las claves de las acciones legales que tienen
    al menos una candidata. ``contextos[accion]`` es un array ``[n, 16]`` y
    ``propiedades[accion]`` es la lista de propiedades en el mismo orden.
    """
    # Import perezoso: ``models`` carga PyTorch en su __init__, y la GUI debe
    # poder importarse sin torch. Esta funcion solo se usa cuando hay agentes
    # RL, que ya requieren torch.
    from models.observation import build_target_context

    legal = None
    if legal_actions is not None:
        legal = {int(action) for action in legal_actions}

    contexts = {}
    properties = {}
    for action in TARGET_ACTIONS:
        if legal is not None and action not in legal:
            continue
        candidates = get_action_targets(
            game, player, action, min_cash_reserve=min_cash_reserve)
        if not candidates:
            continue
        properties[action] = candidates
        contexts[action] = np.stack([
            build_target_context(game, player, prop)
            for prop in candidates
        ]).astype(np.float32)
    return contexts, properties


def filter_actions_without_targets(legal_actions, target_properties):
    """Quita de la mascara las acciones con objetivo sin candidatas.

    La reserva de efectivo puede dejar ``construir`` legal segun el motor pero
    sin ninguna propiedad que la cumpla. Filtrarla evita que la politica elija
    una accion condenada a fallar y pierda el turno.
    """
    available = {normalize_action(action) for action in target_properties}
    filtered = []
    for action in legal_actions:
        normalized = normalize_action(action)
        if normalized in TARGET_ACTIONS and normalized not in available:
            continue
        filtered.append(action)
    return filtered


def _accepts_keyword(func, name):
    """Indica si ``func`` admite el argumento ``name``."""
    try:
        parameters = inspect.signature(func).parameters
    except (TypeError, ValueError):
        return False
    if name in parameters:
        return True
    return any(parameter.kind == inspect.Parameter.VAR_KEYWORD
               for parameter in parameters.values())


def select_agent_action(agent, state, legal_actions, epsilon=0.0,
                        forced_action=None, action_prior=None,
                        target_options=None):
    """Selecciona una accion usando objetivos si el agente los soporta.

    Devuelve ``(accion, log_prob, info)``. Los agentes antiguos que no aceptan
    ``target_options`` siguen funcionando: se les llama sin ese argumento y
    ``apply_action`` conserva el comportamiento de primera propiedad legal.
    """
    kwargs = {
        "epsilon": epsilon,
        "forced_action": forced_action,
    }
    if action_prior is not None:
        kwargs["action_prior"] = action_prior

    selector = getattr(agent, "select_action_with_info", None)
    if selector is not None:
        if (target_options is not None
                and _accepts_keyword(selector, "target_options")):
            kwargs["target_options"] = target_options
        action, log_prob, info = selector(state, legal_actions, **kwargs)
        return action, log_prob, info

    select = getattr(agent, "select_action", None)
    if select is None:
        raise AttributeError(
            "El agente no tiene select_action ni select_action_with_info.")
    if (target_options is not None
            and _accepts_keyword(select, "target_options")):
        kwargs["target_options"] = target_options
    action, log_prob = select(state, legal_actions, **kwargs)
    return action, log_prob, None
