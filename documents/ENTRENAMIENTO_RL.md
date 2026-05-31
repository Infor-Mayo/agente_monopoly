# Entrenamiento de Agentes de Aprendizaje por Refuerzo

## Descripción

Este proyecto incluye un entorno completo de entrenamiento visual para agentes de aprendizaje por refuerzo (RL) que pueden jugar al Monopoly. Los agentes se entrenan utilizando el algoritmo REINFORCE, un método de política basado en gradientes.

## Arquitectura del Sistema

### Componentes Principales

1. **MonopolyAgent** (`models/monopoly_agent.py`)
   - Implementación del agente RL usando PyTorch
   - Red neuronal para política de decisiones
   - Algoritmo REINFORCE para entrenamiento

2. **TrainingVisualizer** (`game/training_visualizer.py`)
   - Interfaz gráfica para entrenamiento visual
   - Configuración de parámetros de entrenamiento
   - Visualización en tiempo real del progreso

3. **Lanzador de Entrenamiento** (`launch_training.py`)
   - Punto de entrada para el entorno de entrenamiento
   - Opciones para diferentes modos de entrenamiento

## Cómo Usar el Entrenamiento Visual

### 1. Iniciar el Entorno de Entrenamiento

```bash
python launch_training.py
```

Esto abrirá una interfaz gráfica con las siguientes opciones:

- **Entrenamiento Visual**: Muestra el progreso en tiempo real
- **Entrenamiento en Segundo Plano**: Ejecución sin interfaz gráfica
- **Cargar Modelos Existentes**: Usa modelos previamente entrenados

### 2. Configuración del Entrenamiento

En la interfaz de entrenamiento visual, puedes configurar:

- **Número de Episodios**: Cantidad de partidas de entrenamiento (1-10000)
- **Velocidad de Entrenamiento**: Tiempo entre episodios (10-1000ms)
- **Selección de Agentes**: Qué agentes RL entrenar

### 3. Monitoreo del Progreso

La interfaz muestra en tiempo real:

- Episodios completados
- Victorias por agente
- Recompensa promedio
- Pérdida promedio del modelo

### 4. Resultados del Entrenamiento

Al finalizar el entrenamiento:

- Los modelos se guardan automáticamente como archivos `.pth`
- Se muestran estadísticas finales de rendimiento
- Los modelos pueden usarse en el juego principal

## Tipos de Agentes

### Agente RL (Aprendizaje por Refuerzo)

- **Algoritmo**: REINFORCE con red neuronal
- **Entradas**: 8 características del estado del juego
- **Acciones**: 10 tipos de decisiones posibles
- **Representación de Estado**: Vector normalizado con:
  - Dinero del jugador
  - Posición en el tablero
  - Número de propiedades
  - Estado de cárcel
  - Tarjetas de salida
  - Propiedades en juego
  - Propiedades propias
  - Dinero promedio de oponentes

### Agente Simple (Baseline)

- **Estrategia**: Basada en reglas simples
- **Uso**: Competidor para evaluar agentes RL
- **Comportamiento**: Selección aleatoria ponderada

## Personalización del Entrenamiento

### Modificar Parámetros del Agente

En `models/monopoly_agent.py` puedes ajustar:

```python
# Hiperparámetros
lr = 0.001        # Tasa de aprendizaje
gamma = 0.99      # Factor de descuento
hidden_size = 128 # Neuronas en capas ocultas
```

### Extender las Acciones

Puedes agregar nuevas acciones modificando:

1. La definición de acciones en `select_action`
2. La simulación de resultados en `simulate_action_result`
3. Las recompensas en `get_reward`

## Uso de Modelos Entrenados

### En el Juego Principal

1. Ejecuta `python game_gui.py`
2. Configura jugadores como "Agente RL"
3. Selecciona modelos previamente entrenados

### Evaluación de Modelos

```python
# Cargar modelo entrenado
agent = MonopolyAgent(state_size=8, action_size=10)
agent.load_model("ruta/al/modelo.pth")
```

## Troubleshooting

### Problemas Comunes

1. **CustomTkinter no encontrado**
   ```bash
   pip install customtkinter
   ```

2. **PyTorch no encontrado**
   ```bash
   pip install torch
   ```

3. **Modelos no se guardan**
   - Verifica permisos de escritura
   - Asegúrate de que haya espacio suficiente

### Mejores Prácticas

- **Entrenamiento Inicial**: Comienza con 100-500 episodios
- **Monitoreo**: Observa las recompensas y pérdidas
- **Ajustes**: Modifica hiperparámetros según el rendimiento
- **Guardado**: Guarda modelos regularmente durante entrenamiento largo

## Desarrollo Futuro

Posibles mejoras para el sistema de entrenamiento:

1. **Algoritmos Avanzados**: PPO, A3C, DQN
2. **Representación Mejorada**: CNN para tablero, atención
3. **Curriculum Learning**: Dificultad progresiva
4. **Transfer Learning**: Reutilización de conocimiento
5. **Multi-agente**: Entrenamiento competitivo/cooperativo

## Licencia

Este proyecto se distribuye bajo la licencia MIT. Ver el archivo LICENSE para más detalles.