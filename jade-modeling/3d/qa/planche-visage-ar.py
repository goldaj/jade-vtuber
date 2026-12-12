"""Assemble the stills from controle-visage-ar.cjs without changing any face pixels."""
import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


REFERENCE = Path(__file__).resolve().parents[2] / "reports" / "Jade_portrait_frontal_mobile_develop_990dfbe.png"
INK = "#26352e"
PAPER = "#faf9f5"


def font(size):
    for family in ("DejaVuSans.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(family, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def panel(sheet, image, x, y, width, label, crop=None):
    ImageDraw.Draw(sheet).text((x + 5, y + 3), label, fill=INK, font=font(18))
    with Image.open(image) as source:
        portrait = source.crop(crop) if crop else source
        size = (width, round(width * portrait.height / portrait.width))
        sheet.paste(portrait.convert("RGB").resize(size, Image.Resampling.LANCZOS), (x, y + 31))


def build(before, after, output):
    a, b = [json.loads((d / "captures.json").read_text()) for d in (before, after)]
    for key in ("rendererSha256", "chromium", "width", "height", "cameras", "framing"):
        if a[key] != b[key]:
            raise ValueError(f"Les captures diffèrent pour {key}")
    output.mkdir(parents=True, exist_ok=True)
    comparison = Image.new("RGB", (984, 714), PAPER)
    panel(comparison, before / "detail-plongee.png", 8, 8, 480, "Avant  ·  plongée 12°")
    panel(comparison, after / "detail-plongee.png", 496, 8, 480, "Proposition  ·  même caméra")
    ImageDraw.Draw(comparison).text((12, 686),
        "Rendus du modèle par le moteur AR sur fond uni, avec une caméra virtuelle.", fill=INK, font=font(16))
    comparison.save(output / "visage-plongee.jpg", quality=94, subsampling=0)

    angles = Image.new("RGB", (984, 1547), PAPER)
    # Match the inter-pupil distance on the front artwork to the frontal GLB camera.
    # This is a linear crop with uniform scaling; the figure's shape is preserved.
    panel(angles, REFERENCE, 8, 6, 316, "Dessin 2D  ·  face", (341, 187, 842, 855))
    panel(angles, before / "detail-frontal.png", 334, 6, 316, "Avant  ·  face")
    panel(angles, after / "detail-frontal.png", 660, 6, 316, "Proposition  ·  face")
    rows = [
        ("detail-gauche", "Trois-quarts −40°", "detail-droite", "Trois-quarts +40°"),
        ("profil-gauche", "Profil −90°", "profil-droit", "Profil +90°"),
        ("dessous", "Dessous −20°", "surprise", "Surprise à 0,30 s"),
    ]
    for row, (left, left_title, right, right_title) in enumerate(rows):
        y = 470 + row * 347
        for side, (camera, title) in enumerate(((left, left_title), (right, right_title))):
            for version, (directory, label) in enumerate(((before, "avant"), (after, "après"))):
                crop = None
                if camera.startswith("profil-"):
                    crop = (115, 206, 337, 502) if camera == "profil-gauche" else (143, 206, 365, 502)
                x = 8 + (side * 2 + version) * 244
                panel(angles, directory / f"{camera}.png", x, y, 237, f"{title} · {label}", crop)
    ImageDraw.Draw(angles).text((12, 1518),
        "Rendus AR sur fond uni. Le dessin 2D de référence figure en haut à gauche.", fill=INK, font=font(16))
    angles.save(output / "visage-angles.jpg", quality=93, subsampling=0)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("before", "after", "output"):
        cli.add_argument(arg, type=Path)
    args = cli.parse_args()
    build(args.before, args.after, args.output)
