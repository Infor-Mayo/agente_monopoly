# 🎲 Monopoly Game - Aplicación de Escritorio

¡Bienvenido al juego clásico Monopoly recreado como una aplicación de escritorio para Windows!

## 🎮 Características

- **Interfaz gráfica completa** con tablero visual del Monopoly
- **2-6 jugadores** pueden jugar simultáneamente
- **Todas las mecánicas clásicas**:
  - Movimiento con dados
  - Compra y venta de propiedades
  - Construcción de casas y hoteles
  - Cartas de Suerte y Caja de Comunidad
  - Sistema de cárcel
  - Impuestos y multas
  - Detección de bancarrota y victoria

## 🚀 Cómo ejecutar el juego

### Opción 1: Ejecutar directamente
1. Asegúrate de tener Python 3.7 o superior instalado
2. Navega al directorio del juego
3. Ejecuta: `python main.py`

### Opción 2: Ejecutar desde el archivo principal
- Doble clic en `main.py` (si tienes Python configurado)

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
├── main.py              # Archivo principal para ejecutar
├── monopoly_game.py     # Lógica principal del juego
├── game_gui.py          # Interfaz gráfica
├── game_data.py         # Datos del juego (propiedades, cartas)
├── requirements.txt     # Dependencias (opcional)
└── README.md           # Este archivo
```

## 🛠️ Tecnologías utilizadas

- **Python 3.7+**
- **Tkinter** (incluido con Python) - Para la interfaz gráfica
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

---
*Creado con ❤️ usando Python y Tkinter*
