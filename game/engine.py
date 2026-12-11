#!/usr/bin/env python3
"""
Monopoly Game - Aplicación de escritorio
Recreación completa del juego clásico Monopoly
"""

import random
from typing import List, Dict, Optional
from dataclasses import dataclass, field
from enum import Enum
from .data import BOARD_PROPERTIES, CHANCE_CARDS, COMMUNITY_CHEST_CARDS, GAME_CONFIG


def roll_for_first_player(players, roll_die=None):
    """Decide quién empieza lanzando dos dados por jugador.

    Si varios jugadores empatan a la suma más alta, solo ellos vuelven a
    tirar. Devuelve ``(ganador, rondas)``; cada ronda es una lista de
    ``(jugador, dado1, dado2)`` para poder animar las tiradas en la GUI.
    """
    if roll_die is None:
        def roll_die():
            return random.randint(1, 6)

    contenders = [p for p in players if not getattr(p, "bankrupt", False)]
    if not contenders:
        return None, []
    if len(contenders) == 1:
        return contenders[0], []

    rounds = []
    while True:
        rolls = [(player, roll_die(), roll_die()) for player in contenders]
        rounds.append(rolls)
        best = max(dice1 + dice2 for _, dice1, dice2 in rolls)
        leaders = [player for player, dice1, dice2 in rolls
                   if dice1 + dice2 == best]
        if len(leaders) == 1:
            return leaders[0], rounds
        contenders = leaders


class PropertyType(Enum):
    STREET = "street"
    RAILROAD = "railroad"
    UTILITY = "utility"
    SPECIAL = "special"


class CardType(Enum):
    CHANCE = "chance"
    COMMUNITY_CHEST = "community_chest"


@dataclass
class Property:
    name: str
    price: int
    rent: List[int]
    house_cost: int
    property_type: PropertyType
    color_group: str
    position: int
    owner: Optional['Player'] = None
    houses: int = 0
    mortgaged: bool = False


@dataclass
class Player:
    name: str
    color: str
    money: int = GAME_CONFIG["starting_money"]
    position: int = 0
    properties: List[Property] = field(default_factory=list)
    in_jail: bool = False
    jail_turns: int = 0
    get_out_of_jail_cards: int = 0
    bankrupt: bool = False
    is_human: bool = True  # Para distinguir entre humanos y agentes
    is_rl_agent: bool = False  # Para identificar agentes de RL


