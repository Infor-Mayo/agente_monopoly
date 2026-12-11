# 🎲 Monopoly - MonipoliAgent

Juego de Monopoly para escritorio con agentes de aprendizaje por refuerzo
(REINFORCE + LSTM). Interfaz en español, 2–10 jugadores y entrenamiento real
sobre el motor del juego.

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://python.org)
[![GUI](https://img.shields.io/badge/GUI-CustomTkinter-green.svg)](https://github.com/TomSchimansky/CustomTkinter)
[![License](https://img.shields.io/badge/License-Educational-yellow.svg)](LICENSE)

## Características

- Tablero completo de Monopoly con 40 casillas y 2–10 jugadores.
- Compra, alquiler, ferrocarriles, servicios, cárcel, impuestos y cartas.
- Casas y hoteles, hipotecas y deshipotecas, venta de casas.
- Subastas por rondas con cuenta atrás tras la mejor puja cuando un jugador
  rechaza comprar una propiedad. En la GUI el cierre tarda 25 s, se reinicia
  al escribir y ofrece botones «Siguiente 10» y «Siguiente 100».
- Intercambios de propiedades y dinero entre jugadores.
- Avisos y confirmaciones con tarjetas temáticas de Monopoly en lugar de
  ventanas nativas del sistema.
- Tirada inicial de dados para decidir quién empieza; los empates se
  desempatan solo entre los jugadores con la suma más alta.
- Agentes RL que juegan solos, cargados desde `agents/*.pth`.
- Entrenamiento visual en el tablero principal o por consola, con métricas de
  aprendizaje y estrategias detectadas por agente.
- Reinicio limpio de partida sin cerrar la aplicación.
- Opciones persistentes (animación de dados, velocidad, último número de
  jugadores y carpeta de modelos).

## Instalación

Requiere **Python 3.10 o superior**. En Windows lo más rápido es:

```bat
install.bat
```

El instalador crea `venv/` e instala las dependencias. Manualmente:

```bat
python -m venv venv
call venv\Scripts\activate.bat
pip install -r requirements.txt
pip install -r requirements-train.txt
pip install -r requirements-dev.txt
```

- `requirements.txt`: juego (CustomTkinter, NumPy).
- `requirements-train.txt`: PyTorch para agentes y entrenamiento.
- `requirements-dev.txt`: pytest.

El juego funciona sin PyTorch; en ese caso los agentes RL quedan desactivados.

## Jugar

```bat
Iniciar_Monopoly.bat
```

o directamente:

```bat
venv\Scripts\python.exe main.py
```

1. Pulsa **Configurar Jugadores** y elige 2–10 jugadores.
2. Marca como **Agente RL** los jugadores que quieras que controle la IA.
3. Pulsa **Iniciar Juego**: cada jugador lanza dos dados y empieza quien
   saque la suma más alta. Si hay empate, solo los empatados vuelven a tirar.
4. Pulsa **Lanzar Dados** y usa los botones de acción:
   - **Comprar** propiedad.
   - **Pasar** / rechazar compra (activa la subasta).
   - **Construir** casa u hotel.
   - **Hipotecar** / **Deshipotecar**: al levantar la hipoteca se paga el
     valor hipotecario (50 % del precio) más un 10 % de interés.
   - **Vender Casa**.
   - **Intercambiar** propiedades y dinero. Con la mesa de tratos abierta,
     haz clic en tus propiedades del tablero para ofrecerlas (marcador verde)
     y en las del rival para pedirlas (marcador dorado). Al clicar una
     propiedad, su dueño pasa automáticamente a ser el rival del trato.
     Revisa ambos lados y pulsa **Proponer intercambio**.
5. Los agentes juegan sus turnos automáticamente, sin diálogos modales.

Cuando un jugador paga a otro (alquiler, dinero en un trato o cartas que
reparten efectivo), verás billetes volar desde la ficha del pagador hasta la
del cobrador y el importe cobrado sobre el tablero.

### Reglas de turno y cárcel

- Si sacas dobles, vuelves a lanzar los dados.
- El tercer doble consecutivo te envía a la cárcel **sin mover la ficha**.
- En la cárcel, cada turno eliges entre usar una carta, pagar $50 o intentar
  sacar dobles.
- Al tercer turno en la cárcel, si no sacas dobles pagas los $50
  obligatoriamente y avanzas con la tirada.
- Salir de la cárcel con dobles consume el turno: caminas esa tirada, pero no
  vuelves a lanzar.

## Entrenamiento

### Visual (interfaz)

```bat
venv\Scripts\python.exe launch_training.py
```

Elige **Entrenamiento Visual** para ver la partida en el tablero principal, o
**Entrenamiento en Segundo Plano** para abrir una consola aparte.

La ventana visual permite elegir de 2 a 10 agentes, una personalidad por
agente, episodios, límite de turnos, fin de episodio, subastas/comercio/fondos,
frecuencia de tratos, autoguardado, exploración y exploración de construcción.
Para entrenar negociación se recomiendan 2 agentes: las subastas y los tratos
1 contra 1 son más claros y los episodios avanzan más rápido. Con 4 o más se
entrena una mesa completa. En la ventana visual el autoguardado es cada 100
episodios por defecto; en consola, cada 25.

También se puede abrir el tablero y empezar sin pasar por el menú:

```bat
venv\Scripts\python.exe launch_training.py --auto --episodes 2000 --agents 10 ^
  --max-turns 1000 --exploration 0.05 --build-exploration 0.15 ^
  --save-every 50
```

`--auto` usa las tres habilidades, 15 turnos entre tratos y la lista de
personalidades indicada en `--personalities`. El tablero muestra las partidas
en vivo y la ventana de progreso resume el aprendizaje por agente.

### Consola

```bat
venv\Scripts\python.exe train_agents_visual.py --episodes 500 --agents 4
venv\Scripts\python.exe train_agents_visual.py --episodes 0 --agents 4 --max-turns 0
venv\Scripts\python.exe train_agents_visual.py --episodes 0 --agents 4 --load-existing

rem Una personalidad distinta por agente (en orden Rojo, Azul, Verde, Amarillo)
venv\Scripts\python.exe train_agents_visual.py --agents 4 ^
  --personalities "Constructor,Monopolista,Conservador,Agresivo"

rem Tambien se pueden indicar por nombre
venv\Scripts\python.exe train_agents_visual.py --agents 4 ^
  --personalities "Agente_Rojo=Especulador,Agente_Azul=Constructor"

rem Terminar cuando quiebre el primer jugador (en vez de esperar al total - 1)
venv\Scripts\python.exe train_agents_visual.py --agents 4 ^
  --termination first_player

rem Entrenar solo subastas y comercio, con un trato cada 10 turnos
venv\Scripts\python.exe train_agents_visual.py --agents 2 ^
  --skills "subastas,comercio" --trade-every 10 ^
  --personalities "Negociador,Negociador"
```

- `--episodes 0` entrena hasta pulsar `Ctrl+C`.
- `--max-turns` controla los turnos máximos por episodio. El valor por
  defecto es `2000` (el límite anterior era `500`); `0` lo elimina por
  completo. Sin límite, un episodio puede alargarse si los agentes no
  quiebran, pero puedes detenerlo en cualquier momento.
- `--personality` fija la personalidad por defecto; `--personalities` permite
  asignar una distinta a cada agente, ya sea por orden o con
  `Agente_Nombre=Personalidad`. Las opciones son `Balanceado`, `Agresivo`,
  `Conservador`, `Constructor`, `Oportunista`, `Monopolista`, `Especulador`
  y `Negociador` (subastas eficientes, tratos y liquidez).
- `--termination` decide cuándo acaba el episodio:
  - `total_minus_one` (por defecto): hasta que todos menos uno quiebren.
  - `first_player`: hasta que quiebre el primer jugador de la partida.
- `--load-existing` empieza una sesión nueva usando el mejor modelo compatible
  de cada color. Para continuar donde se quedó, vuelve a ejecutar el comando
  **sin** `--load-existing`: el progreso se reanuda solo desde `agents/`.
- `--fresh` ignora el progreso guardado y empieza de cero.
- `--save-every 25` autoguarda modelos y estado cada 25 episodios (por
  defecto). Con `0` solo guarda al terminar. Si se corta la luz, la próxima
  ejecución continúa desde el último autoguardado.
- `--skills` activa las habilidades avanzadas: `todas` (por defecto),
  `ninguna` o una lista con `subastas`, `comercio` y `fondos`.
- `--trade-every` indica cada cuántos turnos se intenta un intercambio
  (por defecto `15`).
- `--exploration 0.05` prueba un 5 % de acciones legales al azar durante el
  entrenamiento. Sirve para que un agente descubra conductas que su política
  actual casi nunca elige, como construir; en evaluación se usa `0`.
- `--build-exploration 0.15` fuerza construir cuando es legal con esa
  probabilidad. Acelera la recogida de datos de casas y alquileres; esas
  transiciones se usan para la cabeza de valor, no para la pérdida de política
  porque la acción no la eligió la política.
- Cada sesión guarda checkpoints en `agents/`, con la personalidad de cada
  agente en el nombre y en el índice. El estado de la sesión se guarda en
  `agents/training_state.json` (incluye habilidades y métricas de negociación).
- El progreso muestra recompensa media por agente, patrimonio, acciones
  realizadas, estrategia detectada (constructor, monopolista, agresivo,
  conservador, especulador, oportunista o balanceado) y el motivo de cierre
  de cada episodio (victoria, bancarrota del primer jugador, límite de turnos
  o detenido).

### Estado rico

La red PPO recibe un vector de **80 features** en lugar de las 20 anteriores:

- **Jugador (20):** efectivo, patrimonio, posición, cárcel, cartera, casas,
  hoteles, hipotecas, monopolios desarrollados, liquidez y capacidad de
  hipotecar.
- **Tablero y rivales (12):** jugadores activos, propiedades libres, presión
  del rival más fuerte, distancia a ferrocarriles y servicios y quiebras.
- **Grupos de color (32):** para cada uno de los ocho colores, proporción
  propia, proporción rival, casas propias y casas rivales. El monopolio se
  deduce cuando la proporción propia es 1.
- **Contexto de la decisión (16):** casilla actual, propiedad subastada,
  trato propuesto o propiedad candidata. El primer valor identifica la ruta:
  `+1` acción principal, `-1` subasta, `0` trato y `+2` objetivo.

Las rutas comparten los primeros 64 valores, así que la misma red y el mismo
checkpoint deciden compras, construcción, subastas y tratos sin cambiar
`action_size=10`.

### Acciones con objetivo

Construir, hipotecar, deshipotecar y vender una casa necesitan elegir una
propiedad concreta. El agente mantiene las 10 acciones y añade una **cabeza de
objetivos** que puntúa cada propiedad candidata con la representación LSTM, la
acción elegida y su contexto de 16 features. La probabilidad que aprende PPO
es la conjunta de acción y objetivo; si solo hay una candidata, no se añade
factor de política.

`game/targeting.py` construye las opciones legales por acción y
`apply_action(..., target_property=...)` aplica sobre la propiedad elegida. Si
se pasa una propiedad que no es legal, la acción falla en vez de redirigirse
en silencio; sin objetivo se conserva el comportamiento anterior (primera
propiedad legal). La GUI y el entrenamiento usan la misma API. El detalle
técnico y el checklist de la fase están en
[`documents/ACCIONES_OBJETIVO.md`](documents/ACCIONES_OBJETIVO.md).

### Subastas, comercio, fondos y construcción

El entrenamiento avanzado enseña cinco hábitos con la misma red de 80
features y 10 acciones:

- **Subastas:** cuando un agente decide no comprar, la propiedad se subasta.
  Cada agente elige una puja entre opciones legales que nunca tocan su colchón
  de efectivo. La recompensa penaliza pagar por encima del precio de lista.
  En la GUI, la tarjeta de subasta permite escribir el importe, redondearlo
  con los botones «Siguiente 10» o «Siguiente 100» y reinicia el contador de
  25 segundos con cada tecla para que dé tiempo a pujar.
- **Comercio:** cada `--trade-every` turnos un agente propone un trato para
  conseguir una propiedad que le falta y completar un color. Puede ofrecer
  dinero, una propiedad o ambos; el socio acepta si no pierde patrimonio y
  conserva liquidez.
- **Gestión de fondos:** si no puede pagar un alquiler o impuesto, el agente
  vende casas e hipoteca propiedades antes de declararse en bancarrota.
- **Construcción:** se exige un colchón de efectivo antes de construir. La
  personalidad `Negociador` premia cada casa y hotel, y bonifica desarrollar
  los colores que completa por intercambio; así los monopolios generan rentas
  altas y las partidas pueden cerrarse por bancarrota.
- **Colores completos:** las ofertas de comercio se generan solo para
  propiedades que le faltan al proponente para completar un grupo, y el socio
  exige una prima si el trato le entrega un monopolio al otro.

La pestaña de estadísticas muestra subastas ganadas, tratos aceptados,
monopolios conseguidos por trato y fondos reunidos por agente. También puedes
usar `entrenar_agentes.py` para un menú interactivo con estas opciones.

### Modelos

Los checkpoints se guardan en `agents/` con nombres como:

```
Agente_Rojo_ep200_Balanceado_20260608_180552.pth
Agente_Azul_final_Balanceado_20260608_180553.pth
```

- `agents/index.json` registra el **mejor** checkpoint de cada agente, el
  **último** guardado y sus métricas (win rate y recompensa media).
- El juego carga el mejor modelo del índice; si el índice no existe, usa el
  checkpoint con mayor número de episodios (`final` cuenta como el mejor).
- Cada sesión conserva el mejor modelo y los 3 checkpoints más recientes por
  agente. Los modelos antiguos que nunca se registraron no se borran solos.
- Son compatibles los modelos con `state_size=80`, `action_size=10` y
  arquitectura `lstm_ppo_v4` (incluye la cabeza de objetivos).
- Los checkpoints `lstm_ppo_v3` (sin cabeza de objetivos), los `lstm_ppo_v2`
  de 20 features y los antiguos con claves `network.0.weight` **no** son
  compatibles; hay que reentrenarlos con el estado rico y las acciones con
  objetivo.
- Los checkpoints `agents/*.pth` se versionan con **Git LFS**. Ejecuta
  `git lfs install` antes de clonar y `git lfs pull` si los archivos llegaron
  como punteros. El índice y el estado de la sesión
  (`agents/index.json`, `agents/training_state.json`) se versionan como texto.
- Resultados y modelos de la sesión de 10 agentes y 2.000 episodios en
  [`documents/ENTRENAMIENTO_10_AGENTES_2026-12-08.md`](documents/ENTRENAMIENTO_10_AGENTES_2026-12-08.md).
- En **Opciones** puedes cambiar la carpeta de modelos; se usa tanto para
  cargar agentes como para guardar los checkpoints del entrenamiento. Las
  rutas relativas se resuelven contra la raíz del proyecto o del ejecutable.

## Pruebas

```bat
venv\Scripts\python.exe -m pytest -q
```

Cubren motor, alquileres, cárcel, casas, hipotecas, bancarrota, subastas,
intercambios, reinicio, agente RL, acciones con objetivo, checkpoints, registro
y retención de modelos, entorno de entrenamiento, opciones y smoke tests de
GUI/entrenamiento.

## Crear un ejecutable

```bat
venv\Scripts\python.exe build_exe.py
```

Genera `dist/MonipoliAgent.exe` sin PyTorch (juego humano). Para incluir los
agentes RL:

```bat
venv\Scripts\python.exe build_exe.py --with-torch --onedir
```

Copia los `.pth` que quieras usar a `dist/agents/`.

## Estructura del proyecto

```
monipoliagent/
├── main.py                     # Punto de entrada del juego
├── launch_training.py          # Lanzador de entrenamiento visual
├── train_agents_visual.py      # Entrenador real por consola
├── entrenar_agentes.py         # Menú de entrenamiento
├── build_exe.py                # Empaquetado con PyInstaller
├── install.bat                 # Instalación de dependencias
├── Iniciar_Monopoly.bat        # Inicio rápido en Windows
├── requirements*.txt
├── game/
│   ├── engine.py               # Reglas: propiedades, alquileres, bancarrota
│   ├── actions.py              # Espacio de acciones y máscaras legales
│   ├── trading.py              # Validación y ejecución de intercambios
│   ├── data.py                 # Tablero, cartas y configuración
│   ├── gui.py                  # Interfaz principal
│   ├── board_renderer.py       # Dibujo del tablero
│   ├── training_env.py         # Episodios headless con reglas reales
│   ├── training_visualizer.py  # Entrenamiento visual en el tablero
│   ├── rewards.py              # Recompensas y personalidades
│   ├── settings.py             # Persistencia de opciones
│   └── ui_theme.py             # Colores y estilos
├── models/
│   ├── monopoly_agent.py       # Red LSTM + REINFORCE
│   └── model_store.py          # Descubrimiento y carga de checkpoints
├── agents/                     # Checkpoints .pth (no versionados)
├── tests/                      # pytest
└── documents/                  # Notas históricas de desarrollo
```

## Documentación

El README es la guía vigente. Los archivos de `documents/` son notas
históricas de versiones anteriores y pueden mencionar módulos que ya no
existen (`game_gui.py`, `monopoly_game.py`, `game_data.py`).

## Licencia

Recreación educativa de Monopoly. **Monopoly** es una marca registrada de
**Hasbro**. Este proyecto se distribuye con fines educativos; consulta
`LICENSE`.

---

Creado por **Infor-Mayo** · [GitHub](https://github.com/Infor-Mayo)
