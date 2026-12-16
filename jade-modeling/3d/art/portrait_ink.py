"""Author facial accents in drawing units before wrapping them around Jade.

The apertures, expression masks and colour references are taken from Jade's
own Cubism drawings. These curves restore the fine ink that disappears when
a mobile viewer samples an oblique, minified texture.
"""
import numpy as np
from PIL import Image, ImageFilter


def ramp(a, b, x):
    t = np.clip((x-a)/(b-a), 0, 1)
    return t*t*(3-2*t)


def glaze(base, colour, coverage):
    return base + (np.asarray(colour) - base) * np.asarray(coverage)[..., None]


def ellipse(x, y, centre_x, centre_y, radius_x, radius_y, feather=1):
    r = np.hypot((x-centre_x)/radius_x, (y-centre_y)/radius_y)
    return 1 - ramp(1-feather/min(radius_x, radius_y), 1+feather/min(radius_x, radius_y), r)


def coordinates(paint, crop, scale):
    y, x = np.indices((paint.height, paint.width))
    return crop[0] + (x+.5) / scale, crop[1] + (y+.5) / scale


def rgba(rgb, alpha):
    pixels = np.dstack((rgb, alpha))
    return Image.fromarray(np.rint(pixels).clip(0, 255).astype(np.uint8))


def iris(paint, side, crop, scale):
    """Sapphire rim, blue crescent and cyan pools around the native pupil."""
    source = np.asarray(paint, dtype=float)
    x, y = coordinates(paint, crop, scale)
    cx, cy = (2048., 768.) if side == "L" else (1794.5, 770.)
    u, v = (x-cx)/42.5, (y-cy)/50.
    r = np.hypot(u, v)
    # Keep a clean curved boundary between the sapphire cap and the
    # cyan pool. Broad colour falls off on a different arc from the rim.
    arc = v - .29*u*u
    blue = glaze(np.array([12, 31, 125]), [51, 108, 230], ramp(-.98, -.49, v+.07*u))
    blue = glaze(blue, [20, 69, 196], ramp(-.5, -.11, v+.16*u*u))
    sea = glaze(np.array([33, 143, 251]), [26, 221, 255], ramp(-.09,.49,v))
    blue = glaze(blue, sea, ramp(-.157,-.089,arc))
    pool = ellipse(u, v, -.015, .62, .761, .465, .034)
    blue = glaze(blue, [93, 246, 255], .88 * pool)
    blue = glaze(blue, [160, 253, 255], .86 * pool * ramp(.22, .71, v))
    edge = glaze(np.array([11, 23, 86]), [24, 150, 178], ramp(-.18, .98, v))
    blue = glaze(blue, edge, .96 * ramp(.87, .986, r))
    blue = glaze(blue, source[:, :, :3], .30)
    # The reflected sky breaks in a pair of small rising crescents.
    for sign, xshift in [(-1., .013), (1., -.015)]:
        streak = np.hypot((u-xshift)/.766, (v-.577)/.526)
        shine = (1-ramp(.025,.147,abs(streak-1))) * ramp(.41,.70,u*sign)
        blue = glaze(blue, [215, 254, 255], .87*shine*ramp(.125,.45,v)*(1-ramp(.62,.85,v)))
    blue = glaze(blue, [198, 247, 255], .87*ellipse(u,v,-.57,.356,.079,.040,.026))
    blue = glaze(blue, [222, 246, 255], .63*ellipse(u,v,.610,-.116,.075,.038,.024))
    pupil = np.hypot((u + .005)/.24, (v - .053)/.289)
    violet = glaze(np.array([3, 5, 28]), [30, 20, 77], ramp(-.21, .235, v))
    blue = glaze(blue, [8, 10, 52], 1 - ramp(1.02, 1.098, pupil))
    blue = glaze(blue, violet, 1 - ramp(.76, .86, pupil))
    # Retain Jade's asymmetric pair of catchlights and soft lower reflection.
    blue = glaze(blue, [57, 175, 198], .66*ellipse(u, v, .011, .74, .417, .223, .068))
    blue = glaze(blue, [167, 248, 255], ellipse(u, v, .011, .692, .395, .236, .055))
    blue = glaze(blue, [255, 255, 255], ellipse(u, v, .011, .697, .352, .18, .029))
    for a, b, rx, ry in ((-.111 if side == "L" else -.011, -.434, .126, .105),
                         (-.045, -.231, .052, .052),
                         (-.68, -.118 if side == "L" else -.414, .087, .054),
                         (.569, -.073, .045, .031),
                         (-.73, .446, .034, .032)):
        blue = glaze(blue, [191, 247, 255], .28 * ellipse(u, v, a, b, rx*1.52, ry*1.53, .048))
        blue = glaze(blue, [255, 255, 255], ellipse(u, v, a, b, rx, ry, .019))
    return rgba(blue, source[:, :, 3])


