
import pygame

TILE_SIZE = 40

MAP = [
    "###############",
    "#P....#.......#",
    "#.....#.......#",
    "#..F......F...#",
    "###.#####.#####",
    "#.............#",
    "#.....F.......#",
    "#.............#",
    "#####.#####.###",
    "#.......#.....#",
    "#..F....#..G..#",
    "#...........E.#",
    "###############"
]

def draw_map(screen):
    for y, row in enumerate(MAP):
        for x, tile in enumerate(row):

            if tile == "#":
                color = (70, 60, 85)
            elif tile == "F":
                color = (130, 80, 45)
            elif tile == "E":
                color = (40, 160, 80)
            else:
                color = (185, 175, 160)

            rect = pygame.Rect(
                x * TILE_SIZE,
                y * TILE_SIZE,
                TILE_SIZE,
                TILE_SIZE
            )

            pygame.draw.rect(screen, color, rect)
            pygame.draw.rect(screen, (50, 50, 50), rect, 1)
