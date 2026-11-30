"""Ghosts that share A* movement and differ only in the tile they chase.

Paths are followed for REPLAN_INTERVAL of the ghost's own moves, and are
rebuilt sooner when the chosen target tile changes.
"""

from pathfinding import astar, distance_map, manhattan, neighbors

# How many of a ghost's own moves to follow a path before rebuilding it.
REPLAN_INTERVAL = 3
# How many tiles ahead of the player's facing the Ambusher aims.
AMBUSH_LEAD = 4

GHOST_COLORS = {
    "chaser": (214, 64, 72),
    "ambusher": (232, 146, 48),
    "sentinel": (176, 112, 224),
}


class Ghost:
    def __init__(self, x, y, name):
        self.x = x
        self.y = y
        self.name = name
        self.color = GHOST_COLORS[name]
        self.path = []
        self.target = None
        self.turns_on_plan = 0
        self.last_nodes = 0
        self.route_nodes = 0
        self.replans = 0
        self.avoid_tile = None
        self.avoid_for = 0
        self.idle_turns = 0

    @property
    def pos(self):
        return (self.x, self.y)

    def select_target(self, game):
        raise NotImplementedError

    def choose_step(self, game):
        """Pick the tile this ghost wants next. The game resolves conflicts."""
        target = self.select_target(game)
        if target is None:
            target = self.pos
        # An artifact is something to walk across. Stopping on it leaves the
        # ghost parked on the star for as long as that tile stays the goal.
        target = self._off_artifact(game, target)
        if self.idle_turns >= 2 and manhattan(self.pos, game.player.pos) > 1:
            if self.avoid_for <= 0:
                self.avoid_tile = self.pos
                self.avoid_for = 6
            target = game.player.pos
        elif self.avoid_for > 0 and target == self.avoid_tile:
            target = game.player.pos
            self.avoid_for -= 1
        blocked = self.path and not game.walkable(self.path[0])
        camping = self.target == self.pos and target == self.pos
        need_plan = (
            target != self.target
            or self.turns_on_plan >= REPLAN_INTERVAL
            or blocked
            or (not self.path and not camping)
        )
        if need_plan:
            self._plan(game, target)
        self.turns_on_plan += 1
        if not self.path:
            return self.pos
        return self.path[0]

    def commit(self, step):
        moved = step != self.pos
        if self.path and self.path[0] == step:
            self.path.pop(0)
        elif moved:
            self.path = []
        self.x, self.y = step
        self.idle_turns = 0 if moved else self.idle_turns + 1

    def _off_artifact(self, game, target):
        if target not in game.artifacts:
            return target
        # Already beside the star: wait there instead of walking back onto it.
        if self.pos not in game.artifacts and any(tile == self.pos for tile in neighbors(target)):
            return self.pos
        options = [
            tile for tile in neighbors(target)
            if game.walkable(tile) and tile not in game.artifacts
        ]
        if not options:
            return game.player.pos
        return min(options, key=lambda tile: manhattan(tile, self.pos))

    def _plan(self, game, target):
        path, expanded = astar(self.pos, target, game.walkable)
        self.last_nodes = expanded
        self.replans += 1
        self.path = path[1:] if path else []
        self.target = target
        self.turns_on_plan = 0


class Chaser(Ghost):
    """Baseline pursuer. The target is the player's current tile."""

    def __init__(self, x, y):
        super().__init__(x, y, "chaser")

    def select_target(self, game):
        return game.player.pos


class Ambusher(Ghost):
    """Aims AMBUSH_LEAD tiles ahead of the player's facing, then snaps
    to the nearest walkable tile if that coordinate is inside a wall
    or off the map. With no heading yet, it falls back to the player.
    """

    def __init__(self, x, y):
        super().__init__(x, y, "ambusher")

    def select_target(self, game):
        player = game.player
        if player.dx == 0 and player.dy == 0:
            return player.pos
        projected = (
            player.x + player.dx * AMBUSH_LEAD,
            player.y + player.dy * AMBUSH_LEAD,
        )
        return game.nearest_walkable(*projected)


class Sentinel(Ghost):
    """Estimates the player's route to the nearest uncollected artifact,
    or to the exit once those are gone. It then scores chokepoints on
    that route and paths to the best one.

    A chokepoint is a route tile with two or fewer walkable neighbors
    (a doorway or a corridor). Tiles the ghost can reach no later than
    the player score higher, and a farther cutoff beats tailing them.
    """

    def __init__(self, x, y):
        super().__init__(x, y, "sentinel")

    def select_target(self, game):
        route, route_nodes = self._player_route(game)
        distances, flood_nodes = distance_map(self.pos, game.walkable)
        # Route search plus the flood fill. The step itself is counted in last_nodes.
        self.route_nodes = route_nodes + flood_nodes

        indexed = list(enumerate(route[1:], start=1))
        chokepoints = [
            (index, tile)
            for index, tile in indexed
            if game.degree(tile) <= 2 and tile not in game.artifacts
        ]
        elsewhere = [
            (index, tile)
            for index, tile in indexed
            if tile not in game.artifacts
        ]
        candidates = chokepoints or elsewhere or indexed

        best_tile = game.player.pos
        best_score = -10**9
        for index, tile in candidates:
            ghost_dist = distances.get(tile)
            if ghost_dist is None:
                continue
            score = self._score(index, game.degree(tile), ghost_dist)
            if score > best_score:
                best_score = score
                best_tile = tile
        # A door behind this ghost is not an intercept. Follow the player.
        if manhattan(best_tile, game.player.pos) > manhattan(self.pos, game.player.pos):
            return game.player.pos
        # Waiting is only an intercept when the player will reach this door
        # within two steps. Anywhere else, follow them instead of freezing.
        if best_tile == self.pos:
            ahead = [index for index, tile in indexed if tile == self.pos]
            if not ahead or ahead[0] > 2:
                return game.player.pos
        return best_tile

    def _player_route(self, game):
        """A* from the player to the closest remaining artifact, else the exit."""
        goals = list(game.artifacts) or [game.exit_pos]
        best_path = []
        best_length = 10**9
        expanded = 0
        for goal in goals:
            path, nodes = astar(game.player.pos, goal, game.walkable)
            expanded += nodes
            if path and len(path) < best_length:
                best_length = len(path)
                best_path = path
        return best_path, expanded

    def _score(self, steps_for_player, degree, ghost_dist):
        score = 0
        if degree <= 2:
            score += 40
        if degree == 2:
            score += 15
        if ghost_dist <= steps_for_player:
            score += 60
            score += steps_for_player
        else:
            score -= (ghost_dist - steps_for_player) * 5
        return score


def make_ghost(name, pos):
    kinds = {
        "chaser": Chaser,
        "ambusher": Ambusher,
        "sentinel": Sentinel,
    }
    return kinds[name](*pos)
