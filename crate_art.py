"""Draw upright, top-down 2D energy crates with Pygame."""
from pathlib import Path
import pygame as pg

OUT = Path(__file__).resolve().parent / "assets" / "illustrated"
S = 3


def draw_crate(green=False):
    s = pg.Surface((256*S,264*S),pg.SRCALPHA)
    main = (75,230,104) if green else (245,157,43)
    dark = (26,93,48) if green else (125,65,19)
    light = (182,255,184) if green else (255,219,135)

    def pts(p): return [(round(x*S),round(y*S)) for x,y in p]
    def poly(c,p): pg.draw.polygon(s,c,pts(p))
    def line(c,a,b,w): pg.draw.line(s,c,pts([a])[0],pts([b])[0],round(w*S))
    def bolt(x,y):
        center=pts([(x,y)])[0]
        pg.draw.circle(s,(17,24,29),center,7*S)
        pg.draw.circle(s,dark,center,6*S)
        pg.draw.circle(s,main,center,4*S)
        pg.draw.circle(s,light,center,2*S)

    # Square upper plate and short, vertical front face.
    poly((10,16,20),[(24,19),(232,19),(244,31),(244,228),(230,245),(26,245),(12,230),(12,33)])
    poly((36,45,52),[(17,185),(239,185),(239,224),(228,238),(28,238),(17,225)])
    poly((61,75,85),[(23,194),(233,194),(230,216),(26,216)])
    poly((23,32,39),[(28,220),(228,220),(221,235),(35,235)])
    line(dark,(73,226),(183,226),8)
    line(main,(81,224),(175,224),4)
    poly((91,106,116),[(23,18),(232,18),(242,31),(242,192),(231,204),(24,204),(13,192),(13,32)])
    poly((30,39,46),[(30,29),(225,29),(232,38),(232,181),(222,192),(33,192),(23,181),(23,39)])
    poly((46,59,67),[(39,42),(216,42),(220,174),(36,174)])
    for yy in range(48,174,8):
        line((49,63,71),(42,yy),(214,yy),1)
    poly(dark,[(99,73),(157,73),(174,109),(157,147),(99,147),(82,109)])
    poly(main,[(106,83),(150,83),(161,109),(150,137),(106,137),(95,109)])
    line(light,(110,93),(145,93),3)
    for a,b in (((37,37),(219,37)),((37,181),(219,181)),
                ((37,37),(37,181)),((219,37),(219,181))):
        line((19,25,30),a,b,15)
        line(dark,a,b,12)
        line(main,a,b,8)

    # Reinforcing diagonal struts, with a dark engraved edge.
    for a,b in (((40,44),(215,176)),((215,44),(40,176))):
        line((17,23,28),a,b,32)
        line(dark,a,b,26)
        line(main,a,b,20)
        line(light,(a[0],a[1]-4),(b[0],b[1]-4),3)
    poly(main,[(117,99),(139,99),(146,110),(139,122),(117,122),(110,110)])
    line(light,(119,103),(136,103),3)
    for x,y in ((29,33),(226,33),(29,189),(226,189)):
        poly((74,90,101),[(x-10,y-10),(x+9,y-10),(x+12,y+7),(x+7,y+11),(x-10,y+9)])
        line((119,137,148),(x-8,y-9),(x+7,y-9),2)
        bolt(x,y)
    line((132,149,160),(43,23),(212,23),2)
    return pg.transform.smoothscale(s,(256,264))


if __name__ == "__main__":
    OUT.mkdir(parents=True,exist_ok=True)
    for name,green in (("crate",False),("crate_green",True)):
        pg.image.save(draw_crate(green),str(OUT / (name+".png")))
