"""Offline test of Config > Tenue on the actual mobile Web renderer and MOC.

Uses the same licensed SDK and isolated loopback fixture as jade_r21_visual_qa.
No server account, media input, external origin, or synthetic conversation.
"""
from __future__ import annotations

import argparse
import hashlib
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import threading
import time

import jade_r21_visual_qa as qa


def outfit_page():
    # Mount the real settings controls, app and preference store directly on the
    # fixture. No account or authentication service exists in this test process.
    index = (qa.WEB / "index.html").read_text(encoding="utf-8")
    modal = index[index.index('<div id="auth-modal"'):index.index("</body>")]
    modal = modal.replace('class="auth-layer"', 'class="auth-layer hidden" hidden')
    scripts = '<script src="/assets/preferences.js"></script><script src="/assets/app.js"></script>'
    return qa.html_page().replace(
        b'<script src="/assets/room-motion.js">', (modal+scripts+'<script src="/assets/room-motion.js">').encode())


SNAPSHOT = """() => {
  const internal = __qaModel.internalModel, core = internal.coreModel.getModel();
  const val = id => core.parameters.values[core.parameters.ids.indexOf(id)];
  const d = core.drawables;
  return {choice: JadeAvatar.outfit, value: val('ParamJadeOutfit'),
          hair: val('ParamJadeHairStyle'), canvases: document.querySelectorAll('#avatar-container canvas').length,
          opacity: Object.fromEntries(d.ids.map((id,i)=>[id,d.opacities[i]]))};
}"""


def expected(profile):
    rig = profile["rig"]
    plan = {key: [0] for key in rig["original"]}
    for sheet in profile["sheets"]:
        for piece in sheet["pieces"]:
            plan[piece["id"]] = piece["rig"]["show"]
    return plan


def run(page, url, profile, output):
    ids = profile["rig"]["selector"]["states"]
    plan = expected(profile)
    options = page.locator("#avatar-outfit-selector")
    results = []
    deviations = []
    loads = []

    def load():
        begin = time.monotonic()
        page.goto(url, wait_until="domcontentloaded", timeout=90000)
        page.wait_for_function("window.JadeAvatar?.state.status === 'ready' && !!window.__qaModel", timeout=90000)
        page.wait_for_function("document.querySelector('#avatar-outfit-selector')?.options.length>0")
        loads.append(round(1000*(time.monotonic()-begin)))

    def check(i, hair):
        page.evaluate("()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
        snap = page.evaluate(SNAPSHOT)
        assert snap["choice"] == ids[i] and options.input_value() == ids[i], snap["choice"]
        assert snap["value"] == i and snap["hair"] == hair and snap["canvases"] == 1, str(snap)[:120]
        opacity = snap["opacity"]
        wrong = {key: opacity.get(key) for key, states in plan.items()
                 if key not in opacity or not abs(opacity[key] - int(i in states)) < 1e-5}
        assert not wrong, (i, hair, wrong)
        deviations.append(max(abs(opacity[key] - int(i in states)) for key, states in plan.items()))
        results.append([i, hair])

    load()
    check(0, 0)
    page.locator('[data-view-target="profile"]').click()
    assert options.is_visible()
    assert options.locator("option").all_text_contents() == profile["rig"]["labels"]
    for hair, haircut in enumerate(("classic", "floral-long-bob")):
        page.locator("#avatar-hairstyle-selector").select_option(haircut)
        for i in [1, 0, 2, 1, 2, 0]:
            options.select_option(ids[i])
            check(i, hair)
    page.evaluate("""ids => {
        const choice = document.querySelector('#avatar-outfit-selector');
        for (const id of ids) {
          choice.value=id; choice.dispatchEvent(new Event('change', {bubbles:true}));
        }
    }""", ids * 8)
    check(2, 1)
    page.screenshot(path=str(output/"config-tenue.png"))
    load()
    check(2, 1)
    page.screenshot(path=str(output/"chambre-gothique.png"))
    assert not page.evaluate("JadeAvatar.setOutfit('inconnu')")
    check(2, 1)
    page.locator('[data-view-target="profile"]').click()
    options.select_option("base")
    check(ids.index("base"), 1)
    load()
    check(ids.index("base"), 1)
    page.screenshot(path=str(output/"chambre-parure.png"))
    return {"checked": results, "burst": len(ids)*8, "readyMs": loads,
            "exclusiveMeshes": len(plan), "maxOpacityError": max(deviations)}


def main():
    from playwright.sync_api import sync_playwright
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sdk-dir", required=True, type=Path)
    parser.add_argument("--chromium", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    pattern = qa.BUNDLE.parents[2] / "working_v005/tenues/patron.json"
    profile = json.loads(pattern.read_text(encoding="utf-8"))
    refs = json.loads((qa.BUNDLE/qa.MANIFEST).read_text(encoding="utf-8"))["FileReferences"]
    moc_hash = hashlib.sha256((qa.BUNDLE/refs["Moc"]).read_bytes()).hexdigest()
    server = ThreadingHTTPServer(("127.0.0.1", 0), qa.handler_for(args.sdk_dir.resolve(), outfit_page))
    worker = threading.Thread(target=server.serve_forever, daemon=True)
    worker.start()
    base = f"http://127.0.0.1:{server.server_port}/"
    errors = []
    try:
        with sync_playwright() as pw, pw.chromium.launch(
                executable_path=args.chromium, headless=True,
                args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader",
                      "--disable-background-networking", "--no-first-run"]) as browser:
            with browser.new_context(viewport={"width": 393, "height": 873}, is_mobile=True,
                                     has_touch=True, device_scale_factor=1, service_workers="block") as context:
                context.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base)
                              else route.abort())
                page = context.new_page()
                page.on("pageerror", lambda e: errors.append(str(e)))
                try:
                    result = run(page, base, profile, args.output)
                except Exception:
                    print(json.dumps({"errors": errors[:3], "renderer": page.evaluate("window.JadeAvatar?.state")}))
                    raise
                assert not errors, errors[:3]
                result.update(moc=moc_hash, chromium=browser.version)
                (args.output/"web-tenues.json").write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
                print(json.dumps(result))
    finally:
        server.shutdown()
        server.server_close()
        worker.join(timeout=3)


if __name__ == "__main__":
    main()
