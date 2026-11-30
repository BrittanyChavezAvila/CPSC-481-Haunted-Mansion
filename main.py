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

from game import FIXED_SEED, Game
from map import HUD_HEIGHT, MAP_HEIGHT, TILE_SIZE, WINDOW_SIZE, draw_artifacts, draw_map

GHOST_BLURB = (
    ("chaser", "1", "Chaser", "walks the shortest path to your tile"),
    ("ambusher", "2", "Ambusher", "aims four tiles ahead of your facing"),
    ("sentinel", "3", "Sentinel", "camps a chokepoint on your route"),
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
        self.screen = pygame.display.set_mode(WINDOW_SIZE)
        pygame.display.set_caption("Escape the Haunted Mansion")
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
            pygame.display.flip()
            self.clock.tick(60)
        pygame.quit()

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
                self.flash("The last artifact has appeared")
        elif outcome == "unlocked":
            self.audio.play("unlocked")
            self.flash("The exit is unlocked")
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
        draw_artifacts(self.screen, game.artifacts, game.revealed)
        self.draw_hud(game)
        if game.result:
            self.draw_banner(game)

    def draw_player(self, game):
        player = game.player
        center = (
            player.x * TILE_SIZE + TILE_SIZE // 2,
            player.y * TILE_SIZE + TILE_SIZE // 2,
        )
        pygame.draw.circle(self.screen, (28, 44, 92), center, TILE_SIZE // 3 + 2)
        pygame.draw.circle(self.screen, (64, 132, 255), center, TILE_SIZE // 3)
        if player.dx or player.dy:
            tip = (
                center[0] + player.dx * (TILE_SIZE // 3),
                center[1] + player.dy * (TILE_SIZE // 3),
            )
            pygame.draw.circle(self.screen, (220, 236, 255), tip, 4)

    def draw_ghost(self, ghost, game):
        sharing = [other for other in game.ghosts if other.pos == ghost.pos]
        slot = sharing.index(ghost)
        shift = (slot - (len(sharing) - 1) / 2) * 12
        center = (
            ghost.x * TILE_SIZE + TILE_SIZE // 2 + int(shift),
            ghost.y * TILE_SIZE + TILE_SIZE // 2,
        )
        radius = TILE_SIZE // 3 + 1
        pygame.draw.circle(self.screen, ghost.color, center, radius)
        eye_y = center[1] - 3
        for side in (-5, 5):
            pygame.draw.circle(self.screen, (245, 240, 250), (center[0] + side, eye_y), 3)
            pygame.draw.circle(self.screen, (24, 18, 32), (center[0] + side, eye_y), 1)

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
        exit_text = "Exit open" if game.player.exit_unlocked() else "Exit locked"
        exit_color = (128, 214, 150) if game.player.exit_unlocked() else (224, 112, 122)
        speed = "every turn" if game.interval == 1 else "every 2 turns"
        self.blit(self.font, f"Artifacts  {found}/3", (16, MAP_HEIGHT + 10), (236, 214, 140))
        self.blit(self.font, exit_text, (190, MAP_HEIGHT + 10), exit_color)
        self.blit(self.small, f"Turn {game.turns}", (340, MAP_HEIGHT + 14), (180, 170, 160))
        self.blit(self.small, f"Ghosts move {speed}", (440, MAP_HEIGHT + 14), (180, 170, 160))

        x = 16
        y = MAP_HEIGHT + 44
        if not game.ghosts:
            self.blit(self.small, "No ghosts", (x, y), (180, 170, 160))
        for ghost in game.ghosts:
            pygame.draw.circle(self.screen, ghost.color, (x + 6, y + 8), 6)
            label = ghost.name.capitalize()
            self.blit(self.small, label, (x + 16, y), (230, 222, 214))
            x += 16 + self.small.size(label)[0] + 18

        hint = "WASD or arrows    R restart    M menu    H paths    N sound"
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
                text = "Last replan: " + (", ".join(parts) if parts else "no ghosts")
            self.blit(self.small, text, (16, MAP_HEIGHT + 96), (168, 158, 148))

    def draw_banner(self, game):
        shade = pygame.Surface((WINDOW_SIZE[0], MAP_HEIGHT), pygame.SRCALPHA)
        shade.fill((8, 6, 16, 170))
        self.screen.blit(shade, (0, 0))
        if game.result == "win":
            title = "You escaped"
            detail = f"{game.player.collected}/3 artifacts, {game.turns} turns"
            color = (186, 228, 176)
        else:
            title = "The mansion kept you"
            detail = f"Caught on turn {game.turns}"
            color = (224, 112, 122)
        self.centered(self.title_font, title, MAP_HEIGHT // 2 - 36, color)
        self.centered(self.font, detail, MAP_HEIGHT // 2 + 8, (236, 228, 216))
        self.centered(self.small, "R restart    M menu", MAP_HEIGHT // 2 + 44, (180, 170, 160))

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
        shade = pygame.Surface(WINDOW_SIZE, pygame.SRCALPHA)
        shade.fill((10, 8, 18, 188))
        self.screen.blit(shade, (0, 0))
        self.centered(self.title_font, "Escape the Haunted Mansion", 48, (236, 220, 180))
        self.centered(
            self.font,
            "Find three hidden artifacts, then leave through the exit.",
            96,
            (220, 210, 198),
        )
        self.centered(
            self.small,
            "You move one tile. Then every ghost moves one tile.",
            126,
            (180, 170, 160),
        )

        y = 176
        self.blit(self.font, "Ghosts", (150, y), (236, 220, 180))
        y += 36
        flags = {
            "chaser": self.chaser,
            "ambusher": self.ambusher,
            "sentinel": self.sentinel,
        }
        for name, number, label, blurb in GHOST_BLURB:
            state = "on" if flags[name] else "off"
            state_color = (128, 214, 150) if flags[name] else (150, 130, 140)
            self.blit(self.font, f"{number}  {label}", (150, y), (236, 228, 216))
            self.blit(self.font, state, (330, y), state_color)
            self.blit(self.small, blurb, (420, y + 4), (180, 170, 160))
            y += 34

        y += 16
        speed = "every turn" if self.interval == 1 else "every 2 turns"
        artifacts = "random each run" if self.seed is None else f"fixed seed {self.seed}"
        self.blit(self.font, "Up / Down    ghost speed", (150, y), (236, 228, 216))
        self.blit(self.font, speed, (470, y), (236, 214, 140))
        y += 34
        self.blit(self.font, "Left / Right artifacts", (150, y), (236, 228, 216))
        self.blit(self.font, artifacts, (470, y), (236, 214, 140))
        y += 56
        self.centered(self.font, "Enter to start", y, (236, 220, 180))
        self.centered(self.small, "Esc quits    N sound", y + 36, (180, 170, 160))

    def blit(self, font, text, pos, color):
        self.screen.blit(font.render(text, True, color), pos)

    def centered(self, font, text, y, color):
        surface = font.render(text, True, color)
        x = (WINDOW_SIZE[0] - surface.get_width()) // 2
        self.screen.blit(surface, (x, y))


def main():
    App().run()


if __name__ == "__main__":
    main()
