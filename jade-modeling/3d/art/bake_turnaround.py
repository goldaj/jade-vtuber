"""Bake the three registered paintings onto continuous UV rings in sRGB.

Run with ordinary Python, Pillow and numpy. Blender consumes the result.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image

from body_finish import ARM_PAINT_END, clean_reference_strip, fill_arm_underpaint
from turnaround import PARTS, ROWS, section

HERE=Path(__file__).resolve().parent
FRONT=json.loads((HERE/"profiles.json").read_text(encoding="utf-8-sig"))
MASTER=np.asarray(Image.open(HERE/"paint.png").convert("RGBA"))
DESIGN=np.asarray(Image.open(HERE/"jade-profil-dos.png").convert("RGBA"))
RINGS=["scalp","nape","head","torso","skirt","upperArm.L","upperArm.R","upperLeg.L","upperLeg.R"]
RING_HEIGHTS=[600,256,256,300,330,300,300,480,480]
WIDTH=768
GUTTER=4


def smooth(a,b,x):
    t=np.clip((x-a)/(b-a),0,1)
    return t*t*(3-2*t)


def paint_front(part,x,row):
    p=FRONT["parts"][part]
    xx=p["atlas"][0]+(x-p["crop"][0])*FRONT["artScale"]
    yy=p["atlas"][1]+(row-p["crop"][1])*FRONT["artScale"]
    xx=np.clip(np.rint(xx),p["atlas"][0],p["atlas"][0]+p["atlas"][2]-1).astype(int)
    yy=int(np.clip(np.rint(yy),p["atlas"][1],p["atlas"][1]+p["atlas"][3]-1))
    return MASTER[yy,xx].copy()


def band(name):
    if name.startswith("upperArm"):
        return "arm"
    if name.startswith("upperLeg"):
        return "leg"
    return name


def filled_scanline(view,y,start,end,kind):
    # In the side painting the palm crosses the fabric. Dye that strip with
    # the neighbouring matching fabric before transferring it around the skirt.
    lo,hi=int(round(start)),int(round(end))
    strip=DESIGN[int(np.clip(round(y),0,len(DESIGN)-1)),lo:hi+1].astype(float)
    rr,gg,bb,aa=strip.T
    valid=aa>170
    skin=(rr-gg>12)&(gg-bb>5)&(rr>153)&(rr-bb<112)
    if kind in ("torso","skirt"):
        valid &= ~skin
    elif kind in ("arm","leg") and y<1097:
        valid &= skin
    elif kind=="head":
        # Eyes, lip line and eyebrows are present once, on the frontal mesh.
        # Only warm skin pigment carries around its posterior surface.
        valid &= skin & (rr>180)
        if not valid.any():
            return np.tile((247,214,199),(len(strip),1))
    elif kind=="scalp":
        # Hair sits behind the separately skinned ear. Replace the white
        # fur and skin on the reference with nearby hair pigment.
        valid &= (gg>rr*.92)&(gg>bb*1.12)&~skin
    valid=clean_reference_strip(kind,view,y,lo,strip,valid,skin,section)
    if not valid.any():
        fallback=(157,188,169) if kind in ("torso","skirt") else (249,216,198)
        return np.tile(fallback,(len(strip),1))
    ind=np.arange(len(strip))
    return np.stack([np.interp(ind,ind[valid],strip[valid,i]) for i in range(3)],axis=1)


def sample_strip(strip,frac):
    u=np.clip(frac,0,1)*(len(strip)-1)
    a=np.floor(u).astype(int)
    f=(u-a)[:,None]
    return (1-f)*strip[a]+f*strip[np.minimum(len(strip)-1,a+1)]


def bake():
    atlas=np.zeros((sum(RING_HEIGHTS)+len(RINGS)*GUTTER*2,WIDTH+GUTTER*2,3),dtype=np.uint8)
    cfg={"size":[atlas.shape[1],atlas.shape[0]],"rings":{}}
    angles=np.linspace(0,2*np.pi,WIDTH)
    facing=np.degrees(np.arccos(np.clip(np.cos(angles),-1,1)))
    row0=GUTTER
    for name,height in zip(RINGS,RING_HEIGHTS):
        kind=band(name)
        # The arm hides the far side of the dress. Wrap the back study
        # around that sector, keeping the flowers near the spine round.
        dress = kind in ("torso", "skirt")
        back_u = .5 + .52 * np.tanh(.825 * (angles - np.pi)) if dress else (1 - np.sin(angles)) / 2
        if name=="nape":
            y0,y1=445,1520
        elif name=="scalp":
            y0,y1=265,1607
        else:
            secs=np.array(FRONT["parts"][name]["sections"])
            y0,y1=secs[0,0],secs[-1,0]
            if kind=="arm":
                y1=ARM_PAINT_END
        ring=np.zeros((height,WIDTH,3),dtype=np.uint8)
        for i,row in enumerate(np.linspace(y0,y1,height)):
            if name=="nape":
                # The same uninterrupted sheet crosses the ear roots and
                # nape. Follow the longitudinal brushwork in the back study
                # inside the ears and stop above the garment.
                anchors = np.array([[445,119,870,946],[560,139,865,949],
                                    [720,170,856,955],[925,205,850,963],
                                    [1150,247,844,976],[1320,280,847,987],
                                    [1520,331,844,978]])
                sy,sx0,sx1=(float(np.interp(row,anchors[:,0],anchors[:,k]))
                            for k in (1,2,3))
                f=np.linspace(0,1,WIDTH)
                strand=sample_strip(filled_scanline("back",sy,sx0,sx1,"scalp"),f)
                ring[i]=np.rint(np.clip(strand,0,255)).astype(np.uint8)
                continue
            sy=float(np.interp(row,*np.transpose(ROWS)))
            sx0,sx1,bx0,bx1=section(kind,sy)
            if name in ("upperArm.L","upperLeg.L"):
                bx0,bx1=1824-bx1,1824-bx0
            gy=sy
            # The back hair occludes the upper back of the blouse.
            if kind=="torso" and sy<384:
                # First clear row above the small daisy, below the hair.
                gy=384
            side=sample_strip(filled_scanline("side",sy,sx0,sx1,kind),(1-np.cos(angles))/2)
            if kind=="torso" and sy<380:
                # The upper shirt is overlapped by white-tipped hair in the
                # study. Recover sleeve fabric from its exposed lower area.
                a,b,_,_=section("torso",382)
                clean=sample_strip(filled_scanline("side",382,a,b,"torso"),(1-np.cos(angles))/2)
                t=float(smooth(358,380,sy))
                side=(1-t)*clean+t*side
            if name=="scalp" and 135<sy<208:
                # Continue the hair flow behind the working ear from two
                # unobstructed sections above and below its attachment.
                a,b,_,_=section("scalp",129)
                c,d,_,_=section("scalp",210)
                f=(1-np.cos(angles))/2
                high=sample_strip(filled_scanline("side",129,a,b,"scalp"),f)
                low=sample_strip(filled_scanline("side",210,c,d,"scalp"),f)
                t=(sy-135)/73
                side=(1-t)*high+t*low
            back=sample_strip(filled_scanline("back",gy,bx0,bx1,kind),back_u)
            if name=="scalp":
                # Front paint for the underdrawing is taken from the actual
                # MOC. Separately skinned ears and expression targets sit above.
                r=float(np.interp(row,[234,251,270,310,375,445,525,625,730,870,1000,1285,1607],
                                      [2,99,153,223,310,361,388,390,376,353,329,113,80]))
                x=1920+r*np.sin(angles)
                # Reconstruct the pigment beneath the cropped frontal bangs
                # from adjacent opaque fibres, keeping the layered ink above.
                xx=np.linspace(1508,2303,720)
                pigment=paint_front("fringe",xx,row)
                valid=pigment[:,3]>150
                if row<884 and valid.any():
                    front=np.stack([np.interp(x,xx[valid],pigment[valid,k]) for k in range(3)],axis=1)
                else:
                    front=np.tile([64.,99.,74.],(WIDTH,1))
            else:
                lx=np.interp(row,secs[:,0],secs[:,1])
                rx=np.interp(row,secs[:,0],secs[:,2])
                x=(lx+rx)/2+(rx-lx)/2*np.sin(angles)
                rgba=paint_front(name,x,row).astype(float)
                front=fill_arm_underpaint(rgba) if kind=="arm" else rgba[:,:3]
            # Side and rear paint replace the frontal projection where it
            # would stretch. Transition widths remain narrow at the florals.
            side_w=smooth(39,70,facing)[:,None]
            rear_w=(smooth(66,81,facing) if dress else smooth(112,146,facing))[:,None]
            if name=="head":
                side_w=smooth(30,53,facing)[:,None]
                rear_w=np.zeros_like(side_w)
            pixel=(front*(1-side_w)+side*side_w)*(1-rear_w)+back*rear_w
            ring[i]=np.rint(np.clip(pixel,0,255)).astype(np.uint8)
        atlas[row0-GUTTER:row0+height+GUTTER,:,:]=np.pad(ring,((GUTTER,GUTTER),(GUTTER,GUTTER),(0,0)),mode="edge")
        cfg["rings"][name]=[GUTTER,row0,WIDTH,height,float(y0),float(y1)]
        row0+=height+2*GUTTER
    Image.fromarray(atlas).save(HERE/"turnaround-atlas.jpg",quality=96,subsampling=0)
    (HERE/"turnaround-uv.json").write_text(json.dumps(cfg,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    bake()
