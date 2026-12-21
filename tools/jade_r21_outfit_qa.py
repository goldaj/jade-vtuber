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
import sys
import threading
import time
from urllib.parse import urlparse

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
    replaced = set(rig.get("replaced", []))
    plan = {key: [] if key in replaced else [0] for key in rig["original"]}
    for sheet in profile["sheets"]:
        for piece in sheet["pieces"]:
            plan[piece["id"]] = piece["rig"]["show"]
    # The winter study split the original panels without adding an outfit state.
    winter = json.loads((qa.ROOT / "jade-modeling/recherche/hiver-v57/profil.json").read_bytes())
    for key in (winter["shirt"], winter["knot"], *(tie["id"] for tie in winter["ties"])):
        plan[key] = plan[winter["knit"]]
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
        # Pixi can skip browser frames. Sample after the next actual Cubism tick.
        page.evaluate("""() => {
            window.__qaTick = false;
            __qaModel.internalModel.once('beforeModelUpdate', () => { window.__qaTick = true; });
        }""")
        page.wait_for_function("window.__qaTick", timeout=4000)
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
    assert page.locator(".app-nav-item").all_inner_texts() == ["Accueil", "Chat", "Rappels", "Config"]
    page.locator('[data-view-target="profile"]').click()
    assert not page.locator("#avatar-model-selector").count()
    assert page.locator("#avatar-hairstyle-selector option").all_text_contents() == profile["rig"]["hairLabels"]
    assert options.is_visible()
    labels = dict(zip(ids, profile["rig"]["labels"]))
    ordered = sorted(ids, key=lambda key: (key == "base", labels[key].casefold()))
    assert options.locator("option").all_text_contents() == [labels[key] for key in ordered]
    for hair, haircut in enumerate(("classic", "floral-long-bob")):
        page.locator("#avatar-hairstyle-selector").select_option(haircut)
        for i in [*range(1, len(ids)), 0, *reversed(range(len(ids)))]:
            options.select_option(ids[i])
            check(i, hair)
    page.evaluate("""ids => {
        const choice = document.querySelector('#avatar-outfit-selector');
        for (const id of ids) {
          choice.value=id; choice.dispatchEvent(new Event('change', {bubbles:true}));
        }
    }""", ids * 8)
    last = len(ids) - 1
    check(last, 1)
    page.screenshot(path=str(output/"config-tenue.png"))
    load()
    check(last, 1)
    page.screenshot(path=str(output/f"chambre-tenue-{last}.png"))
    assert not page.evaluate("JadeAvatar.setOutfit('inconnu')")
    check(last, 1)
    page.locator('[data-view-target="profile"]').click()
    options.select_option("base")
    check(ids.index("base"), 1)
    load()
    check(ids.index("base"), 1)
    page.screenshot(path=str(output/"chambre-parure.png"))
    return {"checked": results, "burst": len(ids)*8, "readyMs": loads,
            "exclusiveMeshes": len(plan), "maxOpacityError": max(deviations)}


