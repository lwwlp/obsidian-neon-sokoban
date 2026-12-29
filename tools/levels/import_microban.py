"""Convert David W. Skinner's Microban I (155 levels) into game data."""
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from import_original import parse, analyze

ROOT = Path(__file__).resolve().parents[2] / "data"


def main():
    src = ROOT / "microban_source.txt"
    groups = parse(src.read_text(encoding="utf-8-sig"))
    print(f"Parsed {len(groups)} levels from {src.name}")
    assert len(groups) == 155, f"Expected 155 levels, got {len(groups)}"

    levels = []
    for i, rows in enumerate(groups, 1):
        item = analyze(rows)
        item["original_number"] = i
        levels.append(item)

    # Keep David W. Skinner's original pedagogical order (1..155).
    out = ROOT / "levels_microban.json"
    out.write_text(json.dumps(levels, ensure_ascii=False, indent=2), encoding="utf-8")
    max_w = max(len(v["rows"][0]) for v in levels)
    max_h = max(len(v["rows"]) for v in levels)
    print(f"Imported {len(levels)} Microban I levels -> {out}")
    print(f"Max dimensions: {max_w}x{max_h}, boxes range: {min(v['boxes'] for v in levels)}..{max(v['boxes'] for v in levels)}")
    print(f"Push lower bound range: {min(v['push_lower_bound'] for v in levels)}..{max(v['push_lower_bound'] for v in levels)}")


if __name__ == "__main__":
    main()
