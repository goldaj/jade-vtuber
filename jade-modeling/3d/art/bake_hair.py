"""Bake longitudinal hair brushwork from the approved working drawings.

Each strip follows one painted clump from its root to just before its tip.
The ear panels use the uninterrupted fur and ridge of the Live2D piece.
Run with ordinary Python, Pillow and numpy.
"""
from pathlib import Path
import json

import numpy as np
from PIL import Image, ImageDraw
from hair_landmarks import SIDE_LOCKS, TEMPLES, spline
from turnaround import drawing_row, axis, DEPTH_SCALE

HERE = Path(__file__).resolve().parent
WIDTH, HEIGHT, BORDER = 192, 384, 3
# (row in the rear study, left pigment, right pigment) along a particular lock.
LOCKS = [
    [(70, 905, 927), (104, 895, 938), (144, 897, 930), (187, 901, 925),
     (211, 910, 919), (229, 914, 917)],
    [(90, 864, 887), (119, 853, 879), (159, 847, 879), (201, 838, 872),
     (237, 816, 856), (257, 812, 826)],
    [(153, 941, 961), (183, 943, 967), (214, 951, 974), (238, 957, 990),
     (255, 977, 1000), (259, 988, 994)],
    [(187, 864, 887), (222, 856, 882), (249, 841, 873), (273, 822, 857),
     (294, 803, 833), (304, 798, 815)],
    [(235, 909, 926), (262, 897, 930), (285, 894, 926), (302, 914, 937),
     (315, 929, 947), (319, 937, 943)],
    [(278, 853, 871), (303, 840, 861), (321, 829, 857), (333, 816, 838),
     (338, 804, 821)],
]
COUNT = len(LOCKS) + 6


def sample(image, x, y):
    x = np.clip(x, 0, image.shape[1]-1)
    y = np.clip(y, 0, image.shape[0]-1)
    ix, iy = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = (x-ix)[..., None], (y-iy)[..., None]
    row0 = image[iy, ix]*(1-fx) + image[iy, np.minimum(ix+1, image.shape[1]-1)]*fx
    row1 = image[np.minimum(iy+1, image.shape[0]-1), ix]*(1-fx) + image[np.minimum(iy+1, image.shape[0]-1), np.minimum(ix+1, image.shape[1]-1)]*fx
    return row0*(1-fy) + row1*fy


def nearby_paint(image, mask):
    """Continue valid pigment under the UV border using nearest 2-D colour.

    Jump flooding keeps row-to-row registration smooth even when the sprite
    branches into two disconnected ends. Missing alpha never becomes black.
    """
    yy,xx=np.indices(mask.shape)
    sy=np.where(mask,yy,-1)
    sx=np.where(mask,xx,-1)
    cost=np.where(mask,0.,np.inf)
    jump=2**int(np.ceil(np.log2(max(mask.shape))))
    while jump:
        for dy,dx in ((-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1)):
            cy=np.roll(sy,(dy*jump,dx*jump),axis=(0,1))
            cx=np.roll(sx,(dy*jump,dx*jump),axis=(0,1))
            distance=(cy-yy)**2+(cx-xx)**2
            better=(cy>=0)&(distance<cost)
            cost[better]=distance[better]
            sy[better],sx[better]=cy[better],cx[better]
        jump//=2
    return image[sy,sx,:3]


