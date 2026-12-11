"""Smoke tests de la GUI: crear, dibujar y reiniciar sin abrir diálogos."""

import time

import pytest


@pytest.fixture(scope="module")
def gui():
    pytest.importorskip("customtkinter")
    from game.gui import MonopolyGUI

    instance = MonopolyGUI()
    instance.root.withdraw()
    try:
        yield instance
    finally:
        instance.root.destroy()


@pytest.fixture(autouse=True)
def _reset_game(gui):
    gui.game.reset()
    gui.game.players = []
    gui._game_over_shown = False
    gui._agent_turn_scheduled = False
    gui._agent_turn_active = False
    gui.root.update_idletasks()
    yield
    gui.game.reset()
    gui.game.players = []
    gui._game_over_shown = False
    gui._agent_turn_scheduled = False
    gui._agent_turn_active = False
    gui.root.update_idletasks()


def test_gui_can_be_created_and_destroyed(gui):
    assert len(gui.board_canvas.find_all()) > 0
    assert gui.roll_button.cget("state") == "disabled"


def test_gui_player_panel_updates_without_dialog(gui):
    from game.engine import Player

    gui.game.players = [
        Player(name="Ana", color="red"),
        Player(name="Beto", color="blue"),
    ]
    gui.game.players[0].money = 1000
    gui.game.players[0].position = 1
    gui.game.buy_property(gui.game.players[0], 1)
    gui.update_players_display()
    gui.draw_players_on_board()
    gui.root.update_idletasks()
    assert len(gui._player_widgets) == 2
    assert "props" in gui._player_widgets[0]["detail"].cget("text")


def test_special_icons_fit_inside_their_squares(gui):
    for position in (5, 12, 15, 28):
        bbox = gui.board_canvas.bbox(f"icon_{position}")
        assert bbox is not None
        x, y, w, h = gui.renderer._square_coords(position)
        x1, y1, x2, y2 = bbox
        assert x <= x1 and x2 <= x + w
        assert y <= y1 and y2 <= y + h


def test_gui_draws_ten_players_without_error(gui):
    from game.engine import Player

    colors = ["red", "blue", "green", "yellow", "purple",
              "orange", "pink", "brown", "cyan", "magenta"]
    gui.game.players = [
        Player(name=f"J{i}", color=color) for i, color in enumerate(colors)
    ]
    for player in gui.game.players:
        player.position = 5
    gui.draw_players_on_board()
    gui.root.update_idletasks()
    assert len(gui.board_canvas.find_withtag("player")) == 20

    x, y, w, h = gui.renderer._square_coords(5)
    for item in gui.board_canvas.find_withtag("player"):
        x1, y1, x2, y2 = gui.board_canvas.coords(item)
        assert x <= x1 and x2 <= x + w
        assert y <= y1 and y2 <= y + h


def test_new_game_resets_and_reenables_setup(gui, monkeypatch):
    from game.engine import Player

    monkeypatch.setattr(gui, "_ask_confirm", lambda *a, **k: True)
    player = Player(name="Ana", color="red")
    gui.game.players = [player]
    gui.game.game_started = True
    gui.game.buy_property(player, 1)
    gui.new_game()
    assert gui.game.players == []
    assert gui.game.game_started is False
    assert gui.game.get_property_at_position(1).owner is None
    assert gui.setup_button.cget("state") == "normal"
    assert gui.roll_button.cget("state") == "disabled"


def test_human_turn_rolls_moves_and_advances(gui, monkeypatch):
    from game.engine import Player
    from game import gui as gui_module

    p1 = Player(name="Ana", color="red")
    p2 = Player(name="Beto", color="blue")
    gui.game.players = [p1, p2]
    gui.game.game_started = True
    gui.game.current_player_index = 0
    p1.position = 7

    monkeypatch.setattr(gui, "animate_dice", False)
    monkeypatch.setattr(gui, "animation_speed", 1)
    dice_values = iter([1, 2])
    monkeypatch.setattr(gui_module.random, "randint",
                        lambda *_a: next(dice_values))
    gui._enable_human_controls()
    gui.roll_dice()

    deadline = time.time() + 2
    while (p1.position != 10
           or gui.end_turn_button.cget("state") != "normal") \
            and time.time() < deadline:
        gui.root.update()
        time.sleep(0.001)

    assert p1.position == 10
    assert gui.end_turn_button.cget("state") == "normal"

    gui.end_turn()
    assert gui.game.current_player_index == 1
    assert gui.roll_button.cget("state") == "normal"


def test_agent_auction_applies_human_bid_once(gui, monkeypatch):
    import customtkinter as ctk

    from game.engine import Player

    agent = Player(name="Agente", color="red", is_human=False,
                   is_rl_agent=True)
    human = Player(name="Ana", color="blue")
    gui.game.players = [agent, human]
    gui.game.game_started = True
    prop = gui.game.get_property_at_position(1)

    monkeypatch.setattr(gui, "_show_notice", lambda *a, **k: None)

    def walk(widget):
        yield widget
        for child in widget.winfo_children():
            yield from walk(child)

    def fake_wait(self):
        entries = [w for w in walk(self) if isinstance(w, ctk.CTkEntry)]
        assert entries
        for entry in entries:
            entry.delete(0, "end")
            entry.insert(0, "100")
        button = next(
            w for w in walk(self)
            if isinstance(w, ctk.CTkButton)
            and "Cerrar Subasta" in w.cget("text"))
        button.invoke()

    monkeypatch.setattr(ctk.CTkToplevel, "wait_window", fake_wait)
    gui._start_auction(prop)

    assert prop.owner is human
    assert human.money == 1400
    assert agent.money == 1500
    assert prop in human.properties
    assert prop not in agent.properties

    # Una segunda subasta de la misma propiedad no debe volver a cobrar.
    gui._start_auction(prop)
    assert human.money == 1400
    assert prop in human.properties


