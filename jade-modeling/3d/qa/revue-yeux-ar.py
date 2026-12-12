"""Compare the iris silhouette in the approved drawings and two mobile AR exports."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


REPORTS = Path(__file__).resolve().parents[2] / "reports"
PAPER = "#faf8f3"
INK = "#263a30"


def font(size):
    for family in ("DejaVuSans.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(family, size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)


def rgb(path):
    with Image.open(path) as source:
        paper = Image.new("RGB", source.size, PAPER)
        image = source.convert("RGBA")
        paper.paste(image, mask=image.getchannel("A"))
        return paper


def irises(image):
    """Bounds of blue pigment. The registered eye band excludes clothing and ears."""
    r, g, b = np.asarray(image, dtype=np.int16).transpose(2, 0, 1)
    y = np.arange(image.height)[:, None]
    blue = (b > 145) & (b-r > 65) & (g-r > 15) & (b-g > 8)
    blue &= (y > .30 * image.height) & (y < .72 * image.height)
    columns = np.flatnonzero(blue.sum(axis=0) >= 2)
    # Hair can hide the middle of one iris at an oblique angle. Include all
    # its visible blue fragments when measuring its full projected span.
    runs = np.split(columns, np.flatnonzero(np.diff(columns) > .045 * image.width) + 1)
    boxes = []
    for run in runs:
        if run.size < 2:
            continue
        rows, _ = np.where(blue[:, run])
        boxes.append((int(run[0]), int(rows.min()), int(run[-1]) + 1, int(rows.max()) + 1))
    return boxes


def eye_frame(image):
    # Register reference and GLB by near-iris height to retain the observable
    # change in horizontal iris width. The candidate uses the baseline frame.
    boxes = irises(image)
    if len(boxes) != 2:
        raise ValueError(f"Expected two irises for eye-strip registration, found {boxes}")
    height = max(y1-y0 for _, y0, _, y1 in boxes)
    x = sum(x0+x1 for x0, _, x1, _ in boxes) / 4
    y = sum(y0+y1 for _, y0, _, y1 in boxes) / 4
    return (x - 3.2*height, y - 1.65*height, x + 3.2*height, y + 1.25*height)


def outer_white_ratio(image, direction):
    """Approximate exposed sclera at the temple, in units of near-iris height."""
    x0, y0, x1, y1 = max(irises(image), key=lambda box: box[2]-box[0])
    height = y1 - y0
    y = np.arange(y0+round(.4*height), y0+round(.6*height)+1)
    span = np.arange(round(.9*height))
    x = x1 + span if direction > 0 else x0 - 1 - span
    x = x[(x >= 0) & (x < image.width)]
    samples = np.asarray(image, dtype=np.int16)[np.ix_(y, x)]
    light = (np.ptp(samples, axis=2) <= 22) & (samples.min(axis=2) >= 175)
    return round(float(np.median(light.sum(axis=1))) / height, 3)


def paste(sheet, image, xy, size, box=None):
    view = image.transform(size, Image.Transform.EXTENT, box or (0, 0, *image.size),
                           Image.Resampling.BICUBIC, fillcolor=PAPER)
    sheet.paste(view, xy)


def draw_comparison(before, after, out):
    reference = rgb(REPORTS / "Jade_portrait_frontal_mobile_develop_990dfbe.png")
    quarters = rgb(REPORTS / "Jade_cible_dessinee_trois_quarts_depuis_develop.png")
    middle = quarters.width // 2
    views = [
        ("Face", reference, "face"),
        ("Tête vers la gauche", quarters.crop((0, 0, middle, quarters.height)), "orbite35"),
        ("Tête vers la droite", quarters.crop((middle, 0, quarters.width, quarters.height)), "orbite-35"),
    ]
    sheet = Image.new("RGB", (1192, 1196), PAPER)
    draw = ImageDraw.Draw(sheet)
    for i, label in enumerate(("Avant · caméra en plongée", "Proposition · même caméra")):
        draw.text((10 + 596*i, 7), label, font=font(22), fill=INK)
    plunging_widths = {}
    for j, (camera, label) in enumerate((("detail-droite", "Tête vers la gauche"), ("detail-gauche", "Tête vers la droite"))):
        y = 44 + 212*j
        draw.text((10, y), label + " · 40°, plongée 12°", font=font(18), fill=INK)
        original, candidate = [rgb(directory / (camera + ".png")) for directory in (before, after)]
        # Keep the complete orbit in the same frame even with a thin far iris.
        center = eye_frame(original)
        x, cy = (center[0]+center[2])/2, (center[1]+center[3])/2
        area = (x - 220, cy - 54, x + 220, cy + 85)
        for i, image in enumerate((original, candidate)):
            paste(sheet, image, (8 + 596*i, y+28), (574, 181), area)
        plunging_widths[camera] = [[x1-x0 for x0, _, x1, _ in irises(image)] for image in (original, candidate)]
    for i, label in enumerate(("Dessin de Jade", "Avant · moteur AR", "Proposition · même caméra")):
        draw.text((10 + 397*i, 480), label, font=font(22), fill=INK)
    widths = {}
    whites = {}
    for j, (label, art, camera) in enumerate(views):
        y = 516 + 213*j
        draw.text((10, y), label, font=font(18), fill=INK)
        original, candidate = [rgb(directory / (camera + ".png")) for directory in (before, after)]
        framing = eye_frame(original)
        for i, (image, box) in enumerate(((art, eye_frame(art)), (original, framing), (candidate, framing))):
            paste(sheet, image, (8 + 397*i, y+28), (383, 174), box)
        widths[camera] = [[x1-x0 for x0, _, x1, _ in irises(image)] for image in (art, original, candidate)]
        if camera != "face":
            side = 1 if camera == "orbite35" else -1
            whites[camera] = [outer_white_ratio(image, side) for image in (art, original, candidate)]
    draw.text((9, 1159), "Échelle du dessin alignée sur la hauteur de l’iris proche. Vues AR à 0° et ±35°, en perspective.",
              font=font(16), fill=INK)
    sheet.save(out / "yeux-regard.jpg", quality=94, subsampling=0)
    print(json.dumps({"iris_widths_px_left_to_right_drawing_before_after": widths,
                      "light_temporal_sclera_to_iris_height_drawing_before_after": whites,
                      "plunge_widths_px_left_to_right_before_after": plunging_widths}, ensure_ascii=False))


def draw_orbit(before, after, out):
    sheet = Image.new("RGB", (1152, 1772), PAPER)
    draw = ImageDraw.Draw(sheet)
    rows = [
        (("portrait-gauche", "Trois-quarts gauche"), ("portrait-droit", "Trois-quarts droit")),
        (("plongee", "Plongée 12°"), ("clin", "Clin à 0,40 s")),
        (("orbite-60", "Rotation −60°"), ("orbite60", "Rotation +60°")),
        (("orbite-90", "Profil −90°"), ("orbite90", "Profil +90°")),
        (("plongee-haute", "Plongée 30°"), ("triste", "Triste à 0,67 s")),
    ]
    top = 7
    for row, pair in enumerate(rows):
        for side, (view, title) in enumerate(pair):
            draw.text((9 + 571*side, top), title, font=font(19), fill=INK)
            for col, folder in enumerate((before, after)):
                x = 7 + 571*side + 281*col
                draw.text((x, top+27), ("Avant", "Proposition")[col], font=font(15), fill=INK)
                img = rgb(folder / (view + ".png"))
                if row == 0:
                    paste(sheet, img, (x, top+52), (276, 368))
                else:
                    # Square crops retain the eye, temple and nose at their
                    # actual projected positions, including the hidden far eye.
                    paste(sheet, img, (x, top+52), (276, 276), (10, 138, 470, 598))
        top += 425 if row == 0 else 328
    draw.text((8, 1742), "Rendus du GLB par le moteur du salon AR. Fond uni, caméras virtuelles et instants identiques.",
              font=font(16), fill=INK)
    sheet.save(out / "yeux-rotation.jpg", quality=94, subsampling=0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("before", "after", "output"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    a, b = [json.loads((folder / "captures.json").read_text()) for folder in (args.before, args.after)]
    for key in ("rendererSha256", "chromium", "width", "height", "cameras", "framing"):
        if a[key] != b[key]:
            raise ValueError(f"Before/after capture mismatch: {key}")
    args.output.mkdir(parents=True, exist_ok=True)
    draw_comparison(args.before, args.after, args.output)
    draw_orbit(args.before, args.after, args.output)
