"""Pruebas del entorno headless de entrenamiento."""

from game.data import BOARD_PROPERTIES
from game.engine import Player
from game.rewards import RewardControllers
from game.training_env import _resolve_landing, run_training_episode
from models.monopoly_agent import MonopolyAgent


def _agents():
    return {
        "Agente_Rojo": {
            "agent": MonopolyAgent(20, 10),
            "color": "red",
            "is_rl": True,
        },
        "Agente_Azul": {
            "agent": MonopolyAgent(20, 10),
            "color": "blue",
            "is_rl": True,
        },
    }


def test_training_episode_runs_and_keeps_state_consistent():
    result = run_training_episode(_agents(), max_turns=200, seed=7)
    assert result["turns"] <= 200
    assert "winner" in result
    assert isinstance(result["rewards"], list)
    assert isinstance(result["action_log"], list)
    game = result["game"]
    for player in game.players:
        if player.bankrupt:
            assert player.money == 0
            assert player.properties == []
        else:
            assert player.money >= 0


def test_rewards_are_dense_net_worth_changes():
    import math

    result = run_training_episode(_agents(), max_turns=100, seed=7)
    rewards = result["rewards"]
    assert rewards
    mean_abs = sum(abs(reward) for reward in rewards) / len(rewards)
    assert mean_abs < 1000
    assert all(abs(reward) < 10000 for reward in rewards)
    assert result["losses"]
    assert all(math.isfinite(loss) for loss in result["losses"])


def test_every_rl_agent_updates_its_policy():
    agents = _agents()
    result = run_training_episode(agents, max_turns=100, seed=7)
    for name, info in agents.items():
        agent = info["agent"]
        assert agent.loss_history, f"{name} no actualizó su política"
        assert agent.memory == [], f"{name} dejó transiciones sin usar"
    assert result["losses"]


def test_tax_with_enough_money():
    from game.engine import MonopolyGame
    game = MonopolyGame()
    p1 = Player(name="Ana", color="red")
    game.players = [p1]
    p1.position = 4
    amount = BOARD_PROPERTIES[4]["amount"]
    controllers = RewardControllers()
    controllers.init_agent(p1.name)
    _resolve_landing(game, p1, 7, controllers, [], 0)
    assert p1.money == 1500 - amount
    assert not p1.bankrupt


def test_tax_without_money_causes_bankruptcy():
    from game.engine import MonopolyGame
    game = MonopolyGame()
    p1 = Player(name="Ana", color="red")
    game.players = [p1]
    p1.position = 4
    p1.money = 1
    controllers = RewardControllers()
    controllers.init_agent(p1.name)
    _resolve_landing(game, p1, 7, controllers, [], 0)
    assert p1.bankrupt
    assert p1.money == 0


def test_rent_bankruptcy_transfers_properties_to_owner():
    from game.engine import MonopolyGame
    game = MonopolyGame()
    p1 = Player(name="Ana", color="red")
    p2 = Player(name="Beto", color="blue")
    game.players = [p1, p2]
    game.buy_property(p1, 1)
    game.buy_property(p2, 3)
    owned_by_p2 = game.get_property_at_position(3)
    p2.money = 0
    p2.position = 1
    controllers = RewardControllers()
    controllers.init_agent(p1.name)
    controllers.init_agent(p2.name)
    _resolve_landing(game, p2, 7, controllers, [], 0)
    assert p2.bankrupt
    assert owned_by_p2.owner is p1
    assert owned_by_p2 in p1.properties


def test_card_move_to_nearest_utility_charges_rent():
    from game.engine import MonopolyGame
    game = MonopolyGame()
    p1 = Player(name="Ana", color="red")
    p2 = Player(name="Beto", color="blue")
    game.players = [p1, p2]
    game.buy_property(p2, 12)
    chance_pos = next(pos for pos, data in BOARD_PROPERTIES.items()
                      if data["type"] == "chance")
    p1.position = chance_pos
    p1.money = 1500

    card = {
        "action": "move_to_nearest",
        "type": "utility",
        "text": "Avanza al servicio mas cercano",
    }
    game.draw_chance_card = lambda player: card
    controllers = RewardControllers()
    controllers.init_agent(p1.name)
    controllers.init_agent(p2.name)
    _resolve_landing(game, p1, 5, controllers, [], 0)
    assert p1.position == 12
    assert p1.money == 1500 - 4 * 5


def test_mortgage_with_houses_is_rejected():
    from game.engine import MonopolyGame
    game = MonopolyGame()
    p1 = Player(name="Ana", color="red")
    game.players = [p1]
    game.buy_property(p1, 1)
    game.buy_property(p1, 3)
    prop = game.get_property_at_position(1)
    game.build_house(p1, prop)
    assert not game.mortgage_property(p1, prop)
    assert prop.houses == 1
    assert not prop.mortgaged
