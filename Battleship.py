import pygame
import random
from typing import List, Tuple

# Константи
BOARD_SIZE = 10
CELL_SIZE = 40
GRID_OFFSET = 50
WINDOW_WIDTH = 2 * (BOARD_SIZE * CELL_SIZE + GRID_OFFSET * 3) + 100
WINDOW_HEIGHT = BOARD_SIZE * CELL_SIZE + GRID_OFFSET * 3 + 120
PLAYER_FIELD_Y = GRID_OFFSET + 50
OPP_FIELD_Y = GRID_OFFSET + 50
SHIP_SIZES = [4, 3, 3, 2, 2, 2, 1, 1, 1, 1]

# Кольори
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
BLUE = (0, 100, 200)
LIGHT_BLUE = (135, 206, 235)
RED = (220, 40, 40)
GREEN = (60, 220, 60)
YELLOW = (255, 220, 0)

pygame.init()
font = pygame.font.SysFont("times new roman", 30)
small_font = pygame.font.SysFont("times new roman", 18)
title_font = pygame.font.SysFont("times new roman", 48, bold=True)

class Ship:
    def __init__(self, length: int):
        self.length = length
        self.positions: List[Tuple[int, int]] = []
        self.hits: set = set()
        self.orientation = None

    @property
    def is_sunk(self) -> bool:
        return len(self.hits) == self.length

    def hit(self, x: int, y: int) -> bool:
        pos = (x, y)
        if pos in self.positions and pos not in self.hits:
            self.hits.add(pos)
            return True
        return False

class Board:
    def __init__(self, size: int = BOARD_SIZE):
        self.size = size
        self.grid = [['.' for _ in range(size)] for _ in range(size)]
        self.ships: List[Ship] = []
        self.shots = set()

    def can_place_ship(self, ship: Ship, start_x: int, start_y: int, orientation: str) -> bool:
        positions = []
        for i in range(ship.length):
            x = start_x + (i if orientation == 'v' else 0)
            y = start_y + (i if orientation == 'h' else 0)

            if not (0 <= x < self.size and 0 <= y < self.size):
                return False

            for dx in [-1, 0, 1]:
                for dy in [-1, 0, 1]:
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < self.size and 0 <= ny < self.size:
                        if self.grid[nx][ny] != '.':
                            return False

            positions.append((x, y))

        ship.positions = positions
        ship.orientation = orientation
        return True

    def place_ship(self, ship: Ship):
        for x, y in ship.positions:
            self.grid[x][y] = 'S'
        self.ships.append(ship)

    def receive_shot(self, x: int, y: int) -> str:
        if (x, y) in self.shots:
            return "already"

        self.shots.add((x, y))

        for ship in self.ships:
            if ship.hit(x, y):
                return "sunk" if ship.is_sunk else "hit"

        return "miss"

    def all_ships_sunk(self) -> bool:
        return all(ship.is_sunk for ship in self.ships)

    def draw(self, screen: pygame.Surface, offset_x: int, offset_y: int, hide_ships: bool = False):
        for i in range(self.size):
            for j in range(self.size):
                rect = pygame.Rect(offset_x + j * CELL_SIZE, offset_y + i * CELL_SIZE, CELL_SIZE, CELL_SIZE)
                pygame.draw.rect(screen, LIGHT_BLUE, rect)
                pygame.draw.rect(screen, BLACK, rect, 1)

                pos = (i, j)
                cell = self.grid[i][j]

                if pos in self.shots:
                    if cell == 'H':
                        pygame.draw.line(screen, RED, rect.topleft, rect.bottomright, 5)
                        pygame.draw.line(screen, RED, rect.topright, rect.bottomleft, 5)
                        pygame.draw.rect(screen, YELLOW, rect, 4)
                    elif cell == 'M':
                        pygame.draw.circle(screen, BLACK, rect.center, 8)
                        pygame.draw.circle(screen, WHITE, rect.center, 4)
                    else:
                        if cell == 'S' or any(pos in ship.hits for ship in self.ships):
                            pygame.draw.line(screen, RED, rect.topleft, rect.bottomright, 5)
                            pygame.draw.line(screen, RED, rect.topright, rect.bottomleft, 5)
                            pygame.draw.rect(screen, YELLOW, rect, 4)
                        else:
                            pygame.draw.circle(screen, BLACK, rect.center, 8)
                            pygame.draw.circle(screen, WHITE, rect.center, 4)

                elif cell == 'S' and not hide_ships:
                    pygame.draw.rect(screen, BLACK, rect.inflate(-8, -8), border_radius=4)

