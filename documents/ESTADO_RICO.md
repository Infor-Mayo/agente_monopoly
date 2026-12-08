# Estado rico de 80 features

Este documento describe la observación que usa la red PPO `lstm_ppo_v3`.
El espacio de acciones sigue siendo de 10; solo cambió la entrada de la red.

## Bloques

| Índices | Tamaño | Contenido |
| --- | ---: | --- |
| 0-19 | 20 | Jugador: efectivo, patrimonio, posición, cárcel, cartera, casas, hoteles, hipotecas, monopolios, liquidez, capacidad de hipotecar y ranking. |
| 20-31 | 12 | Tablero y rivales: jugadores activos, propiedades libres, presión del rival más fuerte, distancia a ferrocarriles/servicios y quiebras. |
| 32-63 | 32 | Ocho grupos de color × (proporción propia, proporción rival, casas propias, casas rivales). |
| 64-79 | 16 | Contexto de la decisión: ruta, propiedad/casilla objetivo y datos específicos. |

Los primeros 64 valores son comunes a las tres rutas. El valor 64 identifica
la ruta:

- `+1`: acción principal (comprar, construir, hipotecar, pasar).
- `-1`: subasta.
- `0`: trato.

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

## Compatibilidad

- La arquitectura se guarda como `lstm_ppo_v3` y `state_size=80`.
- Los checkpoints `lstm_ppo_v2` de 20 features se rechazan con un mensaje
  explícito. No se pueden convertir porque el orden y el significado de las
  features cambian.
- Los checkpoints antiguos con claves `network.0.weight` tampoco son
  compatibles.

## Relación con la fase 1

La fase 1 añadirá acciones dirigidas a una propiedad concreta. Este estado ya
incluye la información de grupo, casas y propiedad objetivo necesaria para
enmascarar y puntuar esas acciones; el bloque de contexto se ampliará o
reutilizará sin cambiar el significado de los primeros 64 valores.

## Pruebas

`tests/test_observation.py` cubre el tamaño, la ruta, los grupos de color, el
contexto de compra/construcción, la subasta, el trato y la ausencia de efectos
secundarios sobre la partida.
