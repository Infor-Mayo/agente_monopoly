import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox
import threading
import time
import random
from models.monopoly_agent import MonopolyAgent, SimpleMonopolyAgent
from monopoly_game import MonopolyGame, Player
from game_data import BOARD_PROPERTIES


class TrainingVisualizer:
    def __init__(self, parent_gui):
        self.parent_gui = parent_gui
        self.training_running = False
        self.training_thread = None
        self.episode_count = 0
        self.max_episodes = 100
        self.training_speed = 50
        self.agents = {}
        self.training_stats = {
            'episodes_completed': 0,
            'wins': {},
            'rewards': [],
            'losses': []
        }
        self.action_log = []
        self.main_board_players = []
        self.main_board_integration = True
        self.main_board_visualization = False
        self.training_paused = False

    def create_training_window(self):
        self.training_window = ctk.CTkToplevel(self.parent_gui.root)
        self.training_window.title("Entrenamiento de Agentes RL")
        self.training_window.geometry("850x750")
        self.training_window.configure(fg_color="#2E8B57")

        ctk.CTkLabel(self.training_window, text="ENTRENAMIENTO DE AGENTES RL",
                     font=ctk.CTkFont(size=20, weight="bold"),
                     text_color="white").pack(pady=15)

        main_frame = ctk.CTkFrame(self.training_window, fg_color="#3a9f6e")
        main_frame.pack(pady=5, padx=15, fill="both", expand=True)

        config_frame = ctk.CTkFrame(main_frame, fg_color="#2d7a56")
        config_frame.pack(pady=5, padx=10, fill="x")

        ctk.CTkLabel(config_frame, text="Configuracion",
                     font=ctk.CTkFont(size=14, weight="bold"),
                     text_color="white").pack(pady=5)

        ef = ctk.CTkFrame(config_frame, fg_color="#1e5f3d")
        ef.pack(pady=3, padx=10, fill="x")
        ctk.CTkLabel(ef, text="Episodios:", font=ctk.CTkFont(size=12),
                     text_color="white").pack(side="left", padx=8)
        self.episodes_var = tk.IntVar(value=100)
        ctk.CTkEntry(ef, textvariable=self.episodes_var,
                     font=ctk.CTkFont(size=12), width=80).pack(side="left", padx=8)

        sf = ctk.CTkFrame(config_frame, fg_color="#1e5f3d")
        sf.pack(pady=3, padx=10, fill="x")
        ctk.CTkLabel(sf, text="Velocidad:", font=ctk.CTkFont(size=12),
                     text_color="white").pack(side="left", padx=8)
        self.speed_var = tk.IntVar(value=50)
        s = ctk.CTkSlider(sf, from_=1, to=200, variable=self.speed_var,
                          fg_color="#4CAF50", progress_color="#45a049")
        s.pack(side="left", padx=8, fill="x", expand=True)
        self.speed_label = ctk.CTkLabel(sf, text="50ms",
                                        font=ctk.CTkFont(size=12), text_color="white")
        self.speed_label.pack(side="right", padx=8)
        s.configure(command=lambda v: self.speed_label.configure(text=f"{int(v)}ms"))

        nf = ctk.CTkFrame(config_frame, fg_color="#1e5f3d")
        nf.pack(pady=3, padx=10, fill="x")
        ctk.CTkLabel(nf, text="Agentes RL:", font=ctk.CTkFont(size=12),
                     text_color="white").pack(side="left", padx=8)
        self.num_agents_var = tk.IntVar(value=2)
        ctk.CTkOptionMenu(nf, values=["1", "2", "3", "4", "5", "6"],
                          variable=self.num_agents_var,
                          font=ctk.CTkFont(size=12), width=60).pack(side="left", padx=8)

        af = ctk.CTkFrame(config_frame, fg_color="#1e5f3d")
        af.pack(pady=3, padx=10, fill="x")
        ctk.CTkLabel(af, text="Agentes Simple:",
                     font=ctk.CTkFont(size=12),
                     text_color="white").pack(side="left", padx=8)
        self.num_simple_var = tk.IntVar(value=1)
        ctk.CTkOptionMenu(af, values=["0", "1", "2", "3", "4"],
                          variable=self.num_simple_var,
                          font=ctk.CTkFont(size=12), width=60).pack(side="left", padx=8)

        ctrl_frame = ctk.CTkFrame(self.training_window, fg_color="#2E8B57")
        ctrl_frame.pack(pady=8)

        self.start_btn = ctk.CTkButton(ctrl_frame, text="INICIAR ENTRENAMIENTO",
                                       command=self.start_training,
                                       fg_color="#4CAF50", hover_color="#45a049",
                                       font=ctk.CTkFont(size=14, weight="bold"),
                                       width=200, height=38)
        self.start_btn.pack(side="left", padx=8)

        self.stop_btn = ctk.CTkButton(ctrl_frame, text="DETENER",
                                      command=self.stop_training,
                                      fg_color="#F44336", hover_color="#d32f2f",
                                      font=ctk.CTkFont(size=14, weight="bold"),
                                      width=120, height=38, state="disabled")
        self.stop_btn.pack(side="left", padx=8)

        stats_frame = ctk.CTkFrame(self.training_window, fg_color="#3a9f6e")
        stats_frame.pack(pady=5, padx=15, fill="both", expand=True)

        ctk.CTkLabel(stats_frame, text="Estadisticas",
                     font=ctk.CTkFont(size=14, weight="bold"),
                     text_color="white").pack(pady=3)

        scroll = ctk.CTkScrollableFrame(stats_frame, fg_color="#1e5f3d")
        scroll.pack(pady=3, padx=8, fill="both", expand=True)

        self.stats_text = ctk.CTkTextbox(scroll, font=ctk.CTkFont(size=11),
                                         height=300, fg_color="#1e5f3d")
        self.stats_text.pack(fill="both", expand=True)

        self.stats_text.insert("1.0", "Configura los parametros y presiona INICIAR ENTRENAMIENTO\n\n")
        self.stats_text.insert("end", "Sugerencia: 100+ episodios para resultados significativos\n")
        self.stats_text.insert("end", "Velocidad baja (1-20ms) = rapido, alta (100-200ms) = lento\n")

    def start_training(self):
        self.max_episodes = self.episodes_var.get()
        self.training_speed = self.speed_var.get()
        num_rl = self.num_agents_var.get()
        num_simple = self.num_simple_var.get()

        if num_rl < 1:
            messagebox.showwarning("Advertencia", "Se necesita al menos 1 agente RL")
            return

        self.agents = {}
        colors = ["red", "blue", "green", "yellow", "purple", "orange"]
        for i in range(num_rl):
            name = f"Agente_RL_{colors[i].title()}"
            self.agents[name] = {
                'agent': MonopolyAgent(state_size=8, action_size=10),
                'color': colors[i],
                'is_rl': True
            }

        for i in range(num_simple):
            name = f"Agente_Simple_{i+1}"
            c = colors[(num_rl + i) % len(colors)]
            self.agents[name] = {
                'agent': SimpleMonopolyAgent(),
                'color': c,
                'is_rl': False
            }

        self.stats_text.delete("1.0", tk.END)
        self.stats_text.insert("1.0", f"Agentes creados: {', '.join(self.agents.keys())}\n")
        self.stats_text.insert("end", f"Iniciando {self.max_episodes} episodios...\n")

        self.start_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.training_running = True

        self.training_thread = threading.Thread(target=self._run)
        self.training_thread.daemon = True
        self.training_thread.start()

    def stop_training(self):
        self.training_running = False
        self.start_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")
        self._append_stats("\nEntrenamiento detenido por el usuario\n")

    def pause_training(self):
        self.training_paused = True
        self._append_stats("\nEntrenamiento PAUSADO\n")

    def resume_training(self):
        self.training_paused = False
        self._append_stats("\nEntrenamiento REANUDADO\n")

    def _sync_turn_to_gui(self, episode_game, dice1, dice2):
        if not self.main_board_visualization:
            return
        def update():
            gui = self.parent_gui
            if not hasattr(gui, 'game') or not gui.game.players:
                return
            for i, p in enumerate(episode_game.players):
                if i < len(gui.game.players):
                    gp = gui.game.players[i]
                    gp.position = p.position
                    gp.money = p.money
                    gp.in_jail = p.in_jail
                    gp.bankrupt = p.bankrupt
            for pos, eprop in episode_game.properties.items():
                if eprop.owner is not None and pos in gui.game.properties:
                    owner_idx = episode_game.players.index(eprop.owner)
                    if owner_idx < len(gui.game.players):
                        gui.game.properties[pos].owner = gui.game.players[owner_idx]
                    gui.game.properties[pos].houses = eprop.houses
                elif pos in gui.game.properties:
                    gui.game.properties[pos].owner = None
                    gui.game.properties[pos].houses = 0
            total = dice1 + dice2
            is_doubles = dice1 == dice2
            gui.dice_label.configure(
                text=f"🎲 Dados: {dice1} + {dice2} = {total}" + (" (¡DOBLES!)" if is_doubles else ""))
            gui.draw_players_on_board()
            gui._draw_owner_indicators()
            gui.update_players_display()
        try:
            self.parent_gui.root.after(0, update)
        except:
            pass

    def _run(self):
        self.episode_count = 0
        self.training_stats = {
            'episodes_completed': 0,
            'wins': {name: 0 for name in self.agents.keys()},
            'rewards': [],
            'losses': []
        }
        self.action_log = []

        turn_callback = self._sync_turn_to_gui if self.main_board_visualization else None
        infinite = self.max_episodes == 0
        try:
            while (infinite or self.episode_count < self.max_episodes) and self.training_running:
                while self.training_paused and self.training_running:
                    time.sleep(0.1)
                if not self.training_running:
                    break
                result = self._run_episode(turn_callback=turn_callback)
                self.episode_count += 1
                self.training_stats['episodes_completed'] = self.episode_count
                if result['winner'] in self.training_stats['wins']:
                    self.training_stats['wins'][result['winner']] += 1
                self.training_stats['rewards'].extend(result['rewards'])
                self.training_stats['losses'].extend(result['losses'])
                self._update_display()
                if self.main_board_visualization:
                    for i in range(5):
                        if not self.training_running:
                            break
                        time.sleep(0.1)
                else:
                    time.sleep(self.training_speed / 1000.0)
        except Exception as e:
            self._append_stats(f"Error: {e}\n")
        finally:
            self._finish()

    def _run_episode(self, turn_callback=None):
        game = MonopolyGame()
        game.players = []

        for name, info in self.agents.items():
            p = Player(name=name, color=info['color'],
                       is_human=False, is_rl_agent=info['is_rl'])
            game.players.append(p)

        game.game_started = True
        game.current_player_index = 0

        max_turns = 500
        turn_count = 0
        rewards = []
        losses = []

        while turn_count < max_turns and not self._game_over(game) and self.training_running:
            while self.training_paused and self.training_running:
                time.sleep(0.1)
            if not self.training_running:
                break

            cp = game.players[game.current_player_index]

            dice1, dice2 = random.randint(1, 6), random.randint(1, 6)
            cp.position = (cp.position + dice1 + dice2) % 40

            if cp.position == 30:
                cp.position = 10
                cp.in_jail = True
                cp.jail_turns = 0

            prop = game.get_property_at_position(cp.position)
            if prop and prop.owner is None and cp.money >= prop.price:
                game.buy_property(cp, cp.position)

            if cp.is_rl_agent and cp.name in self.agents:
                info = self.agents[cp.name]
                if info['is_rl']:
                    agent = info['agent']
                    state = agent.get_state_representation(game, cp)
                    action, log_prob = agent.select_action(state)
                    reward = self._simulate_action(game, cp)
                    rewards.append(reward)
                    agent.store_transition(state, log_prob, reward)
                    if turn_count % 10 == 0:
                        agent.update_policy()
                        if agent.loss_history:
                            losses.append(agent.loss_history[-1])

            if turn_callback:
                turn_callback(game, dice1, dice2)
                time.sleep(max(1, self.training_speed) / 1000.0)

            game.current_player_index = (game.current_player_index + 1) % len(game.players)
            turn_count += 1

        winner = self._get_winner(game)
        winner_name = winner.name if winner else "Empate"

        return {'winner': winner_name, 'turns': turn_count, 'rewards': rewards, 'losses': losses}

    def _simulate_action(self, game, player):
        r = 0
        if player.money > 1500:
            r += 20
        if len(player.properties) > 5:
            r += 30
        if player.bankrupt:
            r -= 200
        if player.in_jail:
            r -= 10
        return r

    def _game_over(self, game):
        active = [p for p in game.players if not p.bankrupt]
        return len(active) <= 1

    def _get_winner(self, game):
        active = [p for p in game.players if not p.bankrupt]
        if len(active) == 1:
            return active[0]
        if active:
            return max(active, key=lambda p: p.money + sum(prop.price for prop in p.properties))
        return None

    def _update_display(self):
        def ui():
            total = "∞" if self.max_episodes == 0 else str(self.max_episodes)
            text = f"=== EPISODIO {self.training_stats['episodes_completed']}/{total} ===\n\n"
            text += "Victorias:\n"
            sorted_wins = sorted(self.training_stats['wins'].items(), key=lambda x: -x[1])
            for name, wins in sorted_wins:
                pct = (wins / max(self.training_stats['episodes_completed'], 1)) * 100
                text += f"  {name}: {wins} ({pct:.1f}%)\n"
            if self.training_stats['rewards']:
                avg = sum(self.training_stats['rewards']) / len(self.training_stats['rewards'])
                text += f"\nRecompensa promedio: {avg:.2f}\n"
            if self.training_stats['losses']:
                avg = sum(self.training_stats['losses']) / len(self.training_stats['losses'])
                text += f"Perdida promedio: {avg:.4f}\n"
            if hasattr(self, 'stats_text'):
                self.stats_text.delete("1.0", tk.END)
                self.stats_text.insert("1.0", text)
            print(text)
        self.parent_gui.root.after(0, ui)

    def _append_stats(self, text):
        def ui():
            if hasattr(self, 'stats_text'):
                self.stats_text.insert("end", text)
            print(text)
        self.parent_gui.root.after(0, ui)

    def _finish(self):
        def ui():
            self.training_running = False
            if hasattr(self, 'start_btn'):
                self.start_btn.configure(state="normal")
            if hasattr(self, 'stop_btn'):
                self.stop_btn.configure(state="disabled")
            text = f"\nENTRENAMIENTO COMPLETADO\n"
            total = "∞" if self.max_episodes == 0 else str(self.max_episodes)
            text += f"Episodios: {self.training_stats['episodes_completed']}/{total}\n"
            text += "Resultados finales:\n"
            sorted_wins = sorted(self.training_stats['wins'].items(), key=lambda x: -x[1])
            for i, (name, wins) in enumerate(sorted_wins, 1):
                pct = (wins / max(self.training_stats['episodes_completed'], 1)) * 100
                text += f"  {i}. {name}: {wins} ({pct:.1f}%)\n"
            if hasattr(self, 'stats_text'):
                self.stats_text.insert("end", text)
            print(text)
            self._save_models()
        self.parent_gui.root.after(0, ui)

    def _save_models(self):
        for name, info in self.agents.items():
            if info['is_rl']:
                try:
                    fname = f"trained_agent_{name.replace(' ', '_')}.pth"
                    info['agent'].save_model(fname)
                    self._append_stats(f"Modelo guardado: {fname}\n")
                except Exception as e:
                    self._append_stats(f"Error guardando {name}: {e}\n")

    def start_training_on_main_board(self, episodes=1):
        self.max_episodes = episodes
        self.episode_count = 0
        if not self.agents:
            self.agents = {
                "Agente_RL_Rojo": {'agent': MonopolyAgent(state_size=8, action_size=10), 'color': 'red', 'is_rl': True},
                "Agente_RL_Azul": {'agent': MonopolyAgent(state_size=8, action_size=10), 'color': 'blue', 'is_rl': True},
                "Agente_Simple_1": {'agent': SimpleMonopolyAgent(), 'color': 'green', 'is_rl': False},
                "Agente_Simple_2": {'agent': SimpleMonopolyAgent(), 'color': 'yellow', 'is_rl': False}
            }
        gui = self.parent_gui
        gui.game.players = []
        for name, info in self.agents.items():
            p = Player(name=name, color=info['color'],
                       is_human=False, is_rl_agent=info['is_rl'])
            gui.game.players.append(p)
        def draw_initial():
            gui.draw_players_on_board()
            gui.update_players_display()
            gui.update_turn_display()
        gui.root.after(0, draw_initial)
        self.training_running = True
        if hasattr(gui, 'training_visualization_enabled'):
            gui.training_visualization_enabled = True
        self.training_thread = threading.Thread(target=self._run)
        self.training_thread.daemon = True
        self.training_thread.start()