def socket_ground(pixels, crop, scale):
    """Continue the white of the eye under the animated outer corner.

    The native sclera and upper lash share one brown wedge where they
    touch. Only the moving layer retains it. Otherwise a second fragment
    becomes visible under the outer canthus during partial closure.
    """
    for sign in (-1, 1):
        radius = (np.arange(pixels.shape[1])+.5)/scale + crop[0]
        u = (radius-1921)*sign
        side = (u>173) & (u<224)
        row = (np.arange(pixels.shape[0])[:,None]+.5)/scale+crop[1]
        rows = (row[:,0]>735) & (row[:,0]<806)
        y = row[rows]
        lateral = u[side][None,:]
        near = np.interp(y,[735,755,770,785,798,806],[181,189,189,181,173,179])
        far = np.interp(y,[735,752,768,786,806],[221,224,220,210,182])
        blend = ramp(near,near+5,lateral) * (1-ramp(far-5,far,lateral))
        blend *= ramp(735,749,y)*(1-ramp(793,806,y))
        # Sample the original bluish shadow and its falloff on each side.
        anchor = round((1921+sign*163-crop[0])*scale-.5)
        white = pixels[rows,anchor,:3][:,None,:]
        region = np.ix_(rows,side)
        before = pixels[region]
        before[:,:,:3] = glaze(before[:,:,:3],white,blend)
        pixels[region] = before


def liner(skin, frame, white, crop, scale):
    """Keep the contact line warm and the lash pigment dark at glancing angles."""
    drawing = np.asarray(skin, dtype=float)
    colour = drawing[:, :, :3]
    light = np.asarray(white.getchannel("A"))
    occupied = light > 126
    last = len(light) - np.argmax(occupied[::-1], axis=0)
    y = np.arange(len(light))[:, None]
    thickness = (y - last) / scale
    lower = np.exp(-((thickness - .32)/1.44)**2) * occupied.any(axis=0)
    colour = glaze(colour, [193, 109, 84], .36 * lower * ramp(94, 122, last/scale))
    result = rgba(colour, drawing[:, :, 3])
    pigment = np.asarray(frame, dtype=float)
    ink = pigment[:, :, :3]
    # The source contains a few grey texels of sclera under the upper lid.
    # Without a rim they show as a bright second line above the open eye.
    edge = ramp(100, 145, ink.mean(axis=2))
    ink = glaze(ink, [43, 26, 28], .89 * edge)
    result.alpha_composite(rgba(ink, pigment[:, :, 3]))
    # Carry dark pigment half a texel beyond the alpha threshold of the
    # drawn liner, avoiding a pale fringe where it crosses the moving iris.
    current = np.asarray(result, dtype=float)
    dark = pigment[:, :, 3] > 120
    at = len(light) - np.argmax(dark[::-1], axis=0)
    distance = (y - at) / scale
    rim = ramp(-7., -3.2, distance) * (1 - ramp(2., 4., distance)) * dark.any(axis=0)
    # The canthus sits on two distinct source layers. Transfer their
    # whole brown return to the moving lid. Let its inner edge turn under
    # the outer lashes, following the lower rim of the original socket.
    x, row = coordinates(frame, crop, scale)
    u = np.abs(x - 1921)
    wing = ramp(183,195,u)
    colour = glaze(current[:, :, :3], [25, 15, 12], .85 * rim * (1-wing))
    guard = ramp(-7., -3.2, distance) * (1 - ramp(-.36, .51, distance))
    alpha = np.maximum(current[:, :, 3], 255 * guard * dark.any(axis=0) * (1-wing))

    # Each lash sweeps away from the lid with a slightly different bend.
    # Replace the small triangular gap at the junction in the open frame.
    upper = np.interp(u, [103,119,132,147,160,169,179,187,196,205,214,220,225,230],
                     [719,714,712,712,713,715,718,721,725,730,736,740,742,741])
    high = ramp(105,119,u)*(1-ramp(1,8,row-upper))
    base = drawing[:, :, :3]
    pigment = glaze(np.array([38,19,14]),[55,30,19],ramp(1,9,row-upper))
    lashes = 1-ramp(-.48,.78,upper-row)
    for start, run, length, radius in ((127,8,11,2.4),(160,13,14,2.75),
                                        (188,10,9,2.3),(206,15,12,2.9)):
        height = np.interp(start, [127,160,188,206], [715,715,723,733])
        t = np.clip((height-row)/length,0,1)
        arc = start + run*t*(1.3-.30*t)
        width = radius*(1-t**1.4)
        weight = (1-ramp(width-.52,width+.61,abs(u-arc))) * (1-ramp(height+1,height+5,row))
        lashes = np.maximum(lashes, weight*ramp(height-length-1,height-length+2,row))
    lashes *= 1-ramp(226,230,u)
    colour = glaze(colour, glaze(base,pigment,lashes), high)
    alpha = np.maximum(alpha, 255*high*lashes)
    ys = [739,743,747,752,757,762,767,772,778,783,789,793]
    inner = np.interp(row,ys,[182,182,183,187,193,196,196,195,193,191,187,184])
    outer = np.interp(row,ys,[230,230,226,222,218,214,211,208,203,198,190,184])
    arc = np.interp(u, [187,195,205,212,221,230], [746,752,758,757,749,741])
    light = ramp(-3.2,5.4,row-arc)
    pigment = glaze(np.array([42,19,14]), [134,72,37], light)
    pigment = glaze(pigment,[163,86,44], .72*ellipse(u,row,206,772,7,13,5))
    pigment = glaze(pigment,[181,102,64], .79*ramp(776,793,row))
    pigment = glaze(pigment,[73,35,23], .68*ramp(outer-4,outer,u))
    pigment = glaze(pigment,[50,23,14], .6*(1-ramp(inner+.1,inner+3.1,u)))
    # Keep one texel of matching pigment behind the moving boundary.
    region = ramp(179,194,u)*ramp(2,7,row-upper)*(1-ramp(791,801,row))
    coverage = ramp(inner-1,inner+1,u)
    paint = glaze(pigment,base,ramp(outer-1.6,outer+1.6,u))
    colour = glaze(colour, paint, region*ramp(inner-3.5,inner-1,u))
    alpha += (255*coverage-alpha)*region
    return rgba(colour, alpha)


