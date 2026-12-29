"""Check all map structures. Optional bounded push search with --solve N."""
import argparse
from collections import deque
import heapq
from itertools import count
from level_data import LEVELS, PACK_ORDER, PACKS, RECORDS, decode, DIRECTIONS


def search(rows, limit=10000):
    walls,floor,boxes,goals,player=decode(rows)
    distances=[]
    for goal in goals:
        dist={goal:0}
        q=deque(dist)
        while q:
            x,y=q.popleft()
            for dx,dy in DIRECTIONS:
                p=(x-dx,y-dy)
                if p in floor and (x-2*dx,y-2*dy) in floor and p not in dist:
                    dist[p]=dist[(x,y)]+1
                    q.append(p)
        distances.append(dist)
    live=set().union(*(set(d) for d in distances))
    def heuristic(bs):
        return sum(min(d.get(b,100000) for d in distances) for b in bs)
    def reach(p,bs):
        seen={p}; stack=[p]
        while stack:
            x,y=stack.pop()
            for dx,dy in DIRECTIONS:
                n=x+dx,y+dy
                if n in floor and n not in bs and n not in seen:
                    seen.add(n); stack.append(n)
        return seen
    serial=count()
    bs=frozenset(boxes)
    heap=[(heuristic(bs)*1.5,0,next(serial),player,bs)]
    visited=set()
    while heap and len(visited)<limit:
        _,cost,_,p,bs=heapq.heappop(heap)
        if bs==goals: return True,len(visited)
        area=reach(p,bs)
        key=(min(area),bs)
        if key in visited: continue
        visited.add(key)
        for x,y in bs:
            for dx,dy in DIRECTIONS:
                dst=x+dx,y+dy
                if (x-dx,y-dy) not in area or dst not in live or dst in bs:
                    continue
                nb=frozenset((bs-{(x,y)})|{dst})
                # A filled 2x2 block freezes any non-goal box in it.
                frozen=False
                for ox,oy in ((0,0),(-1,0),(0,-1),(-1,-1)):
                    xx,yy=dst[0]+ox,dst[1]+oy
                    square={(xx,yy),(xx+1,yy),(xx,yy+1),(xx+1,yy+1)}
                    if all(c in walls or c in nb for c in square) and (square & nb)-goals:
                        frozen=True; break
                if not frozen:
                    g=cost+1
                    heapq.heappush(heap,(g+1.5*heuristic(nb),g,next(serial),(x,y),nb))
    return False,len(visited)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--solve",type=int,default=0,help="Search first N levels")
    parser.add_argument("--limit",type=int,default=10000)
    args=parser.parse_args()
    assert len(LEVELS)==50
    assert sorted(r["original_number"] for r in RECORDS)==list(range(1,51))
    assert [r["difficulty"] for r in RECORDS]==sorted(r["difficulty"] for r in RECORDS)
    total=0
    for pid in PACK_ORDER:
        pack=PACKS[pid]
        levels=pack["levels"]
        records=pack["records"]
        assert len(levels)==len(records)>0
        assert sorted(r["original_number"] for r in records)==list(range(1,len(records)+1))
        for i,rows in enumerate(levels):
            walls,floor,boxes,goals,player=decode(rows)
            assert len(set(map(len,rows)))==1
            assert len(boxes)==len(goals)>0 and player in floor and boxes|goals <= floor
            if pid=="original" and i<args.solve:
                solved,states=search(rows,args.limit)
                print(pid,i+1,"solved" if solved else "search limit or exhausted",states)
        total+=len(levels)
        print(f"{pack['name']}: {len(levels)} map structures OK")
    print(f"All {total} map structures OK")
