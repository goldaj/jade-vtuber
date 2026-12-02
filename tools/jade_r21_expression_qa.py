"""Capture A/B acting beats from the mobile WebGL renderer during a tracked head turn.

Requires the same offline SDK, browser and Playwright as jade_r21_visual_qa, plus Pillow.
All images are browser screenshots. The driver supplies only a gaze tracking target,
a phoneme envelope and a known blink input. The actual Cubism motion and meshes draw them.
"""

import argparse
import hashlib
from io import BytesIO
import json
import math
from pathlib import Path
import subprocess
import threading

from http.server import ThreadingHTTPServer

from jade_r21_visual_qa import BUNDLE, INTENTS, MANIFEST, WEB, handler_for, html_page


NAMES = dict(
    zip(
        INTENTS,
        (
            "Neutre",
            "Enjouée",
            "Enthousiaste",
            "Curieuse",
            "Tendre",
            "Rassurante",
            "Sérieuse",
            "Triste",
            "Colère",
            "Surprise",
        ),
    )
)
# Seconds from the first Cubism evaluation. Each row has an accent and a later beat.
BEATS = {
    "playful": ((0.38, 0.95), (0.35, 1.01)),
    "angry": ((0.45, 1.22), (0.38, 1.12)),
    "excited": ((0.31, 0.78), (0.34, 0.76)),
    "curious": ((0.48, 1.26), (0.40, 0.95)),
    "tender": ((0.75, 1.53), (0.36, 1.52)),
    "reassuring": ((0.55, 1.53), (0.52, 1.24)),
    "serious": ((0.48, 1.26), (0.64, 1.18)),
    "neutral": ((0.35, 0.86), (0.48, 0.86)),
    "sad": ((0.23, 0.70), (0.54, 1.08)),
    "surprised": ((0.47, 1.36), (0.47, 1.36)),
}
# The driving audio envelope supplies a syllable or a pause at the illustrated
# beat. A separate open/closed sample checks that every pose releases the lips.
LIPS = {
    "neutral": ((0.12, 0.25), (0, 0.30)),
    "playful": ((0.10, 0.33), (0.10, 0.24)),
    "excited": ((0.62, 0.65), (0.04, 0.68)),
    "curious": ((0.22, 0.22), (0.08, 0.30)),
    "tender": ((0.08, 0.08), (0.10, 0.03)),
    "reassuring": ((0.10, 0.22), (0.08, 0.18)),
    "serious": ((0.22, 0.10), (0, 0.32)),
    "sad": ((0.08, 0.20), (0.02, 0.24)),
    "angry": ((0.26, 0.02), (0.26, 0.02)),
    "surprised": ((0.45, 0.24), (0.02, 0.42)),
}

DRIVER = """
const OriginalApp = PIXI.Application;
PIXI.Application = class extends OriginalApp {
  constructor(options) { super(options); window.qaApp=this; }
};
window.qaDrive = async () => {
  __qaAttach();
  const model=__qaModel, internal=model.internalModel, core=internal.coreModel;
  model.autoUpdate=false; qaApp.ticker.stop();
  let time=performance.now(), blink=1;
  Object.defineProperty(performance,'now',{value:()=>time,configurable:true});
  const ids=core.getModel().parameters.ids.filter(id=>/Angle[XYZ]|Eye|Brow|Ear|Mouth|Cheek/.test(id));
  internal.on('afterMotionUpdate',()=>{
    for (const id of ['ParamEyeLOpen','ParamEyeROpen']) core.setParameterValueById(id,blink);
    if(window.qaMeasureBase) window.qaBase=Object.fromEntries(ids.map(id=>[id,core.getParameterValueById(id)]));
  });
  internal.on('beforeModelUpdate',()=>{
    window.qaFinal=Object.fromEntries(ids.map(id=>[id,core.getParameterValueById(id)]));
  });
  window.qaStart=async ([key,index,spoken=true])=>{
    jadeReset();
    const group=key[0].toUpperCase()+key.slice(1);
    const indices=index==null?[0,1]:[index];
    await Promise.all(indices.map(i=>internal.motionManager.loadMotion(group,i)));
    __qaSamples.length=0; __qaCalls.length=0;
    const options={deferMotion:true};
    if(index!=null) options.variant=index?'B':'A';
    const r=JadeAvatar.applyBodyCommand({version:1,kind:'intent',value:key},
      options);
    if (r.status!=='accepted') throw Error('BodyCommand '+key+' '+r.status);
    JadeAvatar.setSpeaking(spoken); JadeAvatar.startReplyMotion();
    await new Promise(resolve=>setTimeout(resolve,0));
  };
  window.jadeReset=()=>{
    JadeAvatar.resetIntent(); JadeAvatar.setSpeaking(false); JadeAvatar.setMouth(0);
  };
  window.qaFrame=([delta,focus,pitch,mouth,lids,playing,draw=true])=>{
    time+=delta; blink=lids;
    internal.focusController.focus(focus,pitch,true);
    JadeAvatar.setMouth(mouth);
    if (typeof playing === 'boolean') JadeAvatar.setSpeaking(playing);
    model.update(delta);
    if(draw) qaApp.render();
    else if(model.deltaTime) {
      // Pixi's normal _render evaluates the SDK with these two clocks.
      // Skip only the GL submission between photographed frames of long takes.
      internal.update(model.deltaTime,model.elapsedTime); model.deltaTime=0;
    }
    return {...__qaSnapshot(),frame:qaFinal};
  };
  window.qaWetEye=()=>{
    const wet=model.children.find(child=>child instanceof PIXI.Graphics && child.visible);
    if (!wet) return null;
    const raw=core.getModel();
    const i=raw.drawables.ids.indexOf('JAD_R21_EYE_L_APERTURE_MASK');
    const v=raw.drawables.vertexPositions[i], ppu=raw.canvasinfo.PixelsPerUnit;
    const point=k=>internal.localTransform.apply(new PIXI.Point(
      v[k*2]*ppu+internal.originalWidth/2, -v[k*2+1]*ppu+internal.originalHeight/2));
    const p=point(199), left=point(131), right=point(169), bounds=wet.getLocalBounds();
    const d=Math.hypot(p.x-bounds.x-bounds.width/2,p.y-bounds.y-bounds.height/2);
    return {alpha:wet.alpha,offsetFractionOfEyeWidth:d/Math.hypot(left.x-right.x,left.y-right.y)};
  };
};
"""


