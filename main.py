"""Escape the Haunted Mansion.

Collect three artifacts to unlock the green exit. After every move of yours,
each ghost moves one tile. Standing on a ghost ends the run.

Menu
    1, 2, 3     toggle the Chaser, Ambusher, and Sentinel
    Up / Down   ghost speed: every turn, or every second turn
    Left / Right  random artifacts, or the fixed seed used in evaluate.py
    Enter       start
    Esc         quit

During a run
    WASD or arrows   move one tile
    R                restart
    M or Esc         menu
    H                show planned paths, targets, and nodes expanded
    N                mute sounds
"""

import math
import struct

import pygame

from pathlib import Path
from game import FIXED_SEED, Game
from map import HUD_HEIGHT, MAP_HEIGHT, TILE_SIZE, WINDOW_SIZE, draw_artifacts, draw_map

GHOST_BLURB = (
    ("chaser", "1 -", "Chaser", "Walks the Shortest Path to Your Tile"),
    ("ambusher", "2 -", "Ambusher", "Aims Four Tiles Ahead of Your Facing"),
    ("sentinel", "3 -", "Sentinel", "Camps a Chokepoint on Your Route"),
)


class Audio:
    def __init__(self):
        self.muted = False
        self.enabled = False
        self.sounds = {}
        try:
            pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
            self.sounds = {
                "collected": self._tone((660, 80), (880, 120)),
                "unlocked": self._tone((523, 90), (659, 90), (784, 160)),
                "win": self._tone((523, 100), (659, 100), (784, 100), (1046, 220)),
                "lose": self._tone((392, 140), (330, 160), (220, 280)),
            }
            self.enabled = True
        except pygame.error:
            self.enabled = False

    def _tone(self, *notes):
        sample_rate = 22050
        frames = bytearray()
        for frequency, duration_ms in notes:
            count = int(sample_rate * duration_ms / 1000)
            for i in range(count):
                envelope = 1.0
                attack = min(200, count // 4 or 1)
                release = min(500, count // 3 or 1)
                if i < attack:
                    envelope = i / attack
                elif i > count - release:
                    envelope = max(0.0, (count - i) / release)
                sample = math.sin(2 * math.pi * frequency * i / sample_rate)
                frames += struct.pack("<h", int(sample * envelope * 9000))
        return pygame.mixer.Sound(buffer=frames)

    def play(self, name):
        if self.enabled and not self.muted and name in self.sounds:
            self.sounds[name].play()


class App:
    def __init__(self):
        pygame.mixer.pre_init(22050, -16, 1, 512)
        pygame.init()
        pygame.key.set_repeat(0)
        # Keep the original game resolution for all drawing and game logic.
        # Only the displayed window is enlarged/resized.
        self.screen = pygame.Surface(WINDOW_SIZE)

        # Open a larger window when the desktop has room for it.
        desktop = pygame.display.Info()
        scale = min(
            1.4,
            (desktop.current_w - 80) / WINDOW_SIZE[0],
            (desktop.current_h - 120) / WINDOW_SIZE[1],
        )
        scale = max(0.5, scale)
        initial_size = (
            round(WINDOW_SIZE[0] * scale),
            round(WINDOW_SIZE[1] * scale),
        )
        self.window = pygame.display.set_mode(initial_size, pygame.RESIZABLE)
        pygame.display.set_caption("Escape the Haunted Mansion")
        assets = Path(__file__).resolve().parent / "assets"

        self.ghost_sprites = {}

        for name in ("chaser", "ambusher", "sentinel"):
            image = pygame.image.load(
            str(assets / f"{name}.png")
            ).convert_alpha()

            self.ghost_sprites[name] = pygame.transform.scale(
                image, (40, 40)
            )

        self.player_sprite = pygame.image.load(
            str(assets / "player.png")
        ).convert_alpha()

        self.player_sprite = pygame.transform.scale(
            self.player_sprite, (40, 40)
        )

        self.artifact_sprite = pygame.image.load(
            str(assets / "artifact.png")
        ).convert_alpha()

        self.artifact_sprite = pygame.transform.scale(
            self.artifact_sprite, (32, 32)
        )

        self.clock = pygame.time.Clock()
        self.title_font = pygame.font.SysFont("georgia", 34, bold=True)
        self.font = pygame.font.SysFont("georgia", 20)
        self.small = pygame.font.SysFont("consolas", 16)
        self.audio = Audio()
        self.mode = "menu"
        self.game = None
        self.debug = False
        self.message = ""
        self.message_until = 0
        self.chaser = True
        self.ambusher = True
        self.sentinel = True
        self.interval = 1
        self.seed = None

    def run(self):
        running = True
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    running = self.on_key(event.key)
            self.draw()
            self.present()
            pygame.display.flip()
            self.clock.tick(60)
        pygame.quit()

    def present(self):
        """Resize the finished picture without changing the game coordinates."""
        width, height = self.window.get_size()
        scale = min(width / WINDOW_SIZE[0], height / WINDOW_SIZE[1])
        scaled_size = (
            max(1, round(WINDOW_SIZE[0] * scale)),
            max(1, round(WINDOW_SIZE[1] * scale)),
        )

        # Preserve proportions; unused space becomes a dark border.
        picture = pygame.transform.scale(self.screen, scaled_size)
        x = (width - scaled_size[0]) // 2
        y = (height - scaled_size[1]) // 2
        self.window.fill((8, 6, 16))
        self.window.blit(picture, (x, y))

    def on_key(self, key):
        if self.mode == "menu":
            return self.on_menu_key(key)
        if key in (pygame.K_m, pygame.K_ESCAPE):
            self.mode = "menu"
            return True
        if key == pygame.K_r or (self.game.result and key == pygame.K_RETURN):
            self.start_game()
            return True
        if key == pygame.K_h:
            self.debug = not self.debug
            return True
        if key == pygame.K_n:
            self.audio.muted = not self.audio.muted
            return True
        if self.game.result:
            return True
        direction = {
            pygame.K_w: (0, -1),
            pygame.K_UP: (0, -1),
            pygame.K_s: (0, 1),
            pygame.K_DOWN: (0, 1),
            pygame.K_a: (-1, 0),
            pygame.K_LEFT: (-1, 0),
            pygame.K_d: (1, 0),
            pygame.K_RIGHT: (1, 0),
        }.get(key)
        if direction is None:
            return True
        outcome = self.game.move_player(*direction)
        if outcome == "collected":
            self.audio.play("collected")
            if self.game.player.collected == 2:
                self.flash("The last artifact has appeared!")
        elif outcome == "unlocked":
            self.audio.play("unlocked")
            self.flash("The exit is unlocked!")
        elif outcome == "win":
            self.audio.play("win")
            self.mode = "done"
        elif outcome == "lose":
            self.audio.play("lose")
            self.mode = "done"
        return True

    def on_menu_key(self, key):
        if key == pygame.K_ESCAPE:
            return False
        if key == pygame.K_1:
            self.chaser = not self.chaser
        elif key == pygame.K_2:
            self.ambusher = not self.ambusher
        elif key == pygame.K_3:
            self.sentinel = not self.sentinel
        elif key in (pygame.K_UP, pygame.K_DOWN):
            self.interval = 1 if self.interval == 2 else 2
        elif key in (pygame.K_LEFT, pygame.K_RIGHT):
            self.seed = None if self.seed is not None else FIXED_SEED
        elif key == pygame.K_RETURN:
            self.start_game()
        elif key == pygame.K_n:
            self.audio.muted = not self.audio.muted
        return True

    def start_game(self):
        active = []
        if self.chaser:
            active.append("chaser")
        if self.ambusher:
            active.append("ambusher")
        if self.sentinel:
            active.append("sentinel")
        self.game = Game(active, interval=self.interval, seed=self.seed)
        self.mode = "play"
        self.message = ""

    def flash(self, text):
        self.message = text
        self.message_until = pygame.time.get_ticks() + 2200

    def draw(self):
        self.screen.fill((16, 14, 24))
        if self.mode == "menu" or self.game is None:
            draw_map(self.screen)
            self.draw_menu_floor()
            self.draw_menu()
            return
        game = self.game
        draw_map(
            self.screen,
            exit_unlocked=game.player.exit_unlocked(),
        )
        if self.debug:
            self.draw_plans(game)
        for ghost in game.ghosts:
            self.draw_ghost(ghost, game)
        self.draw_player(game)
        draw_artifacts(
            self.screen,
            game.artifacts,
            game.revealed,
            self.artifact_sprite
        )
        self.draw_lighting(game)
        self.draw_hud(game)
        if game.result:
            self.draw_banner(game)

    def draw_lighting(self, game):
        player = game.player

        cx = player.x * TILE_SIZE + TILE_SIZE // 2
        cy = player.y * TILE_SIZE + TILE_SIZE // 2

        radius = 120
        darkness = 150

        # Dark overlay covering only the mansion
        overlay = pygame.Surface(
            (WINDOW_SIZE[0], MAP_HEIGHT),
            pygame.SRCALPHA
        )

        overlay.fill((0, 0, 0, darkness))

        # Create a soft spotlight around the player
        for r in range(radius, 0, -2):
            alpha = int(darkness * (r / radius) ** 2)

            pygame.draw.circle(
                overlay,
                (0, 0, 0, alpha),
                (cx, cy),
                r
            )

        self.screen.blit(overlay, (0, 0))

    def draw_player(self, game):
        player = game.player

        center = (
            player.x * TILE_SIZE + TILE_SIZE // 2,
            player.y * TILE_SIZE + TILE_SIZE // 2,
        )

        rect = self.player_sprite.get_rect(center=center)
        self.screen.blit(self.player_sprite, rect)

    def draw_ghost(self, ghost, game):
        sharing = [
            other for other in game.ghosts
            if other.pos == ghost.pos
        ]

        slot = sharing.index(ghost)
        shift = (slot - (len(sharing) - 1) / 2) * 12

        center = (
            ghost.x * TILE_SIZE + TILE_SIZE // 2 + int(shift),
            ghost.y * TILE_SIZE + TILE_SIZE // 2,
        )

        sprite = self.ghost_sprites[ghost.name]
        rect = sprite.get_rect(center=center)
        self.screen.blit(sprite, rect)

    def draw_plans(self, game):
        for ghost in game.ghosts:
            for x, y in ghost.path:
                center = (x * TILE_SIZE + TILE_SIZE // 2, y * TILE_SIZE + TILE_SIZE // 2)
                pygame.draw.circle(self.screen, ghost.color, center, 4)
            if ghost.target and ghost.target != ghost.pos:
                rect = pygame.Rect(
                    ghost.target[0] * TILE_SIZE + 6,
                    ghost.target[1] * TILE_SIZE + 6,
                    TILE_SIZE - 12,
                    TILE_SIZE - 12,
                )
                pygame.draw.rect(self.screen, ghost.color, rect, 2)

    def draw_hud(self, game):
        panel = pygame.Rect(0, MAP_HEIGHT, WINDOW_SIZE[0], HUD_HEIGHT)
        pygame.draw.rect(self.screen, (22, 18, 34), panel)
        pygame.draw.line(
            self.screen,
            (150, 120, 72),
            (0, MAP_HEIGHT),
            (WINDOW_SIZE[0], MAP_HEIGHT),
            2,
        )
        found = game.player.collected
        exit_text = "Exit Open" if game.player.exit_unlocked() else "Exit Locked"
        exit_color = (128, 214, 150) if game.player.exit_unlocked() else (224, 112, 122)
        speed = "Every Turn" if game.interval == 1 else "Every 2 Turns"
        self.blit(self.font, f"Artifacts Collected:  {found}/3", (16, MAP_HEIGHT + 10), (236, 214, 140))
        self.blit(self.font, exit_text, (290, MAP_HEIGHT + 10), exit_color)
        self.blit(self.small, f"Turn {game.turns}", (440, MAP_HEIGHT + 14), (180, 170, 160))
        self.blit(self.small, f"Ghosts Move: {speed}", (540, MAP_HEIGHT + 14), (180, 170, 160))

        x = 16
        y = MAP_HEIGHT + 44
        if not game.ghosts:
            self.blit(self.small, "No Ghosts", (x, y), (180, 170, 160))
        for ghost in game.ghosts:
            pygame.draw.circle(self.screen, ghost.color, (x + 6, y + 8), 6)
            label = ghost.name.capitalize()
            self.blit(self.small, label, (x + 16, y), (230, 222, 214))
            x += 16 + self.small.size(label)[0] + 18

        sound_status = "OFF" if self.audio.muted else "ON"

        hint = (
          f"WASD or Arrows    R - Restart    M - Menu    "
          f"H - Show Paths    N - Sound Toggle: {sound_status}"
          )
        self.blit(self.small, hint, (16, MAP_HEIGHT + 72), (168, 158, 148))
        if self.message and pygame.time.get_ticks() < self.message_until:
            self.blit(self.font, self.message, (16, MAP_HEIGHT + 94), (236, 214, 140))
        elif self.debug:
            if game.turns == 0:
                text = "Planned paths appear after you move"
            else:
                parts = []
                for ghost in game.ghosts:
                    if ghost.route_nodes:
                        parts.append(
                            f"{ghost.name} {ghost.last_nodes} path, {ghost.route_nodes} route"
                        )
                    else:
                        parts.append(f"{ghost.name} {ghost.last_nodes}")
                text = "Last replan: " + (", ".join(parts) if parts else "No Ghosts")
            self.blit(self.small, text, (16, MAP_HEIGHT + 96), (168, 158, 148))

    def draw_banner(self, game):
        shade = pygame.Surface((WINDOW_SIZE[0], MAP_HEIGHT), pygame.SRCALPHA)
        shade.fill((8, 6, 16, 170))
        self.screen.blit(shade, (0, 0))
        if game.result == "win":
            title = "You Escaped!"
            detail = f"{game.player.collected}/3 artifacts in {game.turns} turns"
            color = (186, 228, 176)
        else:
            title = "The Mansion Kept You"
            detail = f"Caught on Turn {game.turns}"
            color = (224, 112, 122)
        self.centered(self.title_font, title, MAP_HEIGHT // 2 - 36, color)
        self.centered(self.font, detail, MAP_HEIGHT // 2 + 8, (236, 228, 216))
        self.centered(self.small, "R - Restart    M - Menu", MAP_HEIGHT // 2 + 44, (180, 170, 160))

    def draw_menu_floor(self):
        """Keep the title screen on the same grid instead of a blank bar."""
        y = MAP_HEIGHT
        while y < WINDOW_SIZE[1]:
            x = 0
            while x < WINDOW_SIZE[0]:
                rect = pygame.Rect(x, y, TILE_SIZE, TILE_SIZE)
                pygame.draw.rect(self.screen, (86, 74, 66), rect)
                pygame.draw.rect(self.screen, (32, 28, 40), rect, 1)
                x += TILE_SIZE
            y += TILE_SIZE

    def draw_menu(self):
        width, height = WINDOW_SIZE

        gold = (212, 180, 119)
        cream = (236, 228, 216)
        muted = (165, 150, 170)
        green = (128, 214, 150)
        red = (200, 100, 110)

        # Dark background overlay
        shade = pygame.Surface(WINDOW_SIZE, pygame.SRCALPHA)
        shade.fill((10, 8, 18, 225))
        self.screen.blit(shade, (0, 0))

        # Outer decorative border
        pygame.draw.rect(
            self.screen, gold,
            (20, 20, width - 40, height - 40),
            2, border_radius=8
        )

        # Game title
        self.centered(
            self.title_font,
            "Escape the Haunted Mansion",
            45, gold
        )

        self.centered(
            self.small,
            "One step for you. One step closer for them.",
            100, muted
        )

        self.centered(
            self.font,
            "Find three artifacts and escape alive.",
            130, cream
        )

        pygame.draw.line(
            self.screen, gold,
            (70, 170), (width - 70, 170), 1
        )

        # Ghost selection
        flags = {
            "chaser": self.chaser,
            "ambusher": self.ambusher,
            "sentinel": self.sentinel
        }

        selected = sum(flags.values())

        self.centered(
            self.font,
            f"Select Your Ghosts ({selected}/3)",
            190, gold
        )

        descriptions = {
            "chaser": "Follows your path",
            "ambusher": "Predicts your moves",
            "sentinel": "Guards chokepoints"
        }

        card_width = 220
        card_height = 185
        gap = 18

        start_x = (
            width - (card_width * 3 + gap * 2)
        ) // 2

        for i, name in enumerate(flags):
            x = start_x + i * (card_width + gap)
            y = 230

            active = flags[name]

            card = pygame.Rect(
                x, y, card_width, card_height
            )

            # Card background
            pygame.draw.rect(
                self.screen,
                (40, 29, 50) if active else (24, 21, 30),
                card,
                border_radius=10
            )

            # Selection border
            pygame.draw.rect(
                self.screen,
                gold if active else (70, 60, 80),
                card, 2,
                border_radius=10
            )

            # Keyboard number
            self.blit(
                self.small,
                f"[{i + 1}]",
                (x + 12, y + 10),
                muted
            )

            # Existing ghost sprite
            sprite = pygame.transform.scale(
                self.ghost_sprites[name], (76, 76)
            )

            if not active:
                sprite.set_alpha(80)

            sprite_rect = sprite.get_rect(
                center=(x + card_width // 2, y + 55)
            )

            self.screen.blit(sprite, sprite_rect)

            # Ghost name
            label = self.font.render(
                name.capitalize(), True, cream
            )

            self.screen.blit(
                label,
                label.get_rect(
                    center=(x + card_width // 2, y + 105)
                )
            )

            # Ghost description
            description = self.small.render(
                descriptions[name], True, muted
            )

            self.screen.blit(
                description,
                description.get_rect(
                    center=(x + card_width // 2, y + 132)
                )
            )

            # Selection status
            status = self.small.render(
                "ACTIVE" if active else "DISABLED",
                True,
                green if active else red
            )

            self.screen.blit(
                status,
                status.get_rect(
                    center=(x + card_width // 2, y + 160)
                )
            )

        self.centered(
            self.small,
            "Press 1, 2, or 3 to toggle ghosts",
            430, muted
        )

        # Settings panel
        settings = pygame.Rect(
            80, 465, width - 160, 90
        )

        pygame.draw.rect(
            self.screen, (28, 23, 38),
            settings, border_radius=8
        )

        pygame.draw.rect(
            self.screen, (90, 75, 100),
            settings, 1, border_radius=8
        )

        speed = (
            "Every Turn"
            if self.interval == 1
            else "Every 2 Turns"
        )

        artifacts = (
            "Random Each Run"
            if self.seed is None
            else f"Fixed Seed {self.seed}"
        )

        self.blit(
            self.font, "Ghost Speed",
            (100, 480), cream
        )

        self.blit(
            self.small, "[UP / DOWN]",
            (290, 484), muted
        )

        self.blit(
            self.font, speed,
            (490, 480), gold
        )

        self.blit(
            self.font, "Artifacts",
            (100, 515), cream
        )

        self.blit(
            self.small, "[LEFT / RIGHT]",
            (290, 519), muted
        )

        self.blit(
            self.font, artifacts,
            (490, 515), gold
        )

        # Start button
        button = pygame.Rect(
            width // 2 - 180, 580, 360, 65
        )

        pygame.draw.rect(
            self.screen, (100, 35, 52),
            button, border_radius=10
        )

        # Animated glowing border
        pulse = (
            math.sin(pygame.time.get_ticks() / 350) + 1
        ) / 2

        glow = (
            int(170 + 70 * pulse),
            int(130 + 60 * pulse),
            int(75 + 40 * pulse)
        )

        pygame.draw.rect(
            self.screen, glow,
            button, 3, border_radius=10
        )

        self.centered(
            self.font,
            "ENTER THE MANSION",
            590, cream
        )

        self.centered(
            self.small,
            "Press ENTER to Start",
            619, gold
        )

        self.centered(
            self.small,
            "ESC - Quit Game",
            670, muted
        )


    def blit(self, font, text, pos, color):
        surface = font.render(text, True, color)
        self.screen.blit(surface, pos)

    def centered(self, font, text, y, color):
        surface = font.render(text, True, color)
        x = (WINDOW_SIZE[0] - surface.get_width()) // 2
        self.screen.blit(surface, (x, y))

def main():
    App().run()


if __name__ == "__main__":
    main()
