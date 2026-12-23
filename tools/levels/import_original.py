"""Convert the attributed Original collection into game data."""
from collections import deque
from pathlib import Path
import json

ROOT=Path(__file__).resolve().parents[2] / "data"
D=((1,0),(-1,0),(0,1),(0,-1))

def parse(text):
    groups=[]
    current=[]
    for line in text.splitlines()+[""]:
        if line and set(line)<=set(" #$@.*+") and "#" in line:
            current.append(line.rstrip())
        else:
            if current and any("@" in r or "+" in r for r in current):
                groups.append(current)
            current=[]
    return groups

def analyze(rows):
    width=max(map(len,rows))
    rows=[r.ljust(width) for r in rows]
    walls={(x,y) for y,r in enumerate(rows) for x,c in enumerate(r) if c=="#"}
    boxes={(x,y) for y,r in enumerate(rows) for x,c in enumerate(r) if c in "$*"}
    goals={(x,y) for y,r in enumerate(rows) for x,c in enumerate(r) if c in ".*+"}
    players=[(x,y) for y,r in enumerate(rows) for x,c in enumerate(r) if c in "@+"]
    assert len(players)==1 and len(boxes)==len(goals)>0
    # Flood the padded exterior through spaces, preserving interior floor.
    height=len(rows)
    outside={(-1,-1)}
    todo=deque(outside)
    while todo:
        x,y=todo.popleft()
        for dx,dy in D:
            p=x+dx,y+dy
            if not (-1<=p[0]<=width and -1<=p[1]<=height) or p in outside or p in walls:
                continue
            outside.add(p)
            todo.append(p)
    assert not (boxes|goals|set(players)) & outside, "Open boundary"
    floor={(x,y) for y in range(height) for x in range(width)}-walls-outside
    # Reverse pushes from each goal give static distances and dead squares.
    distances=[]
    for gx,gy in goals:
        dist={(gx,gy):0}
        todo=deque(dist)
        while todo:
            x,y=todo.popleft()
            for dx,dy in D:
                prev=x-dx,y-dy
                stand=x-2*dx,y-2*dy
                if prev in floor and stand in floor and prev not in dist:
                    dist[prev]=dist[(x,y)]+1
                    todo.append(prev)
        distances.append(dist)
    assert all(any(b in d for d in distances) for b in boxes), "Dead initial box"
    # Assignment lower bound via Hungarian algorithm.
    bs=sorted(boxes)
    costs=[[d.get(b,100000) for d in distances] for b in bs]
    n=len(bs)
    u=[0]*(n+1); v=[0]*(n+1); match=[0]*(n+1); way=[0]*(n+1)
    for i in range(1,n+1):
        match[0]=i
        j0=0
        mins=[float("inf")]*(n+1)
        used=[False]*(n+1)
        while True:
            used[j0]=True
            i0=match[j0]; delta=float("inf"); j1=0
            for j in range(1,n+1):
                if not used[j]:
                    cur=costs[i0-1][j-1]-u[i0]-v[j]
                    if cur<mins[j]: mins[j]=cur; way[j]=j0
                    if mins[j]<delta: delta=mins[j]; j1=j
            for j in range(n+1):
                if used[j]: u[match[j]]+=delta; v[j]-=delta
                else: mins[j]-=delta
            j0=j1
            if match[j0]==0: break
        while True:
            j1=way[j0]; match[j0]=match[j1]; j0=j1
            if j0==0: break
    lower=-v[0]
    assert lower<100000, "No static assignment"
    corridors=sum(sum((x+dx,y+dy) in floor for dx,dy in D)==2 for x,y in floor)
    score=lower+12*n+0.15*corridors
    return {"rows":rows,"push_lower_bound":lower,"boxes":n,"difficulty":round(score,2)}

if __name__=="__main__":
    groups=parse((ROOT/"original_source.txt").read_text(encoding="utf-8-sig"))
    assert len(groups)==50, len(groups)
    levels=[]
    for i,rows in enumerate(groups,1):
        item=analyze(rows)
        item["original_number"]=i
        levels.append(item)
    levels.sort(key=lambda v:(v["difficulty"],v["original_number"]))
    (ROOT/"levels_original.json").write_text(json.dumps(levels,ensure_ascii=False,indent=2),encoding="utf-8")
    print("Imported",len(levels),"levels")
    print([(v["original_number"],v["boxes"],v["push_lower_bound"]) for v in levels])
