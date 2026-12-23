"""Extract the painted sprites from material_atlas.png."""
from pathlib import Path
from PIL import Image, ImageOps

root=Path(__file__).resolve().parents[2]
out=root/"assets"/"metal"
out.mkdir(parents=True,exist_ok=True)
atlas=Image.open(root/"assets"/"source"/"material_atlas.png").convert("RGBA")
names=("crate","target","robot_down","robot_up","robot_right","robot_left")
for i,name in enumerate(names):
    x,y=i%3*512,i//3*512
    im=atlas.crop((x,y,x+512,y+512))
    alpha=im.getchannel("A")
    box=alpha.point(lambda a: 255 if a>140 else 0).getbbox()
    if not box: raise ValueError(name)
    im.putalpha(alpha.point(lambda a:max(0,min(255,round((a-55)*255/145)))))
    l,t,r,b=box
    im=im.crop((max(0,l-3),max(0,t-3),min(512,r+3),min(512,b+3)))
    if name in ("crate","target"):
        im=im.resize((244,244),Image.Resampling.LANCZOS)
    else:
        im=ImageOps.contain(im,(244,244),Image.Resampling.LANCZOS)
    canvas=Image.new("RGBA",(256,264))
    canvas.alpha_composite(im,((256-im.width)//2,256-im.height))
    canvas.save(out/(name+".png"))