def test_auction_auto_closes_after_countdown(gui, monkeypatch):
    import customtkinter as ctk

    from game.engine import Player

    agent = Player(name="Agente", color="red", is_human=False,
                   is_rl_agent=True)
    human = Player(name="Ana", color="blue")
    gui.game.players = [agent, human]
    gui.game.game_started = True
    prop = gui.game.get_property_at_position(1)
    monkeypatch.setattr(gui, "auction_wait_seconds", 1, raising=False)

    monkeypatch.setattr(gui, "_show_notice", lambda *a, **k: None)

    def fake_wait(dialog):
        deadline = time.time() + 1.8
        try:
            while time.time() < deadline:
                dialog.update()
                if not dialog.winfo_exists():
                    break
                time.sleep(0.02)
        except Exception:
            pass

    monkeypatch.setattr(ctk.CTkToplevel, "wait_window", fake_wait)
    gui._start_auction(prop)

    assert prop.owner is agent
    assert agent.money == 1500 - int(prop.price * 0.5)


def test_auction_dialog_adds_quick_bids_and_a_longer_timer(gui, monkeypatch):
    import customtkinter as ctk

    from game.engine import Player

    agent = Player(name="Agente", color="red", is_human=False,
                   is_rl_agent=True)
    human = Player(name="Ana", color="blue")
    gui.game.players = [agent, human]
    gui.game.game_started = True
    prop = gui.game.get_property_at_position(1)
    monkeypatch.setattr(gui, "_show_notice", lambda *a, **k: None)

    def walk(widget):
        yield widget
        for child in widget.winfo_children():
            yield from walk(child)

    captured = {}

    def fake_wait(self):
        self.update_idletasks()
        labels = []
        for widget in walk(self):
            if not isinstance(widget, ctk.CTkLabel):
                continue
            text = widget.cget("text")
            variable = widget.cget("textvariable")
            if variable:
                text = self.getvar(variable)
            labels.append(text or "")
        captured["countdown"] = next(
            text for text in labels if text.startswith("Cierre automático"))
        buttons = [w for w in walk(self)
                   if isinstance(w, ctk.CTkButton)]
        captured["quick"] = [w.cget("text") for w in buttons
                             if w.cget("text").startswith("Siguiente")]
        next(w for w in buttons
             if w.cget("text") == "Siguiente 100").invoke()
        entry = next(w for w in walk(self)
                     if isinstance(w, ctk.CTkEntry))
        captured["bid"] = entry.get()
        next(w for w in buttons
             if "Cerrar Subasta" in w.cget("text")).invoke()

    monkeypatch.setattr(ctk.CTkToplevel, "wait_window", fake_wait)
    gui._start_auction(prop)

    assert captured["quick"] == ["Siguiente 10", "Siguiente 100"]
    assert captured["bid"] == "100"
    assert captured["countdown"].startswith("Cierre automático en 25")
    assert prop.owner is human


