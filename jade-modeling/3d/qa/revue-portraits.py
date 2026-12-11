"""Compare the approved art and two independently imported GLBs in the same poses."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps


ROOT = Path(__file__).resolve().parents[2]
PAPER = "#f6f0e9"
INK = "#263c31"


def font(size):
    for candidate in ("segoeui.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def on_paper(image):
    if "A" in image.getbands():
        background = Image.new("RGB", image.size, PAPER)
        background.paste(image, mask=image.getchannel("A"))
        return background
    return image.convert("RGB")


def crop(image, box, size):
    return on_paper(image).transform(size, Image.Transform.EXTENT, box, Image.Resampling.BICUBIC,
                                     fillcolor=PAPER)


def portrait_eyes(image):
    pixels = np.asarray(on_paper(image), dtype=np.int16)
    r, g, b = pixels.transpose(2, 0, 1)
    rows = np.indices(r.shape)[0]
    blue = (b > 145) & (b-r > 65) & (g-r > 15) & (b-g > 8)
    blue &= (rows > .19*image.height) & (rows < .58*image.height)
    columns = np.flatnonzero(blue.sum(axis=0) >= 2)
    runs = np.split(columns, np.flatnonzero(np.diff(columns) > 3)+1)
    runs = sorted((run for run in runs if run.size), key=lambda x: -int(blue[:, x].sum()))[:2]
    if len(runs) != 2:
        raise ValueError("Both blue irises must be visible in the portrait")
    eyes = []
    for run in sorted(runs, key=lambda x: x[0]):
        y, x = np.where(blue[:, run])
        eyes.append((float(run[x].mean()), float(y.mean()), int(run[-1]-run[0]+1), len(x)))
    return eyes


def portrait_comparison(image):
    eyes = portrait_eyes(image)
    ipd = eyes[1][0]-eyes[0][0]
    eye_y = (eyes[0][1]+eyes[1][1])/2
    center = image.width/2
    # On a turned head, measure the long dark-green hair on either side of the
    # fixed torso centre. Leave a central band free of collar and chest print.
    rgb = np.asarray(on_paper(image), dtype=np.int16)
    r, g, b = rgb.transpose(2, 0, 1)
    y, x = np.indices(r.shape)
    hair = (g-r > 3) & (g-b > 32) & (b < 160)
    hair &= (y > eye_y+1.50*ipd) & (y < eye_y+2.60*ipd) & (abs(x-center) > .70*ipd)
    sides = [int(np.count_nonzero(hair & compare)) for compare in (x < center, x >= center)]
    return {
        "iris_width_far_near_ratio": round(min(e[2] for e in eyes)/max(e[2] for e in eyes), 3),
        "less_populated_side_hair_percent": round(100*min(sides)/sum(sides), 1) if sum(sides) else None,
    }, (center, eye_y, ipd)


def paint_header(draw, texts, width):
    for column, title in enumerate(texts):
        draw.text((column*width+20, 12), title, font=font(23), fill=INK)


def face_patches(image):
    left,right=portrait_eyes(image)
    cx,cy=(left[0]+right[0])/2,(left[1]+right[1])/2
    ipd=right[0]-left[0]
    regions={"face":(-.85,-.30,.85,.82), "fringe":(-.85,-1.45,.85,-.33),
             "eyes":(-.88,-.36,.88,.25), "nose":(-.22,.13,.22,.48), "mouth":(-.43,.44,.43,.83)}
    return {name:np.asarray(crop(image,(cx+a*ipd,cy+b*ipd,cx+c*ipd,cy+d*ipd),(340,224)),dtype=np.int16)
            for name,(a,b,c,d) in regions.items()}


def head_board(ref, before, after, out):
    approved = Image.open(ROOT/"reports/Jade_cible_dessinee_trois_quarts_depuis_develop.png")
    left = approved.crop((0, 0, approved.width//2, approved.height))
    right = approved.crop((approved.width//2, 0, approved.width, approved.height))
    rows = (("Face", ref, "face.png"), ("Tête vers la gauche", left, "probes/tourne-gauche.png"),
            ("Tête vers la droite", right, "probes/tourne-droite.png"))
    width, height = 472, 485
    board = Image.new("RGB", (3*width, 50+3*(height+33)), "#faf7f1")
    draw = ImageDraw.Draw(board)
    paint_header(draw, ("Référence approuvée", "GLB avant", "GLB candidat"), width)
    metrics = {}
    for row, (title, art, pose) in enumerate(rows):
        y = 50+row*(height+33)
        draw.text((15,y), title, font=font(19), fill=INK)
        values = {}
        target_paint=face_patches(art)
        for col, (name, image) in enumerate((("reference",art), ("avant",Image.open(before/pose)),
                                              ("apres",Image.open(after/pose)))):
            values[name], (cx, ey, ipd) = portrait_comparison(image)
            if col:
                paint=face_patches(image)
                values[name]["mean_rgb_error_vs_drawing_255"]={
                    key:round(float(np.abs(paint[key]-target).mean()),2) for key,target in target_paint.items()}
            # Identical framing in eye-separation units and fixed torso centre.
            span = ipd*(6.4 if row == 0 else 8.0)
            box = (cx-span/2, ey-span*.44, cx+span/2, ey-span*.44+span*height/width)
            board.paste(crop(image,box,(width-8,height)), (col*width+4,y+29))
        metrics[title] = values
    board.save(out/"portraits-passe-3.jpg", quality=94, optimize=True)
    return metrics


def clean_alpha(image, reference):
    image = image.convert("RGBA")
    mask = image.getchannel("A").point(lambda x: 255 if x >= 128 else 0)
    if reference:
        mask = mask.filter(ImageFilter.MedianFilter(3))
        y = int(mask.height*.37)
        xs = np.flatnonzero(np.asarray(mask)[y])
        runs = np.split(xs, np.where(np.diff(xs) != 1)[0]+1)
        longest = max(runs, key=len)
        ImageDraw.floodfill(mask, (int(longest[len(longest)//2]),y), 128)
        mask = mask.point(lambda x: 255 if x == 128 else 0)
    image.putalpha(mask)
    return image


def profile(image):
    # All input faces point left. H includes shoes and ahoge. Use the blue iris
    # to anchor the internal paint measurements, while keeping the original H.
    a = np.asarray(image, dtype=np.int16)
    r, g, b, alpha = a.transpose(2, 0, 1)
    mask = alpha >= 128
    ys,xs = np.where(mask)
    top, height = int(ys.min()), int(np.ptp(ys))+1
    y,x = np.indices(r.shape)
    blue = mask & (b>145) & (b-r>65) & (g-r>15) & (b-g>8)
    blue &= (y>top+.10*height) & (y<top+.23*height)
    ey,ex = (float(np.mean(z)) for z in np.where(blue))
    if not np.isfinite(ey):
        raise ValueError("Missing profile iris")
    # Opening eliminates the thin ahoge before reporting crown flatness.
    kernel = 2*max(2,round(height*.012))+1
    def square_counts(binary):
        half = kernel//2
        prefix = np.pad(binary, ((half+1,half),(half+1,half))).cumsum(0,dtype=np.int32).cumsum(1,dtype=np.int32)
        return prefix[kernel:,kernel:] + prefix[:-kernel,:-kernel] - prefix[:-kernel,kernel:] - prefix[kernel:,:-kernel]
    head = (square_counts(square_counts(mask) == kernel**2) > 0) & (y<ey)
    cy = int(np.where(head)[0].min())
    roof = np.where(head & (y<=cy+.01*height))[1]
    crown_center = (int(roof.min())+int(roof.max()))/2
    skin = mask & (r>178) & (r-g>10) & (g-b>5) & (r-b>22) & (x<ex+.037*height)
    skin &= x>ex-.067*height
    def at(mask, relative_y, end):
        line = round(ey+relative_y*height)
        nearby = []
        for row in range(line-1,line+2):
            xs = np.flatnonzero(mask[row])
            if xs.size:
                nearby.append(xs[0] if end == "front" else xs[-1])
        if not nearby:
            return None
        return (float(np.median(nearby)),line)
    nose_roi = skin & (y>=ey+.010*height) & (y<=ey+.034*height)
    nose_y,nose_x = np.where(nose_roi)
    nose_depth = np.min(nose_x) if nose_x.size else None
    nose_point = (nose_depth,float(np.median(nose_y[nose_x==nose_depth]))) if nose_x.size else None
    fur = mask & (b>118) & (b-r>7) & (np.abs(b-g)<35) & (g-r>0)
    fur &= (x>ex+.025*height) & (x<ex+.17*height) & (y>ey-.08*height) & (y<ey+.013*height)
    fur_y,fur_x = np.where(fur)
    ear_center = (float(np.median(fur_x)),float(np.median(fur_y))) if fur_x.size else None
    points = {"œil": (ex,ey), "calotte": (crown_center,cy), "front": at(mask,-.025,"front"),
              "occiput": at(mask,0,"back"), "nez": nose_point, "menton": at(skin,.050,"front"),
              "oreille": ear_center}
    rel = lambda p: [round(100*(p[0]-ex)/height,2),round(100*(p[1]-ey)/height,2)] if p else None
    rear_levels = {f"{offset:+.0f}": rel(at(mask,offset/100,"back"))[0] for offset in (-6,0,6,10)}
    values = {"points_xy_pct_H_from_iris": {name:rel(p) for name,p in points.items()},
              "back_extent_pct_H_by_eye_level":rear_levels,
              "crown_width_first_one_percent_H": round(100*(int(np.ptp(roof))+1)/height,2),
              "ear_pale_area_pct_H2":round(100*int(fur_x.size)/height**2,3)}
    return values,points,(ex,ey,height)


def profile_board(profile_art, before, after, out):
    width,height = 472,405
    board = Image.new("RGB", (3*width, 62+2*(height+40)), "#faf7f1")
    draw = ImageDraw.Draw(board)
    paint_header(draw, ("Profil de travail", "GLB avant", "GLB candidat"),width)
    metrics = {}
    for i,angle in enumerate((90,-90)):
        base_y=60+i*(height+40)
        draw.text((12,base_y-6), f"Profil {angle:+d}°" + (" · cible miroir" if angle<0 else ""),font=font(19),fill=INK)
        values = {}
        for col,(name, image) in enumerate((("reference",profile_art),("avant",Image.open(before/f"silhouette-{angle}.png")),
                                              ("apres",Image.open(after/f"silhouette-{angle}.png")))):
            canonical = ImageOps.mirror(image) if col and angle<0 else image
            canonical = clean_alpha(canonical,col==0)
            values[name],_,(ex,ey,h) = profile(canonical)
            if col:
                # The body alpha supplies the metrics. The closer independent
                # camera supplies the paint details in the visible proof.
                folder = before if col == 1 else after
                canonical = Image.open(folder/f"tete-silhouette-{angle}.png")
                if angle<0:
                    canonical = ImageOps.mirror(canonical)
                rgb=np.asarray(canonical.convert("RGB"),dtype=np.int16)
                red,green,blue=rgb.transpose(2,0,1)
                row=np.indices(red.shape)[0]
                iris=(blue>145)&(blue-red>65)&(green-red>15)&(blue-green>8)&(row>140)&(row<430)
                ey,ex=(float(np.mean(z)) for z in np.where(iris))
                h *= 1.08/.44
            values[name].update(jaw_stroke(canonical,ex,ey,h))
            span = .36*h
            box=(ex-span*.32,ey-span*.43,ex+span*.68,ey-span*.43+span*height/width)
            patch=crop(canonical,box,(width-8,height))
            if angle<0:
                patch=ImageOps.mirror(patch)
            board.paste(patch,(col*width+4,base_y+26))
        metrics[str(angle)] = values
    board.save(out/"profils-passe-3.jpg", quality=94,optimize=True)
    return metrics


def jaw_stroke(image, eye_x, eye_y, h):
    """Read the actual painted edge of the cheek and mandible on a transparent profile."""
    data = np.asarray(image.convert("RGBA"), dtype=np.int16)
    r,g,b,alpha = data.transpose(2,0,1)
    lum = .2126*r + .7152*g + .0722*b
    xs=np.arange(r.shape[1])
    contrasts=[]
    section = range(round(eye_y+.011*h), round(eye_y+.051*h))
    for row in section:
        occupied=np.flatnonzero((alpha[row]>=128)&(xs>eye_x-.085*h)&(xs<eye_x+.030*h))
        if not occupied.size:
            continue
        edge = int(occupied[0])
        stroke_end, skin_start, skin_end = (round(edge+t*h) for t in (.006,.010,.018))
        # Ignore lines where hair rather than skin is painted behind the edge.
        inside = slice(skin_start,skin_end)
        if np.mean(r[row,inside]-g[row,inside])<=11 or np.mean(r[row,inside])<175:
            continue
        contrasts.append(float(np.mean(lum[row,inside])-np.min(lum[row,edge:stroke_end])))
    if not contrasts:
        return {"jaw_visible_rows": 0, "jaw_section_rows": len(section)}
    return {"jaw_visible_rows": len(contrasts), "jaw_section_rows": len(section),
            "jaw_stroke_percent_rows": round(100*np.mean(np.array(contrasts)>25),1),
            "jaw_median_contrast_255":round(float(np.median(contrasts)),1)}


def body_board(profile_art, back_art, before, after, out):
    width,height = 390,700
    board = Image.new("RGB",(3*width, 50+2*(height+42)), "#faf7f1")
    draw = ImageDraw.Draw(board)
    paint_header(draw, ("Dessin de travail", "GLB avant", "GLB candidat"), width)
    images=(profile_art,Image.open(before/"silhouette-90.png"),Image.open(after/"silhouette-90.png"),
            back_art,Image.open(before/"silhouette-180.png"),Image.open(after/"silhouette-180.png"))
    for i,image in enumerate(images):
        y = 50+(i//3)*(height+42)
        column = i%3
        if column == 0:
            draw.text((12,y), ("Profil +90°","Dos 180°")[i//3],font=font(19),fill=INK)
        image=clean_alpha(image,i in (0,3))
        alpha=image.getchannel("A")
        x0,y0,x1,y1=alpha.getbbox()
        h=y1-y0
        center=(x0+x1)/2
        box=(center-.5*h*width/height,y0,center+.5*h*width/height,y1)
        board.paste(crop(image,box,(width-4,height)),(column*width+2,y+30))
        draw.line((column*width+8,y+30+height,column*width+width-8,y+30+height),fill="#aba89b",width=1)
    board.save(out/"en-pied-passe-3.jpg",quality=94,optimize=True)


def animation_board(native, before, after, out):
    width,height=390,340
    states=(("clin","Enjouée A · 0,40 s"),("oreille-R","Curieuse A · oreille droite · 0,48 s"),
            ("oreille-L","Curieuse A · oreille gauche · 1,28 s"))
    board=Image.new("RGB",(3*width,50+len(states)*(height+35)),"#faf7f1")
    draw=ImageDraw.Draw(board)
    paint_header(draw,("MOC3 natif mobile","GLB avant","GLB candidat"),width)
    sources=((native,Image.open(native.parent/"moc3/repos.png")),(before,Image.open(before/"face.png")),
             (after,Image.open(after/"face.png")))
    for column,(folder,rest) in enumerate(sources):
        l,r=portrait_eyes(rest)
        cx,ey=(l[0]+r[0])/2,(l[1]+r[1])/2
        scale=r[0]-l[0]
        span=5.9*scale
        box=(cx-span/2,ey-span*.49,cx+span/2,ey-span*.49+span*height/width)
        for i,(name,title) in enumerate(states):
            y=50+i*(height+35)
            if column==0:
                draw.text((12,y),title,font=font(19),fill=INK)
            board.paste(crop(Image.open(folder/(name+".png")),box,(width-8,height)),(column*width+4,y+29))
    board.save(out/"gestes-passe-3.jpg",quality=93,optimize=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--motions-native", type=Path, help="directory of MOC3 motion frames from jeu-parametres.py")
    parser.add_argument("--publication", type=Path, help="direct import of the delivered GLB for native clip screenshots")
    args = parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    ref = Image.open(ROOT/"reports/Jade_portrait_frontal_mobile_develop_990dfbe.png")
    turnaround = Image.open(ROOT/"3d/art/jade-profil-dos.png")
    half=turnaround.width//2
    side=turnaround.crop((0,0,half,turnaround.height))
    rear=turnaround.crop((half,0,turnaround.width,turnaround.height))
    result={"portraits": head_board(ref,args.before,args.after,args.out),
            "profils":profile_board(side,args.before,args.after,args.out)}
    body_board(side,rear,args.before,args.after,args.out)
    if args.motions_native:
        animation_board(args.motions_native,args.before,args.publication or args.after,args.out)
    (args.out/"lecture-optique.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


if __name__ == "__main__":
    main()