class MonopolyGame:
    def __init__(self):
        self.players: List[Player] = []
        self.current_player_index = 0
        self.properties = self.initialize_properties()
        self.chance_cards = self.initialize_chance_cards()
        self.community_chest_cards = self.initialize_community_chest_cards()
        self.game_started = False
        self.consecutive_doubles = 0
        random.shuffle(self.chance_cards)
        random.shuffle(self.community_chest_cards)

    def initialize_properties(self) -> Dict[int, Property]:
        """Inicializa todas las propiedades del tablero"""
        properties = {}

        for position, prop_data in BOARD_PROPERTIES.items():
            if prop_data["type"] in ["street", "railroad", "utility"]:
                properties[position] = Property(
                    name=prop_data["name"],
                    price=prop_data["price"],
                    rent=prop_data.get("rent", [0]),
                    house_cost=prop_data.get("house_cost", 0),
                    property_type=PropertyType.STREET if prop_data["type"] == "street" else
                    PropertyType.RAILROAD if prop_data["type"] == "railroad" else PropertyType.UTILITY,
                    color_group=prop_data.get("color", "none"),
                    position=position
                )

        return properties

    def initialize_chance_cards(self) -> List[Dict]:
        """Inicializa las cartas de Suerte"""
        return CHANCE_CARDS.copy()

    def initialize_community_chest_cards(self) -> List[Dict]:
        """Inicializa las cartas de Caja de Comunidad"""
        return COMMUNITY_CHEST_CARDS.copy()

    def reset(self):
        """Reinicia por completo el estado de una partida."""
        self.players = []
        self.current_player_index = 0
        self.properties = self.initialize_properties()
        self.chance_cards = self.initialize_chance_cards()
        self.community_chest_cards = self.initialize_community_chest_cards()
        self.game_started = False
        self.consecutive_doubles = 0
        random.shuffle(self.chance_cards)
        random.shuffle(self.community_chest_cards)

    def can_buy_property(self, player: Player, position: int) -> bool:
        """Verifica si un jugador puede comprar una propiedad"""
        if position not in self.properties:
            return False

        property_obj = self.properties[position]
        return (property_obj.owner is None and
                player.money >= property_obj.price and
                not property_obj.mortgaged)

    def buy_property(self, player: Player, position: int) -> bool:
        """Compra una propiedad para un jugador"""
        if not self.can_buy_property(player, position):
            return False

        property_obj = self.properties[position]
        player.money -= property_obj.price
        property_obj.owner = player
        player.properties.append(property_obj)
        return True

    def calculate_rent(self, property_obj: Property) -> int:
        """Calcula el alquiler de una propiedad"""
        if property_obj.mortgaged or property_obj.owner is None:
            return 0

        if property_obj.property_type == PropertyType.STREET:
            # Alquiler base más casas/hoteles
            rent_index = min(property_obj.houses, len(property_obj.rent) - 1)
            return property_obj.rent[rent_index]

        elif property_obj.property_type == PropertyType.RAILROAD:
            # Contar ferrocarriles del dueño
            railroads_owned = sum(1 for prop in property_obj.owner.properties
                                  if prop.property_type == PropertyType.RAILROAD)
            return property_obj.rent[min(railroads_owned - 1, len(property_obj.rent) - 1)]

        elif property_obj.property_type == PropertyType.UTILITY:
            # Para servicios públicos, se necesita el valor de los dados
            utilities_owned = sum(1 for prop in property_obj.owner.properties
                                  if prop.property_type == PropertyType.UTILITY)
            multiplier = 4 if utilities_owned == 1 else 10
            return multiplier  # Se multiplicará por el valor de los dados

        return 0

    def pay_rent(self, player: Player, property_obj: Property, dice_roll: int = 0,
                 multiplier: int = 1) -> bool:
        """Paga el alquiler de una propiedad."""
        if property_obj.owner == player or property_obj.owner is None:
            return True

        rent = self.calculate_rent(property_obj) * max(1, multiplier)

        # Para servicios públicos, multiplicar por dados. Si no hay tirada
        # disponible se usa un valor medio para no cobrar $0.
        if property_obj.property_type == PropertyType.UTILITY:
            if dice_roll <= 0:
                dice_roll = 7
            rent *= dice_roll

        if player.money >= rent:
            player.money -= rent
            property_obj.owner.money += rent
            return True
        else:
            # El jugador no puede pagar (bancarrota)
            return False

    def get_property_at_position(self, position: int) -> Optional[Property]:
        """Obtiene la propiedad en una posición específica"""
        return self.properties.get(position)

    def owns_color_group(self, player: Player, color_group: str) -> bool:
        """Verifica si un jugador posee todo un grupo de color"""
        if color_group == "none":
            return False

        # Contar propiedades del grupo de color
        total_in_group = sum(1 for prop in self.properties.values()
                             if prop.color_group == color_group)

        owned_in_group = sum(1 for prop in player.properties
                             if prop.color_group == color_group)

        return total_in_group == owned_in_group

    def draw_chance_card(self, player: Player) -> Dict:
        """Saca una carta de Suerte. Cartas jail_free NO se devuelven al mazo."""
        if not self.chance_cards:
            self.chance_cards = self.initialize_chance_cards()
            random.shuffle(self.chance_cards)

        card = self.chance_cards.pop(0)
        if card.get("action") != "jail_free":
            self.chance_cards.append(card)
        return card

    def draw_community_chest_card(self, player: Player) -> Dict:
        """Saca una carta de Caja de Comunidad. Cartas jail_free NO se devuelven al mazo."""
        if not self.community_chest_cards:
            self.community_chest_cards = self.initialize_community_chest_cards()
            random.shuffle(self.community_chest_cards)

        card = self.community_chest_cards.pop(0)
        if card.get("action") != "jail_free":
            self.community_chest_cards.append(card)
        return card

    def process_card_action(self, player: Player, card: Dict) -> str:
        """Procesa la acción de una carta y retorna un mensaje"""
        action = card.get("action")
        message = card["text"]

        if action == "money":
            amount = card["amount"]
            player.money += amount
            if player.money < 0:
                player.bankrupt = True
            if amount > 0:
                message += f"\n\n¡Recibiste ${amount}!"
            else:
                message += f"\n\nPagaste ${abs(amount)}"

        elif action == "move_to":
            old_position = player.position
            player.position = card["position"]
            if player.position < old_position or player.position == 0:
                player.money += 200
                message += "\n\nPasaste por la Salida: +$200"

        elif action == "move_relative":
            old_position = player.position
            player.position = (player.position + card["spaces"]) % 40
            if card["spaces"] > 0 and player.position < old_position:
                player.money += 200
                message += "\n\nPasaste por la Salida: +$200"

        elif action == "go_to_jail":
            self.send_to_jail(player)
            message += "\n\n¡Vas a la cárcel!"

        elif action == "jail_free":
            player.get_out_of_jail_cards += 1
            message += "\n\nGuarda esta carta para salir de la cárcel."

        elif action == "pay_repairs":
            houses = sum(
                prop.houses for prop in player.properties if prop.houses < 5)
            hotels = sum(1 for prop in player.properties if prop.houses == 5)
            cost = houses * card["house_cost"] + hotels * card["hotel_cost"]
            player.money -= cost
            if player.money < 0:
                player.bankrupt = True
            message += f"\n\nPagaste ${cost} en reparaciones"

        elif action == "pay_all_players":
            amount = card["amount"]
            bankrupt = False
            for other_player in list(self.players):
                if other_player == player or other_player.bankrupt:
                    continue
                if player.money >= amount:
                    player.money -= amount
                    other_player.money += amount
                else:
                    # El acreedor recibe el efectivo restante y las
                    # propiedades mediante la bancarrota del motor.
                    self.bankrupt_player(player, other_player)
                    bankrupt = True
                    break
            if bankrupt:
                message += (f"\n\nNo pudiste pagar ${amount} a cada jugador: "
                            f"¡bancarrota!")
            else:
                message += f"\n\nPagaste ${amount} a cada jugador"

        elif action == "collect_from_all":
            amount = card["amount"]
            for other_player in list(self.players):
                if other_player == player or other_player.bankrupt:
                    continue
                if other_player.money >= amount:
                    other_player.money -= amount
                    player.money += amount
                else:
                    # Paga lo que pueda y quiebra a favor del jugador.
                    self.bankrupt_player(other_player, player)
                    message += (f"\n\n{other_player.name} no pudo pagar y "
                                f"cayó en bancarrota")
            message += f"\n\nCobraste ${amount} de cada jugador"

        elif action == "move_to_nearest":
            rtype = card.get("type", "railroad")
            pos = player.position
            if rtype == "railroad":
                rail_positions = [p for p, d in BOARD_PROPERTIES.items() if d.get("type") == "railroad"]
                nearest = min(rail_positions, key=lambda rp: (rp - pos) % 40 if (rp - pos) % 40 != 0 else 40)
                if nearest < pos or nearest == 0:
                    player.money += 200
                    message += "\n\nPasaste por la Salida: +$200"
                player.position = nearest
                message += f"\n\nTe mueves a {BOARD_PROPERTIES[nearest]['name']}"
                if "multiplier" in card:
                    message += " (pagarás el doble de alquiler)"
            elif rtype == "utility":
                util_positions = [p for p, d in BOARD_PROPERTIES.items() if d.get("type") == "utility"]
                nearest = min(util_positions, key=lambda up: (up - pos) % 40 if (up - pos) % 40 != 0 else 40)
                if nearest < pos or nearest == 0:
                    player.money += 200
                    message += "\n\nPasaste por la Salida: +$200"
                player.position = nearest
                message += f"\n\nTe mueves a {BOARD_PROPERTIES[nearest]['name']}"

        return message

    def register_doubles(self, dice1: int, dice2: int) -> str:
        """Actualiza la racha de dobles del turno.

        Retorna ``"normal"``, ``"double"`` (vuelve a tirar) o ``"jail"``
        (tercer doble consecutivo: va a la cárcel sin moverse).
        """
        if dice1 != dice2:
            self.consecutive_doubles = 0
            return "normal"

        self.consecutive_doubles += 1
        if self.consecutive_doubles >= 3:
            self.consecutive_doubles = 0
            return "jail"
        return "double"

    def reset_turn_doubles(self):
        """Reinicia la racha de dobles al empezar un turno."""
        self.consecutive_doubles = 0

    def send_to_jail(self, player: Player):
        """Envía al jugador a la cárcel"""
        player.in_jail = True
        player.jail_turns = 0
        player.position = 10
        self.consecutive_doubles = 0

    def try_leave_jail(self, player: Player, dice1: int, dice2: int, pay_fine: bool = False, use_card: bool = False) -> tuple:
        """Intenta salir de la cárcel. Retorna (success, message)"""
        if not player.in_jail:
            return (True, "")

        if pay_fine:
            if player.money >= 50:
                player.money -= 50
                player.in_jail = False
                player.jail_turns = 0
                return (True, "Pagaste $50 y saliste de la cárcel")
            else:
                return (False, "No tienes suficiente dinero para pagar la multa")

        if use_card and player.get_out_of_jail_cards > 0:
            player.get_out_of_jail_cards -= 1
            player.in_jail = False
            player.jail_turns = 0
            return (True, "Usaste tu carta para salir de la cárcel")

        if dice1 == dice2:
            player.in_jail = False
            player.jail_turns = 0
            return (True, "¡Sacaste dobles! Sales de la cárcel")

        player.jail_turns += 1
        if player.jail_turns >= 3:
            if player.money >= 50:
                player.money -= 50
                player.in_jail = False
                player.jail_turns = 0
                return (True, "3.er turno sin dobles: pagaste $50 y sales "
                              "de la cárcel")
            else:
                self.bankrupt_player(player, None)
                return (False, "No puedes pagar la multa de la cárcel. "
                               "¡Bancarrota!")

        return (False, f"No sacaste dobles. Llevas {player.jail_turns} turno(s) en la cárcel")

    def can_build_house(self, player: Player, property_obj: Property) -> bool:
        """Verifica si se puede construir una casa en una propiedad"""
        if property_obj.property_type != PropertyType.STREET:
            return False

        if property_obj.owner != player:
            return False

        if property_obj.mortgaged:
            return False

        if property_obj.houses >= 5:  # 5 = hotel
            return False

        # Debe tener el monopolio
        if not self.owns_color_group(player, property_obj.color_group):
            return False

        # Debe construir uniformemente
        group_properties = [
            p for p in player.properties if p.color_group == property_obj.color_group]
        min_houses = min(p.houses for p in group_properties)

        if property_obj.houses > min_houses:
            return False

        # Para hotel (5), todas las propiedades deben tener maximo de casas (4)
        if property_obj.houses == 4:
            if any(p.houses < 4 for p in group_properties):
                return False

        # Verificar dinero
        if player.money < property_obj.house_cost:
            return False

        return True

    def build_house(self, player: Player, property_obj: Property) -> bool:
        """Construye una casa/hotel en una propiedad"""
        if not self.can_build_house(player, property_obj):
            return False

        player.money -= property_obj.house_cost
        property_obj.houses += 1
        return True

    def can_sell_house(self, player: Player, property_obj: Property) -> bool:
        """Verifica si se puede vender una casa"""
        if property_obj.owner != player:
            return False

        if property_obj.houses == 0:
            return False

        # Debe vender uniformemente
        group_properties = [
            p for p in player.properties if p.color_group == property_obj.color_group]
        max_houses = max(p.houses for p in group_properties)

        if property_obj.houses < max_houses:
            return False

        return True

    def sell_house(self, player: Player, property_obj: Property) -> bool:
        """Vende una casa/hotel de una propiedad"""
        if not self.can_sell_house(player, property_obj):
            return False

        player.money += property_obj.house_cost // 2  # Se vende a mitad de precio
        property_obj.houses -= 1
        return True

    def mortgage_value(self, property_obj: Property) -> int:
        """Importe que paga el banco al hipotecar (50 % del precio)."""
        return property_obj.price // 2

    def unmortgage_cost(self, property_obj: Property) -> int:
        """Coste de levantar la hipoteca: valor hipotecario + 10 %."""
        value = self.mortgage_value(property_obj)
        return value + int(value * 0.10)

    def mortgage_property(self, player: Player, property_obj: Property) -> bool:
        """Hipoteca una propiedad"""
        if property_obj.owner != player:
            return False

        if property_obj.mortgaged:
            return False

        if property_obj.houses > 0:
            return False  # No se puede hipotecar con casas

        property_obj.mortgaged = True
        player.money += self.mortgage_value(property_obj)
        return True

    def unmortgage_property(self, player: Player, property_obj: Property) -> bool:
        """Quita la hipoteca pagando el valor más el 10 % de interés."""
        if property_obj.owner != player:
            return False

        if not property_obj.mortgaged:
            return False

        cost = self.unmortgage_cost(property_obj)

        if player.money < cost:
            return False

        property_obj.mortgaged = False
        player.money -= cost
        return True

    def raise_funds(self, player: Player, target: int) -> list:
        """Vende casas e hipoteca propiedades hasta reunir ``target``.

        Se usa antes de declarar una bancarrota: en Monopoly el jugador puede
        vender edificios a mitad de precio e hipotecar propiedades para pagar
        una deuda. Devuelve la lista de acciones aplicadas para poder
        registrarlas en el entrenamiento y en la interfaz.
        """
        actions = []
        if target <= player.money:
            return actions

        # Primero se venden casas/hoteles (siempre de forma uniforme).
        guard = 0
        while player.money < target and guard < 100:
            candidates = [
                prop for prop in player.properties
                if self.can_sell_house(player, prop)
            ]
            if not candidates:
                break
            prop = max(candidates,
                       key=lambda p: (p.houses, p.house_cost, p.price))
            if not self.sell_house(player, prop):
                break
            actions.append(("vender_casa", prop))
            guard += 1

        # Después se hipotecan propiedades libres de edificios. Se empieza por
        # las más baratas para conservar las que producen mejores rentas.
        guard = 0
        while player.money < target and guard < 100:
            candidates = [
                prop for prop in player.properties
                if not prop.mortgaged and prop.houses == 0
            ]
            if not candidates:
                break
            prop = min(candidates, key=lambda p: (p.price, p.position))
            if not self.mortgage_property(player, prop):
                break
            actions.append(("hipotecar", prop))
            guard += 1

        return actions

    def get_net_worth(self, player: Player) -> int:
        """Valor neto: efectivo + propiedades - valor de las hipotecas.

        El interés del 10 % se descuenta del efectivo cuando se levanta la
        hipoteca, no al hipotecar.
        """
        total = player.money
        for prop in player.properties:
            total += prop.price
            if prop.mortgaged:
                total -= self.mortgage_value(prop)
        return total

    def bankrupt_player(self, player: Player, creditor: Optional[Player] = None):
        """Marca a un jugador en bancarrota y transfiere sus propiedades.

        Si hay acreedor, las propiedades pasan a él; si no, vuelven al banco.
        Es idempotente: si el jugador ya estaba marcado como bankrupt pero
        conserva propiedades (por ejemplo, una carta lo marcó antes), se
        limpian igualmente para no dejar estado inconsistente.
        """
        if player.bankrupt and not player.properties and player.money <= 0:
            return
        player.bankrupt = True
        payout = player.money
        player.money = 0
        if creditor is not None and not creditor.bankrupt:
            creditor.money += payout
        for prop in list(player.properties):
            player.properties.remove(prop)
            if creditor is not None and not creditor.bankrupt:
                prop.owner = creditor
                creditor.properties.append(prop)
            else:
                prop.owner = None
                prop.houses = 0
                prop.mortgaged = False

    def auction_bid_limit(self, property_obj: Property,
                          bidder: Player) -> int:
        """Máximo que un agente puede y está dispuesto a pujar."""
        if (property_obj.owner is not None or bidder.bankrupt
                or bidder.money <= 0):
            return 0
        return max(0, min(bidder.money, int(property_obj.price * 1.5)))

    def auction_property(self, property_obj: Property,
                         bidders: Optional[List[Player]] = None) -> tuple:
        """Simula una subasta ascendente sin mutar el estado.

        Cada ronda un pujador distinto puede superar la mejor oferta hasta su
        límite, de modo que la subasta no se decide en una sola pasada.
        ``bidders`` permite limitar la subasta (por ejemplo, solo agentes;
        los humanos introducen su puja desde la GUI). Si es ``None`` se
        consideran todos los jugadores activos.

        Retorna ``(winner_player, winning_bid)`` o ``(None, 0)``.
        La transacción se aplica después con :meth:`apply_auction_result`.
        """
        if property_obj.owner is not None:
            return (None, 0)

        if bidders is None:
            active = [p for p in self.players if not p.bankrupt and p.money > 0]
        else:
            active = [p for p in bidders
                      if not p.bankrupt and p.money > 0]
        if not active:
            return (None, 0)

        limits = {
            id(p): self.auction_bid_limit(property_obj, p) for p in active
        }
        min_bid = max(1, int(property_obj.price * 0.25))
        step = max(1, int(property_obj.price * 0.1))
        opening = int(property_obj.price * 0.5)
        winner = None
        winning_bid = 0

        # Rondas ascendentes: nadie puja contra sí mismo y la subasta termina
        # cuando ningún otro pujador puede superar la mejor oferta.
        for _ in range(max(1, len(active) * 50)):
            candidates = [p for p in active
                          if p is not winner
                          and limits[id(p)] > winning_bid]
            if not candidates:
                break
            bidder = random.choice(candidates)
            next_bid = max(opening if winner is None else winning_bid + step,
                           winning_bid + 1)
            bid = min(limits[id(bidder)], next_bid)
            if bid <= winning_bid:
                break
            winner, winning_bid = bidder, bid

        if winner and winning_bid >= min_bid:
            return (winner, winning_bid)
        return (None, 0)

    def apply_auction_result(self, property_obj: Property,
                             winner: Player, winning_bid: int) -> bool:
        """Aplica una subasta ya decidida, cobrando una sola vez."""
        if winner is None or winning_bid <= 0:
            return False
        if property_obj.owner is not None or winner.bankrupt:
            return False
        if winner.money < winning_bid:
            return False
        winner.money -= winning_bid
        property_obj.owner = winner
        if property_obj not in winner.properties:
            winner.properties.append(property_obj)
        return True

if __name__ == "__main__":
    # Inicializar el juego
    game = MonopolyGame()
    print("Monopoly Game iniciado correctamente!")
