
import pygame
from map import MAP, TILE_SIZE, draw_map

pygame.init()

WIDTH = len(MAP[0]) * TILE_SIZE
HEIGHT = len(MAP) * TILE_SIZE

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Escape the Haunted Mansion")

clock = pygame.time.Clock()

# Find the player's starting position
player_x = 0
player_y = 0

for y, row in enumerate(MAP):
    for x, tile in enumerate(row):
        if tile == "P":
            player_x = x
            player_y = y

running = True

while running:
    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:

            new_x = player_x
            new_y = player_y

            if event.key in (pygame.K_w, pygame.K_UP):
                new_y -= 1

            elif event.key in (pygame.K_s, pygame.K_DOWN):
                new_y += 1

            elif event.key in (pygame.K_a, pygame.K_LEFT):
                new_x -= 1

            elif event.key in (pygame.K_d, pygame.K_RIGHT):
                new_x += 1

            # Check if the new position is valid
            if (0 <= new_y < len(MAP) and
                0 <= new_x < len(MAP[new_y])):

                if MAP[new_y][new_x] not in ("#", "F"):
                    player_x = new_x
                    player_y = new_y

    # Draw mansion
    screen.fill((0, 0, 0))
    draw_map(screen)

    # Draw player as a blue circle
    pygame.draw.circle(
        screen,
        (50, 100, 255),
        (
            player_x * TILE_SIZE + TILE_SIZE // 2,
            player_y * TILE_SIZE + TILE_SIZE // 2
        ),
        TILE_SIZE // 3
    )

    pygame.display.flip()
    clock.tick(60)

pygame.quit()
