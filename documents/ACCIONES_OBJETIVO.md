# Plan de la fase 1: acciones con objetivo

Este documento es el checklist que se sigue para cerrar la fase 1. La red
mantiene `action_size=10` y el estado rico de 80 features; lo nuevo es elegir
la propiedad concreta en construir, hipotecar, deshipotecar y vender casa.

## 1. Funciones que ponen una propiedad como objetivo

| Funcion | Modulo | Para que sirve |
| --- | --- | --- |
| `get_action_targets(game, player, action, min_cash_reserve=0)` | `game/actions.py` | Devuelve la lista ordenada de propiedades legales para una accion. |
| `build_target_options(game, player, legal_actions=None, min_cash_reserve=0)` | `game/targeting.py` | Devuelve los contextos `[n, 16]` y la lista de propiedades de cada accion. |
| `select_agent_action(...)` | `game/targeting.py` | Llama al agente con `target_options`; si el agente no lo acepta, reintenta sin objetivos. |
| `select_action_with_info(..., target_options=None)` | `models/monopoly_agent.py` | Elige accion y propiedad, y devuelve la probabilidad conjunta. |
| `apply_action(..., target_property=None)` | `game/actions.py` | Aplica la accion sobre la propiedad elegida; sin objetivo conserva el comportamiento anterior. |

Flujo completo:

```text
get_legal_actions -> build_target_options -> select_agent_action
    -> apply_action(..., target_property=...)
```

## 2. Contexto de objetivo (16 valores)

La ruta `+2` describe una candidata. Los 16 valores son:

| Indice | Contenido | Escala |
| ---: | --- | --- |
| 0 | Ruta de objetivo | `+2.0` |
| 1 | Precio | `/1000` |
| 2 | Tipo | calle `1.0`, ferrocarril `0.5`, servicio `0.0`, otro `-0.5` |
| 3 | Casas | `/5` |
| 4 | Hipotecada | `0/1` |
| 5 | Propiedad del jugador | `0/1` |
| 6 | Tamano del grupo | `/10` |
| 7 | Proporcion propia del grupo | `0..1` |
| 8 | Proporcion rival del grupo | `0..1` |
| 9 | Grupo completo | `0/1` |
| 10 | Alquiler actual | `/1000` |
| 11 | Alquiler del siguiente nivel | `/1000` |
| 12 | Coste de casa | `/1000` |
| 13 | Valor de hipoteca | `/1000` |
| 14 | Coste de deshipoteca | `/1000` |
| 15 | Posicion en el tablero | `/40` |

## 3. Reglas de seleccion

- Con una sola candidata no se anade factor de politica: `target_index=-1`.
- Con dos o mas, la cabeza de objetivos muestrea y PPO aprende
  `log pi(a) + log pi(t | a)`.
- Las acciones forzadas, aleatorias o de exploracion marcan la transicion
  `on_policy=False`; el objetivo se elige al azar y no entrena la politica.
- Si la reserva de efectivo deja una accion con objetivo sin candidatas, esa
  accion se retira de la mascara antes de muestrear.
- Si un agente antiguo no acepta `target_options`, se reintenta sin ellos y se
  aplica la primera propiedad legal como antes.

## 4. Red y PPO

- `MonopolyPolicyNetwork` incorpora `target_layer`:
  `Linear(hidden + action_size + 16, 128) -> ReLU -> Linear(128, 1)`.
- `score_targets(features, actions, contexts)` puntua cada candidata.
- `store_transition` guarda `target_contexts`, `target_index`,
  `target_log_prob`, `action_log_prob`, `log_prob` conjunta y `on_policy`.
- `update_policy` reconstruye la distribucion de objetivos, suma su log-prob y
  su entropia, y mantiene la mascara de politica para las transiciones
  off-policy.
- Arquitectura `lstm_ppo_v4` con `target_hidden=128`. Los checkpoints `v3` y
  `v2` se rechazan.

## 5. Checklist de implementacion

