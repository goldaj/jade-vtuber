"""Compile the real r21 render passes for Jade's private wardrobe, offline.

Uses the same enrolled material and licensed SDK as the mobile renderer.
The packed render passes and index stay under the private profile, outside Git.
"""
from __future__ import annotations

import argparse
import base64
from http.server import ThreadingHTTPServer
from io import BytesIO
import json
from pathlib import Path
import sys
import tempfile
import threading
import zipfile

import jade_r21_visual_qa as qa
from jade_r21_outfit_qa import expected

sys.path.insert(0, str(qa.ROOT))

from src.jade_runtime.mobile_local_outfit import LocalOutfit
from src.jade_runtime.wardrobe_views import FRAME, RECT, WardrobeViews, _surface, version


def pack(png):
    """Pack only drawn pixels so a live lookup never decodes dozens of full canvases."""
    import pygame
    frame = pygame.image.load(BytesIO(png), "pass.png")
    if frame.get_size() != FRAME:
        raise ValueError("unexpected render size")
    rect = frame.get_bounding_rect()
    pixels = pygame.image.tobytes(frame.subsurface(rect), "RGBA") if rect else b""
    return RECT.pack(*rect) + pixels


def verify(archive, sequence, reference):
    import pygame
    full = pygame.Surface(FRAME)
    full.fill((248, 242, 231))
    full.blit(pygame.image.load(BytesIO(reference), "r21.png"), (0, 0))
    if full.get_at((FRAME[0]//2, FRAME[1]//2)) == full.get_at((0, 0)):
        raise ValueError("empty reference")
    a = pygame.image.tobytes(full, "RGB")
    b = pygame.image.tobytes(_surface(archive, sequence), "RGB")
    delta = sum(abs(x-y) for x, y in zip(a, b)) / len(a)
    if delta > .6:
        raise ValueError(f"WebGL difference {delta:.3f}")
    return round(delta, 3)


def html():
    files = ("vendor/pixi.min.js", "vendor/pixi-unsafe-eval.min.js", "vendor/live2dcubismcore.min.js",
             "vendor/cubism4.min.js", "assets/dressing.js")
    return ("<!doctype html><meta charset=utf-8><title>Jade r21</title>" +
            "".join(f'<script src="/{name}"></script>' for name in files)).encode()


def build(profile, sdk, chromium):
    from playwright.sync_api import sync_playwright
    if profile.resolve().is_relative_to(qa.ROOT.resolve()):
        raise ValueError("Choose a private PC profile")
    profile.mkdir(exist_ok=True, parents=True)
    material = LocalOutfit(profile)
    current = material.current()
    page_data = material.current(download=True) if current else None
    if current and not page_data:
        raise ValueError("Local material unavailable")
    gallery = WardrobeViews(profile, material)
    gallery.path.parent.mkdir(exist_ok=True)
    pattern = qa.ROOT / "jade-modeling/assets/live2d/r21_professional_art/working_v005/tenues/patron.json"
    clothes = list(expected(json.loads(pattern.read_bytes())))
    server = ThreadingHTTPServer(("127.0.0.1", 0), qa.handler_for(sdk, html))
    base = f"http://127.0.0.1:{server.server_port}/"
    threading.Thread(target=server.serve_forever, daemon=True).start()
    target = None
    try:
        def route(request):
            url = request.request.url
            if url == base + "material" and page_data:
                return request.fulfill(body=page_data, content_type="image/png", headers={"Cache-Control": "no-store"})
            return request.continue_() if url.startswith(base) else request.abort()

        with sync_playwright() as pw, pw.chromium.launch(
            executable_path=chromium, headless=True, timeout=120000,
            args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--disable-background-networking",
                  "--renderer-process-limit=1", "--no-first-run", "--disable-extensions"]) as browser:
            context = browser.new_context(service_workers="block")
            context.route("**/*", route)
            page = context.new_page()
            page.goto(base, wait_until="domcontentloaded", timeout=90000)
            source = Path(__file__).with_suffix(".js").read_text(encoding="utf-8")
            report = page.evaluate(source, {"local": bool(current), "clothing": clothes,
                                            "width": FRAME[0], "height": FRAME[1]})
            print("Combinations", len(report["table"]), "render passes", report["count"], flush=True)
            if not 0 < report["count"] < 300 or len(report["table"]) != (51840 if current else 36000):
                raise ValueError("Unexpected rendering grid")
            with tempfile.NamedTemporaryFile(dir=gallery.path.parent, delete=False) as out:
                target = Path(out.name)
                with zipfile.ZipFile(out, mode="w") as archive:
                    index = dict(version=version(), material=current and current["sha256"], **report)
                    archive.writestr("index.json", json.dumps(index, separators=(",", ":")), zipfile.ZIP_DEFLATED)
                    for i in range(report["count"]):
                        png = base64.b64decode(page.evaluate("i => pass(i)", i), validate=True)
                        archive.writestr(f"{i}.rgba", pack(png), zipfile.ZIP_DEFLATED)
            if current != material.current():
                raise ValueError("Material changed during export")
            # Compare a complete WebGL frame to the same selection assembled
            # from our independent passes before replacing the previous book.
            samples = [
                ["winter","winter",1,"rose",0,0], ["winter","winter",33,"rose",1,2],
                ["green","winter",3,"rose",0,0], ["rose","winter",24,"base",0,1],
                ["winter","winter",5,"green",1,0], ["rose","rose",56,"green",0,0],
                ["rose","rose",56,"rose",1,0,2], ["rose","green",0,"rose",0,0,1],
                ["winter","rose",24,"base",0,2,2], ["rose","gothic",36,"green",1,3,1],
                ["rose","winter",8,"rose",1,0], ["gothic","rose",48,"gothic",0,1],
                ["green","green",0,"green",0,0], ["gothic","gothic",6,"gothic",1,3],
                ["winter","winter",1,"winter",0,0], ["winter","base",1,"gothic",0,1],
                ["base","base",0,"base",1,0], ["gothic","winter",0,"green",0,2],
                ["gothic","base",0,"base",0,0], ["gothic","gothic",2,"green",1,1],
                ["green","gothic",5,"winter",1,3], ["winter","green",4,"base",1,2],
            ]
            if current:
                samples += [["local","rose",56,"rose",1,0,1], ["rose","local",0,"green",0,0,2],
                            ["local","local",0,"base",0,0], ["local","base",0,"winter",1,1],
                            ["winter","local",1,"gothic",0,3], ["base","local",4,"base",1,2]]
            with zipfile.ZipFile(target) as archive:
                errors = []
                for item in samples:
                    png = base64.b64decode(page.evaluate("i => pass(i)", item), validate=True)
                    passes = list(report["table"]["/".join(map(str, item[:6]))])
                    if len(item) > 6:
                        passes.append(report["clips"][str(item[4]) + ("/daisy" if item[6] == 1 else "/rose")])
                    errors.append(verify(archive, passes, png))
                if current:
                    before = page.evaluate("originalLocal()")
                    after = page.evaluate("pass(['local','local',0,'base',0,0])")
                    standard = page.evaluate("pass(['base','base',0,'base',0,0])")
                    if before != after or after == standard:
                        raise ValueError("The complete Local pose does not match the registered artwork")
                    print("Full Local matches original binding, distinct from public", flush=True)
                print("Verified", len(samples), "max mean error", max(errors), flush=True)
            target.replace(gallery.path)
    finally:
        server.shutdown()
        server.server_close()
        if target is not None:
            target.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-dir", type=Path, required=True)
    parser.add_argument("--sdk-dir", type=Path, required=True)
    parser.add_argument("--chromium", required=True)
    args = parser.parse_args()
    build(args.private_dir, args.sdk_dir, args.chromium)
