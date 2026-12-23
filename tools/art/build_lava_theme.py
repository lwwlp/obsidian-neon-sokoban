"""Build the Lava Core art variants from the base game assets."""
from pathlib import Path
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[2] / "assets"
OUT = ROOT / "lava"


def warm(image, neon=False, rock=False, seed=0):
    a=np.asarray(image.convert("RGBA")).astype(float)
    r,g,b,alpha=np.moveaxis(a,2,0)
    lum=.25*r+.55*g+.20*b
    cyan=np.clip((b-r-18)/70,0,1) if neon else np.zeros_like(r)
    rng=np.random.default_rng(seed)
    grain=rng.normal(0,2.5,lum.shape) if rock else 0
    if rock:
        cloud=Image.fromarray(rng.integers(0,256,(max(2,image.height//13),
                                     max(2,image.width//13)),dtype=np.uint8))
        grain=grain+(np.asarray(cloud.resize(image.size,Image.Resampling.BICUBIC))-128)*.13
    v=np.maximum(0,lum+grain)
    base=np.stack((v*1.18+5,v*.89+2,v*.78+3),axis=2)
    hot=np.stack((np.minimum(255,lum*2.2+55),lum*.57+28,lum*.12),axis=2)
    rgb=base*(1-cyan[...,None])+hot*cyan[...,None]
    return Image.fromarray(np.dstack((np.clip(rgb,0,255),alpha)).astype("uint8"),"RGBA")


def recolor(image, target):
    # Map saturated colors by luminance, leaving white highlights intact.
    a=np.asarray(image.convert("RGBA")).astype(float)
    rgb=a[:,:,:3]
    hi=rgb.max(axis=2); lo=rgb.min(axis=2)
    sat=np.clip((hi-lo)/65,0,1)[...,None]
    lum=(rgb @ np.array([.24,.56,.20]))[...,None]
    colored=np.clip(lum*np.array(target)[None,None,:]/150,0,255)
    a[:,:,:3]=rgb*(1-sat)+colored*sat
    return Image.fromarray(a.astype("uint8"),"RGBA")


def cracks(image, seed, count, color, strength, border=0):
    rng=random.Random(seed)
    w,h=image.size
    layer=Image.new("RGBA",image.size)
    d=ImageDraw.Draw(layer)
    for _ in range(count):
        x=rng.uniform(border,max(border,w-border)); y=rng.uniform(border,max(border,h-border))
        points=[(x,y)]
        for j in range(rng.randint(3,7)):
            x+=rng.uniform(-w*.12,w*.12); y+=rng.uniform(h*.025,h*.12)
            points.append((x,y))
        d.line(points,fill=(*color,strength),width=max(1,round(w/150)))
        if len(points)>3:
            x,y=points[2]
            d.line([(x,y),(x+w*.09,y+h*.035),(x+w*.14,y+h*.13)],
                   fill=(*color,strength//2),width=max(1,round(w/220)))
    # Wall cracks must stay inside the original silhouette.
    layer.putalpha(Image.composite(layer.getchannel("A"),Image.new("L",image.size),
                                  image.getchannel("A")))
    return Image.alpha_composite(image,layer)


def basalt(image, seed):
    """Add irregular stone facets to the dark portions of a wall tile."""
    a=np.asarray(image.convert("RGBA")).copy()
    h,w=a.shape[:2]
    rng=np.random.default_rng(seed)
    yy,xx=np.mgrid[0:h,0:w].astype(float)
    # Slightly warped Voronoi cells give the rock a chipped surface.
    x=xx+2*np.sin(yy*.15)+1.2*np.sin(yy*.37)
    y=yy+2*np.sin(xx*.13)
    distances=[]
    tones=[]
    for cy in range(-18,h+36,25):
        for cx in range(-18,w+36,25):
            distances.append((x-cx-rng.uniform(-8,8))**2+
                             (y-cy-rng.uniform(-8,8))**2)
            tones.append(rng.uniform(-9,9))
    ds=np.stack(distances)
    nearest=ds.argmin(axis=0)
    two=np.partition(ds,1,axis=0)[:2]
    edge=np.sqrt(two[1])-np.sqrt(two[0])
    variation=np.asarray(tones)[nearest]+rng.normal(0,2,(h,w))
    rgb=a[:,:,:3].astype(float)
    # Preserve the bright neon outline and transparent pixels.
    mask=(a[:,:,3]>200)&(rgb.max(axis=2)<155)
    rgb[mask]+=variation[mask,None]
    seam=(edge<1.8)&mask
    rgb[seam]*=.57
    a[:,:,:3]=np.clip(rgb,0,255).astype("uint8")
    return Image.fromarray(a,"RGBA")


def frame_fissures(image):
    w,h=image.size
    rng=random.Random(984)
    layer=Image.new("RGBA",image.size)
    d=ImageDraw.Draw(layer)
    k=w/1200
    for _ in range(20):
        x=rng.uniform(110,1050); y=rng.uniform(125,600)
        pts=[(round(x*k),round(y*k))]
        for i in range(rng.randint(4,8)):
            x=max(100,min(1100,x+rng.uniform(-14,22)))
            y=min(665,y+rng.uniform(4,13))
            pts.append((round(x*k),round(y*k)))
        d.line(pts,fill=(193,65,22,100),width=max(1,round(k)))
    glow=layer.filter(ImageFilter.GaussianBlur(3*k))
    return Image.alpha_composite(Image.alpha_composite(image,glow),layer)


if __name__ == "__main__":
    OUT.mkdir(parents=True,exist_ok=True)
    metal=ROOT/"metal"
    for i in range(16):
        name=f"wall_square_{i}.png"
        im=warm(Image.open(metal/name),neon=True,rock=True,seed=i)
        im=basalt(im,i)
        im.save(OUT/name)
    for i in range(4):
        name=f"floor_{i}.png"
        im=warm(Image.open(metal/name),seed=i)
        im=cracks(im,18+i,2,(152,57,24),85)
        im.save(OUT/name)
    for name in ("frame.png","frame_hd.png","button.png"):
        im=warm(Image.open(metal/name),neon=True)
        if name.startswith("frame"):
            im=frame_fissures(im)
        im.save(OUT/name)
    recolor(Image.open(metal/"target.png"),(45,225,255)).save(OUT/"target.png")
    crystal=ROOT/"crystal"
    recolor(Image.open(crystal/"crystal_blue.png"),(255,153,32)).save(OUT/"crystal_blue.png")
    recolor(Image.open(crystal/"crystal_green.png"),(42,220,255)).save(OUT/"crystal_green.png")
