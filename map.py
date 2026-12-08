"""Mansion layout. Walls and furniture block movement; every other tile is floor."""

import pygame
from pathlib import Path

TILE_SIZE = 32
HUD_HEIGHT = 128

# C, A, and S are ghost homes.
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


# Sprite storage
TILE_SPRITES = {}


def load_tile_sprites():
    assets = Path(__file__).resolve().parent / "assets"

    # Floor and wall sprites
    for name in ("floor", "wall"):
        image = pygame.image.load(
            str(assets / f"{name}.png")
        ).convert_alpha()

        TILE_SPRITES[name] = pygame.transform.scale(
            image, (TILE_SIZE, TILE_SIZE)
        )

    # Door sprites
    for name in ("closeddoor", "opendoor"):
        image = pygame.image.load(
            str(assets / f"{name}.png")
        ).convert_alpha()

        TILE_SPRITES[name] = pygame.transform.scale(
            image, (48, 48)
        )

    # Rug sprite
    rug = pygame.image.load(
        str(assets / "rug.png")
    ).convert_alpha()

    TILE_SPRITES["rug"] = pygame.transform.scale(
        rug, (TILE_SIZE * 3, TILE_SIZE * 2)
    )

    # Cobweb sprite
    cobweb = pygame.image.load(
        str(assets / "cobweb.png")
    ).convert_alpha()

    cobweb = pygame.transform.scale(
        cobweb, (TILE_SIZE, TILE_SIZE)
    )

    TILE_SPRITES["cobweb_left"] = cobweb

    TILE_SPRITES["cobweb_right"] = pygame.transform.flip(
        cobweb, True, False
    )


# Decorative rug locations
RUG_POSITIONS = [
    (8, 2),
    (6, 15),
    (22, 15),
]


# Top-left cobweb locations
COBWEB_LEFT_POSITIONS = [
    (1, 1),
    (7, 1),
    (19, 1),
    (1, 6),
    (17, 10),
    (1, 14),
]

COBWEB_RIGHT_POSITIONS = [
    (17, 1),
    (25, 6),
    (15, 10),
    (25, 10),
    (13, 14),
]


def draw_map(screen, exit_unlocked=False):
    if not TILE_SPRITES:
        load_tile_sprites()

    for y, row in enumerate(MAP):
        for x, tile in enumerate(row):

            pos = (x * TILE_SIZE, y * TILE_SIZE)

            rect = pygame.Rect(
                *pos, TILE_SIZE, TILE_SIZE
            )

            # Walls
            if tile == "#":
                screen.blit(TILE_SPRITES["wall"], pos)
                continue

            # Floors
            screen.blit(TILE_SPRITES["floor"], pos)

            # Furniture
            if tile == "F":
                pygame.draw.rect(
                    screen, (78, 52, 40), rect
                )

                pygame.draw.rect(
                    screen, (132, 88, 56),
                    rect.inflate(-12, -12)
                )

            # Exit door
            elif tile == "E":
                if exit_unlocked:
                    sprite = TILE_SPRITES["opendoor"]
                else:
                    sprite = TILE_SPRITES["closeddoor"]

                door_rect = sprite.get_rect(
                    midbottom=rect.midbottom
                )

                screen.blit(sprite, door_rect)

    # Decorative rugs
    for x, y in RUG_POSITIONS:
        screen.blit(
            TILE_SPRITES["rug"],
            (x * TILE_SIZE, y * TILE_SIZE)
        )

    # Decorative top-left cobwebs
    for x, y in COBWEB_LEFT_POSITIONS:
        screen.blit(
            TILE_SPRITES["cobweb_left"],
            (x * TILE_SIZE, y * TILE_SIZE)
        )

    # Decorative top-right cobwebs
    for x, y in COBWEB_RIGHT_POSITIONS:
        screen.blit(
            TILE_SPRITES["cobweb_right"],
            (x * TILE_SIZE, y * TILE_SIZE)
        )


def draw_artifacts(screen, artifacts, revealed, sprite):
    for x, y in artifacts:
        if (x, y) not in revealed:
            continue

        cx = x * TILE_SIZE + TILE_SIZE // 2
        cy = y * TILE_SIZE + TILE_SIZE // 2

        rect = sprite.get_rect(center=(cx, cy))
        screen.blit(sprite, rect)