"""Pruebas del entorno headless de entrenamiento."""

from game.data import BOARD_PROPERTIES
from game.engine import MonopolyGame, Player
from game.rewards import RewardControllers
from game.training_env import (
    TERMINATION_FIRST_PLAYER,
    TERMINATION_TOTAL_MINUS_ONE,
    _episode_finished,
    _resolve_landing,
    run_training_episode,
)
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


def test_termination_mode_uses_total_minus_one_or_first_player():
    game = MonopolyGame()
    first = Player(name="Primero", color="red")
    second = Player(name="Segundo", color="blue")
    game.players = [first, second]

    assert not _episode_finished(game, TERMINATION_TOTAL_MINUS_ONE)
    assert not _episode_finished(game, TERMINATION_FIRST_PLAYER)

    second.bankrupt = True
    assert _episode_finished(game, TERMINATION_TOTAL_MINUS_ONE)
    assert not _episode_finished(game, TERMINATION_FIRST_PLAYER)

    second.bankrupt = False
    first.bankrupt = True
    assert _episode_finished(game, TERMINATION_FIRST_PLAYER)


def test_training_episode_accepts_a_personality_per_agent():
    agents = _agents()
    agents["Agente_Rojo"]["personality"] = "Conservador"
    agents["Agente_Azul"]["personality"] = "Agresivo"

    result = run_training_episode(agents, max_turns=60, seed=7)

    assert result["personalities"] == {
        "Agente_Rojo": "Conservador",
        "Agente_Azul": "Agresivo",
    }
    assert result["termination_mode"] == TERMINATION_TOTAL_MINUS_ONE


def test_training_episode_reports_first_player_termination_mode():
    result = run_training_episode(
        _agents(), max_turns=20, seed=3,
        termination_mode=TERMINATION_FIRST_PLAYER)

    assert result["termination_mode"] == TERMINATION_FIRST_PLAYER
    assert result["termination_reason"] in {
        "bancarrota_primer_jugador", "limite_turnos", "detenido", "fin"}


def test_first_player_mode_ends_when_first_player_goes_bankrupt(monkeypatch):
    import game.training_env as training_env

    def bankrupt_first(game, player, *args, **kwargs):
        if player.name == "Agente_Rojo":
            game.bankrupt_player(player, None)
            return
        game.players[1].bankrupt = True

    monkeypatch.setattr(training_env, "_resolve_landing", bankrupt_first)
    # Todas las tiradas suman 3: no hay dobles ni cárcel inesperada.
    dice = iter([1, 2] * 100)
    monkeypatch.setattr(training_env.random, "randint", lambda *_a: next(dice))

    result = run_training_episode(
        _agents(), max_turns=50, seed=3,
        termination_mode=TERMINATION_FIRST_PLAYER)

    assert result["termination_reason"] == "bancarrota_primer_jugador"
    assert result["game"].players[0].bankrupt
    assert result["turns"] == 0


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


def test_training_episode_reports_learning_and_strategy_metrics():
    result = run_training_episode(_agents(), max_turns=120, seed=11)
    for key in ("agent_rewards", "action_counts", "net_worths",
                "property_counts", "house_counts", "monopolies",
                "strategies", "termination_reason"):
        assert key in result
    assert result["termination_reason"] in {
        "victoria", "limite_turnos", "detenido", "fin"}
    for name in ("Agente_Rojo", "Agente_Azul"):
        assert name in result["agent_rewards"]
        assert name in result["net_worths"]
        assert name in result["strategies"]
        assert result["strategies"][name] in {
            "Constructor", "Monopolista", "Especulador", "Agresivo",
            "Conservador", "Oportunista", "Balanceado",
        }


def test_training_episode_accepts_unlimited_turns_with_stop_check():
    calls = [0]

    def stop_after_a_few_checks():
        calls[0] += 1
        return calls[0] > 40

    result = run_training_episode(
        _agents(), max_turns=0, stop_check=stop_after_a_few_checks, seed=5)
    assert result["turns"] > 0


def test_safe_build_requires_cash_buffer_after_building():
    from game.training_env import _safe_build_available

    game = MonopolyGame()
    red = Player(name="Agente_Rojo", color="red", is_rl_agent=True)
    game.players = [red]
    game.game_started = True
    assert game.buy_property(red, 1)
    assert game.buy_property(red, 3)

    red.money = 500
    assert _safe_build_available(game, red)
    red.money = 130
    assert not _safe_build_available(game, red)


def test_training_episode_accepts_build_exploration():
    result = run_training_episode(
        _agents(), max_turns=30, seed=7, build_exploration=0.5,
        update_every=5)
    assert result["turns"] > 0


def test_mortgage_interest_is_paid_when_unmortgaging():
    from game.engine import MonopolyGame
    from game.rewards import calculate_reward

    game = MonopolyGame()
    player = Player(name="Ana", color="red", is_human=False)
    game.players = [player]
    controllers = RewardControllers()
    controllers.init_agent(player.name)

    game.buy_property(player, 1)
    prop = game.get_property_at_position(1)
    before = calculate_reward(game, player, controllers)

    game.mortgage_property(player, prop)
    mortgaged = calculate_reward(game, player, controllers)
    assert mortgaged == before  # hipotecar no altera el patrimonio neto

    game.unmortgage_property(player, prop)
    after = calculate_reward(game, player, controllers)
    assert after < mortgaged  # el 10 % se paga al levantar la hipoteca


def test_training_three_doubles_send_player_to_jail(monkeypatch):
    import game.training_env as training_env

    monkeypatch.setattr(training_env.random, "randint", lambda *_a: 2)
    result = run_training_episode(_agents(), max_turns=20, seed=3)
    assert any("3 DOBLES" in line for line in result["action_log"])


def test_every_rl_agent_updates_its_policy():
    agents = _agents()
    result = run_training_episode(agents, max_turns=100, seed=7)
    for name, info in agents.items():
        agent = info["agent"]
        assert agent.loss_history, f"{name} no actualizó su política"
        assert agent.value_loss_history, f"{name} no entrenó el crítico"
        assert agent.entropy_history, f"{name} no registró entropía"
        assert agent.kl_history, f"{name} no registró KL"
        assert agent.rewards_history, f"{name} no guardó recompensas"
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