def paint_lock(i, art, atlas, data):
    temple=i>=10
    sign=1 if i in (8,10) else -1
    name="fringe" if temple else ("hair.L" if sign==1 else "hair.R")
    p=data["parts"][name]
    ax,ay,w,h=p["atlas"];cx,cy=p["crop"][:2]
    native=atlas[ay:ay+h,ax:ax+w]
    py,px=np.indices((h,w))
    world_x=sign*(cx+px/data["artScale"]-1920)
    world_y=cy+py/data["artScale"]
    mask=native[:,:,3]>150
    if temple:
        lo=np.interp(world_y,TEMPLES[:,0],TEMPLES[:,1])
        hi=np.interp(world_y,TEMPLES[:,0],TEMPLES[:,2])
        mask &= (world_x>=lo-4)&(world_x<=hi+6)
    else:
        mask &= world_x<np.interp(world_y,[825,901,970],[334,314,356])
    native=nearby_paint(native,mask)
    # Both closed volumes have a dedicated rear/side paint field. The
    # polygons enclose only the appropriate lock in the profile artwork.
    contour=([(342,70),(357,71),(370,86),(381,105),(389,128),(396,155),
              (395,177),(388,196),(373,209),(351,215),(328,216),(319,211),
              (338,202),(349,186),(349,162),(345,127),(343,102)] if temple else
             [(377,200),(389,199),(393,225),(390,249),(381,270),(373,285),
              (357,302),(331,315),(324,317),(333,300),(342,283),(351,269),
              (357,245),(360,226),(357,219)])
    # Keep only hair pigment within that outline, even at the root where a
    # few foreground eyelashes or skin pixels cover the profile drawing.
    left,top=310,63
    side=art[top:325,left:406]
    matte=Image.new("L",(side.shape[1],side.shape[0]))
    ImageDraw.Draw(matte).polygon([(x-left,y-top) for x,y in contour],fill=255)
    rr,gg,bb,aa=side.transpose(2,0,1)
    green=(gg>=rr*.93)&(gg>=bb*1.10)
    ivory=(bb>=rr*.87)&(gg>=rr*.91)&(rr>114)
    valid=(np.asarray(matte)>0)&(aa>176)&(green if temple else (green|ivory))
    side=nearby_paint(side,valid)
    tau=np.linspace(0,np.pi*2,WIDTH)
    across=np.sin(tau);anterior=np.cos(tau)
    # Keep the actual front pigment until the lateral half of the section.
    blend=np.clip((.65-anterior)/.95,0,1)
    blend=(blend**2*(3-2*blend))[:,None]
    rgb=np.zeros((HEIGHT,WIDTH,3))
    for k,t in enumerate(np.linspace(0,1,HEIGHT)):
        if temple:
            y,lo,hi,depth,thick=spline(TEMPLES,t)
            radius=(hi-lo)*.5
            dx=(lo+hi)*.5+radius*across
            d=depth+thick*anterior-.30*radius*across
            rows=np.full(WIDTH,y)
        else:
            y,mid,depth,radius,thick=spline(SIDE_LOCKS,t)
            dx=mid+radius*across
            rows=y-.12*radius*across*t
            d=depth+thick*anterior
        front=sample(native,(1920+sign*dx-cx)*data["artScale"],(rows-cy)*data["artScale"])
        sy=np.array([drawing_row(row) for row in rows])
        xs=np.array([axis(v) for v in sy])-d/DEPTH_SCALE
        profile=sample(side,xs-left,sy-top)
        rgb[k]=(1-blend)*front+blend*profile
    return rgb