def surprise_speech_pauses(page, index):
    """Two syllables at 40 Hz, each followed by WebRTC's 200 ms speaking hangover and silence."""
    page.evaluate("qaStart", ["surprised", index, False])
    page.evaluate("qaFrame", [0, 0, 0, 0, 1, False])
    frames = page.evaluate("""()=>{
      const frames=[];
      let lastSound=-100;
      for (let i=1;i<=88;i++) {
        const speech=(i>=8 && i<=14) || (i>=40 && i<=47);
        const level=speech ? .53 : [0,.003,.018,.039][i%4];
        if (speech) lastSound=i;
        const playing=(i-lastSound)*25<200;
        const {frame}=qaFrame([25,0,0,level,1,playing]);
        frames.push({level,playing,open:frame.ParamMouthOpenY,form:frame.ParamMouthForm});
      }
      return frames;
    }""")
    for onset, end, stop in ((8, 14, 40), (40, 47, 89)):
        assert max(f["open"] for f in frames[onset - 1 : end]) > 0.3, (
            "Syllable did not open the mouth"
        )
        quiet = frames[end : stop - 1]
        assert {f["playing"] for f in quiet} == {True, False}
        pause_peak = max(f["open"] for f in quiet)
        assert pause_peak < 0.001, (
            f"Surprise {'AB'[index]} reopened during a quiet pause: {pause_peak:.3f}"
        )
        assert max(f["form"] for f in quiet) - min(f["form"] for f in quiet) < 0.015, (
            "Closed lips changed shape in a pause"
        )
    return frames


def silent_surprise(page, index):
    page.evaluate("qaStart", ["surprised", index, False])
    page.evaluate("qaFrame", [0, 0, 0, 0, 1, False])
    openings = page.evaluate(
        "()=>Array.from({length:64},()=>qaFrame([25,0,0,0,1,false]).frame.ParamMouthOpenY)"
    )
    above = [i for i, op in enumerate(openings) if op > 0.10]
    if index == 0:
        assert above and above == list(range(above[0], above[-1] + 1)), (
            "The standalone A gasp should occur once"
        )
        assert openings[18] > 0.5, openings[18]
        assert all(
            current <= previous + 0.001
            for previous, current in zip(openings[24:], openings[25:])
        )
        assert max(openings[36:]) < 0.001, "A did not finish its silent gasp at .90 s"
    else:
        assert max(openings) < 0.001, "B opened its mouth without a syllable"
    assert max(openings[57:]) < 0.001, (
        "The silent display did not settle with closed lips"
    )
    return openings


def surprise_voiced_peak(page, index):
    results = []
    for level in (0.115, 0.95):
        page.evaluate("qaStart", ["surprised", index, True])
        page.evaluate("qaFrame", [0, 0, 0, 0, 1, True])
        opening = page.evaluate(
            """level=>{
            let frame;
            for(let i=0;i<20;i++) frame=qaFrame([23.5,0,0,level,1,true]).frame;
            return frame.ParamMouthOpenY;
        }""",
            level,
        )
        results.append(opening)
    if index == 1:
        assert results[0] < 0.01, (
            f"B should catch a soft syllable at the lips: {results}"
        )
    else:
        assert results[0] > 0.07, (
            f"A should articulate the same soft syllable: {results}"
        )
    assert results[1] > 0.65, f"A loud syllable must remain articulate: {results}"
    return results


