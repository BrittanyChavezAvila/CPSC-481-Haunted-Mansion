"""Four-direction grid search used by every ghost.

A* orders the frontier with Manhattan distance, which is admissible and
consistent when every step costs 1. The first time the goal is expanded,
the path is a shortest path and closed nodes never need to be reopened.

BFS is the uninformed baseline. On this same unit-cost grid it also finds
a shortest path, but it expands every closer tile before it can reach the
goal. evaluate.py times both on identical starts and goals.
"""

import heapq
from collections import deque

DIRECTIONS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def manhattan(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def neighbors(pos):
    x, y = pos
    for dx, dy in DIRECTIONS:
        yield (x + dx, y + dy)


def _priority(g_cost, pos, goal):
    heuristic = manhattan(pos, goal)
    return g_cost + heuristic + heuristic * 0.001


def reconstruct(came_from, current):
    path = [current]
    while came_from.get(current) is not None:
        current = came_from[current]
        path.append(current)
    path.reverse()
    return path


def astar(start, goal, walkable):
    """Return (path, nodes_expanded).

    The path includes the start tile. An empty path means the goal is
    unreachable. nodes_expanded counts tiles taken off the open set.
    """
    if start == goal:
        return [start], 0
    if not walkable(start) or not walkable(goal):
        return [], 0

    counter = 0
    # A fraction of the heuristic breaks ties toward the goal. It stays
    # below the cost of one step, so the path is still a shortest path.
    open_heap = [(_priority(0, start, goal), 0, counter, start)]
    came_from = {start: None}
    g_score = {start: 0}
    closed = set()
    expanded = 0

    while open_heap:
        _, g_cost, _, current = heapq.heappop(open_heap)
        if current in closed or g_cost != g_score.get(current):
            continue
        closed.add(current)
        expanded += 1
        if current == goal:
            return reconstruct(came_from, current), expanded
        for nxt in neighbors(current):
            if nxt in closed or not walkable(nxt):
                continue
            tentative = g_cost + 1
            if tentative < g_score.get(nxt, 10**9):
                came_from[nxt] = current
                g_score[nxt] = tentative
                counter += 1
                heapq.heappush(
                    open_heap,
                    (_priority(tentative, nxt, goal), tentative, counter, nxt),
                )
    return [], expanded


def bfs(start, goal, walkable):
    """Return (path, nodes_expanded) for an unweighted shortest path."""
    if start == goal:
        return [start], 0
    if not walkable(start) or not walkable(goal):
        return [], 0

    queue = deque([start])
    came_from = {start: None}
    expanded = 0
    while queue:
        current = queue.popleft()
        expanded += 1
        if current == goal:
            return reconstruct(came_from, current), expanded
        for nxt in neighbors(current):
            if nxt not in came_from and walkable(nxt):
                came_from[nxt] = current
                queue.append(nxt)
    return [], expanded


def distance_map(start, walkable):
    """BFS distance from start to every reachable tile, plus nodes expanded.

    On a unit-cost grid these distances match A*, so callers can score many
    tiles with one flood fill instead of one search per tile.
    """
    distances = {start: 0}
    queue = deque([start])
    expanded = 0
    while queue:
        current = queue.popleft()
        expanded += 1
        for nxt in neighbors(current):
            if nxt not in distances and walkable(nxt):
                distances[nxt] = distances[current] + 1
                queue.append(nxt)
    return distances, expanded