def bake():
    art = np.asarray(Image.open(HERE/"jade-profil-dos.png").convert("RGBA"), dtype=float)
    atlas = np.asarray(Image.open(HERE/"paint.png").convert("RGBA"), dtype=float)
    data = json.loads((HERE/"profiles.json").read_text(encoding="utf-8-sig"))
    canvas = Image.new("RGB", ((WIDTH+2*BORDER)*4, (HEIGHT+2*BORDER)*3))
    uu, tt = np.meshgrid(np.linspace(0, 1, WIDTH), np.linspace(0, 1, HEIGHT))
    for i in range(COUNT):
        if i < len(LOCKS):
            sy, lo, hi = np.array(LOCKS[i]).T
            yy = sy[0]+tt*(sy[-1]-sy[0])
            xx = np.interp(yy, sy, lo)*(1-uu)+np.interp(yy, sy, hi)*uu
            rgb = sample(art[:, :, :3], xx, yy)
            alpha = sample(art[:, :, 3:], xx, yy)[:, :, 0]
            good = (alpha > 195) & (rgb[:,:,1] >= rgb[:,:,0]*.89) & (rgb[:,:,1] > rgb[:,:,2]*1.09)
            for row, valid in enumerate(good):
                if valid.any():
                    for c in range(3):
                        rgb[row,:,c] = np.interp(np.arange(WIDTH),np.flatnonzero(valid),rgb[row,valid,c])
            # Dark undercuts and a few fine highlights stay attached to each
            # tapered volume; the broad colour strokes come from Jade's paint.
            edges=(2*uu-1)**2
            fine=np.cos(uu*34+1.6*tt)*.011+np.cos(uu*57-2.2*tt)*.007
            rgb*= (.96-.15*edges+fine)[:,:,None]
        elif i < 8:
            sign = 1 if i == 6 else -1
            p = data["parts"]["ear.L" if sign == 1 else "ear.R"]
            ax, ay, width, height = p["atlas"]
            cx, cy = p["crop"][:2]
            layer = atlas[ay:ay+height, ax:ax+width].copy()
            # Find the ivory fur inside each x-column. The other dark lobes
            # below it belong to the hair and must never be projected on an ear.
            rel = np.array([400, 416, 435, 450, 470, 497, 520, 548, 570, 586, 600, 612])
            high, low = [], []
            for x in rel:
                ix = int(np.clip(round((1920+sign*x-cx)*data["artScale"]), 0, width-1))
                strip = layer[:, ix]
                valid = np.where(strip[:, 3]>170)[0]
                white = np.where((strip[:, 3]>168) & (strip[:, 2]>135) & (strip[:, 2]>.955*strip[:, 1]))[0]
                high.append(valid[0]+1)
                low.append(white[-1]-1 if len(white) else valid[0]+12)
            src_x = 400+208*uu
            xx = (1920+sign*src_x-cx)*data["artScale"]
            top, bottom = np.interp(src_x, rel, high), np.interp(src_x, rel, low)
            yy = top*(1-tt)+bottom*tt
            rgb = sample(layer[:, :, :3], xx, yy)
            # The profile study shows the cool inner folds and the slightly
            # jagged ivory rim behind the green ridge. They belong to the
            # ear itself and continue onto its returning side.
            ex=np.array([393,402,414,427,441,457,471,482])
            upper=np.array([137,141,144,146,147,149,150,151])
            lower=np.array([161,173,181,183,179,174,166,152])
            ear=art[128:192,389:488]
            matte=Image.new("L",(ear.shape[1],ear.shape[0]))
            polygon=[(int(x-389),int(y-128)) for x,y in zip(ex,upper)]
            polygon += [(int(x-389),int(y-128)) for x,y in zip(ex[::-1],lower[::-1])]
            ImageDraw.Draw(matte).polygon(polygon,fill=255)
            clean=nearby_paint(ear,(np.asarray(matte)>0)&(ear[:,:,3]>165))
            sx=393+88*uu
            sy=(1-tt)*np.interp(sx,ex,upper)+tt*np.interp(sx,ex,lower)
            fur=sample(clean,sx-389,sy-128)
            weight=.58*np.clip((tt-.08)/.54,0,1)[:,:,None]
            rgb=rgb*(1-weight)+fur*weight
        else:
            rgb=paint_lock(i,art,atlas,data)
        pixels = np.pad(np.uint8(np.clip(rgb, 0, 255)), ((BORDER,BORDER),(BORDER,BORDER),(0,0)),mode="edge")
        canvas.paste(Image.fromarray(pixels), ((i%4)*(WIDTH+2*BORDER),(i//4)*(HEIGHT+2*BORDER)))
    canvas.save(HERE/"hair-brush.jpg", quality=96, subsampling=0)


if __name__ == "__main__":
    bake()
