"""Pack only the five frontal paint islands that are still used on closed geometry."""
import bpy
import numpy as np


WIDTH, HEIGHT, BORDER = 1072, 1440, 8
ORIGIN = {
    "upperArm.R": (8, 8),
    "upperArm.L": (318, 8),
    "upperLeg.R": (628, 8),
    "upperLeg.L": (856, 8),
    "fringe": (8, 900),
}


def separate_forehead(pixels, data):
    """Clear the flat skin filling two gaps in the native 2D fringe.

    The hair plate includes white and pink underpaint above both brows. On a
    moving lock it would appear in front of the skin and its cast shadow.
    Cut these slivers out in the build buffer, leaving the source untouched.
    """
    ax,ay,w,h = data["parts"]["fringe"]["atlas"]
    rgba = pixels[::-1][ay:ay+h, ax:ax+w]
    y,x = np.ogrid[:h,:w]
    # Rebuild the lateral edges as continuous curves. The original gaps
    # are partly filled with skin and contain horizontal steps at the brow.
    # An outer opaque margin is necessary on both sides of the raised tips.
    raw = rgba.copy()
    row = [316,329,341,353,371,390,409,424,439]
    left = np.interp(y,row,[166,164,162,159,153,145,137,129,119])
    right = np.interp(y,row,[348,349,352,355,362,370,381,394,409])
    outer = np.where(x < 256, left-x, x-right)
    inside = np.where(x < 256, x-174, 338-x)
    slit = np.maximum(outer,inside)
    margin = np.maximum(slit,row[0]-y)
    region = (y>305) & (y<443) & (((x>114)&(x<175)) | ((x>337)&(x<416)))
    coverage = np.clip(.45 + margin/15,0,1)
    rgba[:,:,3][region] = coverage[region]
    # Narrow flecks between the remaining central strokes are occluded by
    # their own 3D return. Let the usual opaque gutter supply green pigment.
    red, green, blue = rgba[:,:,:3].transpose(2,0,1)
    skin = (red > green-.057) | (green-blue < .181)
    repair = (x>130) & (x<385) & (y>294) & (y<433) & skin
    # Carry the neighbouring dark green through the rolled return as
    # well. Altering only the alpha would leave pink vertex colours.
    clean = raw
    clean[:,:,3][repair] = 0
    fix = repair | ((clean[:,:,3] < .85) & region)
    rgba[:,:,:3][fix] = extend_ink(clean)[fix]
    # The fine line just inside the temple tapers before the stroke turns.
    gain = np.clip((y-310)/36,0,1) * np.clip((436-y)/41,0,1)
    blade = np.exp(-((outer-1.6)/1.8)**2) * gain
    rgba[:,:,:3] += (np.array([44,91,49])/255-rgba[:,:,:3])*(.62*blade[...,None])
    # Repaint the two slim roots that used to contain the forehead. Dark
    # tapering creases continue the pigments from the hairline, avoiding
    # the bands left by filling missing underpaint one row at a time.
    for path in (
        [(264,170),(294,166),(318,163),(337,161),(355,156),(370,150),(405,138)],
        [(267,343),(294,346),(315,347),(333,350),(356,357),(386,369),(411,382)],
    ):
        ys,xs = np.transpose(path)
        root = np.interp(y,ys,xs)
        lateral = (x-root)*(1 if root[0,0]<225 else -1)
        fade = np.clip((y-267)/38,0,1)*np.clip((406-y)/40,0,1)
        separation = np.exp(-(lateral / 3.2)**2)
        luminance = np.exp(-((lateral-5.8)/2.9)**2)
        color = np.array([114,153,67])/255 + np.array([.046,.045,.009])*np.sin((x+y*.22)/9)[...,None]
        color -= separation[...,None]*np.array([.189,.166,.032])
        color += luminance[...,None]*np.array([.100,.067,.041])
        cover = np.clip(1.7-np.abs(lateral)/10,0,1) * fade
        rgba[:,:,:3] += (color-rgba[:,:,:3])*cover[...,None]
    # Continue the brush stroke behind the raised S-shaped wisp. This
    # slit was occupied by skin in the flat art, including the pixels
    # used by the rolled edges of two of the free tips.
    knot = np.interp(y,[313,330,342,350,358,368],[297,296,295,294,294,293])
    distance = x-knot
    opacity = np.clip((y-310)/21,0,1)*np.clip((368-y)/9,0,1)
    stroke = np.clip(1.9-abs(distance)/3.45,0,1)*opacity
    green_centre = np.array([59,103,64])/255
    bright = np.array([117,150,76])/255
    hue = bright + (green_centre-bright)*np.exp(-.5*((distance+1)/2.3)**2)[...,None]
    rgba[:,:,:3] += (hue-rgba[:,:,:3])*stroke[...,None]


