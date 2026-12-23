"""Generate the two faceted glass crate sprites (Pillow and NumPy)."""
from pathlib import Path
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

S = 4
N = 100*S
OUT = Path(__file__).resolve().parents[2] / "assets" / "crystal"


def make_crystal(complete=False):
    palette = (
        [(7,54,44),(13,142,98),(67,249,157),(190,255,223),(15,102,104)]
        if complete else
        [(19,31,77),(42,103,173),(77,219,255),(208,247,255),(135,93,232)]
    )
    dark, mid, light, white, accent = palette
    im = Image.new("RGBA", (N,N))

    def pts(points):
        return [(round(x*S),round(y*S)) for x,y in points]

    def face(poly, a, b, alpha):
        mask = Image.new("L",(N,N))
        ImageDraw.Draw(mask).polygon(pts(poly),fill=alpha)
        yy,xx=np.mgrid[0:N,0:N]
        t=np.clip((yy*.78+xx*.22)/N,0,1)[...,None]
        rgb=(np.array(a)*(1-t)+np.array(b)*t).astype("uint8")
        part=Image.fromarray(rgb,"RGB").convert("RGBA")
        part.putalpha(mask)
        im.alpha_composite(part)

    def facet(poly, color, alpha):
        layer=Image.new("RGBA",(N,N))
        ImageDraw.Draw(layer).polygon(pts(poly),fill=(*color,alpha))
        im.alpha_composite(layer)

    def line(points, color, alpha=255, width=1):
        layer=Image.new("RGBA",(N,N))
        ImageDraw.Draw(layer).line(pts(points),fill=(*color,alpha),
                                   width=max(1,round(width*S)),joint="curve")
        im.alpha_composite(layer)

    outline=[(13,5),(87,5),(96,23),(94,85),(85,95),(15,95),(6,85),(4,23)]
    face(outline,mid,dark,148)
    # Backlit glass lid and translucent front pane.
    face([(13,7),(87,7),(94,23),(6,23)],light,mid,175)
    face([(6,25),(94,25),(91,84),(83,92),(17,92),(9,84)],mid,dark,175)
    facet([(7,26),(24,31),(21,80),(10,85)],light,95)
    facet([(94,25),(76,33),(80,81),(91,85)],accent,120)
    facet([(12,83),(31,73),(69,73),(88,84),(82,91),(18,91)],light,72)
    facet([(22,32),(45,27),(69,35),(38,68),(23,78)],white,28)
    facet([(76,33),(86,29),(69,62),(43,84),(52,65)],accent,95)
    facet([(19,44),(25,38),(21,62),(14,73)],white,105)
    # Floating crystal heart.
    facet([(50,30),(65,51),(50,77),(35,51)],light,205)
    facet([(50,30),(50,52),(35,51)],white,220)
    facet([(50,30),(65,51),(50,52)],accent,205)
    facet([(35,51),(50,52),(50,77)],mid,220)
    facet([(50,52),(65,51),(50,77)],light,215)
    line([(50,30),(35,51),(50,77),(65,51),(50,30)],white,170,.75)
    line([(35,51),(50,52),(65,51)],white,130,.6)
    # Bevels, lid reflections and polished edges.
    facet([(13,5),(87,5),(82,9),(18,9)],white,140)
    facet([(4,23),(13,5),(18,9),(10,23),(13,82),(9,85)],light,150)
    facet([(96,23),(87,5),(82,9),(90,23),(87,82),(91,85)],accent,175)
    facet([(6,85),(15,95),(85,95),(94,85),(84,89),(16,89)],mid,210)
    line([(13,5),(87,5),(96,23),(94,85),(85,95),(15,95),(6,85),(4,23),(13,5)],light,225,1.1)
    line([(6,23),(94,23)],white,210,1.4)
    line([(10,26),(90,26)],light,155,.75)
    line([(13,9),(38,9)],white,230,1.2)
    line([(11,32),(13,54)],white,190,1)
    line([(18,90),(46,90)],white,130,.8)
    line([(86,33),(83,49)],light,170,.8)
    line([(23,11),(31,19),(55,19)],white,95,.7)
    line([(62,10),(70,19),(83,19)],light,150,.8)
    # Small fixed glints complement the animated glints in the renderer.
    for x,y,r in [(17,25,3),(82,82,2),(71,12,2)]:
        line([(x-r,y),(x+r,y)],white,210,.7)
        line([(x,y-r),(x,y+r)],white,210,.7)
    return im.resize((300,300),Image.Resampling.LANCZOS)


if __name__ == "__main__":
    OUT.mkdir(parents=True,exist_ok=True)
    make_crystal().save(OUT/"crystal_blue.png")
    make_crystal(True).save(OUT/"crystal_green.png")
