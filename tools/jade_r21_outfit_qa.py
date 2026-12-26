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
    extension = json.loads((qa.BUNDLE.parents[2] / "working_v005/tenues/rose.json").read_bytes())
    for key in extension["rig"]["extend"]["visible"]:
        plan[key] = [*plan[key], extension["rig"]["selector"]["states"].index("rose")]
    for sheet in extension["sheets"]:
        for piece in sheet["pieces"]:
            if not piece["rig"].get("selector"):
                plan[piece["id"]] = piece["rig"]["show"]
    return plan


def torso_probe(page, panel):
    """Measure both sides of each visible top at 360 dp, including off-centre poses."""
    result = page.evaluate("""name => {
        const c = __qaModel.internalModel.coreModel, raw = c.getModel(), d = raw.drawables;
        const u = c.getCanvasWidth()/3840, api = JadeDressing;
        const fixed = ["RESTORED_NECK", "BARE_ARM_R", "BARE_LEG_L", "RESTORED_SKIRT"];
        const tops = name === "HIVER_GAUFRE" ? [name, "HIVER_MAILLE"] : [name];
        const ids = [...tops, ...fixed].map(k => d.ids.indexOf("JAD_R21_"+k));
        const get = () => ids.map(i => c.getDrawableVertices(i).slice());
        const saved = raw.parameters.values.slice();
        const torso = d.ids.indexOf("JAD_R21_RESTORED_TORSO");
        let time = performance.now() + 2000;
        function pose(side) {
          api.motion(time += 2000,0,0);
          c.setParameterValueById("ParamJadeWeightShift",side);
          c.setParameterValueById("ParamBodyAngleX",10*side);
          c.setParameterValueById("ParamBodyAngleZ",5*side);
          c.setParameterValueById("ParamBreath",.35);
          c.update();
          return c.getDrawableVertices(torso).slice();
        }
        try {
          const rest = pose(0);
          let pivot = 0, nearest = Infinity;
          for (let k=0; k<rest.length; k+=2) {
            const distance = Math.hypot(rest[k]/u,rest[k+1]/u-980);
            if (distance < nearest) { pivot = k; nearest = distance; }
          }
          const reports = [];
          for (const side of [-1,0,1]) {
            const posed = pose(side), before = get();
            const ox = (posed[pivot]-rest[pivot])/u, oy = (posed[pivot+1]-rest[pivot+1])/u;
            if (side && side*ox < 100) throw Error("No lateral r21 pose");
            for (const direction of [1,-1]) {
              for (let i=0; i<10; i++) api.motion(time+=16,direction*.35,direction*.75);
              const after = get();
              for (let n=0; n<after.length; n++) {
                const a = before[n], b = after[n], travel = [0,0];
                for (let k=0; k<a.length; k+=2) {
                  const dx = (b[k]-a[k])/u, dy = (b[k+1]-a[k+1])/u;
                  const x = a[k]/u-ox, y = a[k+1]/u-oy-980;
                  if (!Number.isFinite(dx+dy)) throw Error("Non-finite torso point");
                  if (n>=tops.length || Math.abs(x)>=342 || Math.abs(y)>=293) {
                    if (dx || dy) throw Error("Displaced anchor "+d.ids[ids[n]]);
                  } else {
                    const half = Number(x>0);
                    if (Math.abs(x)>75) travel[half] = Math.max(travel[half],direction*dy);
                  }
                }
                if (n>=tops.length) continue;
                const tris = d.indices[ids[n]];
                for (let j=0; j<tris.length; j+=3) {
                  const p=2*tris[j], q=2*tris[j+1], r=2*tris[j+2];
                  const area = t => (t[q]-t[p])*(t[r+1]-t[p+1]) - (t[r]-t[p])*(t[q+1]-t[p+1]);
                  if (Math.abs(area(a))>u*u && area(a)*area(b)<=0) throw Error("Fold in "+tops[n]);
                }
                reports.push(travel);
              }
            }
          }
          return reports;
        } finally {
          raw.parameters.values.set(saved);
          c.update();
          api.motion(time+2000,0,0);
        }
    }""", panel)
    # Same portrait framing as Android Avatar.paint. A nonzero vertex delta
    # alone used to pass for movements of less than one screen point.
    dp = [v * 360 * 1.235 * 365 / 289 / 3840 for pair in result for v in pair]
    assert 3.5 < min(dp) <= max(dp) < 6.5, (panel, min(dp), max(dp))
    assert all(abs(left - right) < 3 for left, right in result), (panel, result)
    return [round(min(dp), 2), round(max(dp), 2)]


