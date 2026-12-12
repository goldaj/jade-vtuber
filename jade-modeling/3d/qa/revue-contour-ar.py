"""Compare neutral and moving lower-face contours from the mobile renderer."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont


PAPER = "#faf8f3"
INK = "#263a30"
JAW_RGB = np.array([170, 127, 111])
DRAWING = (Path(__file__).resolve().parents[2] / "reports" /
           "Jade_cible_dessinee_trois_quarts_depuis_develop.png")


def font(size):
    for family in ("DejaVuSans.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(family, size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)


def label(sheet, xy, text, size):
    ImageDraw.Draw(sheet).text(xy, text, font=font(size), fill=INK)


def paste(sheet, path, crop, xy, size):
    with Image.open(path) as source:
        view = source.crop(crop).convert("RGB")
        # One uniform scale, including for the drawing with its independent lens and pose.
        scale = min(size[0] / view.width, size[1] / view.height)
        view = view.resize((round(view.width * scale), round(view.height * scale)), Image.Resampling.LANCZOS)
        sheet.paste(view, (xy[0] + (size[0] - view.width) // 2, xy[1] + (size[1] - view.height) // 2))


def matching_cameras(before, after):
    manifests = [json.loads((folder / "captures.json").read_text()) for folder in (before, after)]
    for field in ("rendererSha256", "chromium", "width", "height", "cameras", "framing",
                  "defaultClip", "defaultTimeMs"):
        if manifests[0][field] != manifests[1][field]:
            raise ValueError(f"Les prises ne sont pas comparables : {field}")
    if (manifests[0]["width"], manifests[0]["height"]) != (480, 640):
        raise ValueError("Les fenêtres de mesure sont étalonnées sur un rendu de 480 × 640.")
    return manifests


def ink_gaps(path, mirrored):
    """Horizontal separation of discrete jaw-ink bands between the nose and the lip."""
    with Image.open(path) as image:
        pixels = np.asarray(image.convert("RGB"), dtype=np.int16)
    if mirrored:
        pixels = pixels[:, ::-1]
    # This ink has a unique unlit material. The crop excludes lips, the nose stroke,
    # the chin rim, the opposite cheek and hair, in both neutral and speaking poses.
    ink = np.max(np.abs(pixels - JAW_RGB), axis=2) <= 2
    gaps = []
    for row in ink[414:489, 130:211]:
        positions = np.flatnonzero(row)
        gaps.append(int(np.diff(positions).max() - 1) if len(positions) > 1 else 0)
    # Isolated dots under the mouth are missed by a two-band edge test. Count
    # only outline pigment with at least 85% skin in its 5x5 neighbourhood.
    r, g, b = pixels.transpose(2, 0, 1)
    skin = (r > 207) & (g > 160) & (r > g+8) & (r > b+8)
    coverage = np.asarray(Image.fromarray(skin.astype("uint8") * 255).filter(ImageFilter.BoxBlur(2)))
    dots = (ink & (coverage >= 217))[477:515, 155:265]
    return {"rows_with_two_bands_separated_by_2px": sum(gap >= 2 for gap in gaps),
            "maximum_gap_px": max(gaps), "isolated_ink_under_mouth_px": int(dots.sum())}


def mouth_pigment(path, mirrored):
    """Measure the largest connected pink area in the close-up speaking frame."""
    with Image.open(path) as image:
        pixels = np.asarray(image.convert("RGB"), dtype=np.int16)
    if mirrored:
        pixels = pixels[:, ::-1]
    r, g, b = pixels.transpose(2, 0, 1)
    pink = (g < 190) & (b - g >= 3) & (r - g > 35)
    remaining = set(zip(*np.where(pink[457:515, 143:265])))
    largest = []
    while remaining:
        queue = [remaining.pop()]
        region = []
        while queue:
            y, x = queue.pop()
            region.append((y + 457, x + 143))
            for point in ((y-1, x), (y+1, x), (y, x-1), (y, x+1)):
                if point in remaining:
                    remaining.remove(point)
                    queue.append(point)
        if len(region) > len(largest):
            largest = region
    if not largest:
        return {"visible_pink_connected_px": 0, "far_lip_to_cheek_px": None}
    # At the outermost painted tip, measure the horizontal strip to hair or
    # background. The median handles a vertical column of equally far lip pixels.
    tip = min(x for y, x in largest)
    skin_or_ink = (r - g > 6) & (r - b > 8) & (g > 65)
    distances = []
    for y, x in largest:
        if x == tip:
            exterior = np.flatnonzero(~skin_or_ink[y, :tip])
            if not len(exterior):
                raise ValueError(f"Cheek silhouette outside frame in {path}")
            distances.append(tip - int(exterior[-1]) - 1)
    return {"visible_pink_connected_px": len(largest),
            "far_lip_to_cheek_px": float(np.median(distances))}


def changed_iris_pixels(before, after):
    with Image.open(before) as a, Image.open(after) as b:
        old = np.asarray(a.convert("RGB"), dtype=np.int16)
        new = np.asarray(b.convert("RGB"), dtype=np.int16)
    r, g, b = old.transpose(2, 0, 1)
    blue = (b > 145) & (b-r > 65) & (g-r > 15) & (b-g > 8)
    return int(np.count_nonzero(blue & np.any(old != new, axis=2)))


def detail_sheet(before, after, out, drawings):
    sheet = Image.new("RGB", (984, 1196 if drawings else 828), PAPER)
    label(sheet, (14, 8), "Contour entre la joue et la bouche", 28)
    label(sheet, (14, 47), "Même caméra que la capture signalée · rotation +40°, vue de 12° au-dessus", 18)
    for i, (folder, title) in enumerate(((before, "Avant"), (after, "Proposition"))):
        x = 12 + i * 488
        label(sheet, (x, 85), title, 23)
        source = folder / "detail-droite.png"
        paste(sheet, source, (75, 235, 423, 558), (x, 122), (472, 438))
        paste(sheet, source, (122, 401, 253, 531), (x, 586), (472, 227))
    label(sheet, (14, 558), "Détail du contour sous le nez", 18)
    if drawings:
        label(sheet, (14, 835), "La joue dans le dessin de référence", 23)
        label(sheet, (14, 869), "Portraits 3D à +25°, à hauteur des yeux · raccourci de l’iris proche de celui du dessin", 17)
        # The near blue iris is 48 px wide on the drawing and 64 px in this
        # camera. Uniformly scale each entire crop by that one fixed ratio.
        views = (
            ("Dessin approuvé", DRAWING, (184, 389, 448, 605)),
            ("Avant", drawings[0] / "parole-dessin25.png", (89, 296, 441, 584)),
            ("Proposition", drawings[1] / "parole-dessin25.png", (89, 296, 441, 584)),
        )
        for i, (title, path, crop) in enumerate(views):
            x = 12 + 324*i
            label(sheet, (x, 907), title, 19)
            paste(sheet, path, crop, (x, 937), (316, 244))
    sheet.save(out / "joue-trois-quarts.png", optimize=True)


def angle_sheet(before, after, out):
    sheet = Image.new("RGB", (1152, 1520), PAPER)
    label(sheet, (14, 8), "Le visage en rotation", 29)
    label(sheet, (14, 47), "Le dessin fixe l’identité de Jade. Sa pose, sa perspective et son expression lui sont propres.", 18)
    for i, title in enumerate(("Dessin 2D approuvé", "Avant", "Proposition")):
        label(sheet, (16 + 380*i, 91), title, 23)
    for i, (name, refbox) in enumerate((
        ("ensemble-droite", (0, 0, 768, 730)), ("ensemble-gauche", (768, 0, 1536, 730))
    )):
        y = 131 + 302*i
        paste(sheet, DRAWING, refbox, (12, y), (366, 294))
        for j, folder in enumerate((before, after), 1):
            paste(sheet, folder / (name + ".png"), (0, 100, 480, 535),
                  (12 + 380*j, y), (366, 294))
    label(sheet, (14, 746), "Face, profils stricts et bouche en mouvement", 23)
    checks = [
        ("Face", "face", (65, 305, 415, 575)),
        ("Parole −90°", "parole-profil-gauche", (50, 329, 414, 610)),
        ("Parole +90°", "parole-profil-droit", (66, 329, 430, 610)),
        ("Parole +40°", "parole-droite", (95, 360, 395, 591)),
        ("Parole −40°", "parole-gauche", (85, 360, 385, 591)),
    ]
    for i, (title, name, box) in enumerate(checks):
        x = 12 + i*228
        label(sheet, (x, 790), title, 18)
        for j, folder in enumerate((before, after)):
            paste(sheet, folder / (name + ".png"), box, (x, 851 + 213*j), (220, 170))
    label(sheet, (12, 822), "Avant", 18)
    label(sheet, (12, 1035), "Proposition", 18)
    label(sheet, (12, 1246), "Même instant de parole pour les deux modèles · Surprised_A, 300 ms, ouverture demandée 0,75.", 17)
    label(sheet, (12, 1293), "Proposition sous quatre angles intermédiaires", 23)
    for i, yaw in enumerate((-55, -35, 35, 55)):
        x = 12 + 285*i
        label(sheet, (x, 1330), f"{yaw:+}°", 17)
        paste(sheet, after / f"joue{yaw}.png", (68, 332, 412, 544), (x, 1358), (274, 150))
    sheet.save(out / "joue-rotation.jpg", quality=94, subsampling=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("before", "after", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--dessin", nargs=2, type=Path, metavar=("BEFORE", "AFTER"),
                        help="Captures de la suite dessin à 85 cm et hauteur des yeux.")
    args = parser.parse_args()
    manifests = matching_cameras(args.before, args.after)
    args.output.mkdir(parents=True, exist_ok=True)
    if args.dessin:
        drawings = matching_cameras(*args.dessin)
        if [m["glbSha256"] for m in drawings] != [m["glbSha256"] for m in manifests]:
            raise ValueError("Les portraits et les trois-quarts doivent provenir des mêmes GLB.")
    detail_sheet(args.before, args.after, args.output, args.dessin)
    angle_sheet(args.before, args.after, args.output)
    results = {}
    for folder, manifest in zip((args.before, args.after), manifests):
        results[manifest["glbSha256"]] = {
            name: ink_gaps(folder / (name + ".png"), name.endswith("gauche"))
            for name in ("detail-droite", "detail-gauche", "parole-droite", "parole-gauche")
        }
        for name in ("parole-droite", "parole-gauche"):
            results[manifest["glbSha256"]][name].update(
                mouth_pigment(folder / (name + ".png"), name.endswith("gauche")))
        for name in ("parole-profil-droit", "parole-profil-gauche"):
            results[manifest["glbSha256"]][name] = mouth_pigment(
                folder / (name + ".png"), name.endswith("gauche"))
    results["changed_iris_pixels"] = {
        name: changed_iris_pixels(args.before / (name + ".png"), args.after / (name + ".png"))
        for name in ("face", "detail-gauche", "detail-droite")
    }
    if args.dessin:
        for folder, manifest in zip(args.dessin, manifests):
            for yaw in (-25, 25):
                name = f"parole-dessin{yaw}"
                results[manifest["glbSha256"]][name] = mouth_pigment(folder / (name + ".png"), yaw < 0)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
