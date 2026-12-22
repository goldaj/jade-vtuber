"""Keep the wardrobe, runtime switch and portable model inventory in agreement."""
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "jade-modeling/assets/live2d/r21_professional_art"
CLOTHES = ART / "working_v005/tenues"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def asset(path):
    with path.open("rb") as stream:
        if stream.peek(100).startswith(b"version https://git-lfs.github.com/spec/v1"):
            lines = stream.read().decode("ascii").splitlines()
            return lines[1].removeprefix("oid sha256:"), int(lines[2].removeprefix("size "))
        return hashlib.file_digest(stream, "sha256").hexdigest(), path.stat().st_size


@unittest.skipIf((ROOT/"PREVIEW_NOT_FOR_PUBLICATION.txt").is_file() and not (ROOT/"jade-modeling").exists(),
                 "The private preview excludes the modeling workshop")
class Wardrobe(unittest.TestCase):
    def setUp(self):
        self.profile = read(CLOTHES/"patron.json")
        self.rig = self.profile["rig"]
        self.rose = read(CLOTHES/"rose.json")

    def test_mobile_web_android_and_desktop_catalogues(self):
        from src.jade_runtime.avatar_r21 import R21_OUTFITS
        spec = importlib.util.spec_from_file_location("catalogue", ROOT/"tools/jade_r21_outfits.py")
        catalogue = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(catalogue)
        for file, text in catalogue.outputs().items():
            self.assertEqual(file.read_text(encoding="utf-8"), text, file.name)
        self.assertEqual(list(R21_OUTFITS), self.rose["rig"]["selector"]["states"])
        self.assertEqual(R21_OUTFITS[:4], ("green", "base", "gothic", "winter"))

    def test_unchanged_runtime_excluding_the_new_outfit_materials(self):
        from src.jade_runtime.avatar_r21 import R21_MANIFEST, R21_MODEL
        original = read(CLOTHES/self.profile["model"])
        delivered = read(R21_MODEL/R21_MANIFEST)
        current, previous = (p["FileReferences"] for p in (delivered, original))
        info = read(R21_MODEL/current["DisplayInfo"])
        self.assertEqual([x.get("Name") for x in info["Parameters"] if x["Id"] == "ParamJadeOutfit"], ["Tenue"])
        v58 = read(CLOTHES/self.rose["model"])["FileReferences"]
        self.assertEqual(v58["Textures"][:-1], previous["Textures"])
        self.assertEqual(current["Textures"][:-1], v58["Textures"])
        self.assertEqual(current["Physics"], v58["Physics"])
        self.assertIn("ParamJadeHairAccessory", [p["Id"] for p in info["Parameters"]])
        self.assertNotEqual(current["Moc"], previous["Moc"])
        physics = read(R21_MODEL/current["Physics"])
        base = read(R21_MODEL/previous["Physics"])["PhysicsSettings"]
        self.assertEqual(physics["PhysicsSettings"][:len(base)], base)
        channels = read(CLOTHES/"inertie.json")["channels"]
        added = {c["parameter"] for c in channels} | {"ParamJadeKnitHem", "ParamJadeTieL", "ParamJadeTieR"}
        self.assertTrue(added <= {p["Id"] for p in info["Parameters"]})
        self.assertCountEqual([o["Destination"]["Id"] for g in physics["PhysicsSettings"][len(base):]
                               for o in g["Output"]], added)
        for key in ("Moc", "DisplayInfo", "Textures", "Physics"):
            del previous[key], current[key]
        self.assertEqual(original, delivered)

    def test_material_ownership_and_visible_sets(self):
        self.assertEqual(asset(CLOTHES/self.profile["source"])[0], self.rig["sourceSha256"])
        replaced = set(self.rig["replaced"])
        self.assertEqual(replaced, {f"JAD_R21_ARM_{side}_WHOLE" for side in "LR"} |
                         {f"JAD_R21_LEG_FOOT_{side}_CONTINUOUS" for side in "LR"})
        plan = {key: [] if key in replaced else [0] for key in self.rig["original"]}
        for sheet in self.profile["sheets"]:
            self.assertEqual(asset(CLOTHES/sheet["file"])[0], sheet["sha256"])
            for part in sheet["pieces"]:
                if "art" in part:
                    ref = part["art"]
                    self.assertEqual(asset(CLOTHES/ref["file"])[0], ref["sha256"], part["id"])
                self.assertNotIn(part["id"], plan)
                if 0 in part["rig"]["show"]:
                    self.assertIn(part["rig"]["donor"], replaced)
                plan[part["id"]] = part["rig"]["show"]
        visible = [{k for k, values in plan.items() if i in values}
                   for i, _ in enumerate(self.rig["selector"]["states"])]
        arms = {f"JAD_R21_BARE_ARM_{side}" for side in "LR"}
        legs = {f"JAD_R21_BARE_LEG_{side}" for side in "LR"}
        shoes = {f"JAD_R21_GREEN_SHOE_{side}" for side in "LR"}
        self.assertEqual(visible[0], (set(self.rig["original"]) - replaced) | arms | legs | shoes)
        self.assertEqual(visible[0] & visible[1], arms | legs)
        self.assertEqual(visible[0] & visible[2], arms)
        self.assertEqual(visible[1] & visible[2],
                         {"JAD_R21_BARE_ARM_L", "JAD_R21_BARE_ARM_R", "JAD_R21_BASE_NECKLINE"})
        self.assertIn("JAD_R21_BASE_BRIEF", visible[1])
        self.assertIn("JAD_R21_BASE_BRA", visible[1])
        winter = {key for key in plan if key.startswith("JAD_R21_HIVER_")}
        self.assertEqual(visible[3], winter | arms | {"JAD_R21_BASE_NECKLINE"})
        self.assertTrue(winter.isdisjoint(set().union(*visible[:3])))
        self.assertIn("JAD_R21_HIVER_MAILLE", winter)
        self.assertIn("JAD_R21_HIVER_RUBAN", winter)
        for side in "LR":
            for name in ("MANCHE", "REVERS", "FLANELLE", "CHAUSSON", "RESERVE"):
                self.assertIn(f"JAD_R21_HIVER_{name}_{side}", winter)
            self.assertIn("JAD_R21_BARE_LEG_"+side, visible[1])
            self.assertEqual(plan["JAD_R21_BARE_FOOT_"+side], [1])
            self.assertEqual(plan["JAD_R21_GREEN_SHOE_"+side], [0])
            self.assertIn("JAD_R21_NOIR_BOOT_"+side, visible[2])
            self.assertIn("JAD_R21_NOIR_DROP_"+side, visible[2])
        for a, b, state in self.rig["seams"]:
            self.assertIn(state, plan[a])
            self.assertIn(state, plan[b])

    def test_rose_extends_only_clothes_and_separates_hair_clip(self):
        spec = self.rose
        self.assertEqual(asset(CLOTHES/spec["source"])[0], spec["rig"]["sourceSha256"])
        sheet, = spec["sheets"]
        self.assertEqual(asset(CLOTHES/sheet["file"])[0], sheet["sha256"])
        clip = spec["rig"]["extend"]["accessory"]
        self.assertEqual(clip["selector"]["states"], ["none", "daisy", "rose"])
        self.assertEqual(clip["detach"], {"JAD_R21_BOB_BOW": [1]})
        parts = {p["id"].removeprefix("JAD_R21_ROSE_"): p["rig"] for p in sheet["pieces"]}
        self.assertEqual(len(parts), 16)
        decoration = parts.pop("BARRETTE")
        self.assertEqual(decoration["selector"], clip["selector"]["id"])
        self.assertEqual(decoration["show"], [2])
        for name, part in parts.items():
            self.assertEqual(part["show"], [4], name)

    def test_sock_opening_wraps_each_ankle(self):
        pieces = {p["id"]: p for p in self.rose["sheets"][0]["pieces"]}
        base = {p["id"]: p["rig"] for s in self.profile["sheets"] for p in s["pieces"]}
        for side in ("L", "R"):
            front = pieces["JAD_R21_ROSE_SOCQUETTE_" + side]
            back = pieces["JAD_R21_ROSE_SOCQUETTE_DOS_" + side]
            leg = base["JAD_R21_BARE_LEG_" + side]
            self.assertLess(back["rig"]["order"], leg["order"])
            self.assertLess(leg["order"], front["rig"]["order"])
            for key in ("donor", "rails", "show"):
                self.assertEqual(front["rig"][key], back["rig"][key])
            self.assertEqual(front["rig"]["donor"], leg["donor"])
            self.assertTrue(front["upperEdge"])
            for x, y in front["upperEdge"]:
                self.assertLess(back["rows"][0][0], y)
                self.assertLess(y, back["rows"][-1][0])
                self.assertTrue(all(left < x < right for _, left, right in back["rows"]))

    def test_catalogue_covers_sources_and_active_assets(self):
        entries = {item["path"]: item for item in read(ROOT/"jade-modeling/ASSET_MANIFEST.json")}
        app = (CLOTHES/self.profile["delivery"]["manifest"]).resolve()
        materials = read(app)["FileReferences"]
        files = [app, (CLOTHES/self.profile["model"]).resolve(), CLOTHES.parent/(self.profile["output"]+".cmo3")]
        files += [CLOTHES.parent/(s["id"]+".psd") for s in self.profile["sheets"]]
        files += [CLOTHES/"patron.json", CLOTHES/self.profile["brief"]]
        files += [CLOTHES/"rose.json", CLOTHES/self.rose["brief"], CLOTHES/self.rose["sheets"][0]["file"],
                  (CLOTHES/self.rose["model"]).resolve(), CLOTHES.parent/"Jade_Rose.psd",
                  CLOTHES.parent/(self.rose["output"]+".cmo3")]
        for profile in (self.profile, self.rose):
            for entry in profile["delivery"]["textures"].values():
                file = CLOTHES/entry["file"]
                self.assertEqual(asset(file)[0], entry["sha256"])
                files.append(file)
        files += [CLOTHES/s["file"] for s in self.profile["sheets"]]
        files += sorted({CLOTHES/p["art"]["file"]
                         for s in self.profile["sheets"] for p in s["pieces"] if "art" in p})
        files += [app.parent/materials[k] for k in ("Moc", "DisplayInfo", "Physics")]
        files += [CLOTHES/"inertie.json", CLOTHES.parent/"Jade_r21_v58_tenues.cmo3"]
        files += [app.parent/t for t in materials["Textures"]]
        for file in files:
            entry = entries[file.relative_to(ROOT).as_posix()]
            with self.subTest(asset=file.name):
                self.assertEqual(asset(file), (entry["sha256"], entry["bytes"]))
