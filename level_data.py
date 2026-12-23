"""Load the attributed Original collection and decode XSB maps."""
from collections import deque
from pathlib import Path
import json

RECORDS=json.loads((Path(__file__).resolve().parent/"data"/"levels_original.json").read_text(encoding="utf-8"))
LEVELS=[r["rows"] for r in RECORDS]
LEVEL_NAMES=[f'原版 {r["original_number"]:02d}' for r in RECORDS]
PUSH_BOUNDS=[r["push_lower_bound"] for r in RECORDS]
DIRECTIONS=((0,-1),(1,0),(0,1),(-1,0))

def decode(rows):
    width=max(map(len,rows))
    height=len(rows)
    walls={(x,y) for y,row in enumerate(rows) for x,c in enumerate(row) if c=="#"}
    boxes={(x,y) for y,row in enumerate(rows) for x,c in enumerate(row) if c in "$*"}
    goals={(x,y) for y,row in enumerate(rows) for x,c in enumerate(row) if c in ".*+"}
    player=next((x,y) for y,row in enumerate(rows) for x,c in enumerate(row) if c in "@+")
    outside={(-1,-1)}
    queue=deque(outside)
    while queue:
        x,y=queue.popleft()
        for dx,dy in DIRECTIONS:
            p=x+dx,y+dy
            if -1<=p[0]<=width and -1<=p[1]<=height and p not in walls and p not in outside:
                outside.add(p)
                queue.append(p)
    floor={(x,y) for y in range(height) for x in range(width)}-walls-outside
    return walls,floor,boxes,goals,player

GOALS=[decode(rows)[3] for rows in LEVELS]
