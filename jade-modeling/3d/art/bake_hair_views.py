"""Prepare three registered hair paintings with a confidence matte for UV baking."""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


HERE = Path(__file__).parent
FRONT_BOX = (1160, 180, 2680, 1800)
FRONT_SCALE = .6
SIDE_BOX = (251, 42, 551, 401)
BACK_BOX = (739, 42, 1082, 401)
SIDE_X = 916
BACK_X = 1220


def pigment_view(image, mask, radius):
    """Extend boundary pigment a short distance across gaps from skin and fur."""
    confidence = mask.astype(np.float32)
    colors = np.asarray(image.convert("RGB"), dtype=np.float32)
    padded = colors.copy()
    filled = mask.copy()
    for spread, strength in ((radius/2,.83),(radius,.61),(radius*2,.24)):
        support = np.asarray(Image.fromarray(np.uint8(mask)*255).filter(ImageFilter.BoxBlur(spread))) / 255
        extend = ~filled & (support > .08)
        if not extend.any():
            continue
        for c in range(3):
            weighted = Image.fromarray(np.uint8(colors[:,:,c]*mask)).filter(ImageFilter.BoxBlur(spread))
            padded[:,:,c][extend] = np.asarray(weighted)[extend]/support[extend]
        confidence[extend] = strength*np.sqrt(support[extend])
        filled |= extend
    result = np.dstack((np.clip(padded,0,255),confidence*255))
    return Image.fromarray(np.uint8(result))


def design_region(design, box, boundary):
    mask = Image.new("L", design.size)
    ImageDraw.Draw(mask).polygon(boundary, fill=255)
    region = design.crop(box)
    r,g,b,a = np.asarray(region,dtype=float).transpose(2,0,1)
    green = (g >= .91*r) & (g > 1.055*b) & (a > 170)
    return pigment_view(region,green & (np.asarray(mask.crop(box))>0),7)


def bake():
    atlas = Image.open(HERE/"paint.png").convert("RGBA")
    data = json.loads((HERE/"profiles.json").read_bytes())
    front = Image.new("RGBA",(912,972))
    for name in ("hairBack","fringe"):
        part = data["parts"][name]
        x,y,w,h = part["atlas"]
        crop = part["crop"]
        box = (round((crop[0]-FRONT_BOX[0])*FRONT_SCALE), round((crop[1]-FRONT_BOX[1])*FRONT_SCALE))
        layer = atlas.crop((x,y,x+w,y+h))
        size = tuple(round(n*FRONT_SCALE/data["artScale"]) for n in (w,h))
        front.alpha_composite(layer.resize(size,Image.Resampling.LANCZOS), box)
    front = pigment_view(front,np.array(front)[:,:,3]>184,9)
    design = Image.open(HERE/"jade-profil-dos.png").convert("RGBA")
    side = design_region(design,SIDE_BOX,[(248,43),(545,42),(544,397),(448,397),(428,382),
            (415,353),(399,327),(381,310),(379,278),(365,248),(366,220),
            (330,218),(313,216),(340,183),(332,165),(296,180),(251,180)])
    rear = design_region(design,BACK_BOX,[(739,42),(1082,42),(1082,358),
            (1030,358),(1006,365),(985,363),(961,380),(938,379),(914,389),
            (891,381),(871,385),(855,370),(832,374),(813,361),(781,356),(739,358)])
    views = Image.new("RGBA",(1568,972))
    views.paste(front)
    views.paste(side,(SIDE_X,0))
    views.paste(rear,(BACK_X,0))
    views.save(HERE/"hair-views.png",optimize=True)


if __name__ == "__main__":
    bake()