class Player:
    def __init__(self, name: str):
        self.name = name
        self.board = Board()
        self.shots_board = Board()

    # Кількість кораблів
    def total_ships_count(self):
        counts = {}
        for ship in self.board.ships:
            counts[ship.length] = counts.get(ship.length, 0) + 1
        return counts

    # Потоплені кораблі
    def sunk_ships_count(self):
        counts = {}
        for ship in self.board.ships:
            if ship.is_sunk:
                counts[ship.length] = counts.get(ship.length, 0) + 1
        return counts

    def place_ships(self, screen, events):
        raise NotImplementedError

    def make_shot(self, screen, events):
        raise NotImplementedError

    # Результати пострілів
    def register_result(self, x: int, y: int, result: str):
        self.shots_board.shots.add((x, y))
        if result == "miss":
            self.shots_board.grid[x][y] = 'M'
        elif result in ("hit", "sunk"):
            self.shots_board.grid[x][y] = 'H'

    def ships_status(self):
        return [ship.length for ship in self.board.ships if not ship.is_sunk]

class HumanPlayer(Player):
    def __init__(self, name: str):
        super().__init__(name)
        self.placing_ship_index = 0
        self.current_ship = None
        self.orientation = 'h'
        self.placing = True
        self.marks = set()

    def count_remaining_ships(self):
        counts = {}
        for size in SHIP_SIZES[self.human.placing_ship_index:]:
            counts[size] = counts.get(size, 0) + 1
        return counts

    def ships_status(self):
        sizes = [ship.length for ship in self.board.ships if not ship.is_sunk]
        return sizes

    def make_shot(self, screen, events):
        for event in events:
            if event.type == pygame.MOUSEBUTTONDOWN:
                mx, my = pygame.mouse.get_pos()
                offset_x = WINDOW_WIDTH // 2 + GRID_OFFSET
                offset_y = OPP_FIELD_Y
                col = (mx - offset_x) // CELL_SIZE
                row = (my - offset_y) // CELL_SIZE

                if 0 <= row < BOARD_SIZE and 0 <= col < BOARD_SIZE:
                    if event.button == 1: # ліва миша
                        if (row, col) not in self.shots_board.shots:
                            return row, col, True
                    elif event.button == 3: # права миша
                        self.marks.add((row, col))
        return None, None, False

    def place_ships(self, screen, events):
        if self.placing_ship_index >= len(SHIP_SIZES):
            self.placing = False
            return True

        if self.current_ship is None:
            length = SHIP_SIZES[self.placing_ship_index]
            self.current_ship = Ship(length)

        placed_this_frame = False

        for event in events:
            if event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                self.orientation = 'v' if self.orientation == 'h' else 'h'

            if event.type == pygame.MOUSEBUTTONDOWN:
                mx, my = pygame.mouse.get_pos()
                col = (mx - GRID_OFFSET) // CELL_SIZE
                row = (my - PLAYER_FIELD_Y) // CELL_SIZE
                if 0 <= col < BOARD_SIZE and 0 <= row < BOARD_SIZE:
                    if self.board.can_place_ship(self.current_ship, row, col, self.orientation):
                        self.board.place_ship(self.current_ship)
                        self.placing_ship_index += 1
                        self.current_ship = None
                        placed_this_frame = True

        return placed_this_frame and self.placing_ship_index >= len(SHIP_SIZES)

class ComputerPlayer(Player):
    def __init__(self, name: str):
        super().__init__(name)
        self.possible_shots = [(x, y) for x in range(BOARD_SIZE) for y in range(BOARD_SIZE)]
        self.last_hits = []

    def place_ships(self, screen=None):
        for length in SHIP_SIZES:
            ship = Ship(length)
            placed = False
            while not placed:
                x = random.randint(0, BOARD_SIZE - 1)
                y = random.randint(0, BOARD_SIZE - 1)
                orient = random.choice(['h', 'v'])
                if self.board.can_place_ship(ship, x, y, orient):
                    self.board.place_ship(ship)
                    placed = True

    def make_shot(self, screen=None, events=None):
        if self.last_hits:
            x, y = self.last_hits[-1]
            candidates = []
            for dx, dy in [(-1,0),(1,0),(0,-1),(0,1)]:
                nx, ny = x + dx, y + dy
                if 0 <= nx < BOARD_SIZE and 0 <= ny < BOARD_SIZE:
                    if (nx, ny) not in self.shots_board.shots:
                        candidates.append((nx, ny))
            if candidates:
                nx, ny = random.choice(candidates)
            else:
                nx, ny = random.choice(self.possible_shots)
        else:
            nx, ny = random.choice(self.possible_shots)

        if (nx, ny) in self.possible_shots:
            self.possible_shots.remove((nx, ny))

        return nx, ny, True