def extend_ink(rgba):
    """Continue the paint across cut edges for mipmapping without transparent holes."""
    rgb = rgba[:,:,:3].copy()
    solid = rgba[:,:,3] >= .92
    for _ in range(10):
        pad = np.pad(solid, 1)
        v = np.pad(rgb * solid[...,None], ((1,1),(1,1),(0,0)))
        count = (pad[1:-1,:-2].astype(np.int32) + pad[1:-1,2:] +
                 pad[:-2,1:-1] + pad[2:,1:-1])
        new = (count>0)&~solid
        values = v[1:-1,:-2]+v[1:-1,2:]+v[:-2,1:-1]+v[2:,1:-1]
        rgb[new] = values[new]/count[new,None]
        solid |= new
    # Deep gutter texels can only be sampled by small mips.
    rgb[~solid] = np.mean(rgb[solid],axis=0)
    return rgb


def compact_material(materials, pixels, data):
    """All islands retain their original resolution, including the thin fringe tips."""
    atlas = np.ones((HEIGHT,WIDTH,4),dtype=np.float32)
    occupied = np.zeros((HEIGHT,WIDTH),dtype=bool)
    for name,(x,y) in ORIGIN.items():
        ax,ay,w,h = data["parts"][name]["atlas"]
        if min(x,y)<BORDER or x+w+BORDER>WIDTH or y+h+BORDER>HEIGHT:
            raise ValueError(f"{name} exceeds the frontal paint atlas")
        patch = np.s_[y-BORDER:y+h+BORDER,x-BORDER:x+w+BORDER]
        if occupied[patch].any():
            raise ValueError(f"{name} overlaps another painted part")
        occupied[patch] = True
        color = extend_ink(pixels[::-1][ay:ay+h,ax:ax+w])
        if name == "fringe":
            # The crown is a continuous surface. Blend into its own pigment
            # around the parting, where bright clipped texels once floated.
            from fringe_tips import paint_tips
            from hair_projection import crown_colors
            from hair_sculpt import CAP
            paint_tips(atlas,color)
            col,row = data["parts"][name]["crop"][:2]
            row = row + (np.arange(h)[:,None]+.5) / data["artScale"]
            dx = col - 1920 + (np.arange(w)[None,:]+.5) / data["artScale"]
            radius = np.interp(row,CAP[:,0],CAP[:,1])
            angle = np.arcsin(np.clip(dx / radius,-1,1))
            amount = np.clip((row-268)/58,0,1)*np.clip((radius-np.abs(dx))/55,0,1)
            amount = (amount*amount*(3-2*amount))[...,None]
            color = color*amount + crown_colors(angle,row)*(1-amount)
        atlas[patch][:,:,:3] = np.pad(color, ((BORDER,BORDER),(BORDER,BORDER),(0,0)),mode="edge")
    image = bpy.data.images.new("Jade | traits de face", WIDTH, HEIGHT, alpha=False)
    image.pixels.foreach_set(np.ascontiguousarray(atlas[::-1]).ravel())
    image.file_format = "PNG"
    image.pack()
    material = materials[2].copy()
    material.name = "Jade | frange et membres"
    next(n for n in material.node_tree.nodes if n.type=="TEX_IMAGE").image = image
    return (material, *materials[1:])


def remap(name, coords, data):
    x,y = ORIGIN[name]
    ax,ay = data["parts"][name]["atlas"][:2]
    size = data["atlasSize"]
    return [((x+u*size-ax)/WIDTH, 1-(y+(1-v)*size-ay)/HEIGHT) for u,v in coords]