def closed_lash(paint, scale):
    """Keep the original closed sprite, with a continuous anti-aliased edge."""
    drawing = np.asarray(paint, dtype=float)
    source = paint.getchannel("A")
    fine = np.asarray(source.filter(ImageFilter.GaussianBlur(1.6*scale)))
    broad = np.asarray(source.filter(ImageFilter.GaussianBlur(4.5*scale)))
    alpha = 255 * ramp(131, 247, .18*fine + .82*broad)
    # Brown skin mixed into partially clear texels makes a speckled edge
    # when the mobile material cuts out the lash at full contact.
    ink = glaze(np.array([32, 18, 14]), np.minimum(drawing[:, :, :3], [75, 58, 45]),
                .65 * ramp(176, 254, drawing[:, :, 3]))
    return rgba(ink, alpha)


def brow(paint, fringe, scale):
    """Keep the original stroke but let the colour of the fringe show through."""
    drawing = np.asarray(paint, dtype=float)
    coverage = np.asarray(fringe.getchannel("A").filter(ImageFilter.GaussianBlur(2*scale))) / 255.
    # A strand can carry a pale glint. Use only its coverage so that the
    # glint cannot be mistaken for a gap in the middle of the brow.
    colour = glaze(drawing[:, :, :3], [91, 126, 67], .32 * coverage)
    # Never spread the brow's transparency beyond its own painted boundary.
    opacity = ramp(25, 205, drawing[:,:,3])
    return rgba(colour, 255 * opacity * (1 - .052 * coverage))


def resting_lip(paint, skin, crop, scale):
    """Tapered contact line across the original 74-unit smile."""
    x, y = coordinates(paint, crop, scale)
    t = (x - 1921.5) / 37.5
    side = np.abs(t)
    line = 931 - 7.4*t*t - 1.45*t**4
    distance = np.hypot(np.maximum(0, side-1)*37.5, y-line)
    width = 1.01 + .92*ramp(.59, .97, side)
    pigmentation = glaze(np.array([211, 140, 113]), [66, 42, 33], ramp(.52, 1., side))
    base = np.asarray(skin, dtype=float)[:, :, :3]
    tint = .28 * np.exp(-((y-line-3)/4.3)**2) * (1-ramp(.7,1.,side))
    lip = glaze(base, [245, 143, 111], tint)
    edge = (1-ramp(2.4,5.3,distance)) * ramp(.08,.70,side)
    lip = glaze(lip, [255,255,254], .66 * edge)
    ink = (1-ramp(width-.62, width+.61, distance)) * (1-ramp(.98,1.05,side))
    ink *= .28 + .72*ramp(.044, .55, side)
    lip = glaze(lip, pigmentation, ink)
    lip = glaze(lip, [255, 255, 252], ellipse(x, y, 1922, 936.6, 4.1, 2.25, .88))
    # Retain a skin guard around the stroke for the AR material's alpha test.
    return rgba(lip, np.asarray(paint)[:, :, 3])


def open_lip(paint, crop, scale):
    """Colour the curved opening. Its mesh, not a minified mask, closes the lips."""
    x, y = coordinates(paint, crop, scale)
    surface = np.asarray(paint, dtype=float)
    t, v = (x - 1922.5)/36.5, (y - 927)/38.5
    pigment = glaze(np.array([115, 46, 59]), [198, 83, 91], ramp(.16, .78, v))
    tongue = ellipse(t, v, .095, .95, .95, .57, .036)
    pink = glaze(np.array([231, 122, 122]), [255, 172, 149], ramp(.42, .94, v))
    pigment = glaze(pigment, pink, tongue)
    teeth = (1 - ramp(.185, .231, v - .26*t*t)) * (1 - ramp(.756, .859, np.abs(t)))
    teeth *= ramp(.03, .109, v - .25*t*t)
    pigment = glaze(pigment, [255, 251, 240], teeth)
    pigment = glaze(pigment, surface[:, :, :3], .21*ramp(64,230,surface[:,:,3]))
    # Extend the tones beyond the aperture. At very small openings, the
    # filtering footprint includes many texels above and below the mouth.
    return rgba(pigment, np.full(pigment.shape[:2],255))
