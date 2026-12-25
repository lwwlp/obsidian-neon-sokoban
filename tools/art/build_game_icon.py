from pathlib import Path

from PIL import Image


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "previews" / "rainbow_goal_gate.png"
OUT = ROOT / "assets" / "ui"


def create_icon():
    image = Image.open(SOURCE).convert("RGBA")
    width, height = image.size
    if width != height:
        side = min(width, height)
        left = (width - side) // 2
        top = (height - side) // 2
        image = image.crop((left, top, left + side, top + side))

    icon = image.resize((512, 512), Image.Resampling.LANCZOS)
    OUT.mkdir(parents=True, exist_ok=True)
    icon.save(OUT / "rainbow_goal_gate.png")
    # Keep the former asset names for existing desktop shortcuts.
    icon.save(OUT / "obsidian_crate.png")
    icon.save(
        OUT / "rainbow_goal_gate.ico",
        format="ICO",
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )
    icon.save(
        OUT / "obsidian_crate.ico",
        format="ICO",
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )


if __name__ == "__main__":
    create_icon()
