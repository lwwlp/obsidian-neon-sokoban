"""Prepare painted Deep Sea Ruins assets from the supplied art sheets."""
from pathlib import Path
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT=Path(__file__).resolve().parents[2]/"assets"
SOURCE=ROOT/"deep_source"
OUT=ROOT/"deep"


def sea_metal(image):
    a=np.asarray(image.convert("RGBA")).astype(float)
    r,g,b=a[:,:,0],a[:,:,1],a[:,:,2]
    lum=.25*r+.55*g+.20*b
    neon=np.clip((b-r-18)/65,0,1)[...,None]
    stone=np.stack((lum*.92+3,lum*1.04+4,lum*1.03+4),axis=2)
    light=np.stack((lum*.35,lum*1.05+8,lum*.99+7),axis=2)
    a[:,:,:3]=np.clip(stone*(1-neon)+light*neon,0,255)
    return Image.fromarray(a.astype("uint8"),"RGBA")


def build():
    OUT.mkdir(parents=True,exist_ok=True)
    atlas=Image.open(SOURCE/"materials.png").convert("RGB")
    w,h=atlas.size
    stone=atlas.crop((3,3,w//2-3,h-3))
    floor=atlas.crop((w//2+4,3,w-4,h-3))
    # Keep a restrained, single-hue floor so crates and goals stand out.
    tile=floor.resize((228,228),Image.Resampling.LANCZOS)
    rgb=np.asarray(tile).astype(float)
    lum=.25*rgb[:,:,0]+.55*rgb[:,:,1]+.20*rgb[:,:,2]
    tint=np.stack((8+lum*.45,20+lum*.65,22+lum*.65),axis=2)
    tile=Image.fromarray(np.clip(tint,0,255).astype("uint8"),"RGB")
    mask=Image.new("L",tile.size)
    ImageDraw.Draw(mask).rounded_rectangle((13,13,214,214),radius=7,fill=230)
    mask=mask.filter(ImageFilter.GaussianBlur(3))
    tile=Image.composite(Image.new("RGB",tile.size,(19,43,45)),tile,mask)
    for i in range(4):
        im=tile
        if i==1: im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        if i==2: im=im.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        if i==3: im=im.transpose(Image.Transpose.ROTATE_180)
        im.save(OUT/f"floor_{i}.png")
    for bits in range(16):
        original=Image.open(ROOT/"metal"/f"wall_square_{bits}.png").convert("RGBA")
        a=np.asarray(original).astype(float)
        base=np.asarray(sea_metal(original)).copy()
        lum=.25*a[:,:,0]+.55*a[:,:,1]+.20*a[:,:,2]
        material=(a[:,:,3]>190)&((a[:,:,2]-a[:,:,0])<30)
        shade=np.clip(lum/65,.38,1.35)
        for variant in range(3):
            rng=random.Random(bits*17+variant*103)
            x=rng.randint(0,stone.width-240); y=rng.randint(0,stone.height-270)
            patch=stone.crop((x,y,x+240,y+270)).resize(original.size,Image.Resampling.LANCZOS)
            rgb=(np.asarray(patch).astype(float)*1.2+5)*shade[:,:,None]
            out=base.copy()
            out[:,:,:3][material]=np.clip(rgb[material],0,255).astype("uint8")
            trim=(a[:,:,3]>190)&(lum>90)&((a[:,:,2]-a[:,:,0])<30)
            bronze=np.stack((lum*1.20+7,lum*.83+3,lum*.44+2),axis=2)
            out[:,:,:3][trim]=np.clip(bronze[trim],0,255).astype("uint8")
            suffix=f"_v{variant}" if variant else ""
            Image.fromarray(out,"RGBA").save(OUT/f"wall_square_{bits}{suffix}.png")
    for name in ("frame.png","frame_hd.png","button.png","target.png"):
        im=sea_metal(Image.open(ROOT/"metal"/name))
        if name.startswith("frame"):
            # Quiet caustics in the empty board surround, leaving HUD panels intact.
            w,h=im.size
            box=tuple(round(v) for v in (w*100/1200,h*125/780,w*1100/1200,h*670/780))
            center=floor.crop((floor.width*.15,floor.height*.15,
                               floor.width*.85,floor.height*.85))
            patch=center.resize((box[2]-box[0],box[3]-box[1]),Image.Resampling.LANCZOS).convert("RGBA")
            im.paste(Image.blend(im.crop(box),patch,.19),box)
        if name=="target.png":
            # The original target is already emerald.
            im=Image.open(ROOT/"metal"/name).convert("RGBA")
        im.save(OUT/name)
    sheet=Image.open(SOURCE/"crates.png").convert("RGBA")
    for name,box in (("blue",(0,0,sheet.width//2,sheet.height)),
                     ("green",(sheet.width//2,0,sheet.width,sheet.height))):
        sprite=sheet.crop(box)
        bounds=sprite.getchannel("A").point(lambda v:255 if v>24 else 0).getbbox()
        if not bounds: raise ValueError("Missing crate transparency")
        sprite=sprite.crop(bounds)
        sprite.thumbnail((286,286),Image.Resampling.LANCZOS)
        canvas=Image.new("RGBA",(300,300))
        canvas.alpha_composite(sprite,((300-sprite.width)//2,(300-sprite.height)//2))
        canvas.save(OUT/f"crystal_{name}.png")


if __name__=="__main__":
    build()
