"""Prepare the four approved piano-white robot sprites from the atlas."""
from pathlib import Path
from PIL import Image, ImageChops, ImageFilter, ImageOps
import pygame as pg

root=Path(__file__).resolve().parents[2]
out=root/"assets"/"piano_white"
out.mkdir(parents=True,exist_ok=True)
atlas=Image.open(root/"assets"/"source"/"piano_white_atlas.png").convert("RGBA")
w,h=atlas.size
for name,col,row in (("down",0,0),("up",1,0),("left",0,1),("right",1,1)):
    im=atlas.crop((col*w//2,row*h//2,(col+1)*w//2,(row+1)*h//2))
    raw=pg.image.frombytes(im.tobytes(),im.size,"RGBA")
    mask=pg.mask.from_surface(raw,threshold=160)
    components=mask.connected_components(1000)
    if not components:
        raise ValueError(f"Missing robot: {name}")
    main=max(components,key=lambda m:m.count())
    clean=main.to_surface(setcolor=(255,255,255,255),unsetcolor=(0,0,0,0))
    clean=Image.frombytes("RGBA",im.size,pg.image.tobytes(clean,"RGBA")).getchannel("A")
    # Retain antialiased edges while discarding detached generation artifacts.
    clean=clean.filter(ImageFilter.MaxFilter(5))
    alpha=im.getchannel("A").point(lambda a:max(0,min(255,round((a-55)*255/140))))
    im.putalpha(ImageChops.multiply(alpha,clean))
    bounds=im.getchannel("A").point(lambda a:255 if a>100 else 0).getbbox()
    l,t,r,b=bounds
    im=im.crop((max(0,l-3),max(0,t-3),min(im.width,r+3),min(im.height,b+3)))
    im=ImageOps.contain(im,(240,244),Image.Resampling.LANCZOS)
    canvas=Image.new("RGBA",(256,264))
    canvas.alpha_composite(im,((256-im.width)//2,256-im.height))
    canvas.save(out/("robot_"+name+".png"))
    print(name,im.size)
