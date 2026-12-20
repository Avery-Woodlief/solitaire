from __future__ import annotations
from pathlib import Path
import pygame
from random import shuffle

CARDS_PATH = Path( "Public-Domain-and-CC0-Playing-Cards-main")
SUITS = ["hearts", "diamonds", "clubs", "spades"]
LABELS = [chr(50 + i) for i in range(8)] + ["10"] + ["ace", "jack", "king", "queen"]
WEIGHTS = {"ace":1, "2" : 2, "3" : 3, "4" : 4,
		   "5" : 5, "6" : 6, "7" : 7, "8" : 8,
		   "9" : 9, "10" : 10, "jack" : 11, "queen" : 12,
		   "king" : 13}

OPPOSITE_COLOR = {"red":"black", "black":"red"}

WEIGHTS_REVERSED = {value : rank for rank, value in WEIGHTS.items()}

scale_factor = 1.25

STANDARD_CARD_HEIGHT = 105 * scale_factor
STANDARD_CARD_WIDTH = 75 * scale_factor

STANDARD_HORIZONTAL_GAP = 25
STANDARD_VERTICAL_GAP = 25

WINDOW_WIDTH = 1325 * scale_factor
WINDOW_HEIGHT = (825 / scale_factor) + STANDARD_CARD_HEIGHT//2
STOCK_PILE_POS = (STANDARD_HORIZONTAL_GAP, STANDARD_VERTICAL_GAP)#(0, WINDOW_HEIGHT-STANDARD_CARD_HEIGHT)
WASTE_PILE_POS = (STANDARD_HORIZONTAL_GAP, (2*STANDARD_VERTICAL_GAP) + STANDARD_CARD_HEIGHT)#(STANDARD_CARD_WIDTH + STANDARD_HORIZONTAL_GAP, WINDOW_HEIGHT-STANDARD_CARD_HEIGHT)

FOUNDATION_START_POS = (WINDOW_WIDTH - STANDARD_HORIZONTAL_GAP - STANDARD_CARD_WIDTH,
						lambda index: ((STANDARD_VERTICAL_GAP + STANDARD_CARD_HEIGHT) * index) + STANDARD_VERTICAL_GAP)
#((i + 1) * STANDARD_HORIZONTAL_GAP) + (i * STANDARD_CARD_WIDTH) + ((2 * STANDARD_CARD_WIDTH) + STANDARD_HORIZONTAL_GAP)
TABLEU_START_POS = (lambda i: (i * (STANDARD_CARD_WIDTH * 2)) + (STANDARD_HORIZONTAL_GAP + (2*STANDARD_CARD_WIDTH)),
					STANDARD_VERTICAL_GAP)

MOVES = -1

def get_tableu_pos(i, j):
	x, y = TABLEU_START_POS
	return x(i), y + (j * STANDARD_VERTICAL_GAP)

COLORS = pygame.color.THECOLORS

ASSET_ROOT = Path(__file__).resolve().parent


def load_card_image(path):
	card = pygame.image.load(str(ASSET_ROOT / path)).convert_alpha()
	#card = pygame.transform.smoothscale(card, (150, 210))
	card = pygame.transform.smoothscale(card, (int(STANDARD_CARD_WIDTH), int(STANDARD_CARD_HEIGHT)))
	return card





#CARD_BACK_BLUE = load_card_image()
#CARD_BACK_RED = load_card_image(CARDS_PATH / "png cards" / "card backs" / "card back red.png")

#JOKER_BLACK = load_card_image(CARDS_PATH / "png cards" / "card fronts" / "jokers" / "black joker.png")
#JOKER_RED = load_card_image(CARDS_PATH / "png cards" / "card fronts" / "jokers" / "red joker.png")

BACK_OF_CARD = None

def init_card_images():
	global BACK_OF_CARD
	BACK_OF_CARD = load_card_image(CARDS_PATH / "png cards" / "card backs" / "card back blue.png")


class Button:
	def __init__(self, x, y, width, height, text, font):
		self.rect = pygame.Rect(x, y, width, height)
		self.text = text
		self.font = font

		self.color = (40, 40, 40)
		self.hover_color = (80, 80, 80)
		self.text_color = (255, 255, 255)

	def render(self, surface):
		hovered = self.rect.collidepoint(pygame.mouse.get_pos())
		color = self.hover_color if hovered else self.color

		pygame.draw.rect(surface, color, self.rect, border_radius=6)

		text = self.font.render(self.text, True, self.text_color)
		surface.blit(text, text.get_rect(center=self.rect.center))

	def is_clicked(self, event):
		return (
			((event.type == pygame.MOUSEBUTTONDOWN
			and event.button == 1) or (event.type == pygame.FINGERDOWN))
			and self.rect.collidepoint(event.pos)
		)