def surprise_long_reply(page, index):
    """Measure the meshes received by Cubism's renderer, before and after the true end."""
    page.evaluate("qaStart", ["surprised", index, True])
    page.evaluate("qaFrame", [0, 0, 0, 0, 1, True])
    # Cubism's GPU renderer is inside the production wrapper which shapes
    # its drawables. The underlying, fully tracked Core vertices provide a
    # reference at the exact same orientation, eye opening and lip articulation.
    step = """([dt,focus,level,blink])=>{
        let frame;
        const n=Math.max(1,Math.ceil(dt/40));
        for(let i=0;i<n;i++) frame=qaFrame([dt/n,focus,0,level,blink,level>0,false]);
        const im=__qaModel.internalModel, core=im.coreModel, d=core.getModel().drawables;
        const renderer=im.renderer, draw=renderer.drawModel;
        let scales;
        renderer.drawModel=function(...args){
          function scale(id,a,b){
            const i=d.ids.indexOf('JAD_R21_'+id);
            const distance=v=>Math.hypot(v[2*a]-v[2*b],v[2*a+1]-v[2*b+1]);
            return distance(core.getDrawableVertices(i))/distance(d.vertexPositions[i]);
          }
          scales={iris:['L','R'].map(s=>scale('EYE_'+s+'_SOCKET_SKIN',0,8)),
                  mouth:scale('MOUTH_OPEN_INTERIOR',63,83)};
          return draw.apply(this,args);
        };
        try{qaApp.render();}finally{renderer.drawModel=draw;}
        return {...scales,opening:frame.frame.ParamMouthOpenY,eyes:frame.eyes,
                angle:frame.frame.ParamAngleX};
    }"""
    results = {}
    previous = 0
    for label, age, focus, level, lids in (
        ("accent", 0.47, 0, 0.95, 1),
        ("8s_soft", 8.00, -0.91, 0.115, 1),
        ("9s_pause", 9.00, -0.91, 0, 1),
        ("9.2s_blink", 9.20, -0.91, 0, 0),
        ("10s_reopened", 10.00, 0, 0, 1),
        ("11s_loud", 11.00, 0.91, 0.95, 1),
        ("12s_pause", 12.00, 0.91, 0, 1),
    ):
        state = page.evaluate(step, [(age - previous) * 1000, focus, level, lids])
        previous = age
        results[label] = state
        expected_iris = 0.63 if lids else 1.0
        assert all(abs(s - expected_iris) < 0.002 for s in state["iris"]), state
        if not lids:
            assert all(
                v > 0.98 if "CLOSED_TRUE" in name else v < 0.01
                for name, v in state["eyes"].items()
            ), state
        if level == 0 or (index == 1 and level == 0.115):
            assert state["opening"] < 0.001, state
        else:
            assert state["opening"] > level * 0.9, state
        if index == 0 and state["opening"] > 0.055:
            assert state["mouth"] < 0.67, state
        else:
            assert abs(state["mouth"] - 1) < 0.002, state
    assert results["8s_soft"]["angle"] < -13 and results["11s_loud"]["angle"] > 13
    page.evaluate("JadeAvatar.finishReply(true)")
    page.wait_for_timeout(910)
    released = page.evaluate(step, [910, 0, 0, 1])
    assert all(abs(s - 1) < 0.002 for s in released["iris"]), released
    results["released"] = released
    return results


EYE_BOUNDS = """() => {
      const m=__qaModel, im=m.internalModel, raw=im.coreModel.getModel();
      const d=raw.drawables, p=raw.canvasinfo.PixelsPerUnit;
      const box=document.querySelector('#avatar-container canvas').getBoundingClientRect();
      const screen=qaApp.renderer.screen;
      return ['L','R'].map(side=>{
        const v=d.vertexPositions[d.ids.indexOf('JAD_R21_EYE_'+side+'_APERTURE_MASK')];
        const xs=[],ys=[];
        for(let i=0;i<v.length;i+=2){
          const local=im.localTransform.apply(new PIXI.Point(
            v[i]*p+im.originalWidth/2, -v[i+1]*p+im.originalHeight/2));
          const pt=m.toGlobal(local);
          xs.push(box.left+pt.x*box.width/screen.width);
          ys.push(box.top+pt.y*box.height/screen.height);
        }
        return [Math.min(...xs),Math.min(...ys),Math.max(...xs),Math.max(...ys)];
      });
    }"""


