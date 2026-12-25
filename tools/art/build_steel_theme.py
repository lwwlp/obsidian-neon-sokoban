from pathlib import Path
from PIL import Image,ImageDraw,ImageFilter
import math

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'assets'/'steel'
K=3

def pt(x,y):return round(x*K),round(y*K)
def line(d,pts,c,w=1):
    d.line([pt(x,y) for x,y in pts],fill=c,width=max(1,round(w*K)),joint='curve')
def poly(d,pts,c,outline=None,w=1):
    p=[pt(x,y) for x,y in pts];d.polygon(p,fill=c)
    if outline:d.line(p+[p[0]],fill=outline,width=max(1,round(w*K)),joint='curve')
def finish(im,size=(152,152)):return im.resize(size,Image.Resampling.LANCZOS)

def floor(i):
    im=Image.new('RGBA',(152*K,152*K));d=ImageDraw.Draw(im)
    shade=i*2
    d.rectangle((0,0,152*K,152*K),fill=(24+shade,30+shade,38+shade,255))
    d.rectangle((2*K,2*K,150*K-1,150*K-1),outline=(37,44,53,255),width=1*K)
    d.line([(2*K,3*K),(150*K-1,3*K)],fill=(42,49,58,255),width=1*K)
    # Rare, almost hidden workshop floor scuffs.
    if i==1:line(d,[(28,112),(43,112),(49,106)],(31,40,48,255),1)
    if i==2:line(d,[(108,44),(118,44),(123,49)],(31,40,48,255),1)
    if i==3:d.ellipse((112*K,112*K,114*K,114*K),fill=(46,56,64,255))
    return finish(im)

def wall(bits,variant):
    im=Image.new('RGBA',(152*K,172*K));d=ImageDraw.Draw(im)
    delta=variant*2
    # Grounding shadow and thick steel body.
    d.rounded_rectangle((4*K,7*K,148*K,166*K),radius=14*K,fill=(4,7,10,170))
    d.rounded_rectangle((4*K,3*K,148*K,156*K),radius=13*K,
                        fill=(51+delta,59+delta,68+delta,255),
                        outline=(92,103,115,255),width=2*K)
    d.rounded_rectangle((9*K,8*K,143*K,150*K),radius=10*K,
                        fill=(78+delta,87+delta,98+delta,255),
                        outline=(128,139,151,255),width=2*K)
    # Wide upper-left chamfer and shaded lower-right bevel mimic molded steel.
    poly(d,[(16,15),(136,15),(128,24),(24,24),(24,139),(16,139)],
         (137,148,160,255))
    poly(d,[(136,15),(136,139),(16,139),(24,131),(128,131),(128,24)],
         (41,48,57,255))
    d.rounded_rectangle((28*K,28*K,124*K,127*K),radius=7*K,
                        fill=(62+delta,71+delta,81+delta,255),
                        outline=(93,103,115,255),width=1*K)
    # Small recessed rectangular slot visible on every block face.
    d.rounded_rectangle((58*K,39*K,94*K,49*K),radius=4*K,
                        fill=(40,46,54,255),outline=(99,109,121,255),width=2*K)
    line(d,[(65,42),(87,42)],(125,135,146,255),1)
    # Corner hardware.
    for x,y in [(20,20),(132,20),(20,135),(132,135)]:
        r=3*K;d.ellipse(((x-3)*K,(y-3)*K,(x+3)*K,(y+3)*K),
                        fill=(38,44,52,255),outline=(141,150,160,255),width=1*K)
        d.ellipse(((x-1)*K,(y-1)*K,(x+1)*K,(y+1)*K),fill=(182,190,198,255))
    # Very dark seams on joined sides keep the grid square and continuous.
    joins=[bool(bits&1),bool(bits&2),bool(bits&4),bool(bits&8)]
    if joins[0]:line(d,[(17,5),(135,5)],(50,58,67,255),2)
    if joins[1]:line(d,[(145,17),(145,141)],(47,55,64,255),2)
    if joins[2]:line(d,[(17,153),(135,153)],(45,52,61,255),2)
    if joins[3]:line(d,[(7,17),(7,141)],(49,57,66,255),2)
    # Lower lip is a compact cast shadow, not a bright light strip.
    poly(d,[(11,148),(141,148),(136,158),(16,158)],(33,39,47,255),(75,84,95,255),1)
    return finish(im,(152,172))

