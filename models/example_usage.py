"""
Ejemplo de uso de agentes de aprendizaje por refuerzo para jugar Monopoly
"""

import sys
import os

# Añadir el directorio raíz al path para importar módulos
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.monopoly_agent import MonopolyAgent, SimpleMonopolyAgent, train_agents


def main():
    """Función principal de ejemplo"""
    print("=== Ejemplo de Agentes de Monopoly ===")
    print("Este ejemplo demuestra cómo crear y entrenar agentes")
    print("para jugar al Monopoly usando aprendizaje por refuerzo.\n")
    
    # Crear agentes
    print("1. Creando agentes...")
    rl_agent = MonopolyAgent(state_size=8, action_size=10, lr=0.001)
    simple_agent = SimpleMonopolyAgent()
    
    print(f"   ✓ Agente RL creado con {rl_agent.policy_network.network[0].in_features} entradas")
    print(f"   ✓ Agente simple creado: {simple_agent.name}")
    
    # Mostrar información sobre el modelo
    print("\n2. Información del modelo RL:")
    print(f"   - Tamaño de estado: {rl_agent.state_size}")
    print(f"   - Tamaño de acción: {rl_agent.action_size}")
    print(f"   - Factor de descuento (gamma): {rl_agent.gamma}")
    print(f"   - Tasa de aprendizaje: {rl_agent.lr}")
    
    # Ejemplo de representación de estado
    print("\n3. Ejemplo de representación de estado:")
    # Crear un objeto jugador de ejemplo
    class DummyPlayer:
        def __init__(self):
            self.money = 1000
            self.position = 5
            self.properties = [1, 2, 3]
            self.in_jail = False
            self.get_out_of_jail_cards = 1
    
    dummy_player = DummyPlayer()
    dummy_game_state = type('obj', (object,), {
        'properties': {},
        'players': []
    })()
    
    state_vector = rl_agent.get_state_representation(dummy_game_state, dummy_player)
    print(f"   Vector de estado: {state_vector}")
    print(f"   Dimensiones: {len(state_vector)}")
    
    # Entrenamiento de ejemplo
    print("\n4. Entrenando agentes (simulación)...")
    print("   Este proceso puede tomar varios minutos para un entrenamiento real.")
    print("   Para un entrenamiento completo, ejecuta train_agents() con más episodios.\n")
    
    # Simular un episodio corto
    print("   Simulando un episodio de entrenamiento...")
    
    # Estado inicial (ejemplo)
    initial_state = rl_agent.get_state_representation(dummy_game_state, dummy_player)
    
    # Selección de acción
    action, log_prob = rl_agent.select_action(initial_state)
    print(f"   Acción seleccionada: {action}")
    print(f"   Log probabilidad: {log_prob.item():.4f}")
    
    # Recompensa (ejemplo)
    reward = 50  # Ganar dinero, por ejemplo
    
    # Almacenar transición
    rl_agent.store_transition(initial_state, log_prob, reward)
    print(f"   Transición almacenada (recompensa: {reward})")
    
    # Actualizar política
    rl_agent.update_policy()
    print("   Política actualizada")
    
    # Guardar modelo
    model_path = "example_monopoly_agent.pth"
    rl_agent.save_model(model_path)
    print(f"   Modelo guardado como '{model_path}'")
    
    print("\n=== Ejemplo completado ===")
    print("Para entrenar agentes reales, ejecuta:")
    print("   from models.monopoly_agent import train_agents")
    print("   train_agents(episodes=1000)")


if __name__ == "__main__":
    main()