class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("Морський бій")
        self.clock = pygame.time.Clock()

        self.human = HumanPlayer("Гравець")
        self.computer = ComputerPlayer("Комп'ютер")

        self.current_player = self.human
        self.opponent = self.computer

        self.phase = "menu"
        self.message = ""

        self.computer.place_ships()

        self.waiting_for_computer = False
        self.shot_result = None
        self.shot_delay_timer = 0

    def run(self):
        running = True
        while running:
            events = pygame.event.get()
            self.screen.fill(WHITE)
            msg_surf = font.render(self.message, True, BLACK)
            self.screen.blit(msg_surf, (WINDOW_WIDTH//2 - msg_surf.get_width()//2, 20))

            for event in events:
                if event.type == pygame.QUIT:
                    running = False

            # Меню
            if self.phase == "menu":
                title = font.render("МОРСЬКИЙ БІЙ", True, BLACK)
                rules_list = [
                    "Правила:",
                    "1. Розташуйте свої кораблі так, щоб вони не торкалися одне одного.",
                    "2. Потім стріляйте по полю противника.",
                    "3. Ліва миша — вистріл.",
                    "4. Права миша — мітка."
                ]

                y_pos = 240
                for line in rules_list:
                    rendered_line = small_font.render(line, True, BLACK)
                    self.screen.blit(rendered_line, (WINDOW_WIDTH//2 - rendered_line.get_width()//2, y_pos))
                    y_pos += 25
                start_button = pygame.Rect(WINDOW_WIDTH//2 - 100, WINDOW_HEIGHT//2 + 60, 200, 50)
                pygame.draw.rect(self.screen, BLUE, start_button)
                self.screen.blit(title, (WINDOW_WIDTH//2 - title.get_width()//2, 150))
                start_text = font.render("Почати гру", True, WHITE)
                text_x = start_button.x + (start_button.width - start_text.get_width()) // 2
                text_y = start_button.y + (start_button.height - start_text.get_height()) // 2
                self.screen.blit(start_text, (text_x, text_y))

                for event in events:
                    if event.type == pygame.MOUSEBUTTONDOWN and start_button.collidepoint(event.pos):
                        self.phase = "placement"
                        self.message = "Розміщення: клік - поставити, R - повернути (за замовчуванням горизонтально)"

            # Розміщення
            elif self.phase == "placement":
                counts = {}
                for size in SHIP_SIZES[self.human.placing_ship_index:]:
                    counts[size] = counts.get(size, 0) + 1

                y_offset = WINDOW_HEIGHT - 120
                self.screen.blit(small_font.render("Ваші кораблі:", True, BLACK), (GRID_OFFSET, y_offset))
                for size, qty in sorted(counts.items(), reverse=True):
                    y_offset += 20
                    self.screen.blit(small_font.render(f"{size} палуби - {qty} шт", True, BLACK), (GRID_OFFSET, y_offset))

                done = self.human.place_ships(self.screen, events)
                self.human.board.draw(self.screen, GRID_OFFSET, PLAYER_FIELD_Y, hide_ships=False)

                if done:
                    self.phase = "battle"
                    self.message = "Ваш ход! Клікніть по полю противника"

            # Битва
            elif self.phase == "battle":
                # Гравець
                human_total = self.human.total_ships_count()
                human_sunk = self.human.sunk_ships_count()

                y_offset = WINDOW_HEIGHT - 120
                self.screen.blit(small_font.render("Потоплено кораблів:", True, BLACK), (GRID_OFFSET, y_offset))
                for size in sorted(set(SHIP_SIZES), reverse=True):
                    total = human_total.get(size, 0)
                    sunk = human_sunk.get(size, 0)
                    if total > 0:
                        y_offset += 20
                        self.screen.blit(small_font.render(f"{size} палуби - {sunk} шт / {total} шт", True, BLACK),
                                         (GRID_OFFSET, y_offset))

                # Компютер
                comp_total = self.computer.total_ships_count()
                comp_sunk = self.computer.sunk_ships_count()

                y_offset = WINDOW_HEIGHT - 120
                self.screen.blit(small_font.render("Потоплено кораблів:", True, BLACK), (WINDOW_WIDTH//2 + GRID_OFFSET, y_offset))
                for size in sorted(set(SHIP_SIZES), reverse=True):
                    total = comp_total.get(size, 0)
                    sunk = comp_sunk.get(size, 0)
                    if total > 0:
                        y_offset += 20
                        self.screen.blit(small_font.render(f"{size} палуби - {sunk} шт / {total} шт", True, BLACK),
                                         (WINDOW_WIDTH//2 + GRID_OFFSET, y_offset))

                if self.current_player == self.human:
                    mx, my = pygame.mouse.get_pos()
                    offset_x = WINDOW_WIDTH // 2 + GRID_OFFSET
                    offset_y = OPP_FIELD_Y
                    col = (mx - offset_x) // CELL_SIZE
                    row = (my - offset_y) // CELL_SIZE

                    if 0 <= row < BOARD_SIZE and 0 <= col < BOARD_SIZE:
                        if (row, col) not in self.human.shots_board.shots:
                            offset_x = WINDOW_WIDTH // 2 + GRID_OFFSET
                            offset_y = OPP_FIELD_Y
                            rect = pygame.Rect(offset_x + col * CELL_SIZE, offset_y + row * CELL_SIZE, CELL_SIZE, CELL_SIZE)
                            surf = pygame.Surface((CELL_SIZE, CELL_SIZE), pygame.SRCALPHA)
                            surf.fill((255, 255, 100, 80))
                            self.screen.blit(surf, rect.topleft)

                    if not self.waiting_for_computer:
                        row, col, made = self.human.make_shot(self.screen, events)
                        if made:
                            result = self.computer.board.receive_shot(row, col)
                            self.human.register_result(row, col, result)

                            if result == "hit":
                                self.message = "Влучили!"
                            elif result == "sunk":
                                self.message = "Корабель потоплений!"
                            else:
                                self.message = "Не влучили..."

                            if self.computer.board.all_ships_sunk():
                                self.phase = "end"
                                self.message = f"ПЕРЕМОГА {self.human.name}!!!"
                            else:
                                self.waiting_for_computer = True
                                self.shot_delay_timer = pygame.time.get_ticks() + 1200
                                self.current_player = self.computer

                else:
                    if self.waiting_for_computer:
                        current_time = pygame.time.get_ticks()
                        if current_time > self.shot_delay_timer:
                            row, col, _ = self.computer.make_shot()
                            result = self.human.board.receive_shot(row, col)
                            self.computer.register_result(row, col, result)

                            if result == "hit":
                                self.message = "Комп'ютер влучив!"
                            elif result == "sunk":
                                self.message = "Комп'ютер потопив корабель!"
                            else:
                                self.message = "Комп'ютер не влучив"

                            self.waiting_for_computer = False

                            if self.human.board.all_ships_sunk():
                                self.phase = "end"
                                self.message = "ПЕРЕМІГ КОМП'ЮТЕР"
                            else:
                                self.current_player = self.human
                                self.message += "   Ваш хід"

            # Кінець
            elif self.phase == "end":
                restart_button = pygame.Rect(WINDOW_WIDTH//2 - 150, WINDOW_HEIGHT//2, 140, 50)
                quit_button = pygame.Rect(WINDOW_WIDTH//2 + 10, WINDOW_HEIGHT//2, 140, 50)

                pygame.draw.rect(self.screen, GREEN, restart_button)
                pygame.draw.rect(self.screen, RED, quit_button)

                self.screen.blit(font.render("Знову", True, WHITE), (restart_button.x+20, restart_button.y+10))
                self.screen.blit(font.render("Вийти", True, WHITE), (quit_button.x+30, quit_button.y+10))

                for event in events:
                    if event.type == pygame.MOUSEBUTTONDOWN:
                        if restart_button.collidepoint(event.pos):
                            self.__init__()
                        elif quit_button.collidepoint(event.pos):
                            running = False

            # Дошки
            if self.phase in ("placement", "battle"):
                self.human.board.draw(self.screen, GRID_OFFSET, PLAYER_FIELD_Y, hide_ships=False)
                self.human.shots_board.draw(self.screen, WINDOW_WIDTH//2 + GRID_OFFSET, OPP_FIELD_Y, hide_ships=True)
                for (r, c) in self.human.marks:
                    rect = pygame.Rect(WINDOW_WIDTH//2 + GRID_OFFSET + c * CELL_SIZE,
                                       OPP_FIELD_Y + r * CELL_SIZE, CELL_SIZE, CELL_SIZE)
                    pygame.draw.circle(self.screen, (120, 120, 120), rect.center, 6)

                self.screen.blit(font.render("Ваше поле", True, BLACK), (GRID_OFFSET + 80, GRID_OFFSET + 20))
                self.screen.blit(font.render("Поле противника", True, BLACK), (WINDOW_WIDTH//2 + GRID_OFFSET + 50, GRID_OFFSET + 20))

            pygame.display.flip()
            self.clock.tick(60)

        pygame.quit()

if __name__ == "__main__":
    game = Game()
    game.run()
