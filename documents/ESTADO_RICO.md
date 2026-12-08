# Estado rico de 80 features

Este documento describe la observación que usa la red PPO `lstm_ppo_v4`.
El espacio de acciones sigue siendo de 10; cambiaron la entrada de la red y la
cabeza que elige la propiedad concreta en las acciones con objetivo.

## Bloques

| Índices | Tamaño | Contenido |
| --- | ---: | --- |
| 0-19 | 20 | Jugador: efectivo, patrimonio, posición, cárcel, cartera, casas, hoteles, hipotecas, monopolios, liquidez, capacidad de hipotecar y ranking. |
| 20-31 | 12 | Tablero y rivales: jugadores activos, propiedades libres, presión del rival más fuerte, distancia a ferrocarriles/servicios y quiebras. |
| 32-63 | 32 | Ocho grupos de color × (proporción propia, proporción rival, casas propias, casas rivales). |
| 64-79 | 16 | Contexto de la decisión: ruta, propiedad/casilla objetivo y datos específicos. |

Los primeros 64 valores son comunes a todas las rutas. El valor 64 identifica
la ruta:

- `+1`: acción principal (comprar, construir, hipotecar, pasar).
- `-1`: subasta.
- `0`: trato.
- `+2`: propiedad candidata de una acción con objetivo.

Así la misma red y el mismo checkpoint se reutilizan en todas las decisiones.

## Grupos de color

El orden es estable y coincide con el tablero:

`brown`, `lightblue`, `pink`, `orange`, `red`, `yellow`, `green`, `darkblue`.

Para cada grupo, a partir de la posición 32:

1. Proporción de propiedades del grupo que posee el jugador.
2. Proporción que posee cualquier rival.
3. Casas propias en el grupo, divididas entre 15.
4. Casas rivales en el grupo, divididas entre 15.

El monopolio se deduce cuando la proporción propia es `1.0`. Las casas
rivales permiten detectar qué color está desarrollando cada oponente.

## Contexto principal (64-79)

`1` si la casilla es una propiedad, `0` si es una casilla especial; precio,
tipo (calle/ferrocarril/servicio), propietario, si comprarla completaría el
color, tamaño del grupo, proporciones, casas, hipoteca, alquiler real y si se
puede construir.

## Contexto de subasta (64-79)

Precio, puja máxima permitida, relación entre presupuesto y precio, colchón de
efectivo, tamaño y reparto del grupo, si completa el color, dinero y
propiedades de los rivales, posición, tipo de propiedad y número de turno.

## Contexto de trato (64-79)

Precio de la propiedad objetivo, efectivo disponible, tamaño y reparto del
grupo, si completa el color, y dinero, propiedades, monopolios, patrimonio y
posición del socio.

## Contexto de objetivo (64-79)

Describe una propiedad candidata para construir, hipotecar, deshipotecar o
vender una casa: precio, tipo, casas, hipoteca, si pertenece al jugador,
tamaño y reparto del grupo, si completa el color, alquiler actual, alquiler
del siguiente nivel, coste de casa, valor de hipoteca, coste de deshipoteca y
posición en el tablero.

La cabeza de objetivos de la red recibe la representación LSTM de la decisión,
un one-hot de la acción principal y este contexto. Puntúa todas las candidatas
legales y PPO optimiza la probabilidad conjunta de acción y objetivo. Con una
sola candidata la elección es determinista y no aporta factor de política.

## Compatibilidad

- La arquitectura se guarda como `lstm_ppo_v4` y `state_size=80`. La cabeza de
  objetivos añade `target_layer.*` y `target_hidden=128`.
- Los checkpoints `lstm_ppo_v3` no tienen la cabeza de objetivos y se rechazan.
- Los checkpoints `lstm_ppo_v2` de 20 features se rechazan con un mensaje
  explícito. No se pueden convertir porque el orden y el significado de las
  features cambian.
- Los checkpoints antiguos con claves `network.0.weight` tampoco son
  compatibles.

## Relación con la fase 1

La fase 1 ya está implementada: las acciones dirigidas eligen una propiedad
concreta mediante `game/targeting.py` y la cabeza de objetivos. El bloque de
contexto de 80 features no cambia de tamaño; la ruta `+2` reutiliza los 16
valores del contexto para describir cada candidata.

## Pruebas

`tests/test_observation.py` cubre el tamaño, la ruta, los grupos de color, el
contexto de compra/construcción, la subasta, el trato y la ausencia de efectos
secundarios sobre la partida.
