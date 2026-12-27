"""Private, offline mobile QA. Use the actual API manifest, SDK and dressing selectors."""

import argparse
import base64
import json
from pathlib import Path
from http.server import ThreadingHTTPServer
import sys
import tempfile
import subprocess
import threading
from urllib.parse import urlparse

import jade_r21_visual_qa as qa
from jade_r21_expression_qa import DRIVER

HERE = Path(__file__).parent
sys.path.insert(0, str(qa.ROOT))

from src.jade_runtime.mobile_gateway import MobileGateway  # noqa: E402
from src.jade_runtime.mobile_local_outfit import LocalOutfit  # noqa: E402
from src.jade_runtime.gestures import PILOTS  # noqa: E402


def html():
    scripts = [
        "vendor/pixi.min.js",
        "vendor/pixi-unsafe-eval.min.js",
        "vendor/live2dcubismcore.min.js",
        "vendor/cubism4.min.js",
        "assets/dressing.js",
        "assets/articulation.js",
    ]
    return (
        "<!doctype html><meta charset=utf-8>" + "".join(f'<script src="/{s}"></script>' for s in scripts)
    ).encode()


def sweep(page, args, local):
    page.add_script_tag(path=str(args.lab / "tools/wardrobe/gesture/sweep.js"))
    page.add_script_tag(path=str(HERE / "jade_r21_gesture_qa.js"))
    looks = page.evaluate(
        (HERE / "jade_r21_lookbook.js").read_text("utf8"),
        dict(motions=True, width=600, height=950, local=local, clothing=[]),
    )
    if args.mode == "capture":
        records = []
        values = json.loads((qa.WEB / "r21-joints.json").read_bytes())["clips"]
        for name in ("green", "winter", "gothic", "rose", "mixed", "wrapped", "dress", "open", "cozyFlat"):
            for i, (ident, title) in enumerate(PILOTS.items()):
                for tight in [False, True]:
                    replay = dict(
                        id=ident,
                        ms=values[ident]["accent"],
                        side="left" if tight else "right",
                        name=name,
                        tight=tight,
                        alpha=True,
                    )
                    png = page.evaluate("opts=>gestureQA.capture(opts)", replay)
                    out = f'{name}-{ident}-{replay["side"]}.png'
                    (args.output / out).write_bytes(base64.b64decode(png))
                    records.append(dict(image=out, title=title, note=name, replay=replay))
        (args.output / "sheet.json").write_text(json.dumps(records, ensure_ascii=False), "utf8")
        return {"captures": len(records)}
    looks_checked = page.evaluate("gestureQA.catalogue()")
    print("Catalogue", {k: v for k, v in looks_checked.items() if k != "samples"}, flush=True)
    if looks_checked["count"] != (51840 if local else 36000) or looks_checked["pins"] != 6:
        raise ValueError("coverage regression")
    # Full action/side/crop matrix on named looks. Independently sample every
    # arm and lower-body signature without expanding a Cartesian pixel test.
    for name in [*looks, *looks_checked["samples"]]:
        step = args.step if name in looks else max(args.step, 80)
        metrics = page.evaluate("a=>gestureQA.series(...a)", [name, step])
        if name in looks or metrics["issues"]:
            print(name, metrics["frames"], metrics["issues"], flush=True)
    return dict(catalogue=looks_checked, **metrics)


def live(page, args):
    page.wait_for_function("window.__qaModel && JadeAvatar?.state.status==='ready'", timeout=90000)
    page.evaluate("qaDrive()")
    return page.evaluate((HERE / "jade_r21_gesture_scene.js").read_text("utf8"), list(PILOTS))