def surprise_reference(page, output):
    """Photograph both approved gestures in silence and measure the blue ink actually drawn."""
    from PIL import Image, ImageDraw, ImageFont

    def eyes(image, boxes, dpr):
        sizes = []
        for x0, y0, x1, y1 in boxes:
            roi = image.crop(
                (
                    int(x0 * dpr) - 2,
                    int(y0 * dpr) - 3,
                    math.ceil(x1 * dpr) + 2,
                    math.ceil(y1 * dpr) + 2,
                )
            )
            data = roi.load()
            pixels = []
            for y in range(roi.height):
                for x in range(roi.width):
                    r, g, b = data[x, y]
                    if b > r + 32 and b > g + 4 and b > 100:
                        pixels.append((x, y))
            assert pixels, "Iris paint vanished"
            xs, ys = zip(*pixels)
            sizes.append(
                {
                    "blueArea": len(xs) / (dpr * dpr),
                    "width": (max(xs) - min(xs) + 1) / dpr,
                    "height": (max(ys) - min(ys) + 1) / dpr,
                }
            )
        return sizes

    headings = (
        "Départ · 0,12 s",
        "Pic · 0,47 s",
        "Tenue au silence · 1,50 s",
    )
    cell_w, cell_h, gutter = 336, 258, 6
    result = Image.new(
        "RGB",
        (len(headings) * (cell_w + gutter) + 15, 2 * (cell_h + 39) + 62),
        "#faf7ef",
    )
    draw = ImageDraw.Draw(result)

    def font(n):
        try:
            return ImageFont.truetype("segoeui.ttf", n)
        except OSError:
            return ImageFont.load_default()

    draw.text((10, 5), "Jade  ·  Surprise", font=font(22), fill="#263e30")
    for col, title in enumerate(headings):
        draw.text(
            (10 + col * (cell_w + gutter), 35), title, font=font(16), fill="#49614e"
        )
    report = {}
    for row, index in enumerate((1, 0)):
        name = "AB"[index]
        report[name] = []
        for focus, times, first_col in (
            (0, (0.12, 0.47, 1.50), 0),
            (-0.91, (0.47,), 4),
            (0.91, (0.47,), 5),
        ):
            page.evaluate("jadeReset()")
            page.evaluate(
                "f=>{for(let i=0;i<16;i++)qaFrame([40,f,0,0,1,false]);}", focus
            )
            page.evaluate("qaStart", ["surprised", index, False])
            page.evaluate("qaFrame", [0, focus, 0, 0, 1, False])
            prev = 0
            for col, goal in enumerate(times, first_col):
                count = math.ceil((goal - prev) * 30)
                state = page.evaluate(
                    """([count,dt,f])=>{let s;for(let i=0;i<count;i++)
                    s=qaFrame([dt,f,0,0,1,false]);return s.frame;}""",
                    [count, 1000 * (goal - prev) / count, focus],
                )
                prev = goal
                full = Image.open(BytesIO(page.screenshot(type="png"))).convert("RGB")
                dpr = full.width / page.viewport_size["width"]
                boxes = page.evaluate(EYE_BOUNDS)
                eye = eyes(full, boxes, dpr)
                report[name].append(
                    {
                        "time": goal,
                        "angle": state["ParamAngleX"],
                        "eyes": eye,
                        "opening": state["ParamMouthOpenY"],
                    }
                )
                if col >= len(headings):
                    continue
                cx = sum(box[0] + box[2] for box in boxes) / 4
                cy = sum(box[1] + box[3] for box in boxes) / 4
                head = full.crop(
                    tuple(
                        round(a * dpr) for a in (cx - 112, cy - 116, cx + 112, cy + 56)
                    )
                )
                top = 60 + row * (cell_h + 39)
                result.paste(
                    head.resize((cell_w, cell_h), Image.Resampling.LANCZOS),
                    (10 + col * (cell_w + gutter), top),
                )
        draw.text(
            (10, top + cell_h + 3),
            "B  ·  Oreilles abaissées" if index else "A  ·  Oreilles levées",
            font=font(16),
            fill="#314e3b",
        )
    result.save(output / "Jade_surprise_phases_mobile.png")
    for poses in report.values():
        entry, peak, held = poses[:3]
        for side in range(2):
            ratio = peak["eyes"][side]["blueArea"] / entry["eyes"][side]["blueArea"]
            assert ratio < 0.75, f"Iris failed to contract at the peak: {ratio:.3f}"
            held_ratio = held["eyes"][side]["blueArea"] / peak["eyes"][side]["blueArea"]
            assert 0.85 < held_ratio < 1.15, (
                f"Iris changed size in hold: {held_ratio:.3f}"
            )
        assert held["opening"] < 0.001
    return report


def variant_sequence(page, key):
    actual = page.evaluate(
        """async key=>{
      const random=Math.random, result=[];
      try {
        // Independent production draws can repeat. The final explicit B is
        // the direct artist/QA entry point used to photograph a chosen pose.
        for(const [sample,letter] of [[.1,null],[.1,null],[.9,null],[.1,1]]) {
          Math.random=()=>sample;
          await qaStart([key,letter]);
          let frame;
          for(let step=0;step<7;step++) frame=qaFrame([35,0,0,.2,1]);
          result.push(frame.samples);
        }
      } finally { Math.random=random; }
      return result;
    }""",
        key,
    )
    assert all(
        len(entry) == 1 and entry[0]["group"] == key.capitalize() and entry[0]["local"]
        for entry in actual
    ), actual
    indices = [entry[0]["index"] for entry in actual]
    assert indices == [0, 0, 1, 1], indices
    return indices