def test_build_sell_mortgage_actions_keep_state_consistent(gui, monkeypatch):
    from game.engine import Player

    class Dialog:
        def __init__(self):
            self.destroyed = False

        def destroy(self):
            self.destroyed = True

    monkeypatch.setattr(gui, "_show_notice", lambda *a, **k: None)
    monkeypatch.setattr(gui, "sell_house_dialog", lambda: None)
    monkeypatch.setattr(gui, "mortgage_dialog", lambda: None)

    player = Player(name="Ana", color="red")
    gui.game.players = [player]
    gui.game.game_started = True
    gui.game.current_player_index = 0
    for position in (1, 3):
        gui.game.buy_property(player, position)
    prop = gui.game.get_property_at_position(1)
    money_before = player.money

    build_dialog = Dialog()
    gui.build_house_action(prop, build_dialog)
    assert build_dialog.destroyed
    assert prop.houses == 1
    assert player.money == money_before - prop.house_cost
    assert gui.board_canvas.find_withtag("house")

    sell_dialog = Dialog()
    gui.sell_house_action(prop, sell_dialog)
    assert sell_dialog.destroyed
    assert prop.houses == 0
    assert player.money == money_before - prop.house_cost + prop.house_cost // 2

    mortgage_dialog = Dialog()
    gui.mortgage_action(prop, mortgage_dialog)
    assert mortgage_dialog.destroyed
    assert prop.mortgaged
    assert player.money == (money_before - prop.house_cost
                            + prop.house_cost // 2 + prop.price // 2)

    unmortgage_dialog = Dialog()
    gui.unmortgage_action(prop, unmortgage_dialog)
    assert unmortgage_dialog.destroyed
    assert not prop.mortgaged
    assert player.money == (money_before - prop.house_cost
                            + prop.house_cost // 2 + prop.price // 2
                            - gui.game.unmortgage_cost(prop))


def test_card_landing_charges_double_railroad_and_utility_dice(gui):
    from game.engine import Player

    owner = Player(name="Dueño", color="red", is_human=False)
    tenant = Player(name="Inquilino", color="blue", is_human=False)
    gui.game.players = [owner, tenant]

    railroad = gui.game.get_property_at_position(5)
    railroad.owner = owner
    owner.properties.append(railroad)
    owner.money = 0
    tenant.money = 1000
    gui._process_card_landing(tenant, 7, 5, dice_roll=7, multiplier=2)
    assert tenant.money == 950
    assert owner.money == 50

    utility = gui.game.get_property_at_position(12)
    utility.owner = owner
    owner.properties.append(utility)
    owner.money = 0
    tenant.money = 1000
    gui._process_card_landing(tenant, 22, 12, dice_roll=8)
    assert tenant.money == 968
    assert owner.money == 32


def test_tax_deducts_and_bankrupts_without_negative_balance(gui, monkeypatch):
    from game.engine import Player

    monkeypatch.setattr(gui, "_show_notice", lambda *a, **k: None)
    payer = Player(name="Ana", color="red", is_human=False)
    other = Player(name="Beto", color="blue", is_human=False)
    gui.game.players = [payer, other]
    gui.game.current_player_index = 0

    payer.money = 500
    gui.process_special_square(payer, 4)
    assert payer.money == 300

    prop = gui.game.get_property_at_position(1)
    prop.owner = payer
    payer.properties.append(prop)
    payer.money = 100
    gui.process_special_square(payer, 4)

    assert payer.bankrupt is True
    assert payer.money == 0
    assert payer.properties == []
    assert prop.owner is None
    assert other.bankrupt is False


def test_agent_card_dialog_shows_card_and_result(gui, monkeypatch):
    import customtkinter as ctk

    from game.data import BOARD_PROPERTIES
    from game.engine import Player

    agent = Player(name="Agente", color="red", is_human=False,
                   is_rl_agent=True)
    human = Player(name="Ana", color="blue")
    gui.game.players = [agent, human]
    gui.game.current_player_index = 0
    chance_pos = next(
        pos for pos, data in BOARD_PROPERTIES.items()
        if data["type"] == "chance")
    card = {"text": "Carta de prueba", "action": "money", "amount": 50}

    monkeypatch.setattr(gui.game, "draw_chance_card", lambda player: card)
    monkeypatch.setattr(
        gui.game, "process_card_action",
        lambda player, drawn: f"{drawn['text']}\n\n¡Recibiste $50!")

    texts = []

    def walk(widget):
        yield widget
        for child in widget.winfo_children():
            yield from walk(child)

    def fake_wait(self):
        labels = [w.cget("text") for w in walk(self)
                  if isinstance(w, ctk.CTkLabel)]
        texts.extend(labels)
        button = next(
            w for w in walk(self)
            if isinstance(w, ctk.CTkButton)
            and "Aceptar" in w.cget("text"))
        button.invoke()

    monkeypatch.setattr(ctk.CTkToplevel, "wait_window", fake_wait)
    gui.process_special_square(agent, chance_pos)

    assert texts
    assert any("Carta de prueba" in text for text in texts)
    assert any("Agente" in text and "agente RL" in text for text in texts)


def test_money_transfer_animation_draws_bills_and_amount(gui):
    from game.engine import Player

    payer = Player(name="Ana", color="red")
    receiver = Player(name="Beto", color="blue")
    payer.position = 6
    receiver.position = 8

    tag = gui.animate_money_transfer(payer, receiver, 120, duration=90)
    assert tag
    items = gui.board_canvas.find_withtag(tag)
    assert items
    texts = [
        gui.board_canvas.itemcget(item, "text")
        for item in items
        if gui.board_canvas.type(item) == "text"
    ]
    assert any("+$120" in text for text in texts)

    deadline = time.time() + 2
    while gui.board_canvas.find_withtag(tag) and time.time() < deadline:
        gui.root.update()
        time.sleep(0.005)
    assert not gui.board_canvas.find_withtag(tag)


def test_agent_rent_payment_animates_collected_amount(gui, monkeypatch):
    from game.engine import Player

    payer = Player(name="Ana", color="red", is_human=False)
    owner = Player(name="Beto", color="blue", is_human=False)
    gui.game.players = [payer, owner]
    gui.game.current_player_index = 0
    prop = gui.game.get_property_at_position(1)
    prop.owner = owner
    owner.properties.append(prop)
    rent = gui.game.calculate_rent(prop)
    assert rent > 0

    calls = []

    def fake_animation(payer_arg, receiver_arg, amount, **kwargs):
        calls.append((payer_arg, receiver_arg, amount))

    monkeypatch.setattr(gui, "animate_money_transfer", fake_animation)
    gui.pay_rent_to_owner(payer, prop, dice_roll=7)

    assert calls == [(payer, owner, rent)]


def test_human_tax_dialog_is_styled_and_pays(gui, monkeypatch):
    import customtkinter as ctk

    from game.engine import Player
    from game.ui_theme import BTN_GREEN, FELT_DEEP

    payer = Player(name="Ana", color="red", is_human=True)
    other = Player(name="Beto", color="blue", is_human=True)
    gui.game.players = [payer, other]
    gui.game.current_player_index = 0
    payer.money = 500

    def walk(widget):
        yield widget
        for child in widget.winfo_children():
            yield from walk(child)

    captured = {}

    def fake_wait(self):
        self.update_idletasks()
        captured["labels"] = " ".join(
            widget.cget("text") for widget in walk(self)
            if isinstance(widget, ctk.CTkLabel))
        captured["title"] = self.title()
        captured["bg"] = self.cget("fg_color")
        button = next(
            widget for widget in walk(self)
            if isinstance(widget, ctk.CTkButton)
            and "Pagar impuestos" in widget.cget("text"))
        captured["button_color"] = button.cget("fg_color")
        button.invoke()

    monkeypatch.setattr(gui, "_show_notice", lambda *a, **k: None)
    monkeypatch.setattr(ctk.CTkToplevel, "wait_window", fake_wait)
    gui.process_special_square(payer, 4)

    assert payer.money == 300
    assert "IMPUESTO SOBRE LA RENTA" in captured["labels"]
    assert "$200" in captured["labels"]
    assert "Impuesto sobre la Renta" in captured["title"]
    assert captured["bg"] == FELT_DEEP
    assert captured["button_color"] == BTN_GREEN


def test_human_tax_dialog_bankrupts_when_unaffordable(gui, monkeypatch):
    import customtkinter as ctk

    from game.engine import Player

    payer = Player(name="Ana", color="red", is_human=True)
    other = Player(name="Beto", color="blue", is_human=True)
    gui.game.players = [payer, other]
    gui.game.current_player_index = 0
    payer.money = 100

    def walk(widget):
        yield widget
        for child in widget.winfo_children():
            yield from walk(child)

    def fake_wait(self):
        self.update_idletasks()
        button = next(
            widget for widget in walk(self)
            if isinstance(widget, ctk.CTkButton)
            and "Pagar impuestos" in widget.cget("text"))
        button.invoke()

    monkeypatch.setattr(gui, "_show_notice", lambda *a, **k: None)
    monkeypatch.setattr(ctk.CTkToplevel, "wait_window", fake_wait)
    gui.process_special_square(payer, 4)

    assert payer.bankrupt is True
    assert payer.money == 0


def test_trade_dialog_swaps_properties_and_money(gui, monkeypatch):
    import customtkinter as ctk

    from game.engine import Player

    p1 = Player(name="Ana", color="red")
    p2 = Player(name="Beto", color="blue")
    gui.game.players = [p1, p2]
    gui.game.game_started = True
    gui.game.buy_property(p1, 1)
    gui.game.buy_property(p2, 3)

    prop1 = gui.game.get_property_at_position(1)
    prop3 = gui.game.get_property_at_position(3)
    p1_money = p1.money
    p2_money = p2.money

    monkeypatch.setattr(gui, "_show_notice", lambda *a, **k: None)

    def walk(widget):
        yield widget
        for child in widget.winfo_children():
            yield from walk(child)

    def fake_wait(self):
        combos = [w for w in walk(self) if isinstance(w, ctk.CTkComboBox)]
        combos[0].set("Ana")
        combos[1].set("Beto")
        gui.root.update_idletasks()

        checkboxes = [w for w in walk(self) if isinstance(w, ctk.CTkCheckBox)]
        assert len(checkboxes) == 2
        checkboxes[0].select()
        checkboxes[1].select()

        entries = [w for w in walk(self) if isinstance(w, ctk.CTkEntry)]
        assert len(entries) == 2
        entries[0]._textvariable.set(100)
        gui.root.update_idletasks()

        button = next(
            w for w in walk(self)
            if isinstance(w, ctk.CTkButton)
            and "Proponer intercambio" in w.cget("text"))
        button.invoke()

    monkeypatch.setattr(ctk.CTkToplevel, "wait_window", fake_wait)
    gui.trade_dialog()

    assert prop1.owner is p2
    assert prop3.owner is p1
    assert p1.money == p1_money - 100
    assert p2.money == p2_money + 100


def test_trade_dialog_keeps_propose_button_inside_the_window(
        gui, monkeypatch):
    import customtkinter as ctk

    from game.engine import Player

    p1 = Player(name="Ana", color="red")
    p2 = Player(name="Beto", color="blue")
    gui.game.players = [p1, p2]
    gui.game.game_started = True
    gui.game.current_player_index = 0
    gui.game.buy_property(p1, 1)
    gui.game.buy_property(p2, 6)

    def walk(widget):
        yield widget
        for child in widget.winfo_children():
            yield from walk(child)

    captured = {}

    def fake_wait(self):
        self.update_idletasks()
        button = next(
            widget for widget in walk(self)
            if isinstance(widget, ctk.CTkButton)
            and "Proponer intercambio" in widget.cget("text"))
        captured["reqheight"] = self.winfo_reqheight()
        captured["side"] = button.master.pack_info()["side"]

        cancel = next(
            widget for widget in walk(self)
            if isinstance(widget, ctk.CTkButton)
            and "Cancelar" in widget.cget("text"))
        cancel.invoke()

    monkeypatch.setattr(ctk.CTkToplevel, "wait_window", fake_wait)
    gui.trade_dialog()

    # La barra de acciones se reserva al fondo y el contenido cabe en el
    # alto máximo de la mesa de tratos, sin quedar bajo la barra de tareas.
    assert captured["side"] == "bottom"
    screen_h = gui.root.winfo_screenheight()
    limit = min(760, max(540, screen_h - 160))
    assert captured["reqheight"] <= limit


def test_board_renderer_maps_clicks_to_square_positions(gui):
    assert gui.board_canvas.bind("<Button-1>")
    for position in (1, 3, 6, 8, 9, 12, 15, 21, 25, 31, 39):
        x, y = gui.renderer._get_center(position)
        assert gui.renderer.position_at(x, y) == position
    assert gui.renderer.position_at(-20, -20) is None


def test_trade_board_clicks_select_own_and_rival_properties(gui, monkeypatch):
    import customtkinter as ctk
    from types import SimpleNamespace

    from game.engine import Player

    p1 = Player(name="Ana", color="red")
    p2 = Player(name="Beto", color="blue")
    gui.game.players = [p1, p2]
    gui.game.game_started = True
    gui.game.current_player_index = 0
    for position in (1, 3):
        gui.game.buy_property(p1, position)
    for position in (6, 8):
        gui.game.buy_property(p2, position)

    monkeypatch.setattr(gui, "_show_notice", lambda *a, **k: None)

    def walk(widget):
        yield widget
        for child in widget.winfo_children():
            yield from walk(child)

    def click(position):
        x, y = gui.renderer._get_center(position)
        gui._on_board_click(SimpleNamespace(x=x, y=y))

    def fake_wait(self):
        # Ana queda fijada como jugador 1; Beto se elige al clicar su
        # propiedad.
        click(1)  # Propiedad propia: se ofrece.
        click(6)  # Propiedad del rival: se pide.
        gui.root.update_idletasks()
        assert gui.board_canvas.find_withtag("trade_mark")

        checkboxes = [
            widget for widget in walk(self)
            if isinstance(widget, ctk.CTkCheckBox)
        ]
        assert len(checkboxes) == 4
        assert sum(cb.get() for cb in checkboxes) == 2

        # Clicar de nuevo la propia la quita de la oferta.
        click(1)
        assert sum(cb.get() for cb in checkboxes) == 1

        # Se vuelve a marcar para cerrar el intercambio.
        click(1)
        button = next(
            widget for widget in walk(self)
            if isinstance(widget, ctk.CTkButton)
            and "Proponer intercambio" in widget.cget("text"))
        button.invoke()

    monkeypatch.setattr(ctk.CTkToplevel, "wait_window", fake_wait)
    gui.trade_dialog()

    assert gui.game.get_property_at_position(1).owner is p2
    assert gui.game.get_property_at_position(6).owner is p1
    assert gui.trade_session is None
    assert not gui.board_canvas.find_withtag("trade_mark")


def test_trade_board_click_selects_the_clicked_owner_as_rival(
        gui, monkeypatch):
    import customtkinter as ctk
    from types import SimpleNamespace

    from game.engine import Player

    p1 = Player(name="Ana", color="red")
    p2 = Player(name="Beto", color="blue")
    p3 = Player(name="Carla", color="green")
    gui.game.players = [p1, p2, p3]
    gui.game.game_started = True
    gui.game.current_player_index = 0
    gui.game.buy_property(p1, 1)
    gui.game.buy_property(p2, 6)
    gui.game.buy_property(p3, 8)

    def walk(widget):
        yield widget
        for child in widget.winfo_children():
            yield from walk(child)

    def click(position):
        x, y = gui.renderer._get_center(position)
        gui._on_board_click(SimpleNamespace(x=x, y=y))

    state = {}

    def fake_wait(self):
        combos = [
            widget for widget in walk(self)
            if isinstance(widget, ctk.CTkComboBox)
        ]
        assert [combo.get() for combo in combos] == ["Ana", ""]

        # Al clicar la propiedad de Carla, Carla pasa a ser el rival.
        click(8)
        gui.root.update_idletasks()
        state["carla"] = [combo.get() for combo in combos]

        # Al clicar la de Beto, el rival cambia a Beto.
        click(6)
        gui.root.update_idletasks()
        state["beto"] = [combo.get() for combo in combos]

        cancel = next(
            widget for widget in walk(self)
            if isinstance(widget, ctk.CTkButton)
            and "Cancelar" in widget.cget("text"))
        cancel.invoke()

    monkeypatch.setattr(ctk.CTkToplevel, "wait_window", fake_wait)
    gui.trade_dialog()

    assert state["carla"] == ["Ana", "Carla"]
    assert state["beto"] == ["Ana", "Beto"]


def test_restore_controls_after_training_allows_new_setup(gui):
    from game.engine import Player

    gui.game.players = [
        Player(name="Agente", color="red", is_human=False, is_rl_agent=True)
    ]
    gui.game.game_started = True
    gui._restore_game_controls(after_training=True)
    assert gui.setup_button.cget("state") == "normal"
    assert gui.roll_button.cget("state") == "disabled"


def test_stop_button_stops_training_and_removes_controls(gui):
    class Trainer:
        def __init__(self):
            self.training_running = True
            self.stopped = False

        def stop_training(self):
            self.stopped = True
            self.training_running = False

    trainer = Trainer()
    gui._add_training_pause_button(trainer)
    gui._add_training_stop_button(trainer)
    assert gui.training_pause_btn.winfo_manager() == "pack"
    assert gui.training_stop_btn.winfo_manager() == "pack"

    gui.training_stop_btn.invoke()
    assert trainer.stopped is True
    assert gui.training_pause_btn is None
    assert gui.training_stop_btn is None
    assert gui._trainer is None


def test_training_config_dialog_returns_turn_limit(gui, monkeypatch):
    import customtkinter as ctk

    def walk(widget):
        yield widget
        for child in widget.winfo_children():
            yield from walk(child)

    def fake_wait(dialog):
        button = next(
            widget for widget in walk(dialog)
            if isinstance(widget, ctk.CTkButton)
            and widget.cget("text") == "INICIAR")
        button.invoke()

    monkeypatch.setattr(ctk.CTkToplevel, "wait_window", fake_wait)
    result = gui._ask_episodes_dialog(None)

    from game.training_env import TERMINATION_TOTAL_MINUS_ONE

    assert result[0] == 100
    assert result[1] == 50
    assert result[2] == 4
    assert result[3] == "Balanceado"
    assert result[4] is False
    assert result[5] == 2000
    assert result[6] == {
        "Agente_Rojo": "Balanceado",
        "Agente_Azul": "Balanceado",
        "Agente_Verde": "Balanceado",
        "Agente_Amarillo": "Balanceado",
    }
    assert result[7] == TERMINATION_TOTAL_MINUS_ONE
    assert result[8]["auctions"] is True
    assert result[8]["trading"] is True
    assert result[8]["fund_management"] is True
    assert result[8]["trade_every"] == 15
    assert result[9] == 100
    assert result[10] == 0.0


def test_training_config_dialog_reads_advanced_options(gui, monkeypatch):
    import customtkinter as ctk

    def walk(widget):
        yield widget
        for child in widget.winfo_children():
            yield from walk(child)

    def entry_for(dialog, label_text):
        label = next(
            widget for widget in walk(dialog)
            if isinstance(widget, ctk.CTkLabel)
            and widget.cget("text") == label_text)
        return next(
            widget for widget in walk(label.master)
            if isinstance(widget, ctk.CTkEntry))

    def fake_wait(dialog):
        for label, value in (("Autoguardado cada", 25),
                             ("Exploracion al azar", 5)):
            entry = entry_for(dialog, label)
            entry._textvariable.set(value)
        button = next(
            widget for widget in walk(dialog)
            if isinstance(widget, ctk.CTkButton)
            and widget.cget("text") == "INICIAR")
        button.invoke()

    monkeypatch.setattr(ctk.CTkToplevel, "wait_window", fake_wait)
    result = gui._ask_episodes_dialog(None)

    assert result[9] == 25
    assert result[10] == 0.05


def test_training_config_dialog_supports_per_agent_personalities(
        gui, monkeypatch):
    import customtkinter as ctk
    from game.training_env import (
        TERMINATION_FIRST_PLAYER,
        TERMINATION_LABELS,
    )

    def walk(widget):
        yield widget
        for child in widget.winfo_children():
            yield from walk(child)

    def personality_menus(dialog):
        return [
            widget for widget in walk(dialog)
            if isinstance(widget, ctk.CTkOptionMenu)
            and "Especulador" in widget.cget("values")]

    def fake_wait(dialog):
        agents_menu = next(
            widget for widget in walk(dialog)
            if isinstance(widget, ctk.CTkOptionMenu)
            and "10" in widget.cget("values"))
        agents_menu.set("10")
        gui.root.update_idletasks()
        assert len(personality_menus(dialog)) == 10

        menus = personality_menus(dialog)
        menus[1].set("Agresivo")

        termination_menu = next(
            widget for widget in walk(dialog)
            if isinstance(widget, ctk.CTkOptionMenu)
            and TERMINATION_LABELS[TERMINATION_FIRST_PLAYER]
            in widget.cget("values"))
        termination_menu.set(
            TERMINATION_LABELS[TERMINATION_FIRST_PLAYER])

        button = next(
            widget for widget in walk(dialog)
            if isinstance(widget, ctk.CTkButton)
            and widget.cget("text") == "INICIAR")
        button.invoke()

    monkeypatch.setattr(ctk.CTkToplevel, "wait_window", fake_wait)
    result = gui._ask_episodes_dialog(None)

    assert result[2] == 10
    assert len(result[6]) == 10
    assert result[6]["Agente_Azul"] == "Agresivo"
    assert result[6]["Agente_Rojo"] == "Balanceado"
    assert result[7] == TERMINATION_FIRST_PLAYER


def test_training_window_builds_personalities_for_ten_agents(gui):
    from game.training_visualizer import TrainingVisualizer

    trainer = TrainingVisualizer(gui)
    trainer.create_training_window()
    gui.root.update_idletasks()
    assert len(trainer.personality_vars) == 4

    trainer._build_personality_rows(10)
    gui.root.update_idletasks()
    assert len(trainer.personality_vars) == 10
    assert "Agente_Magenta" in trainer.personality_vars

    trainer.training_window.destroy()


def test_setup_dialog_starts_two_player_game(gui, monkeypatch, tmp_path):
    import customtkinter as ctk
    from game.settings import Settings

    gui.settings = Settings(tmp_path / "settings.json")
    gui.settings.set("last_num_players", 2)
    monkeypatch.setattr(ctk.CTkToplevel, "wait_window", lambda self: None)
    monkeypatch.setattr(
        gui, "_show_first_roll_dialog",
        lambda winner, rounds: gui._begin_first_turn(winner))
    gui.setup_players()
    gui.root.update_idletasks()

    dialogs = [child for child in gui.root.winfo_children()
               if isinstance(child, ctk.CTkToplevel)]
    dialog = dialogs[-1]

    def walk(widget):
        yield widget
        for child in widget.winfo_children():
            yield from walk(child)

    start_button = next(
        widget for widget in walk(dialog)
        if isinstance(widget, ctk.CTkButton)
        and "Iniciar Juego" in widget.cget("text"))
    start_button.invoke()
    gui.root.update_idletasks()

    assert gui.game.game_started is True
    assert len(gui.game.players) == 2
    assert all(player.is_human for player in gui.game.players)
    assert gui.roll_button.cget("state") == "normal"


def test_initial_roll_starts_with_the_highest_player(gui, monkeypatch):
    from game.engine import Player

    p1 = Player(name="Ana", color="red")
    p2 = Player(name="Beto", color="blue")
    p3 = Player(name="Carla", color="green")
    gui.game.players = [p1, p2, p3]
    gui.game.game_started = True
    rounds = [[(p1, 2, 3), (p2, 5, 6), (p3, 1, 1)]]

    monkeypatch.setattr(
        "game.gui.roll_for_first_player",
        lambda players: (p2, rounds))
    shown = {}

    def fake_dialog(winner, data):
        shown["winner"] = winner
        shown["rounds"] = data

    monkeypatch.setattr(gui, "_show_first_roll_dialog", fake_dialog)
    gui._start_game_with_roll()

    assert shown == {"winner": p2, "rounds": rounds}

    gui._begin_first_turn(p2)
    assert gui.game.current_player_index == 1
    assert gui.roll_button.cget("state") == "normal"


def test_setup_dialog_shows_only_selected_player_rows(
        gui, monkeypatch, tmp_path):
    import customtkinter as ctk
    from game.settings import Settings

    gui.settings = Settings(tmp_path / "settings.json")
    gui.settings.set("last_num_players", 2)
    monkeypatch.setattr(ctk.CTkToplevel, "wait_window", lambda self: None)
    gui.setup_players()
    gui.root.update_idletasks()

    dialogs = [child for child in gui.root.winfo_children()
               if isinstance(child, ctk.CTkToplevel)]
    dialog = dialogs[-1]

    def walk(widget):
        yield widget
        for child in widget.winfo_children():
            yield from walk(child)

    def visible_rows():
        return [widget for widget in walk(dialog)
                if getattr(widget, "_monopoly_player_row", None) is not None
                and widget.winfo_manager() == "pack"]

    assert len(visible_rows()) == 2

    option = next(widget for widget in walk(dialog)
                  if isinstance(widget, ctk.CTkOptionMenu)
                  and "10" in widget.cget("values"))
    option.set("4")
    gui.root.update_idletasks()
    assert len(visible_rows()) == 4

    dialog.destroy()


def test_human_doubles_allow_extra_roll(gui, monkeypatch):
    from game.engine import Player

    p1 = Player(name="Ana", color="red")
    p2 = Player(name="Beto", color="blue")
    gui.game.players = [p1, p2]
    gui.game.game_started = True
    gui.game.current_player_index = 0
    monkeypatch.setattr(gui, "move_player_animated", lambda *a, **k: None)

    gui.process_dice_result(p1, 2, 2)
    assert gui._human_extra_roll is True
    assert gui.game.consecutive_doubles == 1

    gui.process_dice_result(p1, 1, 2)
    assert gui._human_extra_roll is False
    assert gui.game.consecutive_doubles == 0


def test_third_double_sends_to_jail_without_moving(gui, monkeypatch):
    from game.engine import Player

    p1 = Player(name="Ana", color="red")
    p2 = Player(name="Beto", color="blue")
    gui.game.players = [p1, p2]
    gui.game.game_started = True
    gui.game.current_player_index = 0
    p1.position = 5
    gui.game.register_doubles(1, 1)
    gui.game.register_doubles(2, 2)
    monkeypatch.setattr(gui, "_show_notice", lambda *a, **k: None)

    def fail_move(*_args, **_kwargs):
        raise AssertionError("el tercer doble no debe mover la ficha")

    monkeypatch.setattr(gui, "move_player_animated", fail_move)
    gui.process_dice_result(p1, 3, 3)

    assert p1.in_jail is True
    assert p1.position == 10
    assert gui.game.consecutive_doubles == 0
    assert gui.end_turn_button.cget("state") == "normal"


def test_jail_failed_roll_keeps_player_and_ends_turn(gui, monkeypatch):
    from game.engine import Player

    p1 = Player(name="Ana", color="red")
    p2 = Player(name="Beto", color="blue")
    gui.game.players = [p1, p2]
    gui.game.game_started = True
    gui.game.current_player_index = 0
    gui.game.send_to_jail(p1)
    monkeypatch.setattr(gui, "_show_notice", lambda *a, **k: None)

    gui.handle_jail_turn(p1, 1, 2)

    assert p1.in_jail is True
    assert p1.jail_turns == 1
    assert gui.end_turn_button.cget("state") == "normal"
    assert gui.roll_button.cget("state") == "disabled"


def test_jail_double_exit_moves_without_extra_roll(gui, monkeypatch):
    from game.engine import Player

    p1 = Player(name="Ana", color="red")
    p2 = Player(name="Beto", color="blue")
    gui.game.players = [p1, p2]
    gui.game.game_started = True
    gui.game.current_player_index = 0
    gui.game.send_to_jail(p1)
    monkeypatch.setattr(gui, "_show_notice", lambda *a, **k: None)
    monkeypatch.setattr(gui, "process_landing", lambda *a, **k: None)

    gui.handle_jail_turn(p1, 3, 3)

    assert p1.in_jail is False
    assert p1.position == 16
    assert gui._human_extra_roll is False
    assert gui.end_turn_button.cget("state") == "normal"


def test_jail_payment_moves_without_extra_roll(gui, monkeypatch):
    from game.engine import Player
    from game import gui as gui_module

    p1 = Player(name="Ana", color="red")
    p2 = Player(name="Beto", color="blue")
    gui.game.players = [p1, p2]
    gui.game.game_started = True
    gui.game.current_player_index = 0
    gui.game.send_to_jail(p1)
    p1.money = 1500
    monkeypatch.setattr(gui, "_show_notice", lambda *a, **k: None)
    monkeypatch.setattr(gui, "_ask_jail_choice", lambda player: "pay")
    monkeypatch.setattr(gui, "animate_dice", False)
    monkeypatch.setattr(gui_module.random, "randint", lambda *_a: 3)
    monkeypatch.setattr(gui, "process_landing", lambda *a, **k: None)

    def fake_move(player, old_pos, new_pos, steps):
        player.position = new_pos
        gui.finish_player_movement(player, old_pos, new_pos)

    monkeypatch.setattr(gui, "move_player_animated", fake_move)
    gui._start_jail_turn(p1)

    assert p1.in_jail is False
    assert p1.money == 1450
    assert p1.position == 16
    assert gui._human_extra_roll is False
    assert gui.end_turn_button.cget("state") == "normal"


def test_main_dialogs_can_be_built(gui, monkeypatch):
    import customtkinter as ctk
    from game.engine import Player

    monkeypatch.setattr(ctk.CTkToplevel, "wait_window", lambda self: None)

    player = Player(name="Ana", color="red")
    other = Player(name="Beto", color="blue")
    gui.game.players = [player, other]
    gui.game.game_started = True
    for position in (1, 3):
        gui.game.buy_property(player, position)
    gui.game.get_property_at_position(1).houses = 1
    gui.game.get_property_at_position(5).owner = other
    other.properties.append(gui.game.get_property_at_position(5))

    for open_dialog in (gui.build_house_dialog, gui.sell_house_dialog,
                        gui.mortgage_dialog, gui.trade_dialog,
                        gui.show_options, gui.setup_players):
        open_dialog()
        gui.root.update_idletasks()

    gui.game.send_to_jail(player)
    gui.handle_jail_turn(player, 1, 2)
    gui.root.update_idletasks()

    for child in list(gui.root.winfo_children()):
        if isinstance(child, ctk.CTkToplevel):
            child.destroy()

def test_gui_agent_builds_on_the_selected_property(gui):
    import numpy as np
    import torch

    from game.actions import ACTION_BUILD
    from game.engine import Player
    from models.observation import STATE_SIZE

    red = Player(name="Agente_Rojo", color="red")
    blue = Player(name="Agente_Azul", color="blue")
    gui.game.players = [red, blue]
    gui.game.game_started = True
    assert gui.game.buy_property(red, 1)
    assert gui.game.buy_property(red, 3)

    class _TargetModel:
        action_prior = None

        def get_state_representation(self, game, player):
            return np.zeros(STATE_SIZE, dtype=np.float32)

        def select_action_with_info(self, state, legal_actions=None,
                                    epsilon=0.0, forced_action=None,
                                    action_prior=None, target_options=None):
            contexts = target_options[ACTION_BUILD]
            return ACTION_BUILD, torch.tensor(0.0), {
                "action": ACTION_BUILD,
                "log_prob": 0.0,
                "action_log_prob": 0.0,
                "value": 0.0,
                "mask": np.ones(10, dtype=np.float32),
                "prior": np.zeros(10, dtype=np.float32),
                "hidden": None,
                "on_policy": True,
                "target_contexts": contexts,
                "target_index": 1,
                "target_log_prob": 0.0,
            }

    red.rl_agent_model = _TargetModel()
    gui._perform_agent_action(red)

    assert gui.game.get_property_at_position(3).houses == 1
    assert gui.game.get_property_at_position(1).houses == 0