def reel(page, args):
    """Render two sequential offline takes through the application with a virtual clock."""
    page.wait_for_function("window.__qaModel && JadeAvatar?.state.status==='ready'", timeout=90000)
    page.evaluate("qaDrive()")
    page.evaluate((HERE / "jade_r21_gesture_reel.js").read_text("utf8"))
    movie = args.mode == "reel"
    fps = 30
    stems = ("full", "close")
    samples = []
    ffmpeg = ["ffmpeg", "-v", "error", "-nostdin", "-y"]
    with tempfile.TemporaryDirectory(dir=args.output) as temp:
        files = []
        for tight, stem in enumerate(stems):
            files.append(str(Path(temp) / (stem + ".mkv")))
            encoder = None
            if movie:
                encoder = subprocess.Popen(
                    [
                        *ffmpeg,
                        "-f",
                        "image2pipe",
                        "-framerate",
                        str(fps),
                        "-vcodec",
                        "png",
                        "-i",
                        "pipe:0",
                        "-an",
                        "-threads",
                        "2",
                        "-c:v",
                        "ffv1",
                        files[-1],
                    ],
                    stdin=subprocess.PIPE,
                )
            try:
                for i, name in enumerate(PILOTS):
                    take = page.evaluate("reelTake", [name, i, bool(tight)])
                    samples.append(take)
                    end = take["duration"] + 280 if movie else take["accent"]
                    frames = round(end * fps / 1000)
                    for frame in range(frames + 1):
                        ms = (1000 * frame / fps) if movie else end * frame / frames
                        image = base64.b64decode(page.evaluate("reelFrame", ms))
                        if movie:
                            encoder.stdin.write(image)
                        elif frame == frames:
                            (args.output / f"{stem}-{name}.png").write_bytes(image)
                    print(stem, name, frames + 1, flush=True)
            finally:
                if encoder:
                    encoder.stdin.close()
                    if encoder.wait():
                        raise RuntimeError("frame encoder failed")
        if movie:
            subprocess.run(
                [
                    *ffmpeg,
                    "-i",
                    files[0],
                    "-i",
                    files[1],
                    "-filter_complex",
                    "hstack=inputs=2",
                    "-threads",
                    "2",
                    "-c:v",
                    "libx264",
                    "-pix_fmt",
                    "yuv420p",
                    "-crf",
                    "15",
                    "-an",
                    "-movflags",
                    "+faststart",
                    str(args.output / "Jade-6-gestes.mp4"),
                ],
                check=True,
            )
    return dict(takes=samples, fps=fps if movie else None)


def hair_reel(page, args):
    """Same Cubism update on both sides. One WebGL draw with each hair layout."""
    page.wait_for_function("window.__qaModel && JadeAvatar?.state.status==='ready'", timeout=90000)
    page.evaluate("qaDrive()")
    reference = getattr(args, "hair_reference", None)
    page.evaluate(
        (HERE / "jade_r21_hair_reel.js").read_text("utf8"),
        json.loads(reference.read_bytes()) if reference else None,
    )
    angles = []
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "image2pipe",
        "-vcodec",
        "png",
        "-framerate",
        "25",
        "-i",
        "pipe:0",
        "-an",
        "-threads",
        "2",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-crf",
        "15",
        "-movflags",
        "+faststart",
        str(args.output / "Carre-fleuri.mp4"),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        for i in range(314):
            frame = page.evaluate("photo", i)
            angles.append(frame["angle"])
            image = base64.b64decode(frame["image"].split(",")[-1])
            encoder.stdin.write(image)
            if i in (0, 38, 49, 69, 88, 161, 170, 210, 273):
                (args.output / f"Carre-{i:03}.png").write_bytes(image)
    if encoder.returncode:
        raise ValueError("Video encoding failed")
    travel = page.evaluate("window.hairTravel")
    if not all(value and value > 0 for value in travel["current"].values()):
        raise ValueError("Rear panel did not bend or probe missing")
    return {
        "frames": len(angles),
        "fps": 25,
        "angles": [min(angles), max(angles)],
        "peakTravelModelPx": travel,
    }


def hair_studio(page, args):
    """Build the private offline motion editor using the same atlas pages as the app."""
    sys.path.insert(0, str(args.lab.resolve() / "tools/wardrobe"))
    from hair_lab import review

    page.wait_for_function("window.__qaModel && JadeAvatar?.state.status==='ready'", timeout=90000)
    page.evaluate("qaDrive()")
    context = page.evaluate((HERE / "jade_r21_hair_studio.js").read_text("utf8"))
    sample = context["sample"]
    data = json.loads((qa.WEB / "r21-hair.json").read_bytes())
    spec = json.loads((qa.ROOT / "jade-modeling/hair/long-bob.json").read_bytes())
    refs = json.loads((qa.BUNDLE / qa.MANIFEST).read_bytes())["FileReferences"]["Textures"]
    pages = {m["tex"]: qa.BUNDLE / refs[m["tex"]] for m in sample["geo"]}
    html = review(spec, data, sample, textures=pages, inserts=context["inserts"])
    (args.output / "Hair.html").write_bytes(html)
    return {"drivers": len(data["response"]), "layers": len(context["inserts"])}


