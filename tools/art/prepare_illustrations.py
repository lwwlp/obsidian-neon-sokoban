"""Prepare transparent 2D game sprites from illustration_atlas.png.
Requires Pillow only when regenerating the PNG files.
"""
from pathlib import Path
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets" / "illustrated"
OUT.mkdir(parents=True, exist_ok=True)
atlas = Image.open(ROOT / "assets" / "source" / "illustration_atlas.png").convert("RGBA")
w, h = atlas.size
names = ("crate", "crate_green", "robot_down", "robot_up", "robot_left", "robot_right")
alpha_curve = [max(0, min(255, round((a - 65) * 255 / 135))) for a in range(256)]
for i, name in enumerate(names):
    col, row = i % 3, i // 3
    tile = atlas.crop((col*w//3, row*h//2, (col+1)*w//3, (row+1)*h//2))
    tile.putalpha(tile.getchannel("A").point(alpha_curve))
    box = tile.getchannel("A").point(lambda a: 255 if a > 128 else 0).getbbox()
    if box is None:
        raise ValueError(f"Empty sprite {name}")
    l,t,r,b = box
    tile = tile.crop((max(0,l-3),max(0,t-3),min(tile.width,r+3),min(tile.height,b+3)))
    # Keep a consistent foot anchor across the four robot views.
    if name.startswith("crate"):
        tile = tile.resize((232, 236), Image.Resampling.LANCZOS)
        size = (256, 264)
    else:
        tile = ImageOps.contain(tile, (240, 244), Image.Resampling.LANCZOS)
        size = (256, 264)
    canvas = Image.new("RGBA", size)
    canvas.alpha_composite(tile, ((size[0]-tile.width)//2, size[1]-tile.height-8))
    canvas.save(OUT / (name + ".png"), optimize=True)
    print(name, tile.size)

# Use the upright square crate design for the current game.
from crate_art import draw_crate
import pygame
for name, green in (("crate", False), ("crate_green", True)):
    pygame.image.save(draw_crate(green), str(OUT / (name + ".png")))
