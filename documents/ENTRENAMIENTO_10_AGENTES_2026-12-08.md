# Entrenamiento de 10 agentes (2.000 episodios)

Sesión completa ejecutada en la UI del tablero entre el 7 de diciembre de 2026
a las 23:07 y el 8 de diciembre a las 02:25 (hora local).

## Configuración

| Parámetro | Valor |
| --- | --- |
| Agentes | 10 |
| Episodios | 2.000 |
| Turnos máximos por episodio | 1.000 |
| Fin del episodio | total - 1 |
| Exploración general | 5 % |
| Exploración de construcción | 15 % |
| Habilidades | subastas, comercio y gestión de fondos |
| Trato cada | 15 turnos |
| Autoguardado | cada 50 episodios |
| Arquitectura | `lstm_ppo_v4`, `state_size=80`, `action_size=10` |

Personalidades:

| Agente | Personalidad | Victorias |
| --- | --- | ---: |
| Agente_Rojo | Balanceado | 98 |
| Agente_Azul | Agresivo | 76 |
| Agente_Verde | Conservador | 710 |
| Agente_Amarillo | Constructor | 134 |
| Agente_Morado | Oportunista | 94 |
| Agente_Naranja | Monopolista | 160 |
| Agente_Rosa | Especulador | 534 |
| Agente_Marron | Negociador | 55 |
| Agente_Celeste | Constructor | 87 |
| Agente_Magenta | Negociador | 52 |

Las 2.000 partidas terminaron por victoria o por límite de turnos según el
estado guardado. `Agente_Verde` y `Agente_Rosa` concentran la mayoría de las
victorias de esta sesión; el resto de personalidades sigue necesitando ajustes.

## Modelos versionados

`agents/index.json` referencia 30 checkpoints: el mejor, el del episodio 2.000
y el final de cada agente. Todos cargan como `lstm_ppo_v4` con 80 features y
10 acciones.

| Agente | Mejor checkpoint | Episodio |
| --- | --- | ---: |
| Agente_Rojo | `Agente_Rojo_ep600_Balanceado_20261208_000703.pth` | 600 |
| Agente_Azul | `Agente_Azul_ep100_Agresivo_20261207_231833.pth` | 100 |
| Agente_Verde | `Agente_Verde_ep1900_Conservador_20261208_021517.pth` | 1.900 |
| Agente_Amarillo | `Agente_Amarillo_ep50_Constructor_20261207_231311.pth` | 50 |
| Agente_Morado | `Agente_Morado_ep350_Oportunista_20261207_234326.pth` | 350 |
| Agente_Naranja | `Agente_Naranja_ep850_Monopolista_20261208_003324.pth` | 850 |
| Agente_Rosa | `Agente_Rosa_epfinal_Especulador_20261208_022547.pth` | final |
| Agente_Marron | `Agente_Marron_ep300_Negociador_20261207_233847.pth` | 300 |
| Agente_Celeste | `Agente_Celeste_ep200_Constructor_20261207_232814.pth` | 200 |
| Agente_Magenta | `Agente_Magenta_ep50_Negociador_20261207_231311.pth` | 50 |

Los checkpoints están en Git LFS. Para clonar y jugar:

```bat
git lfs install
git clone https://github.com/Infor-Mayo/agente_monopoly.git
cd agente_monopoly
git lfs pull
```

Si el repositorio ya estaba clonado antes de activar LFS, ejecuta
`git lfs pull` para reemplazar los punteros por los archivos reales.

## Limitaciones

Las victorias de la tabla son las de la sesión de entrenamiento, con 5 % de
acciones aleatorias y 15 % de construcción forzada. No sustituyen una
evaluación limpia. La siguiente medición debe usar `exploration=0` y
`build_exploration=0`, con semillas nuevas, y comparar patrimonio, quiebras,
monopolios, casas, subastas y tratos por agente.
