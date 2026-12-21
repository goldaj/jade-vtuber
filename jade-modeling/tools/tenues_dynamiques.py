"""Reproduce the v58 editor candidate from the exact winter study integrated in 2.4.4."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "recherche/hiver-v57"
WORK = ROOT / "assets/live2d/r21_professional_art/working_v005"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(args.lab / "tools/wardrobe"))
    from cubism_document import Document
    import secondary

    hashes = json.loads((SOURCE / "empreintes.json").read_bytes())

    def checked(name):
        path = SOURCE / name
        if hashlib.sha256(path.read_bytes()).hexdigest() != hashes[name]:
            raise ValueError(f"Different winter study asset or missing LFS object: {name}")
        return path

    recipe = json.loads((WORK / "tenues/inertie.json").read_bytes())
    base = json.loads(checked("runtime/B.physics3.json").read_bytes())
    ph = secondary.physics(base, recipe)
    if args.out.exists():
        raise FileExistsError("Use a new folder for the Cubism project")
    doc = Document(checked("source/Jade_Hiver_Etude.cmo3"), "Jade/v58/garments")
    secondary.apply(doc, recipe)
    args.out.mkdir(parents=True)
    for name in ("Jade_Parure.psd", "Jade_Nocturne.psd", "Jade_Souliers.psd",
                 "jade_cubism_v005_r21_rig_only_v2.psd"):
        shutil.copyfile(WORK / name, args.out / name)
    shutil.copyfile(checked("source/Jade_Hiver.psd"), args.out / "Jade_Hiver.psd")
    digest = doc.save(args.out / "Jade_r21_v58_tenues.cmo3")
    (args.out / "Jade_r21_mobile.physics3.json").write_text(
        json.dumps(ph, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8", newline="\n")
    print(json.dumps(dict(cmo=digest, parameters=len(doc.params), groups=len(ph["PhysicsSettings"]))))


if __name__ == "__main__":
    main()
