from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
import colorsys

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'assets'/'matrix'
K=3

def poly(d,pts,fill,outline=None,width=1):
    p=[(round(x*K),round(y*K)) for x,y in pts]
    d.polygon(p,fill=fill)
    if outline:d.line(p+[p[0]],fill=outline,width=max(1,round(width*K)),joint='curve')

def line(d,pts,fill,width=1):
    d.line([(round(x*K),round(y*K)) for x,y in pts],fill=fill,width=max(1,round(width*K)),joint='curve')

def circle(d,x,y,r,fill,outline=None,width=1):
    b=(round((x-r)*K),round((y-r)*K),round((x+r)*K),round((y+r)*K))
    d.ellipse(b,fill=fill,outline=outline,width=max(1,round(width*K)) if outline else 1)

def finish(im,size=(152,152)):
    return im.resize(size,Image.Resampling.LANCZOS)

def floor_tile(variant):
    s=152*K; im=Image.new('RGBA',(s,s));d=ImageDraw.Draw(im)
    base=(14+variant,27+variant,38+variant,255)
    d.rectangle((0,0,s-1,s-1),fill=base)
    d.rectangle((1*K,1*K,151*K-1,151*K-1),outline=(31,54,68,255),width=1*K)
    d.rectangle((4*K,4*K,148*K-1,148*K-1),outline=(18,37,50,255),width=1*K)
    d.line([(3*K,5*K),(149*K-1,5*K)],fill=(31,53,66,255),width=1*K)
    # Only a few very faint PCB traces, with most cells kept clean like the sketch.
    if variant==1:
        line(d,[(22,111),(39,111),(48,102),(48,87)],(25,54,66,255),1)
        circle(d,22,111,2,(35,102,120,255))
    elif variant==2:
        line(d,[(101,25),(101,43),(110,52),(128,52)],(25,54,66,255),1)
        circle(d,128,52,2,(35,102,120,255))
    elif variant==3:
        line(d,[(27,42),(42,42),(50,50)],(25,54,66,255),1)
        circle(d,50,50,2,(35,102,120,255))
    return finish(im)

def wall_tile(bits,variant):
    # A square steel block with a narrow cyan rim, drawn per connection mask.
    s=(152*K,172*K);im=Image.new('RGBA',s);d=ImageDraw.Draw(im)
    d.rounded_rectangle((3*K,4*K,149*K,167*K),radius=14*K,
                        fill=(5,12,19,180))
    d.rounded_rectangle((5*K,3*K,147*K,153*K),radius=12*K,
                        fill=(37+variant*2,56+variant*2,68+variant*2,255),
                        outline=(49,108,127,255),width=2*K)
    d.rounded_rectangle((10*K,8*K,142*K,148*K),radius=8*K,
                        fill=(49+variant*2,69+variant*2,82+variant*2,255),
                        outline=(104,149,166,255),width=2*K)
    # Broad inset slab and cut top-left bevel.
    poly(d,[(17,17),(135,17),(135,135),(17,135)],
         (42+variant*2,59+variant*2,72+variant*2,255))
    poly(d,[(17,17),(135,17),(126,25),(25,25),(25,135),(17,135)],
         (78,103,115,255))
    poly(d,[(135,17),(135,135),(17,135),(25,127),(127,127),(127,25)],
         (24,39,51,255))
    d.rounded_rectangle((29*K,29*K,123*K,123*K),radius=5*K,
                        fill=(41+variant*2,58+variant*2,70+variant*2,255),
                        outline=(66,94,108,255),width=1*K)
    # Cyan edge light continues across joined wall cells.
    edges=[(bits&1)==0,(bits&2)==0,(bits&4)==0,(bits&8)==0]
    for active,pts in zip(edges,[
       [(13,9),(139,9)],[(143,13),(143,139)],[(139,144),(13,144)],[(9,139),(9,13)]
    ]):
        line(d,pts,(75,222,240,255) if active else (45,96,111,255),2 if active else 1)
        if active:
            glow=Image.new('RGBA',s)
            gd=ImageDraw.Draw(glow)
            line(gd,pts,(32,188,218,75),7)
            glow=glow.filter(ImageFilter.GaussianBlur(4*K))
            im=Image.alpha_composite(im,glow);d=ImageDraw.Draw(im)
    # Recessed fastening points in a uniform, restrained steel-blue.
    for x,y in [(18,18),(134,18),(18,135),(134,135)]:
        circle(d,x,y,3,(24,39,49,255),(103,142,155,255),1)
        circle(d,x,y,1,(153,190,198,255))
    # Lower return lip provides the small 3-D side face visible in the reference.
    poly(d,[(12,146),(140,146),(136,157),(17,157)],(22,36,47,255),(50,93,108,255),1)
    line(d,[(23,151),(129,151)],(65,197,218,255),1)
    return finish(im,(152,172))

