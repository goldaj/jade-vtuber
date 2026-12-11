"""Compare Jade's central fringe in still poses and a timed AR speech gesture."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


REPORTS = Path(__file__).resolve().parents[2] / "reports"
FRONT = REPORTS / "Jade_portrait_frontal_mobile_develop_990dfbe.png"
QUARTERS = REPORTS / "Jade_cible_dessinee_trois_quarts_depuis_develop.png"
PAPER = "#faf8f3"
INK = "#263a30"


def label(canvas, position, text, size):
    for family in ("DejaVuSans.ttf", "arial.ttf"):
        try:
            font = ImageFont.truetype(family, size)
            break
        except OSError:
            continue
    else:
        font = ImageFont.load_default(size=size)
    ImageDraw.Draw(canvas).text(position, text, font=font, fill=INK)


def put(canvas, filepath, box, position, size):
    with Image.open(filepath) as source:
        view = source.crop(box).convert("RGB")
    scale = min(size[0] / view.width, size[1] / view.height)
    view = view.resize((round(view.width * scale), round(view.height * scale)), Image.Resampling.LANCZOS)
    canvas.paste(view, (position[0] + (size[0] - view.width)//2, position[1] + (size[1] - view.height)//2))


def detail_sheet(before, after, out):
    sheet = Image.new("RGB", (1152, 952), PAPER)
    label(sheet, (14, 8), "La frange entre les sourcils", 29)
    label(sheet, (14, 54), "Le dessin donne la forme des mèches. Chaque paire de rendus utilise la même caméra.", 18)
    for i, title in enumerate(("Dessin de référence", "Avant", "Proposition")):
        label(sheet, (14 + 380*i, 101), title, 23)
    rows = (("Face", "face", FRONT, (412, 421, 762, 610)),
            ("Trois-quarts +40°", "detail-droite", QUARTERS, (175, 344, 458, 497)),
            ("Trois-quarts −40°", "detail-gauche", QUARTERS, (1090, 344, 1373, 497)))
    for j, (title, name, reference, area) in enumerate(rows):
        y = 145 + 237*j
        label(sheet, (14, y), title, 17)
        put(sheet, reference, area, (14, y+28), (364, 192))
        for i, folder in enumerate((before, after), 1):
            put(sheet, folder / (name + ".png"), (80, 267, 400, 436),
                (14 + 380*i, y+28), (364, 192))
    label(sheet, (14, 867), "Les deux vues à 40° sont prises de 12° au-dessus du regard.", 17)
    label(sheet, (14, 902), "Les trois-quarts dessinés ont leur propre pose et leur propre perspective.", 17)
    sheet.save(out / "frange-details.png", optimize=True)


def rotation_sheet(before, after, out):
    sheet = Image.new("RGB", (1080, 1312), PAPER)
    label(sheet, (14, 8), "La coiffure dans son ensemble", 29)
    for i, name in enumerate(("Trois-quarts −40°", "Face", "Trois-quarts +40°")):
        label(sheet, (12 + 356*i, 65), name, 19)
    for j, (folder, title) in enumerate(((before, "Avant"), (after, "Proposition"))):
        y = 110 + 359*j
        label(sheet, (12, y), title, 20)
        for i, yaw in enumerate((-40, 0, 40)):
            put(sheet, folder / f"coiffure{yaw}.png", (0, 154, 480, 570),
                (12 + 356*i, y+29), (344, 306))
    label(sheet, (14, 837), "La pointe des mèches en oblique", 24)
    for i, (name, title) in enumerate((("orbite-90", "Profil −90°"),
                                      ("dessous-frange", "Depuis le dessous"),
                                      ("orbite90", "Profil +90°"))):
        x = 12 + 356*i
        label(sheet, (x, 878), title, 17)
        box = (65, 208, 415, 406) if name == "dessous-frange" else (65, 224, 415, 422)
        for j, folder in enumerate((before, after)):
            put(sheet, folder / (name + ".png"), box, (x, 929 + 204*j), (344, 167))
    label(sheet, (12, 903), "Avant", 15)
    label(sheet, (12, 1106), "Proposition", 15)
    sheet.save(out / "frange-rotation.jpg", quality=94, subsampling=0)


def pixels(path):
    with Image.open(path) as source:
        return np.asarray(source.convert("RGB"), dtype=np.int16)


def hair_mask(rgb):
    r, g, b = rgb.transpose(2, 0, 1)
    return (g > r-4) & (g-b > 18) & (g > 48)


def blue_mask(rgb):
    r, g, b = rgb.transpose(2, 0, 1)
    return (b > 145) & (b-r > 65) & (g-r > 15) & (b-g > 8)


def small_islands(mask):
    """Count enclosed, non-hair islands up to 9 px among the middle tips."""
    remaining = set(zip(*np.where(~mask)))
    count = 0
    while remaining:
        work = [remaining.pop()]
        size = 0
        enclosed = True
        while work:
            y, x = work.pop()
            size += 1
            if y in (0, mask.shape[0]-1) or x in (0, mask.shape[1]-1):
                enclosed = False
            for point in ((y-1,x), (y+1,x), (y,x-1), (y,x+1)):
                if point in remaining:
                    work.append(point)
                    remaining.remove(point)
        count += int(enclosed and size <= 9)
    return count


def compare_stills(before, after):
    results = {}
    crops = {"face": (149, 286, 327, 360), "detail-droite": (128, 289, 232, 370),
             "detail-gauche": (248, 289, 352, 370)}
    for name, (x0,y0,x1,y1) in crops.items():
        old, new = (pixels(folder / (name + ".png")) for folder in (before, after))
        old_blue, new_blue = blue_mask(old), blue_mask(new)
        results[name] = {
            "blue_iris_pixels_before_after": [int(old_blue.sum()), int(new_blue.sum())],
            "changed_existing_blue_pixels": int(np.count_nonzero(old_blue & np.any(old != new, axis=2))),
            "enclosed_non_green_islands_up_to_9px": [small_islands(hair_mask(rgb[y0:y1, x0:x1])) for rgb in (old, new)],
        }
        if name == "face":
            # The right-hand parting beside the broad central lock should
            # open at its tip. Monitor the skin revealed high up at its root.
            counts = []
            for rgb in (old, new):
                r, g, b = rgb[266:316, 221:281].transpose(2, 0, 1)
                counts.append(int(((r > 210) & (r-g > 8) & (r-b > 14)).sum()))
            results[name]["upper_parting_skin_pixels_before_after"] = counts
    return results


def append_motion(frames, folders, cameras, title):
    masks = [[], []]
    iris_counts = [[], []]
    for camera in cameras:
        name = camera["name"] + ".png"
        sheet = Image.new("RGB", (658, 360), PAPER)
        label(sheet, (12, 5), title, 21)
        label(sheet, (12, 36), "Avant", 17)
        label(sheet, (340, 36), "Proposition", 17)
        for i, folder in enumerate(folders):
            rgb = pixels(folder / name)
            # One rendered pixel per output pixel. Resampling can hide a one-pixel blink.
            sheet.paste(Image.fromarray(rgb[252:510, 84:390].astype("uint8")), (12 + 328*i, 62))
            masks[i].append(hair_mask(rgb[282:376, 122:234]))
            iris_counts[i].append(int(blue_mask(rgb[305:432, 111:174]).sum()))
        label(sheet, (12, 329), f"{camera['clip']} · +40° · caméra fixe · {camera['timeMs']/1000:.2f} s".replace(".", ","), 16)
        frames.append(sheet)
    # A reversible one-frame classification is a flicker candidate, not proof:
    # an animated silhouette passing a fixed pixel can also cross it twice.
    transient = []
    for sequence in masks:
        stack = np.stack(sequence)
        events = (stack[:-2] == stack[2:]) & (stack[1:-1] != stack[:-2])
        transient.append(int(events.sum()))
    return {"one_frame_green_transitions_before_after": transient,
            "minimum_far_iris_blue_pixels_before_after": [min(counts) for counts in iris_counts]}


def matching_captures(folders):
    pair = [json.loads((folder / "captures.json").read_text()) for folder in folders]
    for key in ("cameras", "width", "height", "framing", "rendererSha256", "chromium", "defaultClip", "defaultTimeMs"):
        if pair[0][key] != pair[1][key]:
            raise ValueError(f"Les conditions de capture ont changé : {key}")
    if (pair[0]["width"], pair[0]["height"]) != (480, 640):
        raise ValueError("Le cadrage de mesure suppose un rendu de 480 × 640.")
    return pair


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("before", "after", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--flexion", nargs=2, type=Path, metavar=("BEFORE", "AFTER"),
                        required=True, help="Prises de la suite frange-flexion.")
    args = parser.parse_args()
    still_pair = matching_captures((args.before, args.after))
    turn_pair = matching_captures(args.flexion)
    for a, b in zip(still_pair, turn_pair):
        if a["glbSha256"] != b["glbSha256"] or a["rendererSha256"] != b["rendererSha256"]:
            raise ValueError("La flexion et la parole doivent utiliser le même modèle et le même moteur.")
    frames = []
    args.output.mkdir(parents=True, exist_ok=True)
    detail_sheet(args.before, args.after, args.output)
    rotation_sheet(args.before, args.after, args.output)
    result = compare_stills(args.before, args.after)
    for pair, folders, clip, end_ms, title in (
        (still_pair, (args.before, args.after), "Serious_A", 1500, "Les mèches centrales en parole"),
        (turn_pair, args.flexion, "Playful_A", 1200, "Les mèches suivent le mouvement de tête"),
    ):
        cameras = [c for c in pair[0]["cameras"] if c.get("clip") == clip]
        if [c["timeMs"] for c in cameras] != list(range(0, end_ms+1, 50)):
            raise ValueError(f"Échantillonnage incomplet dans {clip}.")
        result[clip] = append_motion(frames, folders, cameras, title)
    frames[0].save(args.output / "frange-parole.webp", save_all=True,
                   append_images=frames[1:], duration=50, loop=0, lossless=True, method=3)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
