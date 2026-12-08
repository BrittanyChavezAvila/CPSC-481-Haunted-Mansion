"""Compare A* and BFS on the mansion and on the fixed artifact layout.

Both searches run on the same walkable tiles and the same targets. On a
unit-cost grid the path lengths should match. The useful difference is
how many nodes each one expands, and how long that takes.

Run from this folder: python evaluate.py
"""

import time

from game import FIXED_SEED, Game
from map import find_one, is_walkable
from pathfinding import astar, bfs

PAIRS = [
    ("player to exit", find_one("P"), find_one("E")),
    ("chaser to player", find_one("C"), find_one("P")),
    ("ambusher to exit", find_one("A"), find_one("E")),
    ("sentinel to player", find_one("S"), find_one("P")),
    ("chaser to sentinel", find_one("C"), find_one("S")),
    ("exit to ambusher", find_one("E"), find_one("A")),
<<<<<<< HEAD
    ("sentinel to exit", find_one("S"), find_one("E"))
=======
    ("sentinel to exit", find_one("S"), find_one("E")),
>>>>>>> 8de3492 (Update evaluation scripts and project documentation)
]

REPEAT = 40

def walkable(pos):
    return is_walkable(pos[0], pos[1])

def time_search(search, start, goal):
    began = time.perf_counter()
    path = []
    nodes = 0
    for _ in range(REPEAT):
        path, nodes = search(start, goal, walkable)
    elapsed_ms = (time.perf_counter() - began) * 1000 / REPEAT
    return path, nodes, elapsed_ms

def report_pair(label, start, goal):
    astar_path, astar_nodes, astar_ms = time_search(astar, start, goal)
    bfs_path, bfs_nodes, bfs_ms = time_search(bfs, start, goal)
    astar_len = len(astar_path) - 1 if astar_path else None
    bfs_len = len(bfs_path) - 1 if bfs_path else None
    same = astar_len == bfs_len and astar_len not in (None, -1)
    return {
        "label": label,
        "start": start,
        "goal": goal,
        "length": astar_len,
        "bfs_length": bfs_len,
        "astar_nodes": astar_nodes,
        "bfs_nodes": bfs_nodes,
        "astar_ms": astar_ms,
        "bfs_ms": bfs_ms,
        "same": same,
    }

def print_row(row):
    match = "yes" if row["same"] else "NO"
    print(
        f"{row['label']:<22} {str(row['start']):<10} {str(row['goal']):<10} "
        f"{str(row['length']):>4} {str(row['bfs_length']):>4} "
        f"{row['astar_nodes']:>6} {row['bfs_nodes']:>6} "
        f"{row['astar_ms']:>8.3f} {row['bfs_ms']:>8.3f} {match:>5}"
    )

def main():
    print("A* versus BFS on the haunted mansion")
    print("Unit cost, four directions, Manhattan heuristic for A*.")
    print(f"Times are the mean of {REPEAT} runs.")
    print()
    header = (
        f"{'case':<22} {'start':<10} {'goal':<10} "
        f"{'A*':>4} {'BFS':>4} {'A* n':>6} {'BFS n':>6} "
        f"{'A* ms':>8} {'BFS ms':>8} {'same':>5}"
    )
    print(header)
    print("-" * len(header))

    rows = []
    for label, start, goal in PAIRS:
        row = report_pair(label, start, goal)
        rows.append(row)
        print_row(row)

    trial = Game(("chaser", "ambusher", "sentinel"), interval=1, seed=FIXED_SEED)
    artifacts = sorted(trial.artifacts)
    print()
    print(f"Fixed artifact placement, seed {FIXED_SEED}: {artifacts}")
    for index, artifact in enumerate(artifacts, start=1):
        row = report_pair(f"player to artifact {index}", trial.player.pos, artifact)
        rows.append(row)
        print_row(row)

    matched = sum(1 for row in rows if row["same"])
    fewer = sum(1 for row in rows if row["astar_nodes"] < row["bfs_nodes"])
    print()
    print(f"Shortest-path lengths matched on {matched}/{len(rows)} cases.")
    print(f"A* expanded fewer nodes on {fewer}/{len(rows)} cases.")
    if matched != len(rows):
        raise SystemExit(1)

if __name__ == "__main__":
    main()