def check_dressing(page, output):
    """Check the drawn r21, not just the value stored in the garment menu."""
    room = page.locator("#room-selector")
    hanger = page.locator(".dressing-hanger")
    assert hanger.is_hidden()
    room.select_option("dressing")
    hanger.tap()
    grid = page.evaluate("""async () => {
        const rig = __qaModel, core = rig.internalModel.coreModel;
        const ids = core.getModel().drawables.ids;
        const tab = n => document.querySelectorAll('.dressing-rail button')[n].click();
        const pick = (n, id) => {
            tab(n);
            const el = document.querySelector('.dressing-strip [data-item="'+id+'"]');
            el.click();
            if (el.getAttribute('aria-pressed') !== 'true') throw Error(id);
        };
        function panel(name, on) {
            const i = ids.indexOf('JAD_R21_' + name);
            if (i < 0 || core.getDrawableDynamicFlagIsVisible(i) !== on ||
                Math.abs(core.getDrawableOpacity(i) - Number(on)) > .001) throw Error(name);
        }
        let count = 0;
        for (const style of ['classic', 'floral-long-bob']) {
            pick(2, style);
            for (const dress of ['green', 'base', 'winter', 'gothic']) {
                pick(0, dress);
                await new Promise(resolve => rig.internalModel.once('beforeModelUpdate', () =>
                    requestAnimationFrame(() => resolve())));
                for (const footwear of ['auto','base','winter','gothic','green']) {
                    pick(1, footwear);
                    const shoe = footwear === 'auto' ? dress : footwear;
                    for (const jewels of ['auto','drops','brooch','set','none']) {
                        pick(3, jewels);
                        const set = jewels === 'set' || (jewels === 'auto' && dress === 'gothic');
                        panel('NOIR_BROOCH', set || jewels === 'brooch');
                        for (const side of ['_R','_L']) {
                            panel('NOIR_DROP'+side, set || jewels === 'drops');
                            panel('NOIR_BOOT'+side, shoe === 'gothic');
                            panel('GREEN_SHOE'+side, shoe === 'green');
                            panel('HIVER_CHAUSSON'+side, shoe === 'winter');
                            panel('HIVER_FLANELLE'+side, dress === 'winter');
                            panel('BARE_FOOT'+side, shoe === 'base' || (shoe === 'winter' && dress !== 'winter'));
                            panel('NOIR_TIGHTS'+side, dress === 'gothic' && shoe === 'gothic');
                        }
                        if (rig !== __qaModel || JadeAvatar.hairstyle !== style || JadeAvatar.outfit !== dress ||
                            new Set(core.getDrawableRenderOrders()).size !== ids.length) throw Error('rig');
                        count++;
                    }
                }
            }
        }
        pick(0,'winter'); pick(1,'green'); pick(3,'set'); tab(0);
        return count;
    }""")
    assert grid == 200
    page.screenshot(path=str(output/"dressing.png"))
    offer = page.locator(".dressing-offer")
    offer.tap()
    page.locator('.dressing-strip [data-item="gothic"]').tap()
    assert page.evaluate("JadeDressing.wardrobe()") == {
        "outfit": "winter", "shoes": "green", "jewels": "set", "hair": "floral-long-bob",
        "section": "outfit", "local": False, "proposal": ["outfit", "gothic"]}
    # Exercise the actual authenticated client path with an offline loopback responder.
    # An offer describes a hypothetical change, not the current outfit.
    def answer(route):
        route.fulfill(json={})

    def wardrobe_post(request):
        return request.url.endswith("/api/body-state") and "wardrobe" in (request.post_data_json or {})

    page.route("**/api/**", answer)
    with page.expect_request(wardrobe_post, timeout=8000) as reported:
        page.evaluate("JadeMobileApp.login('offline')")
    assert reported.value.headers.get("x-jade-session")
    assert reported.value.post_data_json["wardrobe"] == page.evaluate("JadeDressing.wardrobe()")
    page.locator(".dressing-fold").tap()
    assert page.evaluate("JadeDressing.wardrobe().proposal") == ["outfit", "gothic"]
    assert hanger.is_visible()
    page.locator("#fullscreen").tap()
    page.locator(".dressing-rail").wait_for(state="visible")
    with page.expect_request(lambda r: wardrobe_post(r) and r.post_data_json["wardrobe"]["proposal"] is None,
                             timeout=8000):
        offer.tap()
    assert page.evaluate("JadeDressing.wardrobe().proposal") is None
    page.locator("#fullscreen").tap()
    page.reload(wait_until="domcontentloaded")
    page.unroute("**/api/**", answer)
    hanger.wait_for(state="visible", timeout=90000)
    assert page.evaluate("""JadeAvatar.outfit === 'winter' && JadeAvatar.hairstyle === 'floral-long-bob'
        && JadePreferences.get('avatarShoes') === 'green' && JadePreferences.get('avatarJewelry') === 'set'""")
    hanger.tap()
    for part in (1, 3):
        page.locator(".dressing-rail button").nth(part).tap()
        page.locator('.dressing-strip [data-item="auto"]').tap()
    room.select_option("bedroom")
    page.locator("#dressing-controls").wait_for(state="hidden")
    return grid