def sad_b_blink(page):
    """Time the authored lids and their real closed sprites, with spontaneous blink held open."""
    page.evaluate("qaStart", ["sad", 1])
    page.evaluate("qaFrame", [0, 0, 0, 0, 1])
    frames = page.evaluate("""()=>Array.from({length:64},(_,i)=>{
      const {frame,eyes}=qaFrame([25,0,0,.12,1]);
      return {ms:(i+1)*25,left:frame.ParamEyeLOpen,right:frame.ParamEyeROpen,
        leftInk:eyes.JAD_R21_EYE_L_CLOSED_TRUE,rightInk:eyes.JAD_R21_EYE_R_CLOSED_TRUE};
    })""")
    shut = [
        [f["ms"] for f in frames if f[side] < 0.1 and f[side + "Ink"] > 0.9]
        for side in ("left", "right")
    ]
    assert all(shut), f"Both authored closed eyelids must appear: {shut}"
    assert abs(shut[0][0] - shut[1][0]) <= 25, (
        f"Triste B lids started closing on different beats: {shut}"
    )
    assert set(shut[0]).intersection(shut[1]), (
        "No frame showed both true closed-eye drawings"
    )
    assert min(frames[-1]["left"], frames[-1]["right"]) > 0.4, (
        "Triste B did not reopen both eyes"
    )
    return frames


def board(path, label, rows):
    from PIL import Image, ImageDraw, ImageFont

    def font(size):
        for name in ("segoeui.ttf", "DejaVuSans.ttf"):
            try:
                return ImageFont.truetype(name, size)
            except OSError:
                continue
        return ImageFont.load_default()

    width, height, margin, gap = 320, 282, 16, 8
    sheet = Image.new(
        "RGB", (4 * width + 3 * gap + 2 * margin, 2 * (height + 58) + 74), "#faf7ef"
    )
    draw = ImageDraw.Draw(sheet)
    draw.text((margin, 8), f"Jade · {label}", fill="#203728", font=font(25))
    draw.text(
        (margin, 42),
        "Lecteur mobile Cubism · A puis B · articulation et suivi de tête simulés",
        fill="#526657",
        font=font(16),
    )
    for index, row in enumerate(rows):
        top = 72 + index * (height + 58)
        for col, (shot, angle, seconds) in enumerate(row):
            x = margin + col * (width + gap)
            image = Image.open(BytesIO(shot)).convert("RGB")
            sheet.paste(
                image.resize((width, height), Image.Resampling.LANCZOS), (x, top)
            )
            line = f"{'AB'[index]}   {seconds:.2f} s   ·   {angle:+.0f}°".replace(
                ".", ","
            )
            draw.text((x, top + height + 3), line, fill="#324d3b", font=font(18))
    sheet.save(path)


