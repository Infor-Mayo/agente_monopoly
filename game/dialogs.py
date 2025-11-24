"""
Módulo para gestionar los diálogos del juego
"""

import tkinter as tk
from tkinter import ttk, messagebox
import customtkinter as ctk
import random


class GameDialogs:
    """Clase responsable de gestionar los diálogos del juego"""
    
    def __init__(self, gui_instance):
        self.gui = gui_instance
    
    def show_player_setup(self):
        """Muestra el diálogo de configuración de jugadores"""
        dialog = ctk.CTkToplevel(self.gui.root)
        dialog.title("⚽ Configuración de Jugadores")
        dialog.geometry("600x500")
        dialog.configure(fg_color="#2E8B57")
        dialog.transient(self.gui.root)
        dialog.grab_set()
        
        # Título
        title_label = ctk.CTkLabel(
            dialog,
            text="🎲 Configuración de Jugadores - Monopoly",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color="white"
        )
        title_label.pack(pady=20)
        
        # Frame para número de jugadores
        num_frame = ctk.CTkFrame(dialog, fg_color="#3a9f6e")
        num_frame.pack(pady=10, padx=30, fill="x")
        
        ctk.CTkLabel(
            num_frame,
            text="Número de jugadores (2-6):",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="white"
        ).pack(side="left", padx=20, pady=10)
        
        num_players_var = tk.IntVar(value=2)
        num_spinbox = ctk.CTkOptionMenu(
            num_frame,
            values=["2", "3", "4", "5", "6"],
            variable=num_players_var,
            fg_color="#4CAF50",
            button_color="#45a049",
            font=ctk.CTkFont(size=14, weight="bold"),
            width=100
        )
        num_spinbox.pack(side="right", padx=20, pady=10)
        
        # Frame para nombres de jugadores
        names_frame = ctk.CTkScrollableFrame(
            dialog,
            fg_color="#3a9f6e",
            height=250
        )
        names_frame.pack(pady=10, padx=30, fill="both", expand=True)
        
        player_entries = []
        colors = ["red", "blue", "green", "yellow", "purple", "orange"]
        color_names = ["Rojo 🔴", "Azul 🔵", "Verde 🟢", "Amarillo 🟡", "Púrpura 🟣", "Naranja 🟠"]
        
        for i in range(6):
            player_frame = ctk.CTkFrame(names_frame, fg_color="#2d7a56")
            player_frame.pack(pady=5, padx=10, fill="x")
            
            color_label = ctk.CTkLabel(
                player_frame,
                text=color_names[i],
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color="white",
                width=120
            )
            color_label.pack(side="left", padx=10, pady=8)
            
            entry = ctk.CTkEntry(
                player_frame,
                placeholder_text=f"Jugador {i+1}",
                font=ctk.CTkFont(size=12),
                width=300
            )
            entry.pack(side="right", padx=10, pady=8)
            player_entries.append(entry)
        
        # Checkbox para animación de dados
        anim_var = tk.BooleanVar(value=self.gui.animate_dice)
        anim_check = ctk.CTkCheckBox(
            dialog,
            text="🎲 Activar animación de dados",
            variable=anim_var,
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="white",
            fg_color="#4CAF50",
            hover_color="#45a049"
        )
        anim_check.pack(pady=10)
        
        # Frame para botones
        button_frame = ctk.CTkFrame(dialog, fg_color="#2E8B57")
        button_frame.pack(pady=15)
        
        def on_start():
            num = int(num_players_var.get())
            self.gui.game.players = []
            
            for i in range(num):
                name = player_entries[i].get().strip()
                if not name:
                    name = f"Jugador {i+1}"
                
                player = self.gui.game.Player(name=name, color=colors[i])
                self.gui.game.players.append(player)
            
            self.gui.animate_dice = anim_var.get()
            self.gui.game.game_started = True
            self.gui.update_players_display()
            self.gui.update_turn_display()
            
            # Habilitar controles
            self.gui.ui_controls.update_control_state('roll_button', 'normal')
            self.gui.ui_controls.update_control_state('setup_button', 'disabled')
            self.gui.ui_controls.update_control_state('build_button', 'normal')
            self.gui.ui_controls.update_control_state('mortgage_button', 'normal')
            self.gui.ui_controls.update_control_state('trade_button', 'normal')
            
            dialog.destroy()
        
        def on_cancel():
            dialog.destroy()
        
        start_button = ctk.CTkButton(
            button_frame,
            text="▶️ Iniciar Juego",
            command=on_start,
            fg_color="#4CAF50",
            hover_color="#45a049",
            font=ctk.CTkFont(size=14, weight="bold"),
            width=150,
            height=40
        )
        start_button.pack(side="left", padx=10)
        
        cancel_button = ctk.CTkButton(
            button_frame,
            text="❌ Cancelar",
            command=on_cancel,
            fg_color="#F44336",
            hover_color="#d32f2f",
            font=ctk.CTkFont(size=14, weight="bold"),
            width=150,
            height=40
        )
        cancel_button.pack(side="right", padx=10)
        
        dialog.wait_window()
    
    def show_options_dialog(self):
        """Muestra el diálogo de opciones"""
        dialog = ctk.CTkToplevel(self.gui.root)
        dialog.title("⚙️ Opciones y Ajustes")
        dialog.geometry("500x400")
        dialog.configure(fg_color="#2E8B57")
        dialog.transient(self.gui.root)
        dialog.grab_set()
        
        # Título
        title = ctk.CTkLabel(
            dialog,
            text="⚙️ Opciones y Ajustes",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color="white"
        )
        title.pack(pady=20)
        
        # Frame principal
        main_frame = ctk.CTkFrame(dialog, fg_color="#3a9f6e")
        main_frame.pack(pady=10, padx=30, fill="both", expand=True)
        
        # Animación de dados
        anim_frame = ctk.CTkFrame(main_frame, fg_color="#2d7a56")
        anim_frame.pack(pady=10, padx=15, fill="x")
        
        anim_label = ctk.CTkLabel(
            anim_frame,
            text="🎲 Animación de dados:",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="white"
        )
        anim_label.pack(side="left", padx=15, pady=10)
        
        anim_var = tk.BooleanVar(value=self.gui.animate_dice)
        anim_switch = ctk.CTkSwitch(
            anim_frame,
            text="Activada" if self.gui.animate_dice else "Desactivada",
            variable=anim_var,
            fg_color="#4CAF50",
            progress_color="#45a049",
            command=lambda: anim_switch.configure(
                text="Activada" if anim_var.get() else "Desactivada")
        )
        anim_switch.pack(side="right", padx=15, pady=10)
        
        # Velocidad de movimiento
        speed_frame = ctk.CTkFrame(main_frame, fg_color="#2d7a56")
        speed_frame.pack(pady=10, padx=15, fill="x")
        
        speed_label = ctk.CTkLabel(
            speed_frame,
            text="💨 Velocidad de movimiento:",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="white"
        )
        speed_label.pack(side="left", padx=15, pady=10)
        
        speed_var = tk.IntVar(value=self.gui.animation_speed)
        speed_value_label = ctk.CTkLabel(
            speed_frame,
            text=f"{self.gui.animation_speed}ms",
            font=ctk.CTkFont(size=12),
            text_color="white"
        )
        speed_value_label.pack(side="right", padx=15, pady=10)
        
        def update_speed(value):
            speed_value_label.configure(text=f"{int(value)}ms")
        
        speed_slider = ctk.CTkSlider(
            main_frame,
            from_=50,
            to=500,
            number_of_steps=45,
            variable=speed_var,
            command=update_speed,
            fg_color="#4CAF50",
            progress_color="#45a049"
        )
        speed_slider.pack(pady=5, padx=30, fill="x")
        
        # Labels de velocidad
        speed_labels_frame = ctk.CTkFrame(main_frame, fg_color="#3a9f6e")
        speed_labels_frame.pack(fill="x", padx=30)
        
        ctk.CTkLabel(
            speed_labels_frame,
            text="Rápido",
            font=ctk.CTkFont(size=10),
            text_color="white"
        ).pack(side="left")
        
        ctk.CTkLabel(
            speed_labels_frame,
            text="Lento",
            font=ctk.CTkFont(size=10),
            text_color="white"
        ).pack(side="right")
        
        # Información del tablero
        info_frame = ctk.CTkFrame(main_frame, fg_color="#2d7a56")
        info_frame.pack(pady=15, padx=15, fill="x")
        
        info_label = ctk.CTkLabel(
            info_frame,
            text=f"🎲 Tamaño del tablero: {self.gui.board_size}x{self.gui.board_size} px",
            font=ctk.CTkFont(size=12),
            text_color="white"
        )
        info_label.pack(pady=10, padx=15)
        
        # Botones
        button_frame = ctk.CTkFrame(dialog, fg_color="#2E8B57")
        button_frame.pack(pady=15)
        
        def on_save():
            self.gui.animate_dice = anim_var.get()
            self.gui.animation_speed = speed_var.get()
            messagebox.showinfo("✅ Guardado", "Configuración guardada correctamente")
            dialog.destroy()
        
        def on_cancel():
            dialog.destroy()
        
        save_btn = ctk.CTkButton(
            button_frame,
            text="✅ Guardar",
            command=on_save,
            fg_color="#4CAF50",
            hover_color="#45a049",
            font=ctk.CTkFont(size=14, weight="bold"),
            width=120
        )
        save_btn.pack(side="left", padx=10)
        
        cancel_btn = ctk.CTkButton(
            button_frame,
            text="❌ Cancelar",
            command=on_cancel,
            fg_color="#F44336",
            hover_color="#d32f2f",
            font=ctk.CTkFont(size=14, weight="bold"),
            width=120
        )
        cancel_btn.pack(side="right", padx=10)
        
        dialog.wait_window()
    
    def show_trade_dialog(self):
        """Muestra el diálogo de intercambio de propiedades"""
        if not self.gui.game.game_started or len(self.gui.game.players) < 2:
            messagebox.showwarning("Advertencia", "Se necesitan al menos 2 jugadores para intercambiar")
            return
        
        dialog = ctk.CTkToplevel(self.gui.root)
        dialog.title("🔄 Intercambiar Propiedades")
        dialog.geometry("700x600")
        dialog.configure(fg_color="#2E8B57")
        dialog.transient(self.gui.root)
        dialog.grab_set()
        
        # Título
        title = ctk.CTkLabel(
            dialog,
            text="🔄 Intercambio de Propiedades entre Jugadores",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color="white"
        )
        title.pack(pady=15)
        
        # Frame principal con dos columnas
        main_frame = ctk.CTkFrame(dialog, fg_color="#3a9f6e")
        main_frame.pack(pady=10, padx=20, fill="both", expand=True)
        
        # Jugador 1
        left_frame = ctk.CTkFrame(main_frame, fg_color="#2d7a56")
        left_frame.pack(side="left", padx=10, pady=10, fill="both", expand=True)
        
        ctk.CTkLabel(
            left_frame,
            text="👤 Jugador 1:",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="white"
        ).pack(pady=5)
        
        player1_var = tk.StringVar()
        player1_combo = ctk.CTkComboBox(
            left_frame,
            values=[p.name for p in self.gui.game.players if p.properties],
            variable=player1_var,
            font=ctk.CTkFont(size=12),
            state="readonly"
        )
        player1_combo.pack(pady=5, padx=10, fill="x")
        
        ctk.CTkLabel(
            left_frame,
            text="Propiedades:",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="white"
        ).pack(pady=5)
        
        prop1_frame = ctk.CTkScrollableFrame(left_frame, fg_color="#1e5f3d", height=200)
        prop1_frame.pack(pady=5, padx=10, fill="both", expand=True)
        
        prop1_vars = []
        
        def update_player1_props(*args):
            for widget in prop1_frame.winfo_children():
                widget.destroy()
            prop1_vars.clear()
            
            player_name = player1_var.get()
            if player_name:
                player = next((p for p in self.gui.game.players if p.name == player_name), None)
                if player and player.properties:
                    for prop in player.properties:
                        var = tk.BooleanVar()
                        prop1_vars.append((var, prop))
                        cb = ctk.CTkCheckBox(
                            prop1_frame,
                            text=f"{prop.name} (${prop.price})",
                            variable=var,
                            font=ctk.CTkFont(size=11),
                            text_color="white"
                        )
                        cb.pack(anchor="w", pady=2, padx=5)
        
        player1_var.trace('w', update_player1_props)
        
        # Dinero de jugador 1
        ctk.CTkLabel(
            left_frame,
            text="Dinero a ofrecer:",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="white"
        ).pack(pady=5)
        
        money1_var = tk.IntVar(value=0)
        money1_entry = ctk.CTkEntry(
            left_frame,
            textvariable=money1_var,
            font=ctk.CTkFont(size=12),
            width=120
        )
        money1_entry.pack(pady=5)
        
        # Jugador 2
        right_frame = ctk.CTkFrame(main_frame, fg_color="#2d7a56")
        right_frame.pack(side="right", padx=10, pady=10, fill="both", expand=True)
        
        ctk.CTkLabel(
            right_frame,
            text="👤 Jugador 2:",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="white"
        ).pack(pady=5)
        
        player2_var = tk.StringVar()
        player2_combo = ctk.CTkComboBox(
            right_frame,
            values=[p.name for p in self.gui.game.players if p.properties],
            variable=player2_var,
            font=ctk.CTkFont(size=12),
            state="readonly"
        )
        player2_combo.pack(pady=5, padx=10, fill="x")
        
        ctk.CTkLabel(
            right_frame,
            text="Propiedades:",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="white"
        ).pack(pady=5)
        
        prop2_frame = ctk.CTkScrollableFrame(right_frame, fg_color="#1e5f3d", height=200)
        prop2_frame.pack(pady=5, padx=10, fill="both", expand=True)
        
        prop2_vars = []
        
        def update_player2_props(*args):
            for widget in prop2_frame.winfo_children():
                widget.destroy()
            prop2_vars.clear()
            
            player_name = player2_var.get()
            if player_name:
                player = next((p for p in self.gui.game.players if p.name == player_name), None)
                if player and player.properties:
                    for prop in player.properties:
                        var = tk.BooleanVar()
                        prop2_vars.append((var, prop))
                        cb = ctk.CTkCheckBox(
                            prop2_frame,
                            text=f"{prop.name} (${prop.price})",
                            variable=var,
                            font=ctk.CTkFont(size=11),
                            text_color="white"
                        )
                        cb.pack(anchor="w", pady=2, padx=5)
        
        player2_var.trace('w', update_player2_props)
        
        # Dinero de jugador 2
        ctk.CTkLabel(
            right_frame,
            text="Dinero a ofrecer:",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="white"
        ).pack(pady=5)
        
        money2_var = tk.IntVar(value=0)
        money2_entry = ctk.CTkEntry(
            right_frame,
            textvariable=money2_var,
            font=ctk.CTkFont(size=12),
            width=120
        )
        money2_entry.pack(pady=5)
        
        # Botones
        button_frame = ctk.CTkFrame(dialog, fg_color="#2E8B57")
        button_frame.pack(pady=15)
        
        def on_trade():
            player1_name = player1_var.get()
            player2_name = player2_var.get()
            
            if not player1_name or not player2_name:
                messagebox.showwarning("Advertencia", "Selecciona ambos jugadores")
                return
            
            if player1_name == player2_name:
                messagebox.showwarning("Advertencia", "No puedes intercambiar contigo mismo")
                return
            
            player1 = next((p for p in self.gui.game.players if p.name == player1_name), None)
            player2 = next((p for p in self.gui.game.players if p.name == player2_name), None)
            
            # Obtener propiedades seleccionadas
            props1 = [prop for var, prop in prop1_vars if var.get()]
            props2 = [prop for var, prop in prop2_vars if var.get()]
            
            money1 = money1_var.get()
            money2 = money2_var.get()
            
            # Validar dinero disponible
            if money1 > player1.money:
                messagebox.showerror("Error", f"{player1.name} no tiene suficiente dinero")
                return
            
            if money2 > player2.money:
                messagebox.showerror("Error", f"{player2.name} no tiene suficiente dinero")
                return
            
            # Realizar intercambio
            # Transferir propiedades
            for prop in props1:
                player1.properties.remove(prop)
                player2.properties.append(prop)
                prop.owner = player2
            
            for prop in props2:
                player2.properties.remove(prop)
                player1.properties.append(prop)
                prop.owner = player1
            
            # Transferir dinero
            player1.money -= money1
            player1.money += money2
            player2.money -= money2
            player2.money += money1
            
            # Actualizar visualización
            self.gui.update_players_display()
            self.gui.board_renderer.draw_board()
            self.gui.player_manager.draw_players_on_board(self.gui.game.players, self.gui.game.properties)
            
            messagebox.showinfo(
                "✅ Intercambio exitoso",
                f"Intercambio completado entre {player1.name} y {player2.name}"
            )
            dialog.destroy()
        
        def on_cancel():
            dialog.destroy()
        
        trade_btn = ctk.CTkButton(
            button_frame,
            text="🔄 Realizar Intercambio",
            command=on_trade,
            fg_color="#4CAF50",
            hover_color="#45a049",
            font=ctk.CTkFont(size=14, weight="bold"),
            width=180
        )
        trade_btn.pack(side="left", padx=10)
        
        cancel_btn = ctk.CTkButton(
            button_frame,
            text="❌ Cancelar",
            command=on_cancel,
            fg_color="#F44336",
            hover_color="#d32f2f",
            font=ctk.CTkFont(size=14, weight="bold"),
            width=120
        )
        cancel_btn.pack(side="right", padx=10)
        
        dialog.wait_window()