- [x] `build_target_context` con ruta `+2` y 16 features.
- [x] `TARGET_ACTIONS`, `get_action_targets` y `apply_action` con objetivo.
- [x] `game/targeting.py` con contextos y propiedades por accion.
- [x] Cabeza de objetivos y seleccion conjunta en el agente.
- [x] PPO conjunto con contextos, indice y entropia de objetivo.
- [x] Version `lstm_ppo_v4` y validacion de metadatos.
- [x] Integracion en `run_training_episode`.
- [x] Integracion en `_perform_agent_action` de la GUI.
- [x] Pruebas de targeting, agente, PPO, modelos y GUI.
- [x] Fallback por firma para agentes sin `target_options`.
- [x] Mascara efectiva de acciones con objetivo sin candidatas.
- [x] Pruebas de fallback y mascara efectiva.
- [x] Validacion final: `pytest`, `pyflakes` y smoke de entrenamiento.
- [x] Commit de la fase 1.
- [x] Conectar `--build-exploration` al entrenador por consola.
- [x] Smoke de 2 agentes (20 episodios) con checkpoints v4.
- [x] Exploracion de construccion en la UI y arranque automatico del tablero.
- [x] Entrenamiento largo de los 10 agentes (2.000 episodios).
- [ ] Evaluacion limpia de los 10 agentes con `exploration=0`.

## 6. Verificacion

```bat
python -m pytest -q
python -m pyflakes models game tests train_agents_visual.py
```

Criterios de aceptacion:

1. `apply_action` actua sobre la propiedad pedida y falla si no es legal.
2. `build_target_options` devuelve formas `[n, 16]` y listas alineadas.
3. La probabilidad conjunta coincide con accion + objetivo.
4. PPO actualiza `target_layer` con perdidas finitas.
5. Un checkpoint v4 carga; uno v3 o v2 se rechaza.
6. La GUI y el entrenamiento aplican la propiedad elegida.

## 7. Despues del commit: 8 agentes

1. Smoke de 20-50 episodios con las tres habilidades activas.
2. Piloto de 100-200 episodios midiendo uso de objetivos por personalidad.
3. Entrenamiento largo de las 8 personalidades: `Balanceado`, `Agresivo`,
   `Conservador`, `Constructor`, `Oportunista`, `Monopolista`, `Especulador`
   y `Negociador`.
4. Evaluacion con `exploration=0`: win rate, patrimonio, bancarrotas,
   monopolios, casas, subastas, tratos y uso de cada accion con objetivo.

## 8. Resultado del smoke

Comando ejecutado:

```bat
python train_agents_visual.py --fresh --episodes 20 --agents 2 ^
  --personalities "Constructor,Monopolista" --skills todas ^
  --exploration 0.1 --build-exploration 0.3 --max-turns 300 --save-every 10
```

Resultado:

- 20 episodios, 18 victorias y 2 cierres por limite de turnos.
- Checkpoints `lstm_ppo_v4` con `state_size=80` y `target_hidden=128`.
- `training_state.json` guarda `build_exploration: 0.3`.
- Evaluacion posterior de 3 episodios con `exploration=0`:

| Agente | Comprar | Construir | Hipotecar | Deshipotecar | Vender casa |
| --- | ---: | ---: | ---: | ---: | ---: |
| Agente_Rojo | 3 | 33 | 149 | 145 | 3 |
| Agente_Azul | 59 | 67 | 59 | 10 | 43 |

Los dos agentes usaron las cuatro acciones con objetivo. El Rojo se apoyo en
hipotecas y deshipotecas; el Azul construyo y vendio casas para financiarse.
Con solo 20 episodios no se puede hablar de convergencia, pero el flujo de
aprendizaje y la cabeza de objetivos quedan verificados de extremo a extremo.

## 9. Lanzamiento en la UI

La ventana de entrenamiento y el dialogo del tablero incluyen la exploracion de
construccion. Para abrir el tablero y arrancar sin menus:

```bat
python launch_training.py --auto --episodes 2000 --agents 10 ^
  --max-turns 1000 --exploration 0.05 --build-exploration 0.15 ^
  --save-every 50
```

`--auto` crea los 10 agentes, activa subastas, comercio y gestion de fondos y
asigna las personalidades de `--personalities` en orden de color. El
entrenamiento corre en el tablero principal con una ventana de progreso y
guarda checkpoints v4 cada 50 episodios.

La sesion completa de 2.000 episodios, sus victorias y los 30 checkpoints
versionados con Git LFS estan en
[`ENTRENAMIENTO_10_AGENTES_2026-12-08.md`](ENTRENAMIENTO_10_AGENTES_2026-12-08.md).