def crate(on_goal=False):
    im=Image.new('RGBA',(152*K,152*K));d=ImageDraw.Draw(im)
    if on_goal:
        dark=(13,50,39,255); edge=(53,223,157,255); light=(134,255,199,255)
        panel=(35,133,93,255); core=(21,79,57,255)
    else:
        dark=(53,32,32,255); edge=(255,132,106,255); light=(255,190,158,255)
        panel=(172,69,59,255); core=(108,44,41,255)
    # Ground shadow, thick case, top and side bevels.
    d.rounded_rectangle((17*K,18*K,137*K,139*K),radius=11*K,fill=(5,8,11,170))
    d.rounded_rectangle((13*K,11*K,137*K,133*K),radius=10*K,
                        fill=(35,39,46,255),outline=(120,129,140,255),width=3*K)
    poly(d,[(20,18),(130,18),(122,27),(28,27),(28,119),(20,119)],(145,153,161,255))
    poly(d,[(130,18),(130,119),(20,119),(28,111),(122,111),(122,27)],(42,47,55,255))
    d.rounded_rectangle((27*K,25*K,123*K,119*K),radius=6*K,
                        fill=panel,outline=edge,width=4*K)
    # Recessed diagonal hatch marks on coral crates, clear at small sizes.
    if not on_goal:
        d.rounded_rectangle((37*K,35*K,113*K,109*K),radius=4*K,
                            fill=(191,78,65,255),outline=(245,142,117,255),width=2*K)
        xlo,xhi,ylo,yhi=41,109,39,105
        for total in range(xlo+ylo,xhi+yhi+1,13):
            points=[]
            for x,y in [(xlo,total-xlo),(xhi,total-xhi),
                        (total-ylo,ylo),(total-yhi,yhi)]:
                if xlo<=x<=xhi and ylo<=y<=yhi and (x,y) not in points:
                    points.append((x,y))
            if len(points)>=2:
                a,b=points[:2]
                line(d,[a,b],(112,50,47,255),5)
                line(d,[(a[0],a[1]-1),(b[0],b[1]-1)],(229,121,101,255),1)
    else:
        d.rounded_rectangle((37*K,35*K,113*K,109*K),radius=4*K,
                            fill=core,outline=light,width=2*K)
        # Broad mint check mark stays legible at the game's tile scale.
        line(d,[(49,72),(65,87),(101,52)],(13,87,60,255),13)
        line(d,[(49,69),(65,84),(101,49)],light,8)
    for x,y in [(20,18),(130,18),(20,126),(130,126)]:
        d.ellipse(((x-3)*K,(y-3)*K,(x+3)*K,(y+3)*K),
                  fill=(29,35,42,255),outline=edge,width=1*K)
    return finish(im)

def target():
    im=Image.new('RGBA',(152*K,152*K));d=ImageDraw.Draw(im)
    green=(91,232,177,235); dim=(53,146,119,185)
    # Thin mint reticle and plus sign over the dark cell.
    cx=cy=76
    d.ellipse((39*K,39*K,113*K,113*K),outline=dim,width=2*K)
    d.ellipse((47*K,47*K,105*K,105*K),outline=green,width=2*K)
    line(d,[(cx,29),(cx,57)],green,2)
    line(d,[(cx,95),(cx,123)],green,2)
    line(d,[(29,cy),(57,cy)],green,2)
    line(d,[(95,cy),(123,cy)],green,2)
    d.ellipse((67*K,67*K,85*K,85*K),outline=green,width=2*K)
    d.ellipse((73*K,73*K,79*K,79*K),fill=(140,255,204,255))
    for a in (0,90,180,270):
        pass
    return finish(im)

def frame():
    w,h=1200,780
    im=Image.new('RGBA',(w,h));p=im.load()
    for y in range(h):
        for x in range(w):
            glow=max(0,1-math.sqrt(((x-w/2)/(w*.8))**2+((y-h*.45)/(h*.9))**2))
            p[x,y]=(13+round(7*glow),18+round(9*glow),24+round(12*glow),255)
    d=ImageDraw.Draw(im)
    d.rectangle((12,12,w-13,h-13),outline=(52,64,76,255),width=3)
    d.line([(24,100),(1176,100)],fill=(51,66,77,255),width=2)
    d.line([(24,103),(230,103)],fill=(96,230,184,255),width=2)
    d.line([(970,103),(1176,103)],fill=(96,230,184,255),width=2)
    d.line([(24,683),(1176,683)],fill=(49,63,74,255),width=2)
    d.line([(24,681),(205,681)],fill=(96,230,184,255),width=2)
    d.line([(995,681),(1176,681)],fill=(96,230,184,255),width=2)
    for pts in [[(24,142),(24,122),(42,105),(80,105)],
                [(1176,142),(1176,122),(1158,105),(1120,105)],
                [(24,637),(24,661),(43,679),(84,679)],
                [(1176,637),(1176,661),(1157,679),(1116,679)]]:
        d.line(pts,fill=(63,91,108,255),width=2)
    return im

def buttons():
    im=Image.new('RGBA',(416,104),(0,0,0,0));d=ImageDraw.Draw(im)
    d.rounded_rectangle((2,7,414,101),radius=18,fill=(11,16,22,255),outline=(83,97,111,255),width=3)
    d.rounded_rectangle((9,10,407,91),radius=14,fill=(42,50,60,255),outline=(116,130,143,255),width=3)
    d.line([(24,17),(392,17)],fill=(165,177,187,255),width=3)
    d.line([(23,86),(393,86)],fill=(24,30,38,255),width=5)
    return im

def build():
    OUT.mkdir(parents=True,exist_ok=True)
    for i in range(4):floor(i).save(OUT/f'floor_{i}.png')
    for bits in range(16):
        for variant in range(3):
            tag='' if not variant else f'_v{variant}'
            wall(bits,variant).save(OUT/f'wall_square_{bits}{tag}.png')
    crate(False).save(OUT/'crystal_blue.png')
    crate(True).save(OUT/'crystal_green.png')
    target().save(OUT/'target.png')
    frame().save(OUT/'frame.png')
    buttons().save(OUT/'button.png')

if __name__=='__main__':build()
