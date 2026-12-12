"""Compare rendered neutral, isolated parameter poses and the sagittal hair junction."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def rgb(path):
    return np.asarray(Image.open(path).convert("RGB"), dtype=np.int16)


def blue_eyes(image):
    r, g, b = image.transpose(2, 0, 1)
    h, w = r.shape
    y, x = np.indices(r.shape)
    mask = (b > 145) & (b-r > 65) & (g-r > 15) & (b-g > 8)
    mask &= (x > .25*w) & (x < .75*w) & (y > .28*h) & (y < .72*h)
    eyes = []
    for side in (-1, 1):
        ys, xs = np.nonzero(mask & (side*(x-.5*w) > 0))
        eyes.append([float(np.mean(xs)), float(np.mean(ys)), xs.size] if xs.size else None)
    return eyes


def analyze(folder):
    rest = rgb(folder / "repos.png")
    eyes = blue_eyes(rest)
    ipd = eyes[1][0] - eyes[0][0]
    center = np.mean([eye[:2] for eye in eyes], axis=0)
    report = {}
    for path in sorted(folder.glob("*.png")):
        image = rgb(path)
        if image.shape != rest.shape:
            raise ValueError(f"{path}: inconsistent framing")
        # A visible difference is >8 digital values on any sRGB channel.
        ys, xs = np.nonzero(np.max(np.abs(image-rest), axis=2) > 8)
        entry = {"pixels": xs.size, "changed_area_ipd2": round(xs.size / ipd**2, 4), "eyes": []}
        if xs.size:
            entry["changed_center_ipd"] = [round(float((np.mean(v)-c)/ipd), 3) for v,c in zip((xs,ys), center)]
        for at_rest, at_pose in zip(eyes, blue_eyes(image)):
            if at_pose is None:
                entry["eyes"].append(None)
                continue
            entry["eyes"].append({
                "dx_pct": round(100*(at_pose[0]-at_rest[0])/ipd, 2),
                "dy_pct": round(100*(at_pose[1]-at_rest[1])/ipd, 2),
                "blue_ratio": round(at_pose[2]/at_rest[2], 3),
            })
        report[path.stem] = entry
    # Compare mouth shape under matched opening to avoid counting the opening twice.
    for opening in ("fermee", "mi", "ouverte"):
        middle = rgb(folder / f"bouche-{opening}-neutre.png")
        for mood in ("triste", "sourire"):
            key = f"bouche-{opening}-{mood}"
            change = np.max(np.abs(rgb(folder / (key+".png"))-middle), axis=2)
            report[key]["form_area_ipd2"] = round(float(np.count_nonzero(change > 8))/ipd**2, 4)
    return report, (*center.tolist(), ipd)


def sample_patch(image, frame, extent, size):
    cx, cy, scale = frame
    x0, y0, x1, y1 = extent
    box = (cx+x0*scale, cy+y0*scale, cx+x1*scale, cy+y1*scale)
    return image.transform(size, Image.Transform.EXTENT, box, Image.Resampling.BICUBIC, fillcolor="#f6f0e9")


def neutral_errors(roots):
    results = {}
    for label, region in (("face", (-.85,-.30,.85,.82)), ("fringe", (-.85,-1.45,.85,-.33))):
        patches = []
        for folder, frame in roots:
            neutral = Image.open(folder/"repos.png").convert("RGB")
            patches.append(np.asarray(sample_patch(neutral, frame, region, (340,224)), dtype=np.int16))
        before, after = (np.abs(patches[i]-patches[0]) for i in (1,2))
        results[label] = {"before_vs_moc_mean_rgb": round(float(before.mean()), 3),
                          "after_vs_moc_mean_rgb": round(float(after.mean()), 3),
                          "after_vs_before_mean_rgb": round(float(np.abs(patches[2]-patches[1]).mean()), 3)}
    return results


def font():
    for name in ("segoeui.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, 16)
        except OSError:
            pass
    return ImageFont.load_default(size=16)


def compare_images(roots, labels, output):
    font_face = font()
    rows = [
        ("regard-X-plus", "Regard X +1", (-1.2, -.55, 1.2, .60)),
        ("regard-Y-moins", "Regard Y −1", (-1.2, -.55, 1.2, .60)),
        ("bouche-mi-sourire", "Bouche ½ · sourire", (-.73, .22, .73, .95)),
        ("bouche-mi-triste", "Bouche ½ · triste", (-.73, .22, .73, .95)),
        ("refus-L", "Refus gauche", (-1.2, -.65, 1.2, .5)),
        ("frange-L-plus", "Frange CenterL +1", (-1.2, -1.6, 1.2, -.45)),
        ("parole-clin", "Parole + clin + rotation", (-1.45, -.45, 1.45, .90)),
    ]
    sheet = Image.new("RGB", (170+252*len(roots), 42+120*len(rows)), "#f8f6f1")
    draw = ImageDraw.Draw(sheet)
    for col, ((folder, frame), label) in enumerate(zip(roots, labels)):
        x = 170+252*col
        draw.text((x+12, 12), label, font=font_face, fill="#223f32")
        for row, (name, title, region) in enumerate(rows):
            y = 42+120*row
            if col == 0:
                draw.text((7, y+43), title, font=font_face, fill="#253a31")
            source = Image.open(folder/(name+".png")).convert("RGB")
            sheet.paste(sample_patch(source, frame, region, (246,114)), (x,y))
    sheet.save(output / "details-mouvements.jpg", quality=94, optimize=True)


def hair_seam(folder):
    """Local measure of horizontal breaks on the side hair patch, at the exact same camera framing."""
    data = {}
    for name, mirror in (("profil", False), ("portrait-90", True)):
        image = rgb(folder/(name+".png"))
        patch = (image[:,::-1] if mirror else image)[238:435,339:478]
        # Keep ≥12 adjoining pixels with the same signed vertical jump in luminance.
        # This counts long horizontal edges, including any genuinely painted highlights.
        y = np.dot(patch, [.2126,.7152,.0722])
        delta = np.diff(y, axis=0)
        row_hits = 0
        for line in delta:
            if any(np.max(np.convolve((sgn*line > 20).astype(int), np.ones(12, dtype=int), "valid")) == 12
                   for sgn in (-1,1)):
                row_hits += 1
        data[name] = row_hits
    return data


def compare_front_and_seams(roots, output):
    sheet = Image.new("RGB", (880, 735), "#f8f6f1")
    draw = ImageDraw.Draw(sheet)
    typeface = font()
    for i, ((folder, frame), label) in enumerate(zip(roots, ("GLB avant", "GLB après"))):
        x = i * 440
        draw.text((x+180, 8), label, font=typeface, fill="#223f32")
        front = Image.open(folder/"repos.png").convert("RGB")
        patch = sample_patch(front, frame, (-1.6,-1.23,1.6,.89), (408,270))
        sheet.paste(patch, (x+16,33))
        for j, (name, extent) in enumerate((("profil", (265,205,520,440)),
                                             ("portrait-90", (120,205,375,440)))):
            profile = Image.open(folder.parent/(name+".png")).convert("RGB")
            # Use identical original pixel coordinates before and after.
            crop = profile.crop(extent)
            crop.thumbnail((410,193))
            y = 316+210*j
            sheet.paste(crop, (x+(440-crop.width)//2,y))
            draw.text((x+150, y+191), "Tempe et nuque " + ("+90°", "−90°")[j], font=typeface, fill="#365545")
    sheet.save(output/"face-et-coutures.jpg", quality=94, optimize=True)


def accents(folder, output):
    rows = (("clin", "Enjouée A · 0,40 s", "Clin droit"), ("larme", "Triste B · 1,07 s", "Reflet lacrymal"),
            ("sursaut", "Surprise A · 0,30 s", "Iris et bouche en O"), ("retenue", "Surprise B · 0,30 s", "Iris et lèvres"),
            ("point", "Sérieuse A · 0,43 s", "Mèches centrales"), ("refus", "Colère A · 0,43 s", "Paupières de refus"))
    sheet = Image.new("RGB", (865, 744), "#f8f6f1")
    draw = ImageDraw.Draw(sheet)
    typeface = font()
    draw.text((212,8), "Même pose, détail neutralisé", font=typeface, fill="#223f32")
    draw.text((556,8), "Clip complet", font=typeface, fill="#223f32")
    measured = {}
    for i, (name, label, detail) in enumerate(rows):
        on, off = (rgb(folder/(name+suffix+".png")) for suffix in ("","-sans"))
        diff = np.max(np.abs(on-off), axis=2)
        ys, xs = np.nonzero(diff > 8)
        y = 35+117*i
        draw.text((8,y+30), label, font=typeface, fill="#223f32")
        draw.text((8,y+55), detail, font=typeface, fill="#476154")
        if not xs.size:
            measured[name] = {"pixels": 0}
            draw.text((235,y+42), "Aucun écart visible au seuil mesuré.", font=typeface, fill="#64392f")
            continue
        cx, cy = (xs.min()+xs.max())/2, (ys.min()+ys.max())/2
        width = max(120, xs.max()-xs.min()+35, (ys.max()-ys.min()+15)*2.8)
        height = width/2.8
        box = (cx-width/2, cy-height/2, cx+width/2, cy+height/2)
        for x, img in ((206,off), (534,on)):
            patch = Image.fromarray(img.astype("uint8")).transform((311,111), Image.Transform.EXTENT, box,
                                                                    Image.Resampling.BICUBIC)
            sheet.paste(patch,(x,y))
        measured[name] = {"pixels": int(xs.size), "max_delta_rgb": int(diff.max()),
                          "bounds": [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]}
    sheet.save(output/"accents-des-clips.jpg", quality=94, optimize=True)
    return measured


def compare_motion_frames(native, asset, frames, output):
    shots = (("clin", "Enjouée A · 0,40 s"), ("oreille-R", "Curieuse A · 0,48 s"),
             ("oreille-L", "Curieuse A · 1,28 s"), ("surprise-A", "Surprise A · 0,40 s"))
    sheet = Image.new("RGB", (1018,583), "#faf7f1")
    draw = ImageDraw.Draw(sheet)
    draw.text((16,3), "Jade · Comparaison aux mêmes instants du geste", font=font(), fill="#28322c")
    for y, folder, frame, label in ((53,native,frames[0],"MOC3 mobile · Core Cubism"),
                                     (318,asset,frames[1],"GLB réimporté · Three.js")):
        draw.text((16,y-22), label, font=font(), fill="#33604c")
        for i, (name, title) in enumerate(shots):
            image = Image.open(folder/(name+".png")).convert("RGB")
            thumb = sample_patch(image, frame, (-2.42,-2.92,2.42,1.85), (240,236))
            sheet.paste(thumb, (16+i*250,y))
            if y == 318:
                draw.text((16+i*250,558), title, font=font(), fill="#28322c")
    sheet.save(output/"controle-glb.jpg", quality=93, optimize=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path, help="directory with moc3 and glb/probes for the old GLB")
    parser.add_argument("candidate", type=Path, help="directory with glb/probes for the new GLB")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    results = {}
    inputs = []
    labels = ["MOC3 natif", "GLB avant", "GLB après"]
    for root, name in zip((args.baseline/"moc3", args.baseline/"glb/probes", args.candidate/"glb/probes"), labels):
        results[name], frame = analyze(root)
        inputs.append((root, frame))
    results["seam"] = {"before": hair_seam(args.baseline/"glb"), "after": hair_seam(args.candidate/"glb")}
    results["neutral"] = neutral_errors(inputs)
    compare_images(inputs, labels, args.output)
    compare_front_and_seams(inputs[1:], args.output)
    if (args.candidate/"glb/clin-sans.png").exists():
        results["accents"] = accents(args.candidate/"glb", args.output)
    if (args.baseline/"motions/clin.png").is_file():
        compare_motion_frames(args.baseline/"motions", args.candidate/"glb", (inputs[0][1], inputs[2][1]), args.output)
    (args.output/"mesures-parametres.json").write_text(json.dumps(results, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
