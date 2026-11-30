"""Turn rules. The player moves one tile, then every active ghost moves one tile."""

import random

from ghost import make_ghost
from map import find_one, is_walkable, walkable_tiles
from pathfinding import manhattan, neighbors
from player import Player

FIXED_SEED = 481
MARKER = {"chaser": "C", "ambusher": "A", "sentinel": "S"}


class Game:
    def __init__(self, active_ghosts, interval=1, seed=None):
        self.active_ghosts = list(active_ghosts)
        self.interval = interval
        self.seed = seed
        self.reset()

    def reset(self):
        start = find_one("P")
        self.player = Player(*start)
        self.exit_pos = find_one("E")
        self.ghosts = [
            make_ghost(name, find_one(MARKER[name]))
            for name in self.active_ghosts
        ]
        self.turns = 0
        self.result = None
        self.revealed = set()
        rng = random.Random() if self.seed is None else random.Random(self.seed)
        self._rng = rng
        self.artifacts = self._place_artifacts()
        self._reveal_nearby()

    def walkable(self, pos):
        return is_walkable(pos[0], pos[1])

    def degree(self, pos):
        return sum(1 for tile in neighbors(pos) if self.walkable(tile))

    def nearest_walkable(self, x, y):
        if is_walkable(x, y):
            return (x, y)
        best = None
        best_distance = 10**9
        for tile in walkable_tiles():
            distance = abs(tile[0] - x) + abs(tile[1] - y)
            if distance < best_distance:
                best = tile
                best_distance = distance
        return best if best is not None else self.player.pos

    def _ghost_at(self, pos):
        for ghost in self.ghosts:
            if ghost.pos == pos:
                return ghost
        return None

    def _free_step_toward(self, ghost, goal):
        options = []
        for tile in neighbors(ghost.pos):
            if not self.walkable(tile) or self._ghost_at(tile) is not None:
                continue
            options.append(tile)
        if not options:
            return None
        return min(options, key=lambda tile: manhattan(tile, goal))

    def _move_ghosts(self):
        """Move every ghost one tile without letting them finish on the same square.

        A ghost may enter a tile someone else is leaving. A ghost waiting in a
        doorway steps aside when another ghost needs that door.
        """
        steps = {ghost: ghost.choose_step(self) for ghost in self.ghosts}
        pending = set(self.ghosts)
        for _ in range(len(self.ghosts) * 2 + 1):
            if not pending:
                break
            progressed = False
            for ghost in list(pending):
                if ghost not in pending:
                    continue
                step = steps[ghost]
                if step == ghost.pos:
                    ghost.commit(step)
                    pending.discard(ghost)
                    progressed = True
                    if ghost.pos == self.player.pos:
                        return True
                    continue
                blocker = self._ghost_at(step)
                if blocker is None:
                    ghost.commit(step)
                    pending.discard(ghost)
                    progressed = True
                    if ghost.pos == self.player.pos:
                        return True
                    continue
                if blocker in pending and steps.get(blocker) == ghost.pos:
                    origin = ghost.pos
                    ghost.commit(blocker.pos)
                    blocker.commit(origin)
                    pending.discard(ghost)
                    pending.discard(blocker)
                    progressed = True
                    if self.player.pos in (ghost.pos, blocker.pos):
                        return True
                    continue
                if (
                    blocker in pending
                    and steps.get(blocker) == blocker.pos
                    and self.degree(blocker.pos) <= 2
                ):
                    aside = self._free_step_toward(blocker, self.player.pos)
                    if aside is not None:
                        blocker.avoid_tile = blocker.pos
                        blocker.avoid_for = 6
                        blocker.commit(aside)
                        ghost.commit(step)
                        pending.discard(blocker)
                        pending.discard(ghost)
                        progressed = True
                        if self.player.pos in (ghost.pos, blocker.pos):
                            return True
            if not progressed:
                break
        for ghost in pending:
            ghost.commit(ghost.pos)
        return any(ghost.pos == self.player.pos for ghost in self.ghosts)

    def move_player(self, dx, dy):
        """Apply one player turn. Ghosts act only after a real move."""
        if self.result is not None:
            return self.result

        nx = self.player.x + dx
        ny = self.player.y + dy
        if not is_walkable(nx, ny):
            return "blocked"
        if (nx, ny) == self.exit_pos and not self.player.exit_unlocked():
            return "blocked"

        self.player.face(dx, dy)
        self.player.x = nx
        self.player.y = ny
        outcome = "moved"

        if (nx, ny) in self.artifacts:
            self.artifacts.remove((nx, ny))
            self.player.collected += 1
            outcome = "unlocked" if self.player.exit_unlocked() else "collected"

        self._reveal_nearby()
        if any(ghost.pos == self.player.pos for ghost in self.ghosts):
            self.result = "lose"
            return "lose"
        if self.player.pos == self.exit_pos and self.player.exit_unlocked():
            self.result = "win"
            return "win"

        self.turns += 1
        if self.turns % self.interval == 0 and self._move_ghosts():
            self.result = "lose"
            return "lose"
        return outcome

    def _reveal_nearby(self):
        """Artifacts stay hidden until the player is within 5 tiles.

        The last one is shown as soon as the second is collected, so it
        cannot stay invisible for the rest of the run.
        """
        if self.player.collected >= 2:
            self.revealed.update(self.artifacts)
            return
        for artifact in self.artifacts:
            if manhattan(artifact, self.player.pos) <= 5:
                self.revealed.add(artifact)

    def _place_artifacts(self):
        reserved = {self.player.pos, self.exit_pos}
        reserved.update(ghost.pos for ghost in self.ghosts)
        floors = [tile for tile in walkable_tiles() if tile not in reserved]

        def pick(min_from_player, min_gap):
            pool = [
                tile for tile in floors
                if manhattan(tile, self.player.pos) >= min_from_player
            ]
            self._rng.shuffle(pool)
            chosen = []
            for tile in pool:
                if all(manhattan(tile, other) >= min_gap for other in chosen):
                    chosen.append(tile)
                if len(chosen) == Player.REQUIRED_ARTIFACTS:
                    return chosen
            return chosen

        for min_from_player, min_gap in ((8, 7), (6, 5), (4, 3), (1, 1)):
            chosen = pick(min_from_player, min_gap)
            if len(chosen) == Player.REQUIRED_ARTIFACTS:
                return set(chosen)
        raise RuntimeError("the map does not have room for three artifacts")