def capture_pair(page, key, output, evidence):
    surprise_phases = surprise_reference(page, output) if key == "surprised" else None
    beats = BEATS[key]
    rows = []
    details = []
    for index, times in enumerate(beats):
        cells = []
        shots = []
        for track in (False, True):
            page.evaluate("jadeReset()")
            for _ in range(4):
                page.evaluate("qaFrame", [50, 0, 0, 0, 1])
            page.evaluate("qaStart", [key, index, key != "surprised"])
            page.evaluate("qaFrame", [0, 0, 0, 0, 1])
            group = key.capitalize()
            last = 0
            for beat, goal in enumerate(times):
                # Evaluate the SDK at regular substeps, landing exactly on the acting beat.
                silent = key == "surprised" and beat == 0
                if key == "surprised":
                    page.evaluate("value=>JadeAvatar.setSpeaking(value)", not silent)
                count = max(1, math.ceil((goal - last) * 20))
                for step in range(1, count + 1):
                    age = last + (goal - last) * step / count
                    focus = (
                        0.91
                        * math.cos(math.pi * (age - times[0]) / (times[1] - times[0]))
                        if track
                        else 0
                    )
                    lips = 0 if silent else LIPS[key][index][beat]
                    state = page.evaluate(
                        "qaFrame",
                        [
                            (goal - last) * 1000 / count,
                            focus,
                            0.11 if track else 0,
                            lips,
                            1,
                        ],
                    )
                actual = state["frame"]
                if silent:
                    opening = actual["ParamMouthOpenY"]
                    assert opening > 0.25 if index == 0 else opening < 0.01, opening
                assert (
                    state["state"]["modelId"] == "next" and state["canvasCount"] == 1
                ), state["state"]
                assert state["samples"] == [
                    {"group": group, "index": index, "local": True}
                ], state["samples"]
                shot = page.screenshot(
                    clip={"x": 74, "y": 160, "width": 248, "height": 219}, type="png"
                )
                angle = actual["ParamAngleX"]
                cells.append((shot, angle, goal))
                shots.append(dict(beat=goal, tracking=track, parameters=actual))
                last = goal
            if track:
                assert cells[-2][1] > 13 and cells[-1][1] < -13, [
                    item[1] for item in cells
                ]
            if key == "sad" and index == 1:
                # The recovered left eyelid carries the accent on each side of a turn.
                for gaze in (-0.90, 0.90):
                    pose = page.evaluate("qaFrame", [35, gaze, 0, 0, 1])
                    wet = page.evaluate("qaWetEye()")
                    assert (
                        wet
                        and wet["alpha"] > 0.25
                        and wet["offsetFractionOfEyeWidth"] < 0.16
                    ), wet
                    shots[-1].setdefault("glint", []).append(
                        {"angle": pose["frame"]["ParamAngleX"], **wet}
                    )
            state = page.evaluate("qaFrame", [35, 0, 0, 0.7, 1])
            assert state["frame"]["ParamMouthOpenY"] > 0.2, state["frame"]
            state = page.evaluate("qaFrame", [35, 0, 0, 0, 0])
            if key == "sad" and index == 1:
                assert page.evaluate("qaWetEye()") is None, (
                    "Moisture remained on a closed eye"
                )
            assert state["frame"]["ParamMouthOpenY"] < 0.001 and all(
                v > 0.98 if "CLOSED_TRUE" in name else v < 0.01
                for name, v in state["eyes"].items()
            ), state["eyes"]
            page.evaluate(
                "()=>{JadeAvatar.setSpeaking(false);JadeAvatar.finishReply(true)}"
            )
            page.wait_for_timeout(1390 if key == "curious" and index == 0 else 910)
            rest = page.evaluate("qaFrame", [80, 0, 0, 0, 1])
            assert abs(rest["frame"]["ParamMouthForm"]) < 0.02, rest["frame"]
        rows.append(cells)
        details.append(shots)
    manifest_path = BUNDLE / MANIFEST
    files = json.loads(manifest_path.read_bytes())["FileReferences"]
    resources = [
        manifest_path,
        WEB / "avatar.js",
        WEB / "r21-face-details.js",
        BUNDLE / files["Moc"],
    ]
    resources.extend(
        BUNDLE / clip["File"] for clip in files["Motions"][key.capitalize()]
    )
    hashes = {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in resources
    }
    checks = {}
    if key in ("angry", "surprised"):
        folds = [
            [take[0]["parameters"]["ParamJadeEarFold" + side] for side in ("L", "R")]
            for take in details
        ]
        # B Surprise flattens the ears moderately. The tighter B fold belongs to Anger.
        fold_min = 0.20 if key == "surprised" else 0.40
        assert max(folds[0]) < -0.4 and min(folds[1]) > fold_min, (
            f"{key} A spread / B fold missing: {folds}"
        )
        checks["firstAccentEarFoldAB"] = folds
        checks["variantsThreeIndependentDrawsThenDirectB"] = variant_sequence(page, key)
    if key == "surprised":
        checks["silentVisualPhasesAB"] = surprise_phases
        checks["speechPausesAB"] = [surprise_speech_pauses(page, i) for i in range(2)]
        checks["silentGaspAB"] = [silent_surprise(page, i) for i in range(2)]
        checks["voicedPeakSoftThenLoudAB"] = [
            surprise_voiced_peak(page, i) for i in range(2)
        ]
        checks["heldMeshesThrough12sAB"] = [
            surprise_long_reply(page, i) for i in range(2)
        ]
    elif key == "sad":
        checks["sadBSynchronizedBlink"] = sad_b_blink(page)
    board(output / f"Jade_{key}_AB_mobile.png", NAMES[key], rows)
    (evidence / f"{key}.json").write_text(
        json.dumps(
            {
                "sha256": hashes,
                "mobile": [393, 873],
                "letter_order": ["A", "B"],
                "captures": details,
                "checks": checks,
            }
        ),
        encoding="utf-8",
    )


