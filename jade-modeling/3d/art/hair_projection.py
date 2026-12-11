"""Bake registered front, profile and rear pigment onto individual swept locks.

The resulting material uses one ordinary UV image. It needs no viewer shader
or camera position and follows the rig in Blender and glTF.
"""
import json
import math
from pathlib import Path

import bpy
import numpy as np

from turnaround import DEPTH_SCALE, ROWS


HERE = Path(__file__).parent
PARTS = json.loads((HERE/"profiles.json").read_bytes())["parts"]
FLOOR = max(PARTS[n]["sections"][-1][0] for n in ("upperLeg.L","upperLeg.R"))
UNIT = 1.30/(FLOOR-PARTS["fringe"]["sections"][0][0])
WIDTH, HEIGHT, BORDER, COLUMNS = 160, 272, 4, 8
PATCH_W, PATCH_H = WIDTH+2*BORDER, HEIGHT+2*BORDER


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


class HairProjection:
    def __init__(self,mats):
        self.mats = mats
        image = bpy.data.images.load(str(HERE/"hair-views.png"))
        self.views = pixels(image)
        bpy.data.images.remove(image)
        source = next(n.image for n in mats[-1].node_tree.nodes if n.type=="TEX_IMAGE")
        self.brush = pixels(source)
        self.patches = []
        self.faces = []

    def swatch(self, points, uv, phi, width=WIDTH, height=HEIGHT, wraps=False):
        # Mesh rows follow the lock and columns go around its closed section.
        n,m,_ = points.shape
        xx,yy = np.meshgrid(np.linspace(0,m,width),np.linspace(0,n-1,height))
        p = sample(np.concatenate((points,points[:,:1]),axis=1),xx,yy)
        edge = uv[:,:1].copy()
        if wraps:
            edge[:,:,0] = 2*uv[:,-1:,0]-uv[:,-2:-1,0]
        fallback_uv = sample(np.concatenate((uv,edge),axis=1),xx,yy)
        x,row,d = p.transpose(2,0,1)
        normal = np.cross(np.gradient(p,axis=0),np.gradient(p,axis=1))
        normal *= np.sign(np.sum(normal*(p-p.mean(axis=1,keepdims=True)),axis=2,keepdims=True))
        normal /= np.maximum(1e-8,np.linalg.norm(normal,axis=2,keepdims=True))
        nx,_,nd = normal.transpose(2,0,1)
        ny = np.interp(row,*np.transpose(ROWS))
        axis = np.interp(ny,[14,230,380,475,700,844,1100,1165],[352,350,357,358,360,372,382,382])
        side_x = axis-d/DEPTH_SCALE
        rear_x = 912-(x-1920)/DEPTH_SCALE
        # Coordinates agree with bake_hair_views. Clamp each painting locally
        # to keep an out-of-view sample out of its neighbour in the atlas.
        a = sample(self.views,np.clip((x-1160)*.6,0,911),np.clip((row-180)*.6,0,971))
        b = sample(self.views,916+np.clip(side_x-251,0,299),np.clip(ny-42,0,358))
        c = sample(self.views,1220+np.clip(rear_x-739,0,342),np.clip(ny-42,0,358))
        radians = np.radians(phi)
        cosine,sine = np.cos(radians),np.abs(np.sin(radians))
        direction = np.stack((np.maximum(0,nd+.18+.12*cosine),
                              .15+.87*np.abs(nx)+.13*sine,
                              np.maximum(0,-nd+.17-.10*cosine)),axis=-1)**4
        direction /= np.maximum(1e-7,direction.sum(axis=2,keepdims=True))
        sources = np.stack((a,b,c),axis=2)
        weight = direction*sources[:,:,:,3]
        brush = sample(self.brush,fallback_uv[:,:,0]*self.brush.shape[1]-.5,
                       (1-fallback_uv[:,:,1])*self.brush.shape[0]-.5)
        pigment = np.sum(sources[:,:,:,:3]*weight[:,:,:,None],axis=2)
        # Prefer observed pigment. Inside an occluded strip retain the
        # artist's longitudinal brush rather than borrowing skin or sleeve.
        total = weight.sum(axis=2,keepdims=True)
        confidence = np.minimum(1,total*1.35)
        return confidence*pigment/np.maximum(total,1e-7)+(1-confidence)*brush[:,:,:3]

    def join(self,surface,rows,paint,phi):
        """Register a set of rings, create its faces, then defer UV atlas packing."""
        ids = np.asarray(rows)
        coords = np.array([[surface.points[i] for i in ring] for ring in rows])
        coords = np.stack((1920+coords[:,:,0]/UNIT,FLOOR-coords[:,:,2]/UNIT,-coords[:,:,1]/UNIT),axis=-1)
        uv = np.array([[paint[i] for i in ring] for ring in rows])
        patch = len(self.patches)
        self.patches.append(self.swatch(coords,uv,phi))
        n,m = ids.shape
        for i in range(n-1):
            for j in range(m):
                k = (j+1)%m
                indices = (ids[i,j],ids[i+1,j],ids[i+1,k],ids[i,k])
                coords_uv = ((j/m,i/(n-1)),(j/m,(i+1)/(n-1)),
                             ((j+1)/m,(i+1)/(n-1)),((j+1)/m,i/(n-1)))
                self.faces.append((surface,len(surface.faces),patch,coords_uv))
                surface.face(indices,len(self.mats))
        for ring in (rows[0][::-1],rows[-1]):
            surface.face(ring,len(self.mats)-1,[paint[i] for i in ring])

    def materials(self):
        height = math.ceil(len(self.patches)/COLUMNS)*PATCH_H
        width = COLUMNS*PATCH_W
        atlas = np.ones((height,width,4),dtype=np.float32)
        for i,patch in enumerate(self.patches):
            x,y = (i%COLUMNS)*PATCH_W,(i//COLUMNS)*PATCH_H
            atlas[y:y+PATCH_H,x:x+PATCH_W,:3] = np.pad(
                patch,((BORDER,BORDER),(BORDER,BORDER),(0,0)),mode="edge")
        for surface,index,patch,coords_uv in self.faces:
            x,y = (patch%COLUMNS)*PATCH_W+BORDER,(patch//COLUMNS)*PATCH_H+BORDER
            surface.face_uv[index] = [((x+.5+u*(WIDTH-1))/width,1-(y+.5+v*(HEIGHT-1))/height)
                                      for u,v in coords_uv]
        image = bpy.data.images.new("Jade | peinture des volumes",width,height,alpha=False)
        image.pixels.foreach_set(np.ascontiguousarray(atlas[::-1]).ravel())
        image.file_format = "PNG"
        image.pack()
        material = self.mats[2].copy()
        material.name = "Jade | chevelure peinte des trois vues"
        next(n for n in material.node_tree.nodes if n.type=="TEX_IMAGE").image = image
        return (*self.mats,material)


def crown_paint(surface,rows,mats,turn_uv,data):
    width,height = 1280,480
    proj = HairProjection(mats)
    xyz = np.asarray(surface.points)[rows]
    points = np.stack((1920+xyz[:,:,0]/UNIT,FLOOR-xyz[:,:,2]/UNIT,-xyz[:,:,1]/UNIT),axis=-1)
    uv = np.array([[turn_uv("scalp",*data[i]) for i in ring] for ring in rows])
    pigment = proj.swatch(points,uv,np.linspace(0,360,width),width,height,wraps=True)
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
