"""Scripted trials: a player bot walks the shortest route to the nearest artifact, then the exit.
It ignores ghosts and knows hidden artifact locations. Seeds 0-19. Run: python trials.py"""
from game import Game
from pathfinding import astar
G=("chaser","ambusher","sentinel")
def run(ghosts,interval,seed):
    g=Game(ghosts,interval,seed)
    def ok(p): return g.walkable(p) and (p!=g.exit_pos or g.player.exit_unlocked())
    for _ in range(600):
        goals=sorted(g.artifacts) or [g.exit_pos]
        path=min((astar(g.player.pos,t,ok)[0] for t in goals),key=lambda p:len(p) or 9999)
        g.move_player(path[1][0]-g.player.x,path[1][1]-g.player.y)
        if g.result: return g.result,g.turns,g.player.collected
    return "timeout",g.turns,g.player.collected
for ghosts in [G,("chaser",),("ambusher",),("sentinel",)]:
    for i in (1,2):
        r=[run(ghosts,i,s) for s in range(20)]
        print(ghosts,i,{k:sum(x[0]==k for x in r) for k in ("win","lose","timeout")},"turns",sum(x[1] for x in r)/20,"art",sum(x[2] for x in r)/20)
