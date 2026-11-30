"""Mansion layout. Walls and furniture block movement; every other tile is floor."""

import pygame

TILE_SIZE = 32
HUD_HEIGHT = 128

# C, A, and S are ghost homes (Chaser, Ambusher, Sentinel). They are floor.
# P is the player start. E is the exit. F is furniture.
MAP = [
    "###########################",
    "#P....#...........#......E#",
    "#.....#...........#.......#",
    "#..F..#.....F.....#..F....#",
    "#.....#...........#.......#",
    "###.#####.####.#####.######",
    "#.........................#",
    "#..F............F.........#",
    "#.........................#",
    "#####.######.####.####.####",
    "#...............#.........#",
    "#......F........#....F....#",
    "#...............#.........#",
    "###.#######.#####.###.#####",
    "#.............#...........#",
    "#..F..........#.....F.....#",
    "#.............#...........#",
    "#C...........A#.........S.#",
    "###########################",
]

BLOCKED = {"#", "F"}
COLS = len(MAP[0])
ROWS = len(MAP)

if any(len(row) != COLS for row in MAP):
    raise ValueError("every map row must be the same width")

MAP_WIDTH = COLS * TILE_SIZE
MAP_HEIGHT = ROWS * TILE_SIZE
WINDOW_SIZE = (MAP_WIDTH, MAP_HEIGHT + HUD_HEIGHT)


def in_bounds(x, y):
    return 0 <= x < COLS and 0 <= y < ROWS


def is_walkable(x, y):
    return in_bounds(x, y) and MAP[y][x] not in BLOCKED


def find_all(symbol):
    found = []
    for y, row in enumerate(MAP):
        for x, tile in enumerate(row):
            if tile == symbol:
                found.append((x, y))
    return found


def find_one(symbol):
    found = find_all(symbol)
    if len(found) != 1:
        raise ValueError(f"expected one {symbol!r} tile, found {len(found)}")
    return found[0]


def walkable_tiles():
    tiles = []
    for y, row in enumerate(MAP):
        for x, tile in enumerate(row):
            if tile not in BLOCKED:
                tiles.append((x, y))
    return tiles


def draw_map(screen, exit_unlocked=False):
    for y, row in enumerate(MAP):
        for x, tile in enumerate(row):
            if tile == "#":
                color = (46, 40, 68)
            elif tile == "F":
                color = (78, 52, 40)
            elif tile == "E":
                color = (36, 122, 78) if exit_unlocked else (112, 42, 54)
            else:
                color = (86, 74, 66)
            rect = pygame.Rect(x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE)
            pygame.draw.rect(screen, color, rect)
            pygame.draw.rect(screen, (32, 28, 40), rect, 1)
            if tile == "F":
                pygame.draw.rect(screen, (132, 88, 56), rect.inflate(-12, -12))
            elif tile == "E":
                door = rect.inflate(-10, -6)
                if exit_unlocked:
                    pygame.draw.rect(screen, (186, 228, 176), door)
                else:
                    pygame.draw.rect(screen, (176, 52, 68), door)
                    pygame.draw.rect(screen, (232, 196, 90), door, 3)


def draw_artifacts(screen, artifacts, revealed):
    """Drawn after ghosts so a ghost standing on a star cannot hide it."""
    for x, y in artifacts:
        if (x, y) not in revealed:
            continue
        cx = x * TILE_SIZE + TILE_SIZE // 2
        cy = y * TILE_SIZE + TILE_SIZE // 2
        radius = TILE_SIZE // 5
        diamond = [(cx, cy - radius), (cx + radius, cy), (cx, cy + radius), (cx - radius, cy)]
        pygame.draw.polygon(screen, (232, 196, 78), diamond)
        pygame.draw.polygon(screen, (92, 62, 24), diamond, 2)
