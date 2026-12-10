# Evaluación final de los ocho agentes RL

> **Nota:** esta evaluación corresponde a la fase anterior de 8 agentes. Los
> modelos actuales de 10 agentes y 2.000 episodios están documentados en
> [`ENTRENAMIENTO_10_AGENTES_2026-12-08.md`](ENTRENAMIENTO_10_AGENTES_2026-12-08.md).

## Modelos entregados

Los modelos finales son los checkpoints `ep745` guardados el
`2026-12-07 04:27:34`:

```
agents/Agente_Rojo_ep745_Negociador_20261207_042734.pth
agents/Agente_Azul_ep745_Constructor_20261207_042734.pth
agents/Agente_Verde_ep745_Monopolista_20261207_042734.pth
agents/Agente_Amarillo_ep745_Especulador_20261207_042734.pth
agents/Agente_Morado_ep745_Oportunista_20261207_042734.pth
agents/Agente_Naranja_ep745_Agresivo_20261207_042734.pth
agents/Agente_Rosa_ep745_Conservador_20261207_042734.pth
agents/Agente_Marron_ep745_Balanceado_20261207_042734.pth
```

`agents/index.json` apunta a estos ocho archivos como `best` y `latest`.
Las métricas de `win_rate` del índice son las de la evaluación de mesa de
8 jugadores (40 semillas), no las de la liga 1v1.

## Protocolo de evaluación

- Mesa de 8 agentes, uno por personalidad.
- 40 semillas nuevas: `8600` a `8639`.
- Máximo 3000 turnos por partida.
- Todas las habilidades activas: subastas, tratos y gestión de fondos.
- Un intento de trato cada 10 turnos.
- Sin exploración epsilon ni exploración forzada de construcción.
- El prior de acciones principales guardado en cada checkpoint
  (`+3` comprar, `+6` construir) se aplica solo a las acciones principales;
  no contamina las decisiones de subasta ni de trato.

## Resultados globales

Victorias: Naranja 14, Rojo 10, Morado 6, Amarillo 5, Azul 2, Verde 2,
Marrón 1, Rosa 0. Las 40 partidas terminaron por victoria.

| Agente | Victorias | Quiebras | Props | Casas | Monopolios | Desarrollados | Construcciones | Subastas | Tratos | Fondos | Patrimonio |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Rojo | 10 | 30 | 10.1 | 16.2 | 2.27 | 1.43 | 716/716 | 1/47 | 88/180 | 15 810 | 4 844 |
| Azul | 2 | 38 | 6.4 | 6.1 | 1.57 | 1.20 | 273/273 | 9/45 | 108/143 | 12 380 | 894 |
| Verde | 2 | 38 | 5.8 | 4.0 | 0.97 | 0.62 | 183/183 | 0/45 | 69/180 | 16 515 | 1 202 |
| Amarillo | 5 | 35 | 7.2 | 9.1 | 1.35 | 0.90 | 413/415 | 2/46 | 94/163 | 18 460 | 2 298 |
| Morado | 6 | 34 | 9.3 | 9.2 | 2.05 | 1.18 | 403/407 | 36/48 | 108/163 | 18 720 | 3 331 |
| Naranja | 14 | 26 | 12.4 | 20.3 | 3.08 | 1.90 | 874/874 | 0/45 | 133/161 | 19 525 | 6 019 |
| Rosa | 0 | 40 | 3.9 | 0.6 | 0.65 | 0.53 | 251/432 | 0/47 | 92/119 | 12 800 | 0 |
| Marrón | 1 | 39 | 3.4 | 0.9 | 0.45 | 0.28 | 49/49 | 1/46 | 41/132 | 7 920 | 573 |

`Props`, `Casas`, `Monopolios` y `Desarrollados` son el máximo medio
alcanzado durante la partida. `Construcciones` es elegidas/legales;
`Subastas` es ganadas/entradas; `Tratos` es aceptados/propuestos.

## Matriz de habilidades

Episodios (de 40) en los que cada agente usó la habilidad al menos una vez:

