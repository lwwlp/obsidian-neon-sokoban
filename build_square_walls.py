"""Build connected, square-grid wall sprites. Requires Pillow and NumPy."""
from PIL import Image, ImageDraw, ImageFilter, ImageChops
from build_materials import S, OUT, texture, plate, octagon, draw_line


def wall(bits):
    pad, size = 12, 76
    dims = ((size+2*pad)*S, (size+2*pad)*S)
    top = Image.new("L", dims)
    d = ImageDraw.Draw(top)

    def box(bounds):
        d.rectangle(tuple(round((v+pad)*S) for v in bounds), fill=255)

    box((21,21,55,55))
    arms = ((21,-pad,55,22), (54,21,size+pad,55),
            (21,54,55,size+pad), (-pad,21,22,55))
    for i, arm in enumerate(arms):
        if bits & (1 << i):
            box(arm)

    def shifted(mask, dy):
        return ImageChops.offset(mask, 0, round(dy*S))

    image = Image.new("RGBA", dims)
    shadow = shifted(top, 10).filter(ImageFilter.GaussianBlur(2*S))
    image.paste((2,7,11,170), (0,0,*dims), shadow)
    extrusion = top.copy()
    for dy in range(1,9):
        extrusion = ImageChops.lighter(extrusion, shifted(top, dy))
    face = texture(dims, (25,38,47))
    image.paste(face, (0,0), extrusion)
    metal = texture(dims, (58,76,87))
    rim = ImageChops.subtract(top, top.filter(ImageFilter.MinFilter(5*S+2)))
    metal.paste((96,116,128,255), (0,0,*dims), rim)
    image.paste(metal, (0,0), top)

    # Inset the neon into the exposed outline. Connected arms extend past
    # the crop, so their outlines join without lines across tile seams.
    inner = top.filter(ImageFilter.MinFilter(4*S+1))
    inner2 = top.filter(ImageFilter.MinFilter(7*S+2))
    strip = ImageChops.subtract(inner, inner2)
    bloom = ImageChops.multiply(strip.filter(ImageFilter.GaussianBlur(1.8*S)), top)
    glow = Image.new("RGBA", dims, (25,194,224,0))
    glow.putalpha(bloom.point(lambda a: min(210, round(a*1.5))))
    image.alpha_composite(glow)
    neon = Image.new("RGBA", dims, (64,220,241,0))
    neon.putalpha(strip)
    image.alpha_composite(neon)
    plate(image, octagon(26+pad,26+pad,24,24,3), (80,98,109), bevel=1.5)
    return image.crop((pad*S,pad*S,(pad+size)*S,(pad+86)*S))


if __name__ == "__main__":
    for bits in range(16):
        wall(bits).save(OUT / f"wall_square_{bits}.png")