def run(page, url, profile, output):
    catalog = json.loads((qa.BUNDLE.parents[2] / "working_v005/tenues/rose.json").read_bytes())["rig"]
    ids = catalog["selector"]["states"]
    plan = expected(profile)
    options = page.locator("#avatar-outfit-selector")
    results = []
    travel = {}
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
        if ids[i] not in travel:
            panels = {"green": "RESTORED_TORSO", "base": "BASE_BRA", "winter": "HIVER_GAUFRE", "gothic": "NOIR_BODICE",
                      "rose": "ROSE_CARACO"}
            travel[ids[i]] = torso_probe(page, panels[ids[i]])
        results.append([i, hair])

    load()
    check(0, 0)
    assert page.locator(".app-nav-item").all_inner_texts() == ["Accueil", "Chat", "Rappels", "Config"]
    page.locator('[data-view-target="profile"]').click()
    assert not page.locator("#avatar-model-selector").count()
    assert page.locator("#avatar-hairstyle-selector option").all_text_contents() == catalog["hairLabels"]
    assert options.is_visible()
    labels = dict(zip(ids, catalog["labels"]))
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
            "exclusiveMeshes": len(plan), "maxOpacityError": max(deviations), "torsoDp360": travel}


def check_dressing(page, output):
    """Check the drawn r21, not just the value stored in the garment menu."""
    room = page.locator("#room-selector")
    hanger = page.locator(".dressing-hanger")
    assert hanger.is_hidden()

    # Stress wrapping even when a reader receives a whole paragraph at once.
    caption = page.locator("#jade-captions")
    caption.evaluate("box => { box.hidden = false; box.textContent = 'Encore une phrase. '.repeat(30) + 'Fin.'; }")

    def caption_position():
        return caption.evaluate("""box => {
            const b = box.getBoundingClientRect(), r = box.closest('.room').getBoundingClientRect();
            const end = document.createRange();
            end.setStart(box.firstChild, box.textContent.length - 1);
            end.setEnd(box.firstChild, box.textContent.length);
            const last = end.getBoundingClientRect();
            const menu = document.getElementById('dressing-controls');
            if (Math.abs(b.left + b.right - r.left - r.right) > 1 || b.top < r.top ||
                last.bottom > b.bottom || last.top < b.top ||
                +getComputedStyle(menu).zIndex <= +getComputedStyle(box).zIndex) {
                throw Error("Subtitle left the scene, lost its last line or covered the menu");
            }
            return [b.width, b.height, r.bottom - b.bottom];
        }""")

    position = caption_position()
    room.select_option("dressing")
    hanger.tap()
    page.locator(".dressing-rail").wait_for(state="visible")
    assert caption_position() == position
    caption.evaluate("box => { box.hidden = true; box.textContent = ''; }")
    grid = page.evaluate("""async () => {
        const rig = __qaModel, core = rig.internalModel.coreModel;
        const ids = core.getModel().drawables.ids;
        const tab = n => document.querySelectorAll('.dressing-rail button')[n].click();
        const find = id => document.querySelector('.dressing-strip [data-item="'+id+'"]');
        const section = name => document.querySelector('.dressing-sections [data-section="'+name+'"]').click();
        const pick = (n, id, on=true) => {
            tab(n);
            find(id).click();
            if (find(id).getAttribute('aria-pressed') !== String(on)) throw Error(id);
        };
        function panel(name, on) {
            const i = ids.indexOf('JAD_R21_' + name);
            if (i < 0 || core.getDrawableDynamicFlagIsVisible(i) !== on ||
                Math.abs(core.getDrawableOpacity(i) - Number(on)) > .001) throw Error(name);
        }
        function ankle(side, on, shoe, flannel) {
            panel('ROSE_SOCQUETTE_DOS'+side, on);
            panel('ROSE_SOCQUETTE'+side, on);
            const order = core.getDrawableRenderOrders();
            const at = part => order[ids.indexOf('JAD_R21_' + part + side)];
            const shoePanel = {rose:'ROSE_BALLERINE', green:'GREEN_SHOE',
                winter:'HIVER_CHAUSSON', gothic:'NOIR_BOOT'}[shoe];
            const under = at(on ? 'ROSE_SOCQUETTE' : 'BARE_FOOT'), leg = at('BARE_LEG');
            if ((on && !(at('ROSE_SOCQUETTE_DOS') < leg && leg < under)) ||
                (shoePanel && under >= at(shoePanel)) ||
                (flannel && (shoePanel ? at(shoePanel) : under) >= at('HIVER_FLANELLE')))
                throw Error('ankle layers ' + side + ' ' + shoe);
        }
        let count = 0;
        const items = ['green', 'base', 'winter', 'gothic', 'rose'];
        const rigOk = () => {
            if (rig !== __qaModel || new Set(core.getDrawableRenderOrders()).size !== ids.length)
                throw Error('rig');
            count++;
        };
        for (const style of ['classic', 'floral-long-bob']) {
            pick(2, style);
            for (const clip of ['rose', 'none', 'daisy', 'auto']) {
                pick(3, clip);
                await new Promise(resolve => rig.internalModel.once('beforeModelUpdate', () =>
                    requestAnimationFrame(() => resolve())));
                panel('BOB_BOW', clip === 'daisy');
                panel('ROSE_BARRETTE', clip === 'rose');
                if (JadeAvatar.hairstyle !== style) throw Error('clip changed hairstyle');
            }
            for (const dress of items) {
                tab(0); section('outfit'); pick(0, dress);
                await new Promise(resolve => rig.internalModel.once('beforeModelUpdate', () =>
                    requestAnimationFrame(() => resolve())));
                panel('ROSE_BARRETTE', dress === 'rose');
                panel('BOB_BOW', false);
                for (const footwear of ['auto', ...items]) {
                    pick(1, footwear);
                    const shoe = footwear === 'auto' ? dress : footwear;
                    for (const [gem, drops, pin] of [['drops',true,false], ['brooch',true,true],
                            ['drops',false,true], ['brooch',false,false]]) {
                        pick(4, gem, gem === 'drops' ? drops : pin);
                        panel('NOIR_BROOCH', pin);
                        for (const side of ['_R','_L']) {
                            panel('NOIR_DROP'+side, drops);
                            panel('NOIR_BOOT'+side, shoe === 'gothic');
                            panel('GREEN_SHOE'+side, shoe === 'green');
                            panel('HIVER_CHAUSSON'+side, shoe === 'winter');
                            panel('HIVER_FLANELLE'+side, dress === 'winter');
                            panel('ROSE_BALLERINE'+side, shoe === 'rose');
                            ankle(side, dress === 'rose', shoe, dress === 'winter');
                            panel('BARE_FOOT'+side, dress !== 'rose' && (shoe === 'base' || shoe === 'rose'
                                || (shoe === 'winter' && dress !== 'winter') || (shoe === 'green' && dress === 'gothic')));
                            panel('NOIR_TIGHTS'+side, dress === 'gothic' && shoe === 'gothic');
                        }
                        if (JadeAvatar.hairstyle !== style || JadeAvatar.outfit !== dress) throw Error('preset');
                        rigOk();
                    }
                }
            }
            pick(1, 'gothic'); tab(0); section('outfit'); pick(0,'green');
            for (const top of items) for (const bottom of items) {
                section('top'); pick(0,top);
                section('bottom'); pick(0,bottom);
                section('layers');
                for (const layer of ['cardigan','belt','wrap','ribbon','socks','tights','wrap','ribbon','socks','tights']) {
                    find(layer).click();
                    const now = JadeDressing.wardrobe();
                    if (now.top !== top || now.bottom !== bottom || now.jewels.length) throw Error('piece');
                    panel('HIVER_MAILLE', now.layers.includes('cardigan'));
                    panel('NOIR_BELT', now.layers.includes('belt'));
                    panel('NOIR_TIGHTS_L', bottom === 'gothic' && now.layers.includes('tights')
                        && !now.layers.includes('socks'));
                    panel('ROSE_CARACO', top === 'rose');
                    panel('ROSE_JUPE', bottom === 'rose');
                    panel('ROSE_CACHECOEUR', now.layers.includes('wrap'));
                    panel('ROSE_NOEUD', now.layers.includes('ribbon'));
                    panel('HIVER_RUBAN', bottom === 'winter');
                    panel('HIVER_NOEUD', bottom === 'winter' && !now.layers.includes('ribbon') && !now.layers.includes('belt'));
                    for (const side of ['_R', '_L'])
                        ankle(side, now.layers.includes('socks'), 'gothic', bottom === 'winter');
                    panel('RESTORED_TORSO', top === 'green');
                    panel('RESTORED_SKIRT', bottom === 'green');
                    panel('NOIR_BODICE', top === 'gothic');
                    panel('NOIR_SKIRT', bottom === 'gothic');
                    panel('HIVER_GAUFRE', top === 'winter');
                    panel('HIVER_FLANELLE_L', bottom === 'winter');
                    panel('BASE_BRA', top === 'base');
                    panel('BASE_BRIEF', bottom === 'base');
                    rigOk();
                }
            }
        }
        section('outfit'); pick(0,'winter'); section('bottom'); pick(0,'base');
        pick(1,'gothic'); pick(4,'drops'); pick(4,'brooch');
        return count;
    }""")
    assert grid == 2 * (5 * 6 * 4 + 5 * 5 * 10)
    page.screenshot(path=str(output/"dressing.png"))
    offer = page.locator(".dressing-offer")
    offer.tap()
    page.locator('.dressing-strip [data-item="brooch"]').tap()
    assert page.evaluate("JadeDressing.wardrobe()") == {
        "outfit": "winter", "top": "winter", "bottom": "base", "layers": ["cardigan"],
        "shoes": "gothic", "jewels": ["drops", "brooch"], "hair": "floral-long-bob",
        "section": "jewels", "decoration": "auto", "local": False, "proposal": ["jewels", "brooch"]}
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
    assert page.evaluate("JadeDressing.wardrobe().proposal") == ["jewels", "brooch"]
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
        && JadePreferences.get('avatarShoes') === 'gothic'
        && JadePreferences.get('avatarJewelry').join(',') === 'drops,brooch'
        && JadeDressing.wardrobe().bottom === 'base' && !JadeDressing.wardrobe().proposal""")
    hanger.tap()
    page.locator(".dressing-rail button").nth(4).tap()
    page.locator('.dressing-strip [data-item="brooch"]').tap()
    assert page.evaluate("JadeDressing.wardrobe().jewels") == ["drops"]
    page.locator(".dressing-rail button").nth(1).tap()
    page.locator('.dressing-strip [data-item="auto"]').tap()

    def select(tab, item, group=None):
        page.locator(".dressing-rail button").nth(tab).tap()
        if group:
            page.locator(f'.dressing-sections [data-section="{group}"]').tap()
        page.locator(f'.dressing-strip [data-item="{item}"]').tap()

    def clip(expected):
        page.wait_for_function("""expected => {
            // Pixi restores saved parameter values between ticks. Check the meshes actually drawn.
            const {drawables} = __qaModel.internalModel.coreModel.getModel();
            const opacity = name => drawables.opacities[drawables.ids.indexOf("JAD_R21_"+name)];
            return opacity("BOB_BOW") === Number(expected === 1)
                && opacity("ROSE_BARRETTE") === Number(expected === 2);
        }""", arg=expected, timeout=8000)

    select(4, "drops")
    select(0, "winter", "outfit")
    select(1, "rose")
    page.evaluate("""() => new Promise(resolve => __qaModel.internalModel.once(
        'beforeModelUpdate', () => requestAnimationFrame(() => resolve())))""")
    page.screenshot(path=str(output/"cozy-ballerines.png"))
    select(0, "rose", "outfit")
    clip(2)
    for shoes in ("winter", "rose"):
        select(1, shoes)
        page.evaluate("""() => new Promise(resolve => __qaModel.internalModel.once(
            'beforeModelUpdate', () => requestAnimationFrame(() => resolve())))""")
        page.screenshot(path=str(output/f"socquettes-{shoes}.png"))
    select(1, "auto")
    select(3, "none")
    clip(0)
    select(0, "wrap", "layers")
    select(0, "ribbon", "layers")
    page.screenshot(path=str(output/"caraco.png"))
    select(0, "green", "outfit")
    select(3, "rose")
    select(2, "classic")
    select(3, "rose")
    clip(2)
    page.screenshot(path=str(output/"barrettes.png"))
    select(0, "rose", "outfit")
    select(3, "auto")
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
    state = {"online": True, "available": True, "bad": False, "loads": 0, "offers": 0}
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
            state["offers"] += 1
            reply = {"localOutfit": slot.current()} if state["available"] else {}
            if state.get("fitting"):
                reply["fitting"] = state["fitting"]
            return route.fulfill(json=reply)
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
    def remember_public_pages():
        # Six MOC pages, then the joint atlas. A private page must never
        # replace a public one, including across reloads and partial fittings.
        assert page.evaluate("""() => {
            window.previousModel = __qaModel;
            window.publicPages = __qaModel.textures.slice();
            window.privateIndex = publicPages.length;
            window.pagesIntact = () => previousModel === __qaModel &&
                publicPages.every((t, i) => t.valid && t === __qaModel.textures[i]);
            return privateIndex === 7 && pagesIntact();
        }""")

    remember_public_pages()
    page.evaluate('JadeMobileApp.login("offline")')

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
        assert page.evaluate("""() => pagesIntact() && __qaModel.textures.length === privateIndex + 1
            && __qaModel.textures[privateIndex].valid && !publicPages.includes(__qaModel.textures[privateIndex])
            && JadePreferences.get('avatarOutfit') === 'gothic'""")

    def restored():
        menu(False)
        assert options.input_value() == "gothic"
        assert page.evaluate("""() => pagesIntact() && __qaModel.textures.length === privateIndex
            && JadeAvatar.outfit === 'gothic'""")

    menu(True)
    labels = options.locator("option").all_text_contents()
    toggle = page.get_by_role("checkbox", name="Local", exact=True)
    assert toggle.is_checked()
    assert labels[-2:] == ["Sous-vêtements", "Local"]
    assert state["loads"] == 0
    try_on()

    def panels(top, bottom):
        assert page.evaluate("""([top,bottom]) => {
            const core = __qaModel.internalModel.coreModel;
            const source = id => core.getDrawableTextureIndices(core.getModel().drawables.ids.indexOf("JAD_R21_"+id));
            const look = JadeDressing.wardrobe();
            return look.top === top && look.bottom === bottom && pagesIntact() &&
                __qaModel.textures.length === privateIndex + 1 && __qaModel.textures[privateIndex].valid &&
                source("BASE_BRA") === (top === "local" ? privateIndex : 4) &&
                source("BASE_BRIEF") === (bottom === "local" ? privateIndex : 4) &&
                !JSON.stringify(JadePreferences.get("avatarGarments",null)).includes("local");
        }""", [top, bottom])

    # The private image is checked in memory. Never save a screenshot of it.
    panels("local", "local")
    local_travel = torso_probe(page, "BASE_BRA")
    page.locator('[data-view-target="home"]').click()
    page.wait_for_function("JadeAvatar.bodyState.jointMotion === true")
    assert page.evaluate("JadeAvatar.performGesture({value:'wave',side:'left'}).status === 'accepted'")
    page.wait_for_function("JadeAvatar.bodyState.performance?.status === 'confirmed'", timeout=10000)
    panels("local", "local")
    room = page.locator("#room-selector")
    room.select_option("dressing")
    page.locator(".dressing-hanger").tap()

    def pick(group, piece):
        page.locator(f'.dressing-sections [data-section="{group}"]').tap()
        page.locator(f'.dressing-strip [data-item="{piece}"]').tap()

    pick("bottom", "base")
    panels("local", "base")
    pick("bottom", "local")
    pick("top", "base")
    panels("base", "local")
    assert state["loads"] == 1

    def change(ticket, result):
        before = page.evaluate("JadeDressing.fitKey(JadeDressing.wardrobe())")
        result += "/auto"
        state["fitting"] = {"id": ticket, "before": before, "after": result}
        page.wait_for_function("key => JadeDressing.fitKey(JadeDressing.wardrobe()) === key",
                               arg=result, timeout=16000)
        del state["fitting"]

    change("mix", "winter/winter/local/cardigan/gothic/brooch,drops")
    panels("winter", "local")
    change("bra", "local/base/local//auto/auto")
    panels("base", "local")
    assert state["loads"] == 1

    # Disable a partial fitting. A valid PC offer must not reinsert any tile.
    page.locator('[data-view-target="profile"]').click()
    toggle.uncheck()
    restored()
    page.locator('[data-view-target="home"]').click()
    page.locator(".dressing-hanger").tap()
    for group in ("outfit", "top", "bottom"):
        page.locator(f'.dressing-sections [data-section="{group}"]').tap()
        assert page.locator('.dressing-strip [data-item="local"]').count() == 0
        assert page.locator('.dressing-strip [data-item="green"]').count() == 1
    assert not page.evaluate("JadeDressing.wardrobe().local")
    page.locator('[data-view-target="profile"]').click()
    toggle.check()
    menu(True)
    assert options.input_value() == "gothic" and state["loads"] == 1
    try_on()
    page.locator('[data-view-target="home"]').click()
    room.select_option("bedroom")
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
    menu(True)
    state["hold"] = True
    options.select_option("local")
    for _ in range(50):
        if pending:
            break
        page.wait_for_timeout(50)
    assert pending
    toggle.uncheck()
    state["hold"] = False
    pending.pop().fulfill(body=slot.current(download=True), content_type="image/png")
    restored()
    assert not options.get_attribute("aria-busy")

    page.reload(wait_until="domcontentloaded", timeout=90000)
    page.wait_for_function("window.JadeAvatar?.state.status === 'ready'", timeout=90000)
    page.locator('[data-view-target="profile"]').click()
    remember_public_pages()
    assert not toggle.is_checked()
    count = state["offers"]
    page.evaluate('JadeMobileApp.login("offline")')
    for _ in range(100):
        if state["offers"] > count:
            break
        page.wait_for_timeout(50)
    assert state["offers"] > count
    assert options.input_value() == "gothic"
    assert "Local" not in options.locator("option").all_text_contents()
    toggle.check()
    menu(True)
    assert options.input_value() == "gothic"
    change("layered", "winter/winter/base/cardigan/gothic/brooch,drops")
    change("local-panel", "winter/winter/local/cardigan/gothic/brooch,drops")
    panels("winter", "local")
    change("public", "gothic/gothic/gothic/belt,tights/auto/auto")
    assert page.evaluate("JadeAvatar.outfit === 'gothic' && pagesIntact() && __qaModel.textures.length === privateIndex")
    return {"labels": labels, "downloads": state["loads"], "firstLoadPublic": True, "visibilityToggle": True, "fittings": 5, "torsoDp360": local_travel,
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