def run(args):
    from playwright.sync_api import sync_playwright

    if args.output.resolve().is_relative_to(qa.ROOT):
        raise ValueError("Use a private report directory outside Git")
    args.output.mkdir(parents=True, exist_ok=True)
    material = None
    if args.local_profile and args.mode in ("sweep", "all"):
        material = LocalOutfit(args.local_profile).current(download=True)
        if not material:
            raise ValueError("Local material unavailable")
    files, model = MobileGateway(None, None, token="offline" * 6)._second_model_files()
    joints = json.loads((qa.WEB / "r21-joints.json").read_bytes())
    if (
        set(joints["clips"]) != set(PILOTS)
        or f'public-v1/{joints["export"]}/' not in model["FileReferences"]["Moc"]
    ):
        raise ValueError("gesture package does not match the live protocol and model")
    hair_probe = (
        """
    {const bind=StrandMotion.attach; StrandMotion.attach=(c,data)=>{const s=bind(c,data);window.hairProbe={rig:s.rig,data,attach:bind};return s;};}
    """
        if args.mode in ("hair", "hair-reel", "hair-studio", "all")
        else ""
    )
    scene = (
        qa.html_page()
        .decode()
        .replace(
            "<script src='/assets/avatar.js'>",
            "<script>" + DRIVER + hair_probe + "</script><script src='/assets/avatar.js'>",
        )
    )
    errors = []
    with ThreadingHTTPServer(("127.0.0.1", 0), qa.handler_for(args.sdk_dir, html)) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{server.server_port}/"

        def route(r):
            url = r.request.url
            if not url.startswith(base):
                errors.append("external request")
                return r.abort()
            path = urlparse(url).path
            if path == "/scene":
                return r.fulfill(body=scene, content_type="text/html; charset=utf-8")
            if path == "/material" and material:
                return r.fulfill(
                    body=material, content_type="image/png", headers={"Cache-Control": "no-store"}
                )
            if path.startswith("/models/next/"):
                name = path.removeprefix("/models/next/")
                if name == "Jade.model3.json":
                    return r.fulfill(json=model)
                if name in files:
                    return r.fulfill(path=files[name][0])
                return r.abort()
            return r.continue_()

        try:
            with sync_playwright() as pw, pw.chromium.launch(
                executable_path=args.chromium,
                args=[
                    "--use-angle=swiftshader",
                    "--enable-unsafe-swiftshader",
                    "--disable-background-networking",
                    "--no-first-run",
                ],
            ) as browser:
                ctx = browser.new_context(
                    service_workers="block",
                    viewport={"width": 393, "height": 873},
                    is_mobile=True,
                    has_touch=True,
                    device_scale_factor=1.5,
                )
                ctx.route("**/*", route)
                modes = ["sweep", "scene", "hair"] if args.mode == "all" else [args.mode]
                for mode in modes:
                    page = ctx.new_page()
                    page.on("pageerror", lambda e: errors.append(str(e)))
                    page.on(
                        "response",
                        lambda r: (
                            errors.append(str(r.status) + " " + r.url[len(base) :])
                            if r.status >= 400
                            else None
                        ),
                    )
                    page.on(
                        "console",
                        lambda e: (
                            print(e.type, e.text[:170])
                            if e.type in ("error", "warning") and "GPU stall" not in e.text
                            else None
                        ),
                    )
                    stage = mode in ("scene", "reel", "proof", "hair", "hair-reel", "hair-studio")
                    page.goto(base + ("scene" if stage else ""), wait_until="domcontentloaded", timeout=90000)
                    if mode == "hair-studio":
                        report = hair_studio(page, args)
                    elif mode == "hair-reel":
                        report = hair_reel(page, args)
                    elif mode == "hair":
                        page.wait_for_function(
                            "window.__qaModel && JadeAvatar?.state.status==='ready'", timeout=90000
                        )
                        page.evaluate("qaDrive()")
                        page.add_script_tag(path=str(args.lab / "tools/wardrobe/hair/monitor.js"))
                        report = page.evaluate((HERE / "jade_r21_hair_qa.js").read_text("utf8"), list(PILOTS))
                        report["irisCoverage"] = page.evaluate(
                            (HERE / "jade_r21_hair_eyes.js").read_text("utf8")
                        )
                        (args.output / "hair-trace.json").write_text(json.dumps(report.pop("trace")), "utf8")
                    elif mode in ("reel", "proof"):
                        report = reel(page, args)
                    else:
                        report = live(page, args) if mode == "scene" else sweep(page, args, bool(material))
                    page.close()
                    print(mode, str(report)[:630], flush=True)
                    (args.output / (mode + ".json")).write_text(json.dumps(report, indent=2), "utf8")
                    if report.get("issues") or errors:
                        raise AssertionError((report.get("examples", [])[:4], errors[:3]))
        finally:
            server.shutdown()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--lab", required=True, type=Path)
    cli.add_argument("--sdk-dir", required=True, type=Path)
    cli.add_argument("--chromium")
    cli.add_argument("--output", required=True, type=Path)
    cli.add_argument("--local-profile", type=Path)
    cli.add_argument("--hair-reference", type=Path, help="Compare a previous compiled table in hair-reel.")
    cli.add_argument(
        "--mode",
        choices=("sweep", "scene", "capture", "proof", "reel", "hair", "hair-reel", "hair-studio", "all"),
        default="all",
    )
    cli.add_argument("--step", type=int, choices=range(5, 101), default=40)
    run(cli.parse_args())
