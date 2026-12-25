"""Prepare the painted hover robot for four grid directions. Requires Pillow."""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2] / "assets" / "robot_pod"

def main():
    src = Image.open(ROOT / "source.png").convert("RGBA")
    alpha = src.getchannel("A")
    bbox = alpha.point(lambda a: 255 if a > 32 else 0).getbbox()
    if not bbox:
        raise ValueError("Source has no visible pixels")
    src = src.crop(bbox)
    # Slightly broaden the painted pod to read clearly at tile size.
    height = 224
    width = min(224, round(src.width / src.height * height * 1.20))
    src = src.resize((width, height), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (256, 256))
    canvas.alpha_composite(src, ((256-width)//2, (256-height)//2))
    t = Image.Transpose
    for name, im in {
        "right": canvas,
        "left": canvas.transpose(t.FLIP_LEFT_RIGHT),
        "up": canvas.transpose(t.ROTATE_90),
        "down": canvas.transpose(t.ROTATE_270),
    }.items():
        im.save(ROOT / (name + ".png"))

if __name__ == "__main__":
    main()