| Agente | Compra | Puja | Gana subasta | Trato | Construye | Monopolio | Desarrolla | Reúne fondos |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Rojo | 40 | 26 | 1 | 39 | 22 | 23 | 22 | 28 |
| Azul | 40 | 26 | 8 | 40 | 30 | 31 | 29 | 28 |
| Verde | 39 | 25 | 0 | 37 | 17 | 17 | 16 | 35 |
| Amarillo | 40 | 26 | 2 | 38 | 15 | 16 | 14 | 34 |
| Morado | 40 | 28 | 22 | 36 | 26 | 26 | 25 | 28 |
| Naranja | 40 | 26 | 0 | 40 | 27 | 28 | 27 | 24 |
| Rosa | 39 | 27 | 0 | 36 | 21 | 22 | 21 | 35 |
| Marrón | 39 | 26 | 1 | 34 | 11 | 11 | 11 | 31 |

Las ocho personalidades compran, pujan, comercian, construyen, completan
al menos un monopolio, desarrollan un grupo y reúnen fondos. La cobertura
de habilidades es completa; no depende de que el agente gane la partida.

## Lectura por personalidad

- **Naranja (Agresivo)**: la personalidad más fuerte en mesa. Gana 14/40,
  alcanza 20.3 casas y 3.08 monopolios de media, y construye en 27/40
  partidas. Es el referente de desarrollo.
- **Rojo (Negociador)**: 10 victorias, 16.2 casas y 2.27 monopolios. Muy
  activo en tratos (88 aceptados de 180 propuestos) y en construcción.
- **Morado (Oportunista)**: el mejor subastador. Gana 22/48 subastas y
  obtiene 37 monopolios por trato; compensa el sobrepago de 2 253 con
  desarrollo y rentas.
- **Amarillo (Especulador)**: 5 victorias, 9.1 casas y 2 subastas ganadas.
  Su construcción ya no está bloqueada y completa monopolios en 16/40.
- **Azul (Constructor)**: 30/40 partidas con construcción y 31/40 con
  monopolio; su problema es la supervivencia (38 quiebras), no la falta
  de habilidades.
- **Verde (Monopolista)**: completa monopolio en 17/40 y reúne fondos en
  35/40, pero casi no logra subastas y queda muy endeudado.
- **Marrón (Balanceado)**: compra, puja y comercia de forma constante,
  pero construye solo en 11/40 y gana 1/40. Es el siguiente objetivo de
  entrenamiento.
- **Rosa (Conservador)**: construye y completa monopolio en más de la
  mitad de las partidas y reúne fondos en 35/40, pero sigue vendiendo las
  casas para pagar alquileres y termina en bancarrota las 40 veces. La
  penalización por vender casas y el bono por cobrar renta están activos,
  pero aún no revierten ese ciclo.

## Ajustes aplicados

- Prior de acciones principales configurable y guardado en el checkpoint:
  `+3` a comprar y `+6` a construir. Se aplica solo en el espacio de
  acciones principal, no en subastas ni tratos.
- Exploración dirigida a construir solo cuando queda un colchón seguro
  (`efectivo restante >= reserva + 100`).
- `update_every` configurable para que construir reciba crédito de rentas
  futuras.
- Bono común de desarrollo elevado para que ninguna personalidad ignore
  la casa más cara.
- Recompensa de `Conservador`: penaliza vender casas y premia cobrar
  renta, sin castigar tener propiedades.
- `agents/index.json` promovido a los `ep745` y con métricas de mesa.

## Modelos descartados

El ajuste posterior en mesa de 8 (`ep775`, 30 episodios) se descartó:
Naranja y Amarillo concentraron las victorias y el resto perdió
construcción y monopolios (Rosa 0/30 y Marrón 1/30, con 0,6 y 1,7 casas
medias). Los `ep745`, evaluados en semillas nuevas, conservan mejor la
cobertura de habilidades y un reparto de victorias más amplio.

## Verificación

- `pytest`: 144 pruebas superadas.
- `pyflakes`: limpio en `game`, `models`, `train_agents_visual.py` y
  `tests`.
- Carga de la GUI comprobada: los ocho colores resuelven su checkpoint
  `ep745` mediante `find_best_model` y `load_agent_for_color`.

## Conclusión

Los ocho agentes están entrenados con personalidades distintas y todos
ejecutan las habilidades requeridas: compran, subastan, comercian,
gestionan fondos, construyen y completan monopolios. Naranja, Rojo y
Morado dominan la mesa; Azul, Verde, Amarillo y Marrón cumplen las
habilidades pero necesitan más entrenamiento para sobrevivir; Rosa
completa monopolios de forma intermitente pero sigue siendo la más
frágil. La siguiente mejora debe centrarse en la supervivencia de Rosa y
Marrón, no en añadir nuevas habilidades.