def capture_sustained(page, pairs, output, evidence):
    """Measure late facial acting separately from articulation, gaze, blink and idle."""
    from PIL import Image, ImageDraw, ImageFont

    width, height, pad = 250, 193, 8
    columns = 4 if len(pairs) > 1 else 2
    rows = math.ceil(2 * len(pairs) / columns)
    sheet = Image.new(
        "RGB", (columns * (width + pad) + pad, 62 + rows * (height + 33)), "#faf7ef"
    )
    draw = ImageDraw.Draw(sheet)
    try:
        title, label = (ImageFont.truetype("segoeui.ttf", size) for size in (23, 17))
    except OSError:
        title = label = ImageFont.load_default()
    draw.text(
        (pad, 4),
        "Jade · Expressions au cours d’une longue réplique",
        font=title,
        fill="#243d2d",
    )
    draw.text(
        (pad, 35),
        "9 secondes de parole · même ouverture de voix pour les 20 prises",
        font=label,
        fill="#4a6250",
    )
    page.evaluate("""() => {
        window.qaMeasureBase=true;
        const ids=['ParamEyeLOpen','ParamEyeROpen','ParamBrowLY','ParamBrowRY',
                   'ParamBrowLAngle','ParamBrowRAngle','ParamJadeEarFoldL','ParamJadeEarFoldR'];
        window.qaSustainSample=([count,level,lids,playing])=>{
          let s;
          for(let i=0;i<count;i++) s=qaFrame([40,0,0,level,lids,playing,i===count-1]);
          const offsets=Object.fromEntries(ids.map(id=>[id,s.frame[id]-qaBase[id]]));
          return {offsets, lips:s.frame.ParamMouthOpenY, form:s.frame.ParamMouthForm,
                  lids:s.eyes, body:JadeAvatar.bodyState, motions:s.samples};
        };
    }""")
    observations = {}
    failures = []
    for pair_index, key in enumerate(pairs):
        takes = []
        for variant in (0, 1):
            page.evaluate("qaStart", [key, variant, True])
            page.evaluate("qaFrame", [1, 0, 0, 0.32, 1, True])
            take = {}
            for name, count, level, lids, playing in (
                ("8s", 200, 0.32, 1, True),
                ("9s", 25, 0.32, 1, True),
                ("10s_pause", 25, 0, 1, False),
                ("blink", 5, 0, 0, False),
                ("10.6s_reopened", 10, 0, 1, False),
                ("11s_speech", 10, 0.68, 1, True),
                ("12s", 25, 0.32, 1, True),
            ):
                sample = page.evaluate("qaSustainSample", [count, level, lids, playing])
                take[name] = sample
                assert (
                    sample["body"]["phase"] == "started"
                    and sample["body"]["intent"] == key
                ), (key, name, sample["body"])
                assert sample["motions"] == [
                    {"group": key.capitalize(), "index": variant, "local": True}
                ], (key, name, sample["motions"])
                if name == "9s":
                    boxes = page.evaluate(EYE_BOUNDS)
                    cx = sum(box[0] + box[2] for box in boxes) / 4
                    cy = sum(box[1] + box[3] for box in boxes) / 4
                    shot = page.screenshot(
                        clip={
                            "x": round(cx - 112),
                            "y": round(cy - 116),
                            "width": 224,
                            "height": 173,
                        }
                    )
                    head = Image.open(BytesIO(shot)).convert("RGB")
                    cell = pair_index * 2 + variant
                    x = pad + (cell % columns) * (width + pad)
                    y = 62 + (cell // columns) * (height + 33)
                    sheet.paste(
                        head.resize((width, height), Image.Resampling.LANCZOS), (x, y)
                    )
                    draw.text(
                        (x, y + height + 2),
                        f"{NAMES[key]} {'AB'[variant]}",
                        font=label,
                        fill="#314e3b",
                    )
            assert (
                take["10s_pause"]["lips"] < 0.001 and take["11s_speech"]["lips"] > 0.30
            ), (key, variant)
            for side in "LR":
                closed = "JAD_R21_EYE_" + side + "_CLOSED_TRUE"
                assert (
                    take["blink"]["lids"][closed] > 0.98
                    and take["10.6s_reopened"]["lids"][closed] < 0.05
                ), (key, variant, side)
            page.evaluate(
                "() => { JadeAvatar.setSpeaking(false); JadeAvatar.setMouth(0); JadeAvatar.finishReply(true); }"
            )
            # finishReply uses wall-clock timers for its post-voice hold and exit.
            page.wait_for_timeout(200)
            take["afterEnd200ms"] = page.evaluate("qaSustainSample", [5, 0, 1, False])
            assert (
                take["afterEnd200ms"]["body"]["intent"] == key
                and take["afterEnd200ms"]["body"]["phase"] == "started"
            )
            # Curious A releases the first ear and raises the other before fading.
            exit_ms = 1390 if key == "curious" and variant == 0 else 910
            page.wait_for_timeout(exit_ms - 200)
            released = page.evaluate(
                "qaSustainSample", [math.ceil((exit_ms - 200) / 40), 0, 1, False]
            )
            take[f"afterEnd{exit_ms}ms"] = released
            assert (
                released["body"]["phase"] == "idle"
                and released["body"]["intent"] == "neutral"
                and abs(released["form"]) < 0.02
                and max(abs(delta) for delta in released["offsets"].values()) < 0.02
            ), (key, variant)
            takes.append(take)
        # The smallest pair separation over speech, silence and resumed speech.
        # Only native, non-phoneme channels participate. Ear physics, head
        # orientation and background pixels cannot accidentally pass this test.
        separation = {}
        for mark in (
            "8s",
            "9s",
            "10s_pause",
            "10.6s_reopened",
            "11s_speech",
            "12s",
            "afterEnd200ms",
        ):
            a, b = (take[mark]["offsets"] for take in takes)
            separation[mark] = max(abs(a[id] - b[id]) for id in a)
        # The two neutral variants intentionally stay close to the resting face.
        if min(separation.values()) < (0.10 if key == "neutral" else 0.12):
            failures.append((key, separation))
        observations[key] = {"takes": takes, "pairSeparation": separation}
        print(key, "late A/B", round(min(separation.values()), 2), flush=True)
    sheet.save(output / "Jade_expressions_20_tenue_mobile.png")
    (evidence / "sustained-expressions.json").write_text(
        json.dumps(observations), encoding="utf-8"
    )
    assert not failures, (
        f"Late pairs indistinguishable by upper-face parameters: {failures}"
    )


def film_trial(page, output):
    """Short real-renderer movie for the owner's pending Enthousiaste B decision."""
    page.evaluate("jadeReset()")
    target = output / "Jade_excited_B_mobile.mp4"
    command = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "image2pipe",
        "-framerate",
        "15",
        "-i",
        "pipe:0",
        "-vf",
        "pad=ceil(iw/2)*2:ceil(ih/2)*2",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-crf",
        "17",
        "-movflags",
        "+faststart",
        str(target),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        try:
            for frame in range(50):
                age = (frame - 7) / 15
                if frame == 7:
                    page.evaluate("qaStart", ["excited", 1])
                if frame == 37:
                    page.evaluate(
                        "()=>{JadeAvatar.setSpeaking(false);JadeAvatar.finishReply(true)}"
                    )
                mouth = (
                    (0.18 + 0.48 * max(0, math.sin(13 * (age - 0.54))))
                    if 0.58 <= age < 1.95
                    else 0
                )
                page.evaluate(
                    "qaFrame", [1000 / 15, 0.18 * math.sin(1.7 * age), 0.03, mouth, 1]
                )
                shot = page.screenshot(
                    clip={"x": 64, "y": 150, "width": 268, "height": 248}, type="png"
                )
                encoder.stdin.write(shot)
        finally:
            encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("The expression movie could not be encoded")


def main():
    from playwright.sync_api import sync_playwright

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sdk-dir", required=True, type=Path)
    parser.add_argument("--chromium", required=True)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument(
        "--evidence",
        required=True,
        type=Path,
        help="Directory for measured per-beat Cubism parameters",
    )
    parser.add_argument(
        "--film-trial",
        action="store_true",
        help="Render the requested Enthousiaste B mobile trial to MP4",
    )
    parser.add_argument("pairs", nargs="+", choices=INTENTS)
    parser.add_argument(
        "--sustained",
        action="store_true",
        help="Measure long reply holds across the selected A/B pairs",
    )
    args = parser.parse_args()
    for path in (args.output, args.evidence):
        path.mkdir(parents=True, exist_ok=True)
    html = (
        html_page()
        .decode()
        .replace(
            "<script src='/assets/avatar.js'>",
            "<script>" + DRIVER + "</script><script src='/assets/avatar.js'>",
        )
    )
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler_for(args.sdk_dir))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}"
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(
                executable_path=args.chromium,
                args=[
                    "--use-angle=swiftshader",
                    "--enable-unsafe-swiftshader",
                    "--autoplay-policy=no-user-gesture-required",
                ],
            )
            try:
                ctx = browser.new_context(
                    viewport={"width": 393, "height": 873},
                    is_mobile=True,
                    has_touch=True,
                    device_scale_factor=1.5,
                    service_workers="block",
                )

                def route(request):
                    if request.request.url == url + "/":
                        request.fulfill(
                            body=html, content_type="text/html; charset=utf-8"
                        )
                    elif request.request.url.startswith(url + "/"):
                        request.continue_()
                    else:
                        request.abort()

                ctx.route("**/*", route)
                page = ctx.new_page()
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.on(
                    "response",
                    lambda reply: errors.append(f"{reply.status} {reply.url}")
                    if reply.status >= 400
                    else None,
                )
                page.goto(url, wait_until="domcontentloaded")
                page.wait_for_function(
                    "window.__qaModel && JadeAvatar?.state.status==='ready'",
                    timeout=90000,
                )
                page.evaluate("qaDrive()")
                if args.sustained:
                    capture_sustained(page, args.pairs, args.output, args.evidence)
                else:
                    for key in args.pairs:
                        capture_pair(page, key, args.output, args.evidence)
                        print(key, "captured", flush=True)
                if errors:
                    raise RuntimeError(
                        f"Errors reported by the mobile player: {errors}"
                    )
                if args.film_trial:
                    film_trial(page, args.output)
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()