class Card:
	def __init__(self, file_path):

		name = Path(file_path).stem
		vals = name.split(" ")

		self.rank = vals[0]
		self.suit = vals[2]
		self.color = "black" if (self.suit in ("spades", "clubs")) else "red"

		self.front = None#load_card_image(file_path)
		self.back = BACK_OF_CARD#load_card_image(CARDS_PATH / "png cards" / "card backs" / "card back blue.png")
		self.file_path = file_path

		self.is_grabbed = False

		self.width = STANDARD_CARD_WIDTH
		self.height = STANDARD_CARD_HEIGHT

		self.is_loaded = False

		self.child = None # for linking with cards in the tableu
		self.chain_id = 0 # only 1 chain can exist at any given time so id in (0, 1)

		self.parent = None # where it came from i.e., stock, waste, tableu, or foundation

	def get_rect(self, topleft):
		return self.front.get_rect(topleft=topleft)

	def render(self, command, surface, pos):
		if command == "FRONT":
			if not self.is_loaded:
				self.front = load_card_image(self.file_path)
				self.is_loaded = True
			if not (self.front is None):
				surface.blit(self.front, pos)
		elif command == "BACK":
			surface.blit(self.back, pos)

	def __str__(self):
		return self.rank + " of " + self.suit

	def id(self):
		return (self.rank, self.suit)

	def __lt__(self, other : Card) -> bool:
		return WEIGHTS[self.rank] < WEIGHTS[other.rank]
	def __gt__(self, other : Card) -> bool:
		return WEIGHTS[self.rank] > WEIGHTS[other.rank]

	def __eq__(self, other : object) -> bool:
		if not callable(getattr(other, "id", None)):
			return False

		try:
			rank, suit = other.id()
		except Exception:
			return False
		if (not (rank in list(WEIGHTS.keys()))) or (not (suit in SUITS)):
			return False

		return (WEIGHTS[self.rank] == WEIGHTS[rank]) and (self.suit == suit)

	def __le__(self, other : Card) -> bool:
		return WEIGHTS[self.rank] <= WEIGHTS[other.rank]
	def __ge__(self, other : Card) -> bool:
		return WEIGHTS[self.rank] >= WEIGHTS[other.rank]


class FoundationPile:
	def __init__(self, suit):
		self.pile = []
		self.suit = suit
		self.filler_card = load_card_image(Path("fillers") / (suit + "_foundation" + ".png"))
		self.expecting = ("ace", suit)
		self.index = SUITS.index(self.suit)
		x, y = FOUNDATION_START_POS
		self.x = x
		self.y = y(self.index)
		self.empty_collision_body = pygame.Rect(self.x, self.y, STANDARD_CARD_WIDTH, STANDARD_CARD_HEIGHT)

		self.is_full = False

	def __getitem__(self, index):
		try:
			return self.pile[index]
		except IndexError:
			return
	def __len__(self):
		return len(self.pile)

	def can_add_to_pile(self, card):
		return card.id() == self.expecting

	def add_card(self, card):
		if card.id() == self.expecting:
			card.parent.remove_card(card)
			self.pile.append(card)
			card.parent = self
			card_rank, _ = card.id()
			if card_rank != "king":
				self.expecting = (WEIGHTS_REVERSED[WEIGHTS[self.expecting[0]] + 1], self.suit)
			else:
				self.expecting = (None, self.suit) # pile is full
				self.is_full = True

	def remove_card(self, card):
		card_rank, _ = card.id()
		if card in self.pile: # already checks for suit equality in __eq__
			self.pile.remove(card)
			self.is_full = False
			card.parent = None
			if card_rank != "ace":
				self.expecting = (WEIGHTS_REVERSED[WEIGHTS[self.expecting[0]] - 1], self.suit)

			else:
				self.expecting = ("ace", self.suit)

	def render(self, surface):

		if len(self.pile) == 0:
			surface.blit(self.filler_card, (self.x, self.y))
		else:
			top_foundation_card = self.pile[-1]
			if top_foundation_card.is_grabbed:
				if len(self) == 1:
					surface.blit(self.filler_card, (self.x, self.y))
				else:
					self[-2].render("FRONT", surface, (self.x, self.y))
			else:
				top_foundation_card.render("FRONT", surface, (self.x, self.y))

	def get_rect(self):
		return self.empty_collision_body # position does not change

class Waste:
	def __init__(self):
		self.pile = []

	def remove_card(self, card_):
		for card in self.pile:
			if card.id() == card_.id():
				self.pile.remove(card)
				card.parent = None
				return

	def __len__(self):
		return len(self.pile)

	def __getitem__(self, index):
		try:
			return self.pile[index]
		except IndexError:
			return

	def add_card(self, card_):
		if card_.parent is None:
			card_.parent = self
		else:
			card_.parent.remove_card(card_)
			card_.parent = self
		self.pile.append(card_)

	def render(self, surface):
		if len(self.pile) == 0:
			return
		if not self.pile[-1].is_grabbed:
			self.pile[-1].render("FRONT", surface, WASTE_PILE_POS)
		else:
			if len(self.pile) == 1:
				return
			else:
				self.pile[-2].render("FRONT", surface, WASTE_PILE_POS)

