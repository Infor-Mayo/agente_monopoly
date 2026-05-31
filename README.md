# 🎲 Monopoly Game - Aplicación de Escritorio

[![Python](https://img.shields.io/badge/Python-3.7+-blue.svg)](https://python.org)
[![Tkinter](https://img.shields.io/badge/GUI-Tkinter-green.svg)](https://docs.python.org/3/library/tkinter.html)
[![License](https://img.shields.io/badge/License-Educational-yellow.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/Platform-Windows-lightgrey.svg)](https://www.microsoft.com/windows)

¡Bienvenido al juego clásico **Monopoly** recreado como una aplicación de escritorio nativa para Windows!

## 📸 Capturas de Pantalla

*Próximamente: Capturas de pantalla del juego en acción*

## 🎮 Características

- **Interfaz gráfica completa** con tablero visual del Monopoly
- **2-10 jugadores** pueden jugar simultáneamente
- **Todas las mecánicas clásicas**:
  - Movimiento con dados
  - Compra y venta de propiedades
  - Construcción de casas y hoteles
  - Cartas de Suerte y Caja de Comunidad
  - Sistema de cárcel
  - Impuestos y multas
  - Detección de bancarrota y victoria
- **Agentes de aprendizaje por refuerzo** entrenables visualmente
  - Entrenamiento de agentes RL con interfaz visual
  - Algoritmo REINFORCE con redes neuronales
  - Visualización en tiempo real de acciones de agentes
  - Tablero interactivo con movimiento de jugadores
  - Estadísticas detalladas con scroll
  - Registro de acciones tomadas por agentes
  - Visualización directa en el tablero principal
  - Hasta 10 jugadores en simulaciones de entrenamiento
  - Sin límite de agentes RL entrenables

## 🚀 Cómo ejecutar el juego

### Opción 1: Ejecutar directamente
1. Asegúrate de tener Python 3.7 o superior instalado
2. Navega al directorio del juego
3. Ejecuta: `python main.py`

### Opción 2: Ejecutar desde el archivo principal
- Doble clic en `main.py` (si tienes Python configurado)

### Opción 3: Entrenar agentes RL
1. Ejecuta: `python launch_training.py`
2. Selecciona "Entrenamiento Visual" en la interfaz
3. Configura los parámetros y agentes a entrenar
4. Haz clic en "Iniciar Entrenamiento"

## 🎯 Cómo jugar

1. **Configurar jugadores**: 
   - Haz clic en "Configurar Jugadores"
   - Ingresa el número de jugadores (2-6)
   - Introduce los nombres de cada jugador

2. **Jugar**:
   - Cada jugador por turno hace clic en "Lanzar Dados"
   - El jugador se mueve automáticamente en el tablero
   - Sigue las instrucciones en pantalla
   - Haz clic en "Terminar Turno" cuando termines

3. **Mecánicas del juego**:
   - **Salida**: Cobra $200 al pasar por ella
   - **Propiedades**: Puedes comprarlas si no tienen dueño
   - **Alquiler**: Pagas al dueño si caes en su propiedad
   - **Cárcel**: Puedes ser enviado por cartas o casillas especiales
   - **Cartas**: Sigue las instrucciones de las cartas de Suerte y Caja de Comunidad

## 📁 Estructura del proyecto

```
monipoliagent/
├── main.py                     # Archivo principal para ejecutar
├── monopoly_game.py            # Lógica principal del juego
├── game_gui.py                 # Interfaz gráfica
├── game_data.py                # Datos del juego (propiedades, cartas)
├── requirements.txt            # Dependencias (opcional)
├── launch_training.py          # Lanzador del entorno de entrenamiento
├── train_agents_visual.py      # Entrenamiento de agentes con visualización
├── demo_training.py            # Demo de entrenamiento
├── game/
│   ├── training_visualizer.py  # Visualizador de entrenamiento
│   └── ...                     # Otros módulos del juego
├── models/
│   ├── monopoly_agent.py       # Implementación de agentes RL
│   └── ...                     # Otros modelos
├── documents/
│   └── ENTRENAMIENTO_RL.md     # Documentación de entrenamiento
└── README.md                  # Este archivo
```

## 🛠️ Tecnologías utilizadas

- **Python 3.7+**
- **Tkinter** (incluido con Python) - Para la interfaz gráfica
- **CustomTkinter** - Interfaz moderna y mejorada
- **PyTorch** - Para implementación de agentes de aprendizaje por refuerzo
- **Librerías estándar**: random, json, dataclasses, enum

## 🎨 Características de la interfaz

- **Tablero visual** con todas las casillas del Monopoly clásico
- **Panel de jugadores** con información en tiempo real
- **Controles intuitivos** para lanzar dados y gestionar turnos
- **Colores distintivos** para cada jugador
- **Información del turno** y estado del juego

## 🔧 Personalización

Puedes modificar fácilmente:
- **Propiedades**: Edita `game_data.py` para cambiar precios y alquileres
- **Cartas**: Modifica las cartas de Suerte y Caja de Comunidad
- **Reglas**: Ajusta las reglas en `monopoly_game.py`
- **Interfaz**: Personaliza colores y diseño en `game_gui.py`

## 📋 Próximas características (en desarrollo)

- [ ] Sistema completo de compra/venta de propiedades
- [ ] Construcción de casas y hoteles
- [ ] Implementación completa de todas las cartas
- [ ] Sistema de hipotecas
- [ ] Sonidos y efectos visuales
- [ ] Guardado y carga de partidas
- [ ] Modo multijugador en red
- [ ] Temas personalizables
- [ ] Algoritmos de RL avanzados (PPO, A3C)
- [ ] Entrenamiento multi-agente competitivo

## 🐛 Reportar problemas

Si encuentras algún error o tienes sugerencias, por favor:
1. Describe el problema detalladamente
2. Incluye los pasos para reproducirlo
3. Menciona tu versión de Python y sistema operativo

## 📜 Licencia

Este proyecto es una recreación educativa del juego Monopoly. 
Monopoly es una marca registrada de Hasbro.

## 🎉 ¡Disfruta el juego!

¡Que tengas suerte comprando propiedades y construyendo tu imperio inmobiliario!

## 🤝 Contribuciones

¡Las contribuciones son bienvenidas! Si quieres mejorar el juego:

1. Fork el repositorio
2. Crea una rama para tu feature (`git checkout -b feature/AmazingFeature`)
3. Commit tus cambios (`git commit -m 'Add some AmazingFeature'`)
4. Push a la rama (`git push origin feature/AmazingFeature`)
5. Abre un Pull Request

## 📝 Roadmap

- [ ] Sistema completo de construcción de casas y hoteles
- [ ] Implementación completa de todas las cartas
- [ ] Sistema de hipotecas
- [ ] Sonidos y efectos visuales
- [ ] Guardado y carga de partidas
- [ ] Modo multijugador en red
- [ ] Temas personalizables
- [ ] Soporte para otros idiomas
- [ ] Mejoras en algoritmos de RL
- [ ] Dashboard de análisis de entrenamiento

## 📄 Licencia

Este proyecto es una recreación educativa del juego Monopoly. 
**Monopoly** es una marca registrada de **Hasbro**.

Este proyecto se distribuye bajo una licencia educativa. Ver `LICENSE` para más información.

## 👨‍💻 Autor

Creado por **Infor-Mayo** - [GitHub](https://github.com/Infor-Mayo)

---
*Creado con ❤️ usando Python y Tkinter*