def crate(green=False):
    s=152*K;im=Image.new('RGBA',(s,s));d=ImageDraw.Draw(im)
    if green:
        outer=(29,192,95,255); hi=(125,255,169,255); core=(71,255,129,255)
        dark=(10,39,30,255); inset=(16,64,38,255)
    else:
        outer=(199,104,32,255); hi=(255,193,78,255); core=(255,160,39,255)
        dark=(46,28,16,255); inset=(83,46,20,255)
    d.rounded_rectangle((7*K,6*K,145*K,146*K),radius=13*K,
                        fill=(8,13,19,220),outline=(83,118,133,255),width=3*K)
    d.rounded_rectangle((12*K,11*K,140*K,140*K),radius=10*K,
                        fill=dark,outline=hi,width=4*K)
    # four chamfered luminous brackets around a dark glass center
    d.rounded_rectangle((19*K,18*K,133*K,133*K),radius=8*K,
                        fill=inset,outline=outer,width=4*K)
    d.rounded_rectangle((27*K,27*K,125*K,125*K),radius=5*K,
                        fill=(18,35,32,255) if green else (52,35,20,255),
                        outline=hi,width=3*K)
    poly(d,[(76,39),(112,39),(119,46),(119,106),(112,113),(40,113),
            (33,106),(33,46),(40,39)],
         core,hi,3)
    poly(d,[(76,46),(106,46),(112,52),(112,100),(106,106),(46,106),
            (40,100),(40,52),(46,46)],
         (133,255,157,255) if green else (255,212,118,255),hi,2)
    # square inner power cell echoes the icon in the reference board.
    d.rounded_rectangle((59*K,59*K,93*K,93*K),radius=4*K,
                        fill=(18,82,44,255) if green else (126,61,13,255),
                        outline=hi,width=3*K)
    d.rectangle((68*K,68*K,84*K,84*K),
                fill=(196,255,202,255) if green else (255,240,180,255))
    for x,y in [(18,17),(134,17),(18,135),(134,135)]:
        circle(d,x,y,3,(24,40,47,255),hi,1)
    return finish(im)

def target():
    s=152*K;im=Image.new('RGBA',(s,s));d=ImageDraw.Draw(im)
    g=(40,255,133,255);soft=(38,136,85,255); core=(27,66,43,235)
    d.rounded_rectangle((14*K,14*K,138*K,138*K),radius=11*K,
                        fill=(5,18,18,105),outline=soft,width=2*K)
    # four separate L brackets like the green destinations in the reference.
    for x,y,sx,sy in [(29,29,1,1),(123,29,-1,1),(29,123,1,-1),(123,123,-1,-1)]:
        line(d,[(x,y),(x+sx*25,y)],g,5)
        line(d,[(x,y),(x,y+sy*25)],g,5)
        circle(d,x,y,3,(160,255,191,255))
    d.rounded_rectangle((56*K,56*K,96*K,96*K),radius=5*K,
                        fill=core,outline=g,width=2*K)
    d.rounded_rectangle((67*K,67*K,85*K,85*K),radius=2*K,
                        outline=(130,255,179,255),width=2*K)
    return finish(im)

def recolor_frame():
    # Minimal command surround, leaving the square-grid board as the main focus.
    width,height=1200,780
    frame=Image.new('RGBA',(width,height))
    pix=frame.load()
    for y in range(height):
        for x in range(width):
            dx=(x-width/2)/(width*.75);dy=(y-height*.44)/(height*.85)
            glow=max(0,1-(dx*dx+dy*dy)**.5)
            pix[x,y]=(5+round(3*glow),12+round(9*glow),20+round(13*glow),255)
    d=ImageDraw.Draw(frame)
    d.rectangle((12,12,width-13,height-13),outline=(25,51,65,255),width=2)
    d.line([(24,103),(1176,103)],fill=(37,76,91,255),width=2)
    d.line([(24,106),(238,106)],fill=(70,211,231,255),width=2)
    d.line([(962,106),(1176,106)],fill=(70,211,231,255),width=2)
    # Four restrained corner traces echo the cyan traces inside the map.
    for pts in [
        [(25,141),(25,126),(39,112),(81,112)],
        [(1175,141),(1175,126),(1161,112),(1119,112)],
        [(25,635),(25,654),(42,671),(88,671)],
        [(1175,635),(1175,654),(1158,671),(1112,671)],
    ]:
        d.line(pts,fill=(35,98,117,255),width=2)
        x,y=pts[-1];d.ellipse((x-3,y-3,x+3,y+3),fill=(69,190,211,255))
    d.line([(24,682),(1176,682)],fill=(37,76,91,255),width=2)
    d.line([(24,680),(210,680)],fill=(70,211,231,255),width=2)
    d.line([(990,680),(1176,680)],fill=(70,211,231,255),width=2)
    d.line([(24,752),(1176,752)],fill=(22,47,60,255),width=2)
    return frame

def build():
    OUT.mkdir(parents=True,exist_ok=True)
    for i in range(4):
        floor_tile(i).save(OUT/f'floor_{i}.png')
    for bits in range(16):
        for variant in range(3):
            tag='' if variant==0 else f'_v{variant}'
            wall_tile(bits,variant).save(OUT/f'wall_square_{bits}{tag}.png')
    crate(False).save(OUT/'crystal_blue.png')
    crate(True).save(OUT/'crystal_green.png')
    target().save(OUT/'target.png')
    recolor_frame().save(OUT/'frame.png')
    button=Image.open(ROOT/'assets'/'metal'/'button.png').convert('RGBA')
    # Buttons receive the same cyan family as wall seams and status lights.
    p=button.load()
    for y in range(button.height):
        for x in range(button.width):
            r,g,b,a=p[x,y]
            if a and r>g*1.25 and r>b*1.2:
                v=max(r,g,b);p[x,y]=(round(v*.12),round(v*.78),min(255,round(v*.95)),a)
    button.save(OUT/'button.png')

if __name__=='__main__':
    build()