class Stock:
	def __init__(self, waste_pile : Waste):
		self.cards = []
		for suit in SUITS:
			for label in LABELS:
				card_path = CARDS_PATH / "png cards" / "card fronts" / suit / (label + " of " + suit + ".png")
				constructed_card = Card(card_path)
				constructed_card.parent = self
				self.cards.append(constructed_card)

		shuffle(self.cards)
		self.top = self.cards[-1]
		self.filler = Card(Path("fillers")/"empty stock pile.png")
		self.stock_is_empty = False
		#self.index = 0
		self.waste = waste_pile

	def get_top(self):
		if self.top.front is None:
			self.top.front = load_card_image(self.top.file_path)
			self.top.is_loaded = True
		return self.top.front

	def next(self):

		if len(self.cards) > 0:
			card_added_to_waste = self.cards[-1]
			self.waste.add_card(card_added_to_waste) # internally removes from the stock and replaces parent
			#self.remove_card(card_added_to_waste)
			#card_added_to_waste.parent = self.waste
			#self.waste.append(card_added_to_waste)

			if len(self.cards) > 0:
				self.top = self.cards[-1]
			else:
				self.top = self.filler
				self.stock_is_empty = True
		else:
			self.top = self.filler
			self.stock_is_empty = True

	def remove_card(self, card_):
		for card in self.cards:
			if card.id() == card_.id():
				self.cards.remove(card)
				card.parent = None
				return

	def recycle_cards(self):
		self.cards = self.waste[::-1]
		#self.index = 0
		#self.waste = []

		for card in self.cards:
			self.waste.remove_card(card)
			card.parent = self
		if len(self.cards) > 0:
			self.stock_is_empty = False


	def __getitem__(self, index):
		try:
			return self.cards[index]
		except IndexError:
			return None

	def render(self, surface):
		if not self.stock_is_empty:
			self.top.render("BACK", surface, STOCK_PILE_POS)
		else:
			self.top.render("FRONT", surface, STOCK_PILE_POS)


class Tableu:
	def __init__(self, cards : Stock):
		self.table = [[] for _ in range(7)]

		for i in range(7):
			for j in range(i + 1):
				card = cards[0]
				self.table[i].append(card)
				cards.remove_card(card)
				card.parent = self

	def get_column_index(self, card):
		for i, column in enumerate(self.table):
			if card in column:
				return i
		return None

	def __getitem__(self, column_index):
		try:
			return self.table[column_index]
		except IndexError:
			return None

	def add_card(self, card, column_index):
		col_resp = self.get_column_index(card)
		if not (col_resp is None):
			self.table[col_resp].remove(card)
		self.table[column_index].append(card)
		if card.parent != self:
			if not (card.parent is None):
				card.parent.remove_card(card)
			card.parent = self

	def remove_card(self, card):
		card_id = card.id()
		for column in self.table:
			for j, card in enumerate(column):
				if card.id() == card_id:
					return column.pop(j)
		return None

	def get_clicked_card(self, mouse_pos):
		get_x, gap_y = TABLEU_START_POS

		for i, column in enumerate(self.table):
			for j in reversed(range(len(column))):
				card = column[j]

				x, y = get_tableu_pos(i, j)

				card_rect = pygame.Rect(x, y, STANDARD_CARD_WIDTH, STANDARD_CARD_HEIGHT)

				if card_rect.collidepoint(mouse_pos) and card.is_loaded:
					return card, i, j

		return None

	def render(self, surface):
		x, y = TABLEU_START_POS

		for i in range(7):
			column = self.table[i]

			for j, card in enumerate(column):
				if card.is_grabbed or (card.chain_id == 1):
					continue


				#pos = (x(i), (y * j) + STANDARD_VERTICAL_GAP)
				pos = get_tableu_pos(i, j)

				if j == len(column) - 1 or card.is_loaded:
					card.render("FRONT", surface, pos)
				else:
					card.render("BACK", surface, pos)

	def get_hovered_card(self, dragged_card, drag_pos):
		get_x, gap_y = TABLEU_START_POS
		drag_rect = dragged_card.get_rect(topleft=drag_pos)

		for i, column in enumerate(self.table):
			if not column:
				continue

			card = column[-1]

			if card.is_grabbed:
				continue

			x, y = get_tableu_pos(i, len(column) - 1)

			if drag_rect.colliderect(card.get_rect(topleft=(x, y))):
				return card, i

		return None

	def grab_cards(self, i, j):
		column = self.table[i]

		if not column[j].is_loaded:
			return []

		grabbed_cards = []

		for card in column[j:]:
			if not card.is_loaded:
				break

			card.is_grabbed = True
			grabbed_cards.append(card)

		return grabbed_cards

	def get_hovered_empty_column(self, dragged_card, drag_pos):
		#get_x, _ = TABLEU_START_POS
		drag_rect = dragged_card.get_rect(topleft=drag_pos)

		for i, column in enumerate(self.table):
			if column:
				continue

			x, y = get_tableu_pos(i, 0)
			empty_rect = pygame.Rect(
				x,
				y,
				STANDARD_CARD_WIDTH,
				STANDARD_CARD_HEIGHT
			)

			if drag_rect.colliderect(empty_rect):
				return i

		return None