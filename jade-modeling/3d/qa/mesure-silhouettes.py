"""Compare orthographic GLB views with Jade's profile/back drawing using height-normalized silhouettes."""

import argparse
import json
from pathlib import Path
from statistics import median

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps


REGIONS = {"crâne": (.10, .18), "torse": (.33, .38), "jupe": (.52, .60), "chevilles": (.88, .93)}
REF = Path(__file__).resolve().parents[1] / "art/jade-profil-dos.png"


def silhouette(im, drawing=False):
    """Keep the rendered silhouette, exclude isolated matte debris only on the drawing."""
    im = im.convert("RGBA")
    mask = im.getchannel("A").point(lambda x: 255 if x >= 128 else 0)
    if drawing:
        # The source contains isolated background specks. Select the connected
        # figure seeded in the longest opaque run at the waist.
        cleaned = mask.filter(ImageFilter.MedianFilter(3))
        y = int(cleaned.height * .37)
        xs = np.flatnonzero(np.asarray(cleaned)[y])
        runs = np.split(xs, np.where(np.diff(xs) != 1)[0] + 1)
        run = max(runs, key=len)
        ImageDraw.floodfill(cleaned, (int(run[len(run) // 2]), y), 128)
        mask = cleaned.point(lambda x: 255 if x == 128 else 0)
    if not mask.getbbox():
        raise ValueError("Empty alpha mask")
    im.putalpha(mask)
    return im


def edges(mask, ys):
    pairs = []
    for y in ys:
        xs = np.flatnonzero(mask[y])
        if xs.size:
            pairs.append((xs[0], xs[-1] + 1))
    if not pairs:
        raise ValueError("Empty band in silhouette")
    return pairs


def normalized(im):
    mask = im.getchannel("A")
    _, top, _, ground = mask.getbbox()
    height = ground - top
    data = np.asarray(mask)
    soles = edges(data, range(top + int(.97 * height), top + int(.99 * height)))
    center = median((a + b) / 2 for a, b in soles)
    # 420 pixels high, 240 pixels wide. Align the floor and the centre of support.
    width = height * 240 / 420
    box = (center - width / 2, top, center + width / 2, ground)
    thumb = im.transform((240, 420), Image.Transform.EXTENT, box, Image.Resampling.BICUBIC)
    stats = {}
    for name, (y0, y1) in REGIONS.items():
        pairs = edges(data, range(top + round(y0 * height), top + round(y1 * height)))
        # Each band's measurement is the median outermost width along its scanlines.
        stats[name] = {
            "width_percent": round(median(100 * (b - a) / height for a, b in pairs), 2),
            "center_percent": round(median(100 * ((a + b) / 2 - center) / height for a, b in pairs), 2),
        }
    return thumb, stats


def iris_width(im):
    """Blue run in the upper, forward part of a left-facing head; confirm by visual inspection."""
    data = np.asarray(im.convert("RGBA")).astype(np.int16)
    r, g, b, alpha = data.transpose(2, 0, 1)
    mask = alpha >= 128
    _, top, _, ground = im.getchannel("A").getbbox()
    height = ground - top
    soles = edges(mask, range(top + int(.97 * height), top + int(.99 * height)))
    center = median((a + b0) / 2 for a, b0 in soles)
    y, x = np.indices(mask.shape)
    region = (x > center - .12 * height) & (x < center + .02 * height)
    region &= (y > top + .105 * height) & (y < top + .21 * height)
    blue = region & mask & (b > 145) & (b - r > 65) & (g - r > 15) & (b - g > 8)
    xs = np.flatnonzero(blue.any(axis=0))
    return round(100 * (xs[-1] + 1 - xs[0]) / height, 2) if xs.size else 0


def blue_groups(image):
    a = np.asarray(image.convert("RGB"), dtype=np.int16)
    r, g, b = a.transpose(2, 0, 1)
    mask = (b > 145) & (b-r > 65) & (g-r > 15) & (b-g > 8)
    column_counts = mask[round(.2 * image.height):round(.66 * image.height)].sum(axis=0)
    columns = np.flatnonzero(column_counts >= 2)
    runs = np.split(columns, np.flatnonzero(np.diff(columns) > 2) + 1)
    return [[int(run[0]), int(run[-1])] for run in runs if run.size and column_counts[run].sum() > 20]


def font(size):
    for face in ("segoeui.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(face, size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)


def compare_oblique_views(render_dir, output):
    angles = [(35, "droite"), (60, "portrait60"), (90, "profil"), (120, "portrait120"),
              (-35, "gauche"), (-60, "portrait-60"), (-90, "portrait-90"), (-120, "portrait-120")]
    sheet = Image.new("RGB", (960, 620), "#f8f6f1")
    draw = ImageDraw.Draw(sheet)
    observations = {"0": blue_groups(Image.open(render_dir / "face.png"))}
    draw.text((12, 4), "Rotation autour de la tête · même pose et même cadrage", font=font(20), fill="#27382e")
    for i, (angle, name) in enumerate(angles):
        x, y = 240 * (i % 4), 35 + 290 * (i // 4)
        portrait = Image.open(render_dir / (name + ".png")).convert("RGB")
        observations[str(angle)] = blue_groups(portrait)
        sheet.paste(ImageOps.contain(portrait, (240, 260)), (x + 5, y))
        draw.text((x + 102, y + 262), f"{angle:+d}°", font=font(16), fill="#365545")
    sheet.save(output / "angles.jpg", quality=93, optimize=True)
    (output / "iris.json").write_text(json.dumps(observations, indent=2) + "\n", encoding="utf-8")


def compare(render_dir, output):
    ref = Image.open(REF).convert("RGBA")
    half = ref.width // 2
    profile = silhouette(ref.crop((0, 0, half, ref.height)), drawing=True)
    back = silhouette(ref.crop((half, 0, ref.width, ref.height)), drawing=True)
    views = [(90, profile, "Profil +90°"), (-90, ImageOps.mirror(profile), "Profil −90° · cible miroir"),
             (180, back, "Dos 180°")]
    front_file = render_dir / "silhouette-0.png"
    margin = 180 if front_file.is_file() else 0
    sheet = Image.new("RGB", (1080 + margin, 502), "#f8f6f1")
    draw = ImageDraw.Draw(sheet)
    draw.text((12, 4), "Silhouettes à hauteur égale · ligne de sol et appui alignés", font=font(20), fill="#27382e")
    if margin:
        front, _ = normalized(silhouette(Image.open(front_file)))
        front = front.crop((30, 0, 210, 420))
        sheet.paste(front, (0, 59), front)
        draw.text((10,34), "Face 0°", font=font(16), fill="#263d33")
        draw.text((45,481), "GLB livré", font=font(14), fill="#365545")
        draw.line((5,479,176,479), fill="#a3a99b", width=1)
    result = {}
    for i, (angle, source, label) in enumerate(views):
        x = margin + i * 360
        target = silhouette(Image.open(render_dir / f"silhouette-{angle}.png"))
        art, art_stats = normalized(source)
        glb, glb_stats = normalized(target)
        draw.text((x + 10, 34), label, font=font(16), fill="#263d33")
        # Place each figure in a 180px column; only empty side margin is cropped.
        for col, image in enumerate((art, glb)):
            region = image.crop((30, 0, 210, 420))
            sheet.paste(region, (x + col * 180, 59), region)
        # Red stroke superposes the drawing's envelope on the GLB to expose shifts.
        alpha = art.getchannel("A")
        border = ImageChops.subtract(alpha, alpha.filter(ImageFilter.MinFilter(3)))
        outline = Image.new("RGB", (180, 420), "#b34c39")
        sheet.paste(outline, (x + 180, 59), border.crop((30, 0, 210, 420)))
        draw.line((x + 5, 479, x + 354, 479), fill="#a3a99b", width=1)
        draw.text((x + 36, 481), "Dessin", font=font(14), fill="#365545")
        draw.text((x + 189, 481), "GLB + contour du dessin", font=font(14), fill="#64392f")
        result[str(angle)] = {}
        for region in REGIONS:
            a, b = art_stats[region], glb_stats[region]
            result[str(angle)][region] = {
                "reference_percent": a["width_percent"], "glb_percent": b["width_percent"],
                "delta_percentage_points": round(b["width_percent"] - a["width_percent"], 2),
                "center_delta_points": round(b["center_percent"] - a["center_percent"], 2),
            }
        if angle != 180:
            left_facing = target if angle == 90 else ImageOps.mirror(target)
            result[str(angle)]["iris_blue_width"] = {
                "reference_percent": iris_width(profile), "glb_percent": iris_width(left_facing),
            }
    output.mkdir(parents=True, exist_ok=True)
    sheet.save(output / "silhouettes.jpg", quality=93, optimize=True)
    compare_oblique_views(render_dir, output)
    (output / "silhouettes.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("renders", type=Path, help="directory produced by controle-glb.cjs")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.renders, args.output), indent=2, ensure_ascii=False))