def check_local(page, url, profile_dir, output):
    """Run the same WebGL loader against the PC's verified pack, entirely on loopback."""
    sys.path.insert(0, str(qa.ROOT))
    from src.jade_runtime.mobile_gateway import MobileGateway
    from src.jade_runtime.mobile_local_outfit import LocalOutfit, ROUTE

    if output.resolve().is_relative_to(qa.ROOT.resolve()):
        raise ValueError("Choose a private output directory")
    slot = LocalOutfit(profile_dir)
    if not slot.current():
        raise ValueError("Local material unavailable")
    files, model = MobileGateway(None, None, token="offline" * 6)._second_model_files()
    state = {"online": True, "available": True, "bad": False, "loads": 0}
    pending = []

    def assets(route):
        name = urlparse(route.request.url).path.removeprefix("/models/next/")
        if name == "Jade.model3.json":
            return route.fulfill(json=model)
        if name in files:
            return route.fulfill(path=files[name][0])
        route.abort()

    def api(route):
        path = urlparse(route.request.url).path
        if not state["online"]:
            return route.abort()
        if path == "/api/avatar/presentation" and route.request.method == "GET":
            return route.fulfill(json={"localOutfit": slot.current()} if state["available"] else {})
        if path == ROUTE:
            assert route.request.headers["authorization"] == "Bearer offline"
            state["loads"] += 1
            if state.get("hold"):
                pending.append(route)
                return
            data = slot.current(download=True)
            if state["bad"]:
                data = data[:-1] + bytes([data[-1] ^ 1])
            return route.fulfill(body=data, content_type="image/png", headers={"Cache-Control": "no-store"})
        return route.fulfill(json={})

    page.route("**/models/next/**", assets)
    page.route("**/api/**", api)
    page.goto(url, wait_until="domcontentloaded")
    page.wait_for_function("window.JadeAvatar?.state.status === 'ready' && !!window.__qaModel", timeout=90000)
    options = page.locator("#avatar-outfit-selector")
    page.locator('[data-view-target="profile"]').click()
    assert "Local" not in options.locator("option").all_text_contents()
    options.select_option("gothic")
    page.evaluate("""() => {
        window.previousTexture = __qaModel.textures[4];
        window.previousModel = __qaModel;
        JadeMobileApp.login("offline");
    }""")

    def menu(visible):
        page.wait_for_function("""on => Boolean(document.querySelector(
            '#avatar-outfit-selector option[value="local"]')) === on""", arg=visible, timeout=16000)

    def try_on():
        menu(True)
        options.select_option("local")
        page.wait_for_function("JadeAvatar.outfit === 'local'", timeout=15000)
        page.evaluate("()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
        snap = page.evaluate(SNAPSHOT)
        assert snap["value"] == 1 and snap["canvases"] == 1
        assert page.evaluate("""() => previousModel === __qaModel && previousTexture !== __qaModel.textures[4]
            && __qaModel.textures[4].valid && JadePreferences.get('avatarOutfit') === 'gothic'""")

    def restored():
        menu(False)
        assert options.input_value() == "gothic"
        assert page.evaluate("""() => previousModel === __qaModel && previousTexture === __qaModel.textures[4]
            && previousTexture.valid && JadeAvatar.outfit === 'gothic'""")

    menu(True)
    labels = options.locator("option").all_text_contents()
    assert labels[-2:] == ["Sous-vêtements", "Local"]
    assert state["loads"] == 0
    try_on()
    page.screenshot(path=str(output/"config-local.png"))
    page.locator('[data-view-target="home"]').click()
    page.screenshot(path=str(output/"chambre-locale.png"))
    state["available"] = False
    restored()
    state["available"] = True
    page.locator('[data-view-target="profile"]').click()
    try_on()
    state["online"] = False
    restored()
    state["online"] = True
    menu(True)
    assert options.input_value() == "gothic"
    state["hold"] = True
    options.select_option("local")
    for _ in range(50):
        if pending:
            break
        page.wait_for_timeout(50)
    assert pending
    options.select_option("green")
    state["hold"] = False
    pending.pop().fulfill(body=slot.current(download=True), content_type="image/png")
    page.wait_for_timeout(400)
    assert options.input_value() == "green" and page.evaluate("JadeAvatar.outfit === 'green'")
    options.select_option("gothic")
    state["bad"] = True
    options.select_option("local")
    restored()
    state["bad"] = False
    try_on()
    page.evaluate("window.dispatchEvent(new Event('offline'))")
    restored()
    page.reload(wait_until="domcontentloaded", timeout=90000)
    page.wait_for_function("window.JadeAvatar?.state.status === 'ready'", timeout=90000)
    assert options.input_value() == "gothic"
    assert "Local" not in options.locator("option").all_text_contents()
    return {"labels": labels, "downloads": state["loads"], "firstLoadPublic": True,
            "sameModel": True, "absence": True, "offline": True, "lateResponse": True,
            "wrongDigest": True, "restoredPublicPreference": True}


def main():
    from playwright.sync_api import sync_playwright
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sdk-dir", required=True, type=Path)
    parser.add_argument("--chromium", required=True)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--local-profile", type=Path, help="Optional PC registration. Keep output private.")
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
                    result["dressing"] = check_dressing(page, args.output)
                    if args.local_profile:
                        # Release the public test's WebGL surfaces before loading
                        # private material. Keep the same preference store.
                        page.close()
                        page = context.new_page()
                        page.on("pageerror", lambda e: errors.append(str(e)))
                        result["local"] = check_local(page, base, args.local_profile, args.output)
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
