"""Build the game's 2D metal textures and UI skins. Requires Pillow and NumPy."""
from pathlib import Path
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/"assets"/"metal"
OUT.mkdir(parents=True,exist_ok=True)
S=3
rng=np.random.default_rng(1842)

def octagon(x,y,w,h,c):
    return [(x+c,y),(x+w-c,y),(x+w,y+c),(x+w,y+h-c),
            (x+w-c,y+h),(x+c,y+h),(x,y+h-c),(x,y+c)]

def scaled(points,s):
    return [(round(x*s),round(y*s)) for x,y in points]

def texture(size,base):
    w,h=size
    y,x=np.mgrid[0:h,0:w]
    fine=rng.normal(0,2.5,(h,w))
    cloud=Image.fromarray(rng.integers(0,256,(max(2,h//32),max(2,w//32)),dtype=np.uint8))
    cloud=np.asarray(cloud.resize((w,h),Image.Resampling.BICUBIC),dtype=float)/255-.5
    brushed=rng.normal(0,1.3,(h,1))
    v=fine+cloud*12+brushed+5*(1-y/max(1,h))-3*y/max(1,h)
    rgb=np.clip(np.asarray(base)[None,None,:]+v[:,:,None],0,255).astype("uint8")
    return Image.fromarray(rgb,"RGB").convert("RGBA")

def plate(canvas,points,base=(37,50,59),scale=S,bevel=2):
    """Paint a textured plate with directional machined edges."""
    pp=scaled(points,scale)
    x0=max(0,min(x for x,y in pp)-2*scale)
    y0=max(0,min(y for x,y in pp)-2*scale)
    x1=min(canvas.width,max(x for x,y in pp)+2*scale+1)
    y1=min(canvas.height,max(y for x,y in pp)+2*scale+1)
    if x1<=x0 or y1<=y0: return
    size=(x1-x0,y1-y0)
    mask=Image.new("L",size)
    ImageDraw.Draw(mask).polygon([(x-x0,y-y0) for x,y in pp],fill=255)
    tile=texture(size,base)
    b=max(1,round(bevel*scale))
    eroded=mask.copy()
    for dx,dy in ((b,0),(-b,0),(0,b),(0,-b),(b,b),(-b,b),(b,-b),(-b,-b)):
        eroded=ImageChops.darker(eroded,ImageChops.offset(mask,dx,dy))
    shifted=ImageChops.offset(mask,b,b)
    highlight=ImageChops.subtract(mask,shifted)
    shadow=ImageChops.subtract(mask,ImageChops.offset(mask,-b,-b))
    tile.paste((93,114,127,255),(0,0,*size),highlight)
    tile.paste((13,22,29,255),(0,0,*size),shadow)
    rim=ImageChops.subtract(mask,eroded)
    tile.paste((59,78,90,255),(0,0,*size),ImageChops.subtract(rim,ImageChops.lighter(highlight,shadow)))
    canvas.paste(tile,(x0,y0),mask)

def draw_line(im,points,color,width=1,s=S):
    ImageDraw.Draw(im).line(scaled(points,s),fill=color,width=max(1,round(width*s)),joint="curve")

def floor_tile(index):
    im=Image.new("RGBA",(76*S,51*S),(7,13,18,255))
    plate(im,octagon(1,1,74,49,3),(29+index%2,43+index%2,52+index%2),bevel=1)
    d=ImageDraw.Draw(im)
    for x,y in ((5,5),(71,5),(5,46),(71,46)):
        d.ellipse(((x-1.7)*S,(y-1.7)*S,(x+1.7)*S,(y+1.7)*S),fill=(10,19,25))
        d.line(((x-1)*S,(y-1)*S,(x+1)*S,(y-1)*S),fill=(83,99,107),width=S)
    patterns=[
        [[(4,17),(17,17),(23,11),(38,11)],[(51,47),(51,35),(62,24),(73,24)]],
        [[(4,35),(22,35),(30,27),(49,27)],[(59,3),(59,14),(70,24),(73,24)]],
        [[(9,3),(9,14),(20,25),(38,25)],[(44,48),(44,39),(52,31),(71,31)]],
        [[(3,24),(14,24),(26,36),(39,36)],[(44,4),(44,13),(55,24),(72,24)]],
    ]
    for path in patterns[index%4]:
        draw_line(im,path,(49,55,53,255),1.3)
        draw_line(im,path,(68,71,59,255),.45)
    draw_line(im,[(5,3),(70,3)],(62,78,87,255),.7)
    return im.resize((152,102),Image.Resampling.LANCZOS)

def wall_tile(bits):
    # Near-overhead view. Tile origin is (0,10), with a short front face.
    w,h=76,64
    im=Image.new("RGBA",(w*S,h*S))
    north,east,south,west=[bool(bits & (1<<i)) for i in range(4)]
    boxes=[(21,18,55,41)]
    if north: boxes.append((21,-4,55,19))
    if east: boxes.append((54,18,80,41))
    if south: boxes.append((21,40,55,56))
    if west: boxes.append((-4,18,22,41))
    def mask_at(offset):
        m=Image.new("L",im.size)
        d=ImageDraw.Draw(m)
        for a,b,c,e in boxes:
            d.rectangle((a*S,(b+offset)*S,c*S,(e+offset)*S),fill=255)
        return m
    top=mask_at(0)
    shadow=ImageChops.offset(mask_at(10),2*S,2*S).filter(ImageFilter.GaussianBlur(2*S))
    im.paste((0,0,0,145),(0,0,*im.size),shadow.point(lambda a: int(a*.55)))
    extrusion=Image.new("L",im.size)
    for off in range(11):
        extrusion=ImageChops.lighter(extrusion,mask_at(off))
    face=texture(im.size,(20,32,40))
    im.paste(face,(0,0),extrusion)
    metal=texture(im.size,(58,76,87))
    rim=ImageChops.subtract(top,top.filter(ImageFilter.MinFilter(6*S+1)))
    metal.paste((98,118,129,255),(0,0,*im.size),rim)
    im.paste(metal,(0,0),top)
    d=ImageDraw.Draw(im)
    if not south:
        a,b=(3,73) if east or west else (24,52)
        draw_line(im,[(a,49),(b,49)],(5,15,22),5)
        draw_line(im,[(a+1,48),(b-1,48)],(21,86,103),4)
        draw_line(im,[(a+2,48),(b-2,48)],(53,211,234),2)
        draw_line(im,[(a+3,47),(b-3,47)],(148,241,248),.8)
        draw_line(im,[(a,54),(b,54)],(46,63,73),1)
    if north or south:
        draw_line(im,[(26,2),(26,53)],(12,30,39),4)
        draw_line(im,[(26,3),(26,52)],(35,164,190),1.5)
    # Individual armored coupler at each grid joint.
    plate(im,octagon(26,17,24,24,3),(85,103,114),bevel=1.6)
    draw_line(im,[(29,20),(47,20)],(145,160,168),.8)
    if east or west:
        for xx in (5,70):
            draw_line(im,[(xx,20),(xx,38)],(25,40,49),1)
    return im.resize((152,128),Image.Resampling.LANCZOS)

def frame(native=False):
    s=2
    im=texture((1200*s,780*s),(9,15,21))
    def panel(x,y,w,h,c,base,b=2):
        plate(im,octagon(x,y,w,h,c),base,scale=s,bevel=b)
    # The frame is assembled from nested, bevelled armor plates.
    panel(14,12,1172,756,30,(38,51,61),4)
    panel(23,21,1154,738,25,(17,27,35),3)
    panel(78,104,1044,584,24,(49,65,76),4)
    panel(88,115,1024,562,19,(9,17,23),3)
    for x in (28,1116):
        panel(x,111,56,566,13,(42,57,67),3)
        panel(x+9,132,38,523,9,(13,23,30),2)
        for y in (153,309,465):
            panel(x+14,y,28,121,6,(35,46,54),2)
            panel(x+20,y+10,16,99,4,(10,18,24),1)
            for k in range(7):
                draw_line(im,[(x+24,y+20+k*11),(x+32,y+20+k*11)],(223,132,35),3,s)
        for y in (279,435,591):
            panel(x+10,y,36,23,5,(33,47,57),2)
            for k in range(3):
                draw_line(im,[(x+15+k*8,y+16),(x+21+k*8,y+6)],(11,20,27),2,s)
                draw_line(im,[(x+15+k*8,y+14),(x+20+k*8,y+6)],(65,84,95),1,s)
    for x in (84,1085):
        for y in (111,645):
            panel(x,y,30,30,6,(66,83,95),2)
            draw_line(im,[(x+6,y+5),(x+23,y+5)],(126,144,155),1,s)
    for args in ((35,22,329,66,12),(374,22,452,66,14),(836,22,329,66,12),
                 (218,692,764,67,17)):
        panel(*args,(39,53,64),3)
        x,y,w,h,c=args
        panel(x+6,y+6,w-12,h-12,max(5,c-3),(16,27,35),2)
    for x in (30,1156):
        for y in (32,706):
            panel(x,y,15,15,4,(65,80,90),1)
    for x in (171,1029):
        for y in (31,728):
            draw_line(im,[(x,y),(x+18,y)],(30,121,143),2,s)
    for x in (167,998):
        panel(x,700,44,43,8,(30,44,54),2)
        for k in range(3):
            draw_line(im,[(x+8+k*8,731),(x+15+k*8,711)],(57,214,235),2,s)
    return im if native else im.resize((1200,780),Image.Resampling.LANCZOS)

def button():
    s=3
    im=Image.new("RGBA",(208*s,52*s))
    plate(im,octagon(1,5,206,46,10),(23,47,57),bevel=2)
    plate(im,octagon(2,1,204,42,10),(65,82,94),bevel=2)
    plate(im,octagon(8,6,192,31,7),(24,36,46),bevel=1.5)
    draw_line(im,[(15,41),(193,41)],(47,197,221),2)
    return im.resize((416,104),Image.Resampling.LANCZOS)

if __name__=="__main__":
    for i in range(4): floor_tile(i).save(OUT/f"floor_{i}.png")
    for i in range(16): wall_tile(i).save(OUT/f"wall_{i}.png")
    frame().save(OUT/"frame.png")
    frame(native=True).save(OUT/"frame_hd.png")
    button().save(OUT/"button.png")
    print("Metal materials built.")
