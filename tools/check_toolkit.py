"""Optional local comparison with a trusted Agent Toolkit clone, never part of startup."""
from __future__ import annotations

import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PIN = "e5041c177f31f4f46d03eabd664e2c9ba9bf826f"
# Reviewed Jade sources. A change requires a new comparison before refreshing the blob.
SOURCES = {
    "jade-modeling/tools/export_r21_intent_motions.py": "3a18c6a4b69734f4ac697fc65ff1547f22bf30fa",
    "jade-modeling/tools/validate_jade_vts_package.py": "493986b97680f4f938c245188dc02a7b9262b9d9",
    "src/jade_runtime/turn_metrics.py": "b1599230be1e00c38e9d74229be2801a984a4eea",
    "tools/jade_context_benchmark.py": "c0bccf0690aac96aef525b92eb68ade505680482",
    "tools/jade_art_asset_audit.py": "c37c67685a2e2620ea203ee9797c36459d0d4403",
    "tests/test_jade_botanical_ui.py": "88e8b7679737d6dcf4ecaae834f5c4cd6df6fbf8",
    "tests/fixtures/ar-lite-camera.js": "2295f9da9e148c5ca6cdd805ebfec45a9eded861",
    "tests/fixtures/ar-lite-room.js": "b0910d61401249223400afbbb2d4b6a0a64f0008",
    "android/jade/check_delivery.py": "86ee2319d28e2e7fc6eed8fe519f40e1bf002544",
    "src/jade_runtime/mobile_icons.py": "e54fdf141a5772c5a0e849357764b1bcb7803e20",
}
COMPARISONS = {
    "graphics-animation/live2d": ("--jade-root", ROOT),
    "ai/turn-measurement": (ROOT / "src/jade_runtime/turn_metrics.py",),
    "ai/retrieval-evaluation": (ROOT / "tools/jade_context_benchmark.py",),
    "web-qa/asset-inventory": (ROOT / "tools/jade_art_asset_audit.py",),
    "web-qa/pwa-manifest": (ROOT / "tests/test_jade_botanical_ui.py",),
}


def check_sources(root):
    for name, blob in SOURCES.items():
        content = (root / name).read_bytes().replace(b"\r\n", b"\n")
        actual = subprocess.check_output(["git", "hash-object", "--stdin"], input=content)
        if actual.decode().strip() != blob:
            raise ValueError(f"Review Jade source before comparing: {name}")


def export_tools(clone, destination):
    # Read only committed objects. No fetch, checkout, or execution from the working tree.
    names = [f"tools/{group}/tests/compare_source.py" for group in COMPARISONS]
    names += [
        "tools/graphics-animation/live2d/examples/editable-motion.json",
        "tools/graphics-animation/live2d/motion.py",
        "tools/graphics-animation/live2d/package_audit.py",
        "tools/graphics-animation/live2d/tests/test_live2d.py",
        "tools/ai/turn-measurement/turn_metrics.py",
        "tools/ai/retrieval-evaluation/retrieval_metrics.py",
        "tools/web-qa/asset-inventory/asset_inventory.py",
        "tools/web-qa/pwa-manifest/pwa_manifest.py",
        "tools/web-qa/pwa-manifest/tests/test_pwa_manifest.py",
        "tools/mobile-qa/android/apk_release_check.py",
        "tools/data-measurement/ar/synthetic-floor-camera.cjs",
        "tools/data-measurement/ar/synthetic-room.cjs",
    ]
    archive = subprocess.check_output(
        ["git", "--no-replace-objects", "-C", clone, "archive", "--format=zip", PIN, "--", *names],
        env=dict(os.environ, GIT_ALLOW_PROTOCOL="", GIT_NO_LAZY_FETCH="1"),
    )
    with zipfile.ZipFile(io.BytesIO(archive)) as files:
        for name in names:
            target = destination / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(files.read(name))


def load_module(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check_pwa(tools, scratch):
    from src.jade_runtime.mobile_icons import icon_png

    contract = load_module(tools / "web-qa/pwa-manifest/pwa_manifest.py")
    web = ROOT / "src/jade_runtime/mobile_web"
    manifest = json.loads((web / "manifest.webmanifest").read_text(encoding="utf-8"))
    contract.manifest_contract(
        manifest, theme_color="#2f5d45", background_color="#fffdf7",
        required_icons=[("/icon.svg", "any"), ("/icon-192.png", "192x192"), ("/icon-512.png", "512x512")],
    )
    contract.png_dimensions(web / "splash-jade.png")
    for size in (192, 512):
        icon = scratch / f"icon-{size}.png"
        icon.write_bytes(icon_png(size))
        contract.check_png(icon, size, size)
    print("Jade PWA: palette, three declarations, splash header and two generated PNG sizes")


def check_apk(verify_archive, scratch):
    """Compare only shared member integrity checks, leaving Jade's privacy rules native."""
    from android.jade import check_delivery as delivery

    prefix = "assets/models/next/"
    source = scratch / "coat.png"
    source.write_bytes(b"fixture")
    model = {"FileReferences": {"Textures": [source.name]}}
    profile = {"sha256": {prefix + source.name: hashlib.sha256(source.read_bytes()).hexdigest()}}
    apk = scratch / "fixture.zip"
    for case in ("valid", "missing", "changed"):
        with zipfile.ZipFile(apk, "w") as archive:
            archive.writestr(prefix + "Jade.model3.json", json.dumps(model))
            if case != "missing":
                archive.writestr(prefix + source.name, b"wrong" if case == "changed" else source.read_bytes())
        with (zipfile.ZipFile(apk) as archive,
              patch.object(delivery, "read_manifest", return_value=(None, "")),
              patch.object(delivery, "inventory", return_value=({source.name: (source, scratch)}, model))):
            try:
                delivery.check_artwork(archive)
                native = True
            except ValueError:
                native = False
        try:
            verify_archive(apk, profile)
            shared = True
        except ValueError:
            shared = False
        if native != shared or native != (case == "valid"):
            raise ValueError(f"Unexpected APK verdict for {case}: Jade={native}, shared={shared}")
    print("APK member parity: accepted original, rejected missing and modified members")


def main():
    directory = os.environ.get("AGENT_TOOLKIT_DIR")
    if not directory or not Path(directory).is_dir():
        raise SystemExit("Set AGENT_TOOLKIT_DIR to a trusted local clone. See PROJECT_TOOLKIT.md.")
    check_sources(ROOT)
    sys.path.insert(0, str(ROOT))
    with tempfile.TemporaryDirectory(prefix="jade-parity-") as tmp:
        scratch = Path(tmp)
        export_tools(Path(directory).resolve(), scratch)
        tools = scratch / "tools"
        for group, args in COMPARISONS.items():
            # The pinned comparisons use assertions. Do not inherit PYTHONOPTIMIZE.
            subprocess.run([sys.executable, "-E", "-B", tools / group / "tests/compare_source.py", *args],
                           cwd=scratch, check=True)
        subprocess.run(["node", ROOT / "tools/check_toolkit_ar.cjs", tools / "data-measurement/ar"],
                       cwd=scratch, check=True)
        check_pwa(tools, scratch)
        apk = load_module(tools / "mobile-qa/android/apk_release_check.py")
        check_apk(apk.verify_archive, scratch)
    print(f"Jade local checks passed with Agent Toolkit {PIN}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError, zipfile.BadZipFile) as error:
        raise SystemExit(f"Jade parity failed: {error}") from None
