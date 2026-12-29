"""Load attributed Sokoban level packs and decode XSB maps."""
from collections import deque
from pathlib import Path
import json

DATA_DIR = Path(__file__).resolve().parent / "data"
DIRECTIONS = ((0, -1), (1, 0), (0, 1), (-1, 0))


def decode(rows):
    width = max(map(len, rows))
    height = len(rows)
    walls = {(x, y) for y, row in enumerate(rows) for x, c in enumerate(row) if c == "#"}
    boxes = {(x, y) for y, row in enumerate(rows) for x, c in enumerate(row) if c in "$*"}
    goals = {(x, y) for y, row in enumerate(rows) for x, c in enumerate(row) if c in ".*+"}
    player = next((x, y) for y, row in enumerate(rows) for x, c in enumerate(row) if c in "@+")
    outside = {(-1, -1)}
    queue = deque(outside)
    while queue:
        x, y = queue.popleft()
        for dx, dy in DIRECTIONS:
            p = x + dx, y + dy
            if -1 <= p[0] <= width and -1 <= p[1] <= height and p not in walls and p not in outside:
                outside.add(p)
                queue.append(p)
    floor = {(x, y) for y in range(height) for x in range(width)} - walls - outside
    return walls, floor, boxes, goals, player


def _load_pack(pack_id, name, short_name, desc, filename, prefix, name_fmt):
    records = json.loads((DATA_DIR / filename).read_text(encoding="utf-8"))
    levels = [r["rows"] for r in records]
    return {
        "id": pack_id,
        "name": name,
        "short_name": short_name,
        "desc": desc,
        "prefix": prefix,
        "records": records,
        "levels": levels,
        "names": [name_fmt.format(n=r["original_number"]) for r in records],
        "push_bounds": [r["push_lower_bound"] for r in records],
        "goals": [decode(rows)[3] for rows in levels],
    }


PACK_ORDER = ("original", "microban")
PACKS = {
    "original": _load_pack(
        "original",
        "原版 50 关",
        "原版",
        "Thinking Rabbit · 经典大型",
        "levels_original.json",
        "原版",
        "原版 {n:02d}",
    ),
    "microban": _load_pack(
        "microban",
        "入门/精选 155 关",
        "入门精选",
        "Microban I · 小巧精妙",
        "levels_microban.json",
        "精选",
        "精选 {n:03d}",
    ),
}


def get_pack(pack_id):
    return PACKS.get(pack_id, PACKS["original"])


# Backward-compatible exports for the Original collection.
RECORDS = PACKS["original"]["records"]
LEVELS = PACKS["original"]["levels"]
LEVEL_NAMES = PACKS["original"]["names"]
PUSH_BOUNDS = PACKS["original"]["push_bounds"]
GOALS = PACKS["original"]["goals"]
