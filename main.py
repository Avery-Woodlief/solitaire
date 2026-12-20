import asyncio
import sys
import pygame
from card import *


def draw_text(surface, text, font, color, position):
	rendered_text = font.render(str(text), True, color)
	surface.blit(rendered_text, position)


async def main():
	show_new_game_popup = False




	pygame.init()
	screen = pygame.display.set_mode((int(WINDOW_WIDTH), int(WINDOW_HEIGHT)))
	init_card_images()
	await asyncio.sleep(0)

	SOUNDS = {}
	MUTED = False
	MOVES = -1
	try:
		if not pygame.mixer.get_init():
			pygame.mixer.init()
		for name, filename in (("slide", "card_slide.wav"), ("shuffle", "cards_shuffling.wav")):
			SOUNDS[name] = pygame.mixer.Sound(str(ASSET_ROOT / "sounds" / filename))
	except (pygame.error, OSError) as error:
		print("Audio unavailable:", error)

	def play_a_sound(sound_name):
		nonlocal MOVES
		MOVES += 1
		if not MUTED and sound_name in SOUNDS:
			SOUNDS[sound_name].play()

	running = True
	clock = pygame.time.Clock()

	dragging = False
	dragged_card = None
	drag_offset = (0, 0)
	drag_pos = (0, 0)

	game_won = False

	#STOCK_PILE = [CARDS[suit][label] for suit in SUITS for label in LABELS]
	#print(STOCK_PILE)
	waste_pile = Waste()
	stock_pile = Stock(waste_pile)
	play_a_sound("shuffle")
	tableu = Tableu(stock_pile)
	#foundation_piles = Foundation()
	foundation_piles = {suit : FoundationPile(suit) for suit in SUITS}

	arial_font = pygame.font.Font(None, 30) if sys.platform == "emscripten" else pygame.font.SysFont("Arial", 24, bold=True)
	start_time = pygame.time.get_ticks()

	new_game_button = Button((3*STANDARD_HORIZONTAL_GAP)//4, WINDOW_HEIGHT - (4*STANDARD_VERTICAL_GAP), 130, 40, "New Game", arial_font)
	mute_button = Button((3*STANDARD_HORIZONTAL_GAP)//4, WINDOW_HEIGHT - (2*STANDARD_VERTICAL_GAP), 130, 40, "Mute", arial_font)

	popup_rect = pygame.Rect(0, 0, 400, 180)
	popup_rect.center = (WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2)

	yes_button = Button(
		popup_rect.centerx - 130,
		popup_rect.centery + 20,
		110, 40, "Yes", arial_font
	)

	no_button = Button(
		popup_rect.centerx + 20,
		popup_rect.centery + 20,
		110, 40, "No", arial_font
	)

	overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
	overlay.fill((0, 0, 0, 150))



	def new_game():
		nonlocal waste_pile, stock_pile, tableu, foundation_piles
		nonlocal dragging, dragged_card, drag_offset, drag_pos
		nonlocal MOVES, start_time

		waste_pile = Waste()
		stock_pile = Stock(waste_pile)
		tableu = Tableu(stock_pile)
		foundation_piles = {suit: FoundationPile(suit) for suit in SUITS}

		dragging = False
		dragged_card = None
		drag_offset = (0, 0)
		drag_pos = (0, 0)

		MOVES = -1
		play_a_sound("shuffle")
		start_time = pygame.time.get_ticks()


	active_finger = None
	touch_types = {
		pygame.FINGERDOWN: pygame.MOUSEBUTTONDOWN,
		pygame.FINGERMOTION: pygame.MOUSEMOTION,
		pygame.FINGERUP: pygame.MOUSEBUTTONUP,
	}

	while running:

		for event in pygame.event.get():
			# Translate one finger into the same pixel coordinates as the mouse.
			if event.type in touch_types:
				finger = (event.touch_id, event.finger_id)
				if event.type == pygame.FINGERDOWN:
					if active_finger is not None or dragging:
						continue
					active_finger = finger
				elif finger != active_finger:
					continue

				width, height = screen.get_size()
				x = max(0, min(width - 1, int(event.x * width)))
				y = max(0, min(height - 1, int(event.y * height)))
				if event.type == pygame.FINGERUP:
					active_finger = None
					if dragging:
						drag_pos = (x - drag_offset[0], y - drag_offset[1])
				event = pygame.event.Event(touch_types[event.type], pos=(x, y), button=1)
			elif event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEMOTION, pygame.MOUSEBUTTONUP):
				# SDL can also send mouse events for the same touch.
				if getattr(event, "touch", False) or active_finger is not None:
					continue

			if event.type == pygame.QUIT:
				running = False

			if event.type == pygame.KEYDOWN:
				if event.key == pygame.K_q:
					running = False

			if show_new_game_popup:
				if yes_button.is_clicked(event):
					new_game()
					show_new_game_popup = False

				elif no_button.is_clicked(event):
					show_new_game_popup = False

				elif event.type == pygame.KEYDOWN:
					if event.key == pygame.K_ESCAPE:
						show_new_game_popup = False
					elif event.key == pygame.K_RETURN:
						new_game()
						show_new_game_popup = False

				continue

			if new_game_button.is_clicked(event):
				show_new_game_popup = True
				continue

			if new_game_button.is_clicked(event):
				waste_pile = Waste()
				stock_pile = Stock(waste_pile)
				tableu = Tableu(stock_pile)
				foundation_piles = {suit: FoundationPile(suit) for suit in SUITS}

				dragging = False
				dragged_card = None
				drag_offset = (0, 0)
				drag_pos = (0, 0)

				MOVES = -1
				play_a_sound("shuffle")
				start_time = pygame.time.get_ticks()

				continue

			if mute_button.is_clicked(event):
				MUTED = not MUTED
				mute_button.text = "Unmute" if MUTED else "Mute"

			if (event.type == pygame.MOUSEBUTTONDOWN  and event.button == 1):
				mouse_pos = event.pos

				############################
				#TABLEU PILE EVENT HANDLING#
				############################

				tableu_response = tableu.get_clicked_card(mouse_pos)

				if tableu_response is not None:
					card, tab_i, tab_j = tableu_response
					card.is_grabbed = True
					dragging = True
					dragged_card = card
					tab_x, tab_y = get_tableu_pos(tab_i, tab_j)
					tmp_card = card
					tmp_card.chain_id = 1
					for card_ in tableu.table[tab_i][tab_j + 1:]:
						if card_.is_loaded:
							tmp_card.child = card_
							tmp_card = card_
							tmp_card.chain_id = 1

					tmp_card.child = None


					drag_pos = (tab_x, tab_y)
					drag_offset = (
						mouse_pos[0] - tab_x,
						mouse_pos[1] - tab_y
					)
				################################
				#FOUNDATION PILE EVENT HANDLING#
				################################

				for foundation_pile in foundation_piles.values():
					foundation_rect = foundation_pile.get_rect()
					if len(foundation_pile) > 0:
						if foundation_rect.collidepoint(mouse_pos):
							top_foundation_card = foundation_pile[-1]
							top_foundation_card.is_grabbed = True
							dragging = True
							dragged_card = top_foundation_card
							drag_pos = (foundation_pile.x, foundation_pile.y)
							drag_offset = (
							    mouse_pos[0] - foundation_pile.x,
							    mouse_pos[1] - foundation_pile.y
							)
				###########################
				#STOCK PILE EVENT HANDLING#
				###########################

				if stock_pile.get_top().get_rect(topleft=STOCK_PILE_POS).collidepoint(mouse_pos):
					if not stock_pile.stock_is_empty:
						stock_pile.next()
						play_a_sound("slide")
					else:
						stock_pile.recycle_cards()
						play_a_sound("shuffle")


				if len(stock_pile.waste) > 0:
					top_waste_card = stock_pile.waste[-1]
					card_rect = top_waste_card.get_rect(topleft=WASTE_PILE_POS)

					if card_rect.collidepoint(mouse_pos):
						print("top waste card is grabbed")
						top_waste_card.is_grabbed = True
						dragging = True

						dragged_card = top_waste_card
						drag_pos = card_rect.topleft

						drag_offset = (
						    mouse_pos[0] - card_rect.x,
						    mouse_pos[1] - card_rect.y
						)

			elif (event.type == pygame.MOUSEMOTION):
				if dragging:
					drag_pos = (event.pos[0] - drag_offset[0],event.pos[1] - drag_offset[1])

			elif (event.type == pygame.MOUSEBUTTONUP and event.button == 1):
				if dragging:
					print("card released")
					dragged_card.is_grabbed = False
					# Check whether the drop location is valid here.
					#drag_x, drag_y = drag_pos
					tableu_response = tableu.get_hovered_card(dragged_card, drag_pos)
					if not (tableu_response is None):
						card_over, column_index = tableu_response
						# checking if less than in rank and color is opposite
						if dragged_card.color == OPPOSITE_COLOR[card_over.color]:
							if WEIGHTS[dragged_card.rank] == WEIGHTS[card_over.rank] - 1:
								tmp = dragged_card

								while tmp is not None:
									tableu.add_card(tmp, column_index)
									tmp = tmp.child

								play_a_sound("slide")



					else:
						empty_column_resp = tableu.get_hovered_empty_column(dragged_card, drag_pos)
						if empty_column_resp is not None:
							if dragged_card.rank == "king":
								column_index = empty_column_resp
								tableu.add_card(dragged_card, column_index)
								play_a_sound("slide")

					#######################################
					#FOR PUTTING CARD ON A FOUNDATION PILE#
					#######################################
					for foundation_pile in foundation_piles.values():
						x = event.pos[0] - drag_offset[0]
						y = event.pos[1] - drag_offset[1]
						if foundation_pile.get_rect().colliderect(dragged_card.get_rect(topleft=(x, y))):
							print("on top of a foundation pile")
							print("foundation suit is " + foundation_pile.suit)
							print(f"{dragged_card.id()} is id of dragged card")
							if foundation_pile.can_add_to_pile(dragged_card): # semantics
								foundation_pile.add_card(dragged_card)
								play_a_sound("slide")
								print(foundation_pile.pile)
								# internally removes from parent
								# only actually adds to pile if suit is valid
							else:
								print("cannot add dragged card to foundation pile " + foundation_pile.suit)

					tmp = dragged_card

					while tmp is not None:
						next_card = tmp.child

						tmp.chain_id = 0
						tmp.is_grabbed = False
						tmp.child = None

						tmp = next_card

					dragging = False
					dragged_card = None
		screen.fill(COLORS["grey"])
		pygame.draw.rect(screen, COLORS["darkgrey"], (0, 0, STANDARD_HORIZONTAL_GAP + (3*STANDARD_CARD_WIDTH)//2, WINDOW_WIDTH - STANDARD_VERTICAL_GAP))

		new_game_button.render(screen)
		mute_button.render(screen)
		#foundation_piles.render(screen)
		for foundation_pile in foundation_piles.values():
			foundation_pile.render(screen)
		tableu.render(screen)
		stock_pile.render(screen)
		#stock_pile.render_waste(screen, WASTE_PILE_POS)
		waste_pile.render(screen)

		if dragging and dragged_card is not None:
			dragged_card.render("FRONT", screen, drag_pos)
			tmp = dragged_card.child
			drag_x, drag_y = drag_pos
			child_number = 1
			while tmp is not None:

				tmp.render("FRONT", screen, (drag_x, drag_y + (child_number * STANDARD_VERTICAL_GAP)))
				tmp = tmp.child
				child_number += 1


		draw_text(screen, f"Moves: {MOVES}", arial_font, COLORS["white"], ((2*STANDARD_HORIZONTAL_GAP) + (2*STANDARD_CARD_WIDTH), WINDOW_HEIGHT - 50))
		elapsed_time = (pygame.time.get_ticks() - start_time) // 1000

		minutes, seconds = divmod(elapsed_time, 60)

		draw_text(screen, f"Time: {minutes:02}:{seconds:02}", arial_font, COLORS["white"], ((2*STANDARD_HORIZONTAL_GAP) + (4*STANDARD_CARD_WIDTH), WINDOW_HEIGHT - 50))

		pile_responces = [pile.is_full for pile in foundation_piles.values()]

		if all(pile_responces):
			game_won = True

		if game_won:
			show_new_game_popup = True

		if show_new_game_popup:
			screen.blit(overlay, (0, 0))

			pygame.draw.rect(screen, (40, 40, 40), popup_rect, border_radius=12)
			pygame.draw.rect(screen, (150, 150, 150), popup_rect, 2, border_radius=12)

			if not game_won:
				message = arial_font.render("Start a new game?", True, COLORS["white"])
			else:
				message = arial_font.render("You won!\nStart a new game?", True, COLORS["white"])
				game_won = False
			message_rect = message.get_rect(
				center=(popup_rect.centerx, popup_rect.centery - 35)
			)

			screen.blit(message, message_rect)

			yes_button.render(screen)
			no_button.render(screen)

		pygame.display.flip()

		if sys.platform != "emscripten":
			clock.tick(60)
		await asyncio.sleep(0)

	pygame.quit()


if __name__ == "__main__":
	asyncio.run(main())
