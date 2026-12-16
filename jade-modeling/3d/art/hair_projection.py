"""Sample the painted strand guides and colour the continuous base at the crown."""
import json
import math
from pathlib import Path

import bpy
import numpy as np



HERE = Path(__file__).parent
PARTS = json.loads((HERE/"profiles.json").read_bytes())["parts"]
FLOOR = max(PARTS[n]["sections"][-1][0] for n in ("upperLeg.L","upperLeg.R"))
UNIT = 1.30/(FLOOR-PARTS["fringe"]["sections"][0][0])


def pixels(image):
    w,h = image.size
    data = np.empty((h,w,4),dtype=np.float32)
    image.pixels.foreach_get(data.ravel())
    return data[::-1]


def sample(image,x,y):
    x = np.clip(x,0,image.shape[1]-1)
    y = np.clip(y,0,image.shape[0]-1)
    i,j = np.floor(x).astype(int),np.floor(y).astype(int)
    fx,fy = (x-i)[...,None],(y-j)[...,None]
    ii,jj = np.minimum(i+1,image.shape[1]-1),np.minimum(j+1,image.shape[0]-1)
    return ((1-fy)*((1-fx)*image[j,i]+fx*image[j,ii])+
            fy*((1-fx)*image[jj,i]+fx*image[jj,ii]))


def crown_colors(angle,row):
    """Continuous field under the locks, converging at the parting point."""
    # Do not project side art across the white fur or the pale front streaks.
    # The canopy below the eye line is the dark lining, visible between tiers.
    t = np.clip((row - 232)/630, 0, 1)
    f = angle + .053 * np.sin(angle*5 + t*2.7) + .049*t
    flow = np.cos(13*f) + .65*np.sin(29*f) + .24*np.cos(66*f - 2*t)
    ridges = .13*flow * np.clip(t*16,0,1)
    light = np.clip((np.cos(angle)+.28)*.83,0,1)
    shade = np.clip(1-t+.36*light,0,1)
    top = np.array([112,148,73])
    base = np.array([34,79,63])
    rgb = base + (top-base)*shade[...,None]**1.48
    rgb += np.array([21,31,9])*light[...,None]
    rgb *= (1+.49*ridges)[..., None]
    root = np.exp(-t*18)
    rgb = rgb*(1-root[...,None]) + np.array([40,81,48])*root[...,None]
    # Keep both arcs of the centre part registered where the fringe takes
    # over from the dome. The crease frames the green shoot, with a second
    # broken, warm stroke running outwards in the direction of growth.
    from hair_sculpt import CAP
    lateral = np.sin(angle)
    x = abs(lateral) * np.interp(row, CAP[:,0], CAP[:,1])
    y = row + lateral * 2.4
    front = np.clip((np.cos(angle)+.035)/.68,0,1)
    front = front * front * (3-2*front)

    def ribbon(height, width, colour, weight):
        q = np.clip((1-np.abs(y-height)/width)*1.48,0,1)
        alpha = (q*q*(3-2*q) * front * weight)[...,None]
        return rgb*(1-alpha)+np.array(colour)*alpha

    # Cool bed below the fork, thin line at the seam.
    arc = 279 + .0086*(x-54)**2
    fade = np.clip((175-x)/87,0,1)
    rgb = ribbon(arc+9, 17, [20,62,54], .82*fade)
    rgb = ribbon(arc+2, 4.5, [24,66,51], .78*fade)
    rgb = ribbon(arc-.2, 2.1, [234,236,163], .70*fade*np.clip((x-6)/26,0,1))
    # Reflected light breaks up into two points under the top edge.
    bloom = 252 + .0034*(x-59)**2
    rise = np.clip((x-4)/31,0,1)*np.clip((167-x)/67,0,1)
    rgb = ribbon(bloom+4.4, 17, [161,183,93], .52*rise)
    rgb = ribbon(bloom-1, 4.9, [241,233,163], .79*rise)
    rgb = ribbon(bloom+7 + 4*np.cos(.064*x), 2.2, [245,241,185], .73*rise)
    return np.clip(rgb/255,0,1)


def crown_paint(surface,rows,mats,data):
    width,height = 1024,432
    v = np.linspace(0,len(rows)-1,height)[:,None]
    u = np.linspace(0,len(rows[0]),width)[None,:]
    ring_rows = np.asarray([[data[i][1] for i in ring] for ring in rows])
    row = sample(np.pad(ring_rows,((0,0),(0,1)),mode="wrap")[...,None], u,v)[...,0]
    pigment = crown_colors(2*math.pi*u/len(rows[0]),row)
    texels = np.ones((height,width,4),dtype=np.float32)
    texels[:,:,:3] = pigment[::-1]
    image = bpy.data.images.new("Jade | calotte peinte",width,height,alpha=False)
    image.pixels.foreach_set(texels.ravel())
    image.file_format = "PNG"
    image.pack()
    material = mats[2].copy()
    material.name = "Jade | implantation de la coiffure"
    next(n for n in material.node_tree.nodes if n.type=="TEX_IMAGE").image = image
    def uv_at(i,j):
        return ((.5+(width-1)*j/len(rows[0]))/width,1-(.5+(height-1)*i/(len(rows)-1))/height)
    for i in range(len(rows)-1):
        for j in range(len(rows[0])):
            k = (j+1)%len(rows[0])
            surface.face((rows[i][j],rows[i+1][j],rows[i+1][k],rows[i][k]),len(mats),
                         [uv_at(i,j),uv_at(i+1,j),uv_at(i+1,j+1),uv_at(i,j+1)])
    return (*mats,material)
