"""Integrate painted Lava Core textures and sprites into the game assets.

Run build_lava_theme.py first to regenerate the HUD and target variants.
"""
from pathlib import Path
import random
import numpy as np
from PIL import Image, ImageEnhance
from build_lava_theme import warm

ROOT=Path(__file__).resolve().parents[2] / "assets"
OUT=ROOT/"lava"
SOURCE=ROOT/"lava_source"


def build():
    atlas=Image.open(SOURCE/"materials.png").convert("RGB")
    w,h=atlas.size
    rock=atlas.crop((3,3,w//2-3,h-3))
    floor=atlas.crop((w//2+4,3,w-4,h-3))
    for i in range(4):
        tile=floor.transpose((Image.Transpose.FLIP_LEFT_RIGHT if i==1 else
                              Image.Transpose.FLIP_TOP_BOTTOM if i==2 else
                              Image.Transpose.ROTATE_180)) if i else floor
        tile.resize((228,228),Image.Resampling.LANCZOS).save(OUT/f"floor_{i}.png")

    for bits in range(16):
        original=Image.open(ROOT/"metal"/f"wall_square_{bits}.png").convert("RGBA")
        base=warm(original,neon=True)
        a=np.asarray(original).astype(float)
        b=np.asarray(base).copy()
        lum=.25*a[:,:,0]+.55*a[:,:,1]+.20*a[:,:,2]
        # Keep the continuous neon outline and transparent silhouette.
        material=(a[:,:,3]>190)&((a[:,:,2]-a[:,:,0])<30)
        shade=np.clip(lum/65,.38,1.35)
        for variant in range(3):
            rng=random.Random(bits*17+variant*103)
            cw,ch=240,270
            x=rng.randint(0,rock.width-cw); y=rng.randint(0,rock.height-ch)
            patch=rock.crop((x,y,x+cw,y+ch)).resize(original.size,Image.Resampling.LANCZOS)
            rgb=np.asarray(patch).astype(float)
            rgb=(rgb*1.45+9)*shade[:,:,None]
            out=b.copy()
            out[:,:,:3][material]=np.clip(rgb[material],0,255).astype("uint8")
            suffix="" if variant==0 else f"_v{variant}"
            Image.fromarray(out,"RGBA").save(OUT/f"wall_square_{bits}{suffix}.png")

    sheet=Image.open(SOURCE/"crates.png").convert("RGBA")
    for name,box in (("blue",(0,0,sheet.width//2,sheet.height)),
                     ("green",(sheet.width//2,0,sheet.width,sheet.height))):
        sprite=sheet.crop(box)
        alpha=sprite.getchannel("A")
        bounds=alpha.point(lambda v:255 if v>24 else 0).getbbox()
        if not bounds:
            raise ValueError("Crate sheet has no transparent sprites")
        sprite=sprite.crop(bounds)
        sprite.thumbnail((286,286),Image.Resampling.LANCZOS)
        canvas=Image.new("RGBA",(300,300))
        canvas.alpha_composite(sprite,((300-sprite.width)//2,(300-sprite.height)//2))
        canvas.save(OUT/f"crystal_{name}.png")


if __name__=="__main__":
    OUT.mkdir(parents=True,exist_ok=True)
    build()
