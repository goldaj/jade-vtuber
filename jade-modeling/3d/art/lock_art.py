"""Curve-following pigment. The same packed UV islands travel with the rig in glTF and Blender."""
import math

import bpy
import numpy as np

from pathlib import Path
from hair_landmarks import spline
from lock_sweep import pinna_section
from hair_projection import sample, pixels

# Each slot is a full turn around a lock. The tail and its underside share a palette.
# Pad the UVs for the phone's mip filters. Keep this entire material under 2048 px.
W, H, PAD = 248, 400, 4
COLS, ROWS = 8, 4

# Painted stops from roots to tips, plus intensity of the rim and the strand lines.
# Jade's cooler, darker hair at the nape is important for reading the jaw and neck.
PALETTES = {
    "sprout": ("174230 4b8040 bdd58f e0eaa7 8baa57 428540", .92, .48),
    "cheek": ("365634 89a548 7b9d45 779d41 598637 235333", .94, .94),
    "temple": ("365534 81a24b 709746 4b8040 336237 285446", .83, .91),
    "sap": ("31583c 80a254 86ab54 8bad56 779843 315528", .82, .80),
    "earlet": ("346054 679257 9cb876 b8cb84 ccd891 dddf9b", .57, .81),
    "leaf": ("29563c 608638 769437 6a9438 456e32 34622d", .81, .78),
    "bib": ("26543f 587a32 619235 719d45 94b463 6b9044", .59, .87),
    "floss": ("204e3a 476f35 4e7e36 739b4c b7c88a d9e5ee", .75, .85),
    "inner": ("1a5145 235f52 2f6759 377462 427b61 3d705c", .42, .47),
    "under": ("214a38 245942 2c5e46 326750 406f53 6c9053", .52, .64),
    "sea": ("285c4a 386d63 40725f 487e6b 709266 b9c776", .66, .72),
    "honey": ("355a3b 386551 4a7861 678e63 9ab574 d3d989", .89, .78),
    "jade": ("2b594e 37745f 4d806a 588567 779d62 b3bf74", .66, .70),
    "sage": ("324f3c 477053 5b8553 82a15c 9db76c b2c575", .74, .78),
    "ash": ("214b39 275542 386f56 46765a 81a578 d8e3dd", .72, .68),
    "moss": ("215340 366748 4d8053 759459 94ab68 bcca7d", .75, .72),
    "crown": ("255436 779b4f 91ad57 8baa4d 7a9c46 b9cd79", .83, .86),
    "laurel": ("27563f 3c744f 417858 477b54 759757 b3c67b", .79, .79),
    "dark": ("174535 1c453c 255849 386b4c 507b4f 608350", .51, .64),
    "nape": ("164433 2a5944 336950 437352 5c8755 77a269", .56, .64),
    "frill": ("1c4f3d 427757 6d9561 8db276 cedfcb f6f9ee", .72, .60),
    "quill": ("1a513c 477333 658a45 779d64 9cb1a1 c5d5e0", .77, .87),
    "edge": ("284936 86a74d 86a24c 59853c 285c39 154736", .78, .68),
    "wing": ("24503c 45805f 406e55 3a7057 4a8164 78a184", .44, .70),
    "pinna": ("396c54 4b7c5c 497962 517c5e 659173 91b29d", .34, .58),
}


# (left X, left Y, right X, right Y) over the uninterrupted interiors in the
# 2x rear study, crop origin (740,52). Each station matches its physical ring.
# There is no view-dependent sampling: the colour is baked into the strand UV.
STUDIES = {
    "part": [(337,36,350,36),(327,53,363,53),(304,98,392,98),
             (291,157,403,157),(294,222,398,222),(306,280,378,280),
             (325,324,363,324),(340,352,363,352),(357,373,367,373),(369,382,371,382)],
    "arch": [(318,43,323,43),(282,67,315,68),(256,113,295,115),
             (241,175,281,177),(239,240,279,242),(237,312,301,309),
             (227,364,285,381),(207,400,249,415),(195,416,199,418)],
    "overear": [(282,54,299,55),(245,104,261,116),(218,168,242,179),
                (202,210,228,228),(183,252,207,265),(158,283,185,297),
                (127,299,135,301)],
    "upper": [(253,144,259,155),(214,252,225,267),(199,292,222,304),
              (184,328,227,349),(165,365,202,401),(135,389,162,425),
              (102,399,113,419),(88,402,90,405)],
    "middle": [(307,339,316,348),(298,375,345,389),(292,424,385,407),
               (300,477,393,456),(322,506,391,489),(354,525,399,512),
               (396,535,413,525),(427,534,428,533)],
    "cloud": [(231,383,233,388),(205,421,237,425),(182,441,223,450),
              (155,467,182,480),(119,482,139,513),(85,488,100,508),
              (68,487,72,490)],
    "lower": [(278,356,285,360),(255,404,285,400),(201,453,280,459),
              (155,502,253,529),(116,527,214,571),(96,539,164,588),
              (91,545,124,578),(91,546,95,555)],
    "tail": [(296,475,302,479),(297,500,304,495),(303,539,348,528),
             (319,569,379,551),(339,593,374,578),(361,603,374,595),
             (381,613,383,611)],
    "tuft": [(276,497,279,500),(241,566,257,566),(234,605,259,586),
             (244,621,266,607),(258,631,273,623),(279,633,280,632)],
}


# Degrees around the guide at equal intervals. Use just part of the roll
# measured at the back so the lighter return is visible from both angles.
TURNS = {
    "overear": (0, 4, 27, 60, 106),
    "upper": (0, 18, 50, 82, 102),
    "arch": (0, 0, 6, 18, 37),
    "cloud": (0, 9, 18, 47, 86),
    "lower": (0, 29, 48, 73, 92),
    "deep": (0, 30, 42, 44, 37),
    "middle": (0, -3, -9, -17, -32),
    "tail": (0, -4, -15, -20, -28),
}


def mix(a, b, weight):
    return a + (b - a) * np.asarray(weight)[..., None]


def step(a, b, x):
    t = np.clip((x-a)/(b-a), 0, 1)
    return t*t*(3-2*t)


def stops(name, t):
    pal = np.asarray([list(bytes.fromhex(c)) for c in PALETTES[name][0].split()], np.float32)
    return np.stack([np.interp(t, np.linspace(0, 1, len(col)), col) for col in pal.T], axis=-1)


def pinna(s, t, front, rgb):
    # The curled green upper rim casts a pointed shadow into the cool white fur.
    # A scalloped lower layer turns through silver, pale blue and lavender.
    v = .5 + .5*s
    top = .71 - .63*t + .065*np.sin(t*6)
    white = step(.025, -.01, top + .046*np.cos(t*25+1) + .022*np.sin(t*53) - v)
    lit = (.52 + .41*t + .13*front - .5*v*v + .14*np.sin(12*t-14*v))
    fur = mix(np.array([133,146,180]), np.array([249,252,255]), np.clip(lit+.17, 0, 1))
    fur += 11*np.sin(71*(t-.6*v) + 1.6*np.cos(5*v))[..., None] * v[..., None]
    fur = mix(fur, np.array([100,122,157]), step(.86, .998, v)*.43)
    fur = mix(fur, np.array([245,250,255]), .27*step(.22,.75,t))
    return mix(rgb, fur, white)


def paint(name, number, s, t, front):
    """Tapered streaks, warm planes, sky bounce and broken specular accents."""
    _, rim, ink = PALETTES[name]
    phase = (number*2.39996) % math.tau
    # Draw long strokes with a small drift relative to the centreline. Let
    # them close up as the section narrows. All variation is deterministic.
    x = s + .074*np.sin(t*5+phase)*(1-s*s) + .07*np.sin(4*t+3*s+phase)
    wave = np.sin(11*x+2.2*t+phase)
    light = (.87 + .116*front + .026*wave + .025*np.sin(18*x+1.6*t+phase)
             + .021*np.cos(8*x-5*t+phase) + .008*np.sin(48*x+phase-2*t))
    rgb = stops(name, t) * light[..., None]
    if name == "pinna":
        return pinna(s, t, front, rgb)
    if name == "sprout":
        rgb = mix(rgb, np.array([245,236,163]), step(.6, .07, abs(x+.3)) * step(.13,.5,t) * .63)
    if name in ("floss", "frill", "ash", "quill"):
        start = {"floss":.554, "frill":.43, "ash":.68, "quill":.54}[name]
        edge = start + .20*(.5-s) + .04*np.sin(10*x+phase) + .04*np.sin(19*x)
        if name in ("floss", "quill"):
            edge = (.492 if name=="floss" else .42)+.15*(.68-s)+.06*np.sin(6*x+t*2)+.016*np.cos(17*x)
        if name == "quill":
            edge = .363 + .093*(.58-s) + .043*np.sin(7*x+t*2)+.016*np.cos(17*x)
        white = step(-.012, .012, t-edge)
        pearl = mix(np.array([122,152,165]), np.array([244,249,255]),
                    np.clip(.62+.52*t-.49*(1-front)+.065*wave+.039*np.sin(23*x),0,1))
        if name not in ("floss","quill"):
            pearl[..., 0] += 4
        rgb = mix(rgb, pearl, white*(.59 if name=="ash" else .79 if name=="frill" else .95))
    if name in ("cheek","temple","sap","crown"):
        # Confine the broken ring of light to the upper planes of the crown.
        spec = {"crown":.38, "laurel":.285, "sap":.326, "cheek":.232, "temple":.256}[name]
        y = t-spec + .060*s*s
        tooth = .024*np.sin(18*x+phase) + .013*np.sin(26*x+1.5) + .008*np.sin(59*x+phase)
        fleck = step(.050, .039, abs(y+.75*tooth)+.011*np.sin(21*x))
        glow = (.21*np.exp(-78*y*y) + .61*fleck) * step(.06,.68,front)
        rgb = mix(rgb, np.array([254,232,154]), glow*(.33 if name in ('crown','laurel') else .81))
    # A broad band on the rim, then very fine and irregular split brush tips.
    flank = -.42 if name in ("cheek","temple","sprout","leaf","bib") else .28
    distance = abs(x - flank - .21*np.sin(3*t+phase))
    span = (.30+.07*np.cos(22*x-4*t+phase)) * step(.26, .85, t)
    stripe = step(span+.026, span-.018, distance)
    shine = (.14*np.exp(-6*distance**2) + .27*stripe)*step(.15,.83,front)
    if name == "cheek":
        shine += .27*stripe*step(.55,.88,t)
    if name in ("floss","ash","frill","quill"):
        shine *= step(.95,.60,t)
    rgb = mix(rgb, np.array([236,247,255] if name in ("floss","quill") else [253,242,172]), shine*rim)
    for i, u in enumerate((-.84,-.63,-.23,.12,.43,.70,.87)):
        line = x-u-.07*np.sin(phase+2*i+6*t)
        fade = np.maximum(0, np.cos(4.5*t+phase+i*1.8))**2
        stroke = step(.043, .010, abs(line)) * fade
        c = [254,242,180] if i in (0,3,5) else [18,62,47]
        rgb = mix(rgb, np.array(c), (.20 if i%2 else .16)*stroke*ink)
    # Dark, inked turn where each broad plane rolls into the next one.
    edge = (1-step(.04,.39,front))*.37 + (1-step(.02,.13,front))*.41
    return mix(rgb, np.array([15,55,42]), ink*edge)


def filaments(kind, rgb, t, angle):
    """Accent strokes are authored in the moving lock frame, like the broad paint."""
    s = np.sin(angle)
    facing = step(-.18, .66, np.cos(angle))

    def stroke(points, color, alpha, softness=.012):
        nonlocal rgb
        knots,u,width = np.transpose(points)
        center = np.interp(t,knots,u)
        w = np.interp(t,knots,width)
        amount = step(w+softness, w-softness, abs(s-center))
        fade = step(0, .016, w)
        rgb = mix(rgb,np.array(color),amount*fade*facing*alpha)

    if kind == "cheek":
        stroke([(.17,.61,0),(.36,.77,.033),(.55,.65,.197),(.65,.62,.22),
                (.80,.48,.28),(.91,.34,.19),(1,.31,0)], [208,220,147], .77,.04)
        stroke([(.32,.65,0),(.51,.52,.009),(.75,.23,.018),(.92,.10,.009),
                (.97,.13,0)], [251,247,181], .65)
        stroke([(.19,-.24,0),(.47,-.31,.015),(.64,-.51,.024),(.83,-.57,.013),
                (.96,-.44,0)], [17,70,42], .45)
        stroke([(.39,-.30,0),(.56,-.39,.012),(.69,-.47,.017),(.83,-.50,0)],
               [245,241,169], .78)
    if kind == "temple":
        stroke([(.19,.62,0),(.40,.63,.03),(.55,.68,.054),(.69,.55,.079),
                (.80,.32,.11),(.92,.10,.043),(.987,-.22,0)], [176,198,97],.64)
        stroke([(.39,.42,0),(.52,.39,.012),(.62,.54,.022),(.78,.28,.036),
                (.87,.04,.019),(.93,-.33,0)], [250,239,155],.87)
    if kind in ("temple","edge","wing"):
        stroke([(.095,.12,0),(.25,.06,.021),(.45,.16,.017),(.76,.38,0)],
               [239,229,151], .62)
        stroke([(.13,-.39,0),(.30,-.31,.013),(.61,-.45,.021),(.87,-.37,0)],
               [13,60,48], .63)
    if kind in ("sea","jade","inner","sage","wing"):
        stroke([(.17,.14,0),(.38,.25,.04),(.58,.42,.09),(.76,.67,.06),
                (.90,.76,0)], [165,195,139], .34, .055)
        stroke([(.14,.02,0),(.29,.11,.015),(.56,.05,.024),(.77,-.06,.009),
                (.89,-.24,0)], [30,82,63], .35)
    if kind in ("floss","quill"):
        # Cool, narrow shadows split the pearl tips, including the returns
        # along each side. The bright centre catches the lighter collar.
        ice = abs(np.cos(angle))
        blue = step(.38,.57,t)*(.18+.58*(1-ice)**1.5)
        rgb = mix(rgb,np.array([139,161,205]),blue)
        stroke([(.37,.76,0),(.56,.64,.06),(.73,.38,.12),(.85,.21,.03),
                (.92,-.10,0)], [116,143,177],.67)
        stroke([(.36,.42,0),(.48,.37,.09),(.70,.10,.27),(.86,-.18,.08),
                (.97,-.21,0)], [238,244,251],.79,.019)
        stroke([(.32,.68,0),(.44,.55,.013),(.73,.15,.028),(.84,.08,0)],
               [253,250,238],.82)
        stroke([(.43,-.43,0),(.61,-.58,.08),(.81,-.77,0)], [159,181,212],.62)
    if kind in ("leaf","bib"):
        stroke([(.10,-.44,0),(.23,-.33,.010),(.72,-.47,.05),(.95,-.66,0)],
               [29,68,34],.68)
        stroke([(.17,.61,0),(.35,.52,.09),(.55,.41,.13),(.65,.22,.043),
                (.76,.11,0)], [158,183,94],.57,.026)
        stroke([(.26,.26,0),(.53,.29,.020),(.70,.20,.009),(.85,-.03,0)],
               [237,240,169],.49)
    if kind == "earlet":
        rgb = mix(rgb,np.array([52,94,69]), .78*step(.51,.21,t))
        stroke([(.21,.56,0),(.40,.35,.078),(.74,-.03,.22),(.97,-.38,0)],
               [209,220,150],.77,.14)
        stroke([(.30,.57,0),(.61,.32,.044),(.82,.11,.015),(.93,-.03,0)],
               [248,240,172],.65)
    if kind == "inner":
        stroke([(.28,.136,0),(.42,.224,.022),(.55,.236,.065),(.83,.184,0)],
               [30,75,77],.67,.02)
        stroke([(.29,-.18,0),(.45,-.22,.044),(.62,-.13,.061),(.76,-.07,0)],
               [27,75,66],.71,.045)
    if kind == "sprout":
        stroke([(.08,-.05,0),(.37,.16,.20),(.56,.12,.17),(.80,.21,.08),(.98,.35,0)],
               [241,241,185], .73,.045)
    if kind in ("sea","moss","sage","ash","honey","under","frill"):
        stroke([(.19,.62,0),(.51,.48,.013),(.72,.19,.021),(.91,-.21,.015),
                (1,-.51,0)], [226,220,158], .49)
        stroke([(.42,.85,0),(.62,.67,.023),(.83,.27,.035),(.93,-.04,0)],
               [242,240,180], .34)
    if kind in ("sea","moss","honey","under","jade"):
        # The back hair in r21 catches the light on the outside of each fan,
        # leaving a jade-green core. Follow the curl around the shoulder rather
        # than continuing the highlight across the shadow of the front locks.
        strength = {"sea": .98, "moss": .86, "honey": .72, "under": .26, "jade": .70}[kind]
        stroke([(.03,.61,0),(.20,.49,.21),(.39,.28,.37),(.53,.19,.54),
                (.70,.17,.62),(.88,.02,.71),(1,-.04,.8)], [150,178,116], .64*strength,.24)
        stroke([(.21,.56,0),(.34,.52,.06),(.50,.40,.09),(.63,.35,.17),
                (.80,.32,.28),(.93,.18,.38),(1,.10,.41)], [213,220,150],.88*strength,.09)
        stroke([(.29,.50,0),(.44,.34,.018),(.60,.17,.04),
                (.74,.13,.033),(.88,.01,0)], [245,241,185],.86*strength)
        stroke([(.31,-.42,0),(.48,-.31,.10),(.63,-.17,.13),
                (.77,-.27,.064),(.89,-.53,0)], [164,188,128],.47*strength,.065)
        stroke([(.24,-.56,0),(.44,-.64,.017),(.62,-.52,.025),
                (.75,-.53,.014),(.92,-.40,0)], [22,70,53], .82*strength)
        stroke([(.33,-.77,0),(.47,-.79,.019),(.67,-.66,.018),
                (.75,-.53,0)], [159,191,137], .80*strength)
        stroke([(.36,.72,0),(.49,.68,.038),(.57,.48,.010),
                (.81,.57,0)], [49,101,70], .69*strength)
        stroke([(.39,.83,0),(.61,.71,.041),(.77,.53,.069),(.91,.42,0)],
                [248,241,182],.7*strength,.04)
        stroke([(.58,-.34,0),(.66,-.19,.024),(.82,-.33,0)],
                [202,210,152],.78*strength)
    if kind in ("ash","frill"):
        stroke([(.28,.61,0),(.53,.48,.079),(.72,.23,.12),(.81,.02,.034),
               (.94,-.13,0)], [239,242,219],.8,.047)
        stroke([(.43,-.27,0),(.61,-.22,.025),(.72,-.03,.15),(.93,-.03,.25),(1,.1,.3)],
               [245,250,247], .9,.08)
        stroke([(.51,-.08,0),(.68,-.20,.033),(.83,-.53,.019),(.92,-.75,0)],
               [104,147,127],.53)
    if kind in ("temple","cheek"):
        stroke([(.40,.86,0),(.54,.89,.015),(.71,.84,.032),(.87,.64,.028),
                (.97,.43,0)], [246,237,157],.99,.012)
        stroke([(.29,-.90,0),(.48,-.91,.013),(.80,-.91,.023),
                (.88,-.85,.024),(.98,-.53,0)], [240,243,154],.72,.007)
    if kind == "wing":
        # Cool reflections on the folded plane above the ear. They narrow
        # and fork towards the white rim, as in the paired profile study.
        stroke([(.17,-.62,0),(.38,-.58,.14),(.59,-.41,.18),
                (.72,-.22,.19),(.95,-.10,0)], [105,147,111], .53,.09)
        stroke([(.28,-.48,0),(.51,-.39,.015),(.66,-.24,.035),
                (.85,-.20,0)], [190,201,133], .63)
        stroke([(.33,.56,0),(.61,.46,.028),(.77,.37,.046),
                (.95,.28,0)], [30,76,62], .54)
        stroke([(.65,-.13,0),(.74,.03,.044),(.86,.21,.057),(.98,.30,0)],
               [120,165,128],.7,.037)
        stroke([(.63,.39,0),(.83,.45,.04),(.95,.60,0)],[173,196,155],.52)
    # Short blades of reflected light on top of the long washes. The
    # shoulder-facing surfaces pick up pearl rather than overhead gold.
    if kind == "cheek":
        stroke([(.19,-.115,0),(.27,-.23,.12),(.39,-.31,.11),
                (.54,-.48,.052),(.66,-.52,0)], [22,68,46],.51,.07)
        stroke([(.25,-.27,0),(.39,-.39,.026),(.53,-.51,.031),
                (.62,-.51,.048),(.74,-.49,.018),(.83,-.4,0)], [250,247,189],.95,.009)
        stroke([(.20,.39,0),(.31,.28,.033),(.37,.33,.06),
                (.43,.47,.02),(.51,.60,0)], [178,196,105],.69,.035)
        stroke([(.28,.50,0),(.41,.44,.02),(.50,.45,.057),
                (.54,.41,.019),(.56,.36,0)], [242,235,150],.63)
        stroke([(.324,.87,0),(.505,.85,.017),(.67,.75,.040),
                (.75,.69,.072),(.83,.57,.11),(.942,.40,0)], [200,220,140],.78,.036)
        stroke([(.34,.83,0),(.50,.82,.016),(.67,.70,.022),
                (.73,.60,.015),(.81,.55,0)], [252,245,181],.83)
        stroke([(.697,.66,0),(.731,.57,.034),(.795,.422,.073),
                (.814,.35,.064),(.89,.185,0)], [197,216,140],.91)
        stroke([(.58,.334,0),(.67,.269,.047),(.77,.316,.015),
                (.81,.33,0)], [135,166,81],.88)
        stroke([(.681,-.419,0),(.771,-.594,.026),(.871,-.50,.073),
                (.92,-.34,.039),(.978,-.1,0)], [40,89,51],.83)
    if kind == "temple":
        stroke([(.18,.09,0),(.285,.23,.074),(.48,.16,.12),
                (.60,.29,.092),(.83,.24,0)], [44,99,66],.48,.055)
        stroke([(.31,.112,0),(.4,.13,.023),(.59,.234,.019),
                (.74,.256,0)], [16,54,38],.82)
        stroke([(.43,.328,0),(.58,.428,.035),(.712,.463,.027),
                (.89,.148,0)], [248,241,160],.86)
        stroke([(.53,.71,0),(.62,.69,.066),(.73,.59,.049),
                (.826,.42,0)], [94,133,66],.80)
    if kind == "inner":
        stroke([(.21,.17,0),(.342,.29,.074),(.43,.37,.036),
                (.54,.32,0)], [89,137,106],.41,.016)
        stroke([(.30,.39,0),(.40,.346,.015),(.56,.37,.043),
                (.67,.48,0)], [13,71,65],.5)
        stroke([(.25,.57,0),(.46,.48,.054),(.62,.45,0)], [68,125,101],.68,.04)
    if kind in ("sea","moss","sage","ash","honey"):
        stroke([(.195,-.57,0),(.32,-.54,.063),(.53,-.55,.09),
                (.61,-.48,.03),(.79,-.56,0)], [77,136,104],.51,.053)
        stroke([(.32,-.47,0),(.497,-.56,.016),(.67,-.38,.025),
                (.76,-.37,0)], [238,240,172],.67)
        stroke([(.605,.026,0),(.69,-.02,.051),(.735,-.16,.037),
                (.772,-.29,0)], [230,235,188],.63)
    if kind == "sprout":
        stroke([(.18,.32,0),(.46,.436,.075),(.69,.326,.137),
                (.77,.11,.08),(.81,.074,0)], [245,241,174],.89,.025)
        stroke([(.34,.68,0),(.61,.461,.031),(.79,.231,.05),
                (.94,.182,0)], [255,250,204],.85)
    if isinstance(kind,tuple):
        # Split the broad painted planes with swept, tapering brush strokes.
        # Their stems stay deliberately irregular, as on the drawing.
        piece = kind[1]
        if piece == "arch":
            stroke([(.23,-.33,0),(.31,-.34,.14),(.49,-.41,.49),(.61,-.32,.40),
                    (.70,-.26,.27),(.84,-.19,0)], [134,164,82], .74,.15)
            stroke([(.22,.62,0),(.35,.47,.03),(.50,.07,.092),(.63,-.27,.05),
                    (.78,-.60,0)], [58,115,78], .67,.04)
            stroke([(.29,-.32,0),(.47,-.39,.023),(.59,-.53,.036),(.73,-.60,0)],
                    [184,196,102],.52)
            stroke([(.18,.67,0),(.31,.60,.05),(.5,.46,.12),(.72,.15,.046),
                    (.89,.05,0)], [58,104,75],.61,.12)
        if piece == "part":
            # The central whorl is paler at its flick, with a bright edge
            # that folds back to the middle of the strand.
            stroke([(.12,-.32,0),(.25,-.37,.024),(.46,-.20,.043),(.67,.14,0)],
                   [95,139,70], .62,.017)
            stroke([(.22,.79,0),(.4,.60,.05),(.56,.48,.082),(.79,.07,0)],
                   [84,126,69], .54,.051)
            stroke([(.29,-.42,0),(.44,-.33,.015),(.51,-.30,.025),(.66,-.27,0)],
                   [202,210,111], .52)
            stroke([(.35,.35,0),(.5,.26,.04),(.68,.13,.09),(.83,.01,.16),
                    (.94,-.21,.2),(1,-.28,0)], [199,209,127],.60,.14)
            stroke([(.47,.02,0),(.65,-.04,.013),(.81,-.19,.02),(.9,-.35,0)],
                   [249,246,162], .65)
        if piece in ("middle","tail","cloud","upper","lower","overear","arch"):
            stroke([(.08,.30,0),(.32,.23,.09),(.48,.16,.13),(.67,.01,.087),
                    (.91,-.06,0)], [45,97,74],.33,.11)
            stroke([(.29,-.45,0),(.41,-.49,.045),(.57,-.44,.095),
                    (.70,-.34,.064),(.86,-.11,0)], [185,201,120],.43,.06)
            stroke([(.31,-.60,0),(.57,-.62,.022),(.71,-.43,.036),(.86,-.36,0)],
                    [241,233,161], .48)
            stroke([(.11,.35,0),(.34,.27,.016),(.47,.24,.026),(.69,.06,0)],
                    [19,69,55],.45)
            stroke([(.26,.26,0),(.44,.16,.026),(.56,.06,.02),(.7,-.11,0)],
                    [198,213,122],.46)
            stroke([(.49,.04,0),(.59,-.08,.054),(.70,-.26,.03),(.83,-.56,0)],
                    [67,119,76],.41,.03)
        if piece == "deep":
            # The half-lit green curl below the white one is not another
            # sunlit temple. A broken cool wash returns into the dark nape.
            wash = step(.36,.86,t)*step(1.05,.86,s)*step(-.4,.15,np.cos(angle))
            rgb = mix(rgb,np.array([63,105,73]),.51*wash)
            stroke([(.19,-.59,0),(.38,-.47,.15),(.56,-.44,.37),
                    (.70,-.28,.53),(.83,-.12,.51),(.96,-.24,.43),
                    (1,-.28,.30)],[134,163,104],.70,.22)
            stroke([(.34,-.16,0),(.47,-.15,.036),(.61,-.08,.14),
                    (.69,.07,.224),(.78,.02,.146),(.88,-.14,.045),(.91,-.26,0)],
                   [109,148,104],.67,.04)
            stroke([(.54,-.58,0),(.68,-.41,.044),(.77,-.32,.08),
                    (.863,-.219,.125),(.93,-.21,.026),(.97,-.33,0)],
                   [180,199,136],.81,.061)
            stroke([(.54,-.50,0),(.69,-.27,.011),(.75,-.216,.024),
                    (.82,-.153,.016),(.88,-.11,0)],[214,222,155],.87)
            stroke([(.32,.23,0),(.57,.181,.019),(.71,.254,.051),
                    (.792,.21,.036),(.88,.16,0)],[30,82,59],.72,.025)
            stroke([(.26,.41,0),(.61,.328,.085),(.77,.44,.177),
                    (.88,.55,.10),(.97,.72,0)],[33,78,59],.72,.14)
            stroke([(.39,.49,0),(.63,.368,.019),(.802,.484,.033),
                    (.879,.493,0)],[110,156,118],.74,.026)
            stroke([(.58,.14,0),(.72,.035,.012),(.85,.063,.024),
                    (.95,.051,0)],[171,195,123],.85)
        if piece == "lower":
            # The white underfur catches the same light as the front fans.
            # Reveal it gradually from the body of the lock, not the rim.
            stroke([(.48,-.64,0),(.62,-.51,.072),(.75,-.29,.306),
                    (.83,-.24,.461),(.93,-.33,.463),(1,-.28,.21)],
                   [202,222,167],.78,.11)
            stroke([(.58,-.54,0),(.73,-.35,.122),(.82,-.26,.162),
                    (.91,-.344,.30),(.98,-.25,.33),(1,-.15,.06)],
                   [232,237,222],.97,.047)
            stroke([(.63,-.23,0),(.77,-.054,.083),(.85,-.093,.165),
                    (.933,-.188,.24),(.976,-.23,0)], [245,249,235],.93,.041)
            stroke([(.76,-.22,0),(.85,-.31,.048),(.908,-.30,.083),
                    (.978,-.41,0)], [153,191,164],.71,.045)
            stroke([(.685,-.41,0),(.724,-.28,.021),(.81,-.15,.038),
                    (.901,-.051,0)], [248,253,232],.87)
        # The dark inner border is deliberately interrupted at the root and tip.
        stroke([(.03,.81,0),(.34,.86,.024),(.65,.91,.029),(.83,.97,.018),
                (.97,.86,0)], [13,54,41], .58)
        stroke([(.16,-.70,0),(.38,-.75,.012),(.67,-.71,.023),(.89,-.62,0)],
               [230,228,154], .36)
        stroke([(.55,.43,0),(.72,.25,.016),(.87,-.02,.022),(.95,-.22,0)],
               [248,241,176], .36)
    if kind == "cheek":
        # The front study has a broad return in dark jade and one short,
        # cool crescent breaking across it below the corner of each eye.
        turn = step(.26,.55,t) * step(.45,.87,s) * step(-.65,.20,np.cos(angle))
        rgb = mix(rgb,np.array([35,89,61]),.57*turn)
        stroke([(.19,.62,0),(.39,.66,.073),(.53,.58,.178),(.68,.53,.213),
                (.80,.59,.22),(.919,.698,.25),(.975,.68,.39),(1,.57,.45)],
               [82,131,60],.54,.086)
        stroke([(.34,.38,0),(.49,.24,.051),(.62,.27,.15),(.671,.27,.25),
                (.743,.37,.294),(.843,.47,.319),(.927,.61,.364),
                (.974,.66,.353),(1,.54,.24)],[202,222,167],.94,.014)
        stroke([(.383,.39,0),(.50,.28,.011),(.605,.17,.028),
                (.67,.156,.016),(.71,.22,0)],[244,243,176],.93,.009)
        stroke([(.575,.22,0),(.638,.285,.031),(.70,.298,.103),
                (.802,.409,.14),(.923,.581,.155),(.99,.88,0)],
               [209,223,174],.57,.026)
        # Retain brushwork in the narrow dark half-plane on the return.
        stroke([(.466,.91,0),(.65,.866,.068),(.75,.872,.077),
                (.82,.91,.068),(.95,.86,0)], [34,83,60], .76,.045)
        stroke([(.458,.89,0),(.52,.908,.021),(.633,.93,.018),(.726,.932,0)],
               [216,232,161], .83,.008)
        stroke([(.338,.093,0),(.447,.035,.02),(.525,-.084,.019),(.61,-.125,0)],
               [67,117,43],.78)
        tip = step(.88,.996,t)
        rgb = mix(rgb, np.array([146,178,98]),.78*tip)
    if kind == "temple":
        wash = step(.28,.65,t) * step(-.56,.04,np.cos(angle))
        rgb = mix(rgb,np.array([26,79,63]),.66*wash)
        stroke([(.16,.33,0),(.42,.41,.068),(.63,.39,.135),
                (.758,.37,.225),(.86,.277,.162),(.97,-.03,0)],
               [33,78,59],.7,.04)
        stroke([(.25,.49,0),(.45,.486,.03),(.583,.47,.026),(.692,.41,.031),
                (.746,.363,.04),(.851,.454,.022),(.943,.50,.02),(.976,.36,0)],
               [247,239,183],.97,.009)
        stroke([(.47,.80,0),(.585,.77,.038),(.714,.721,.071),(.793,.651,0)],
               [75,144,105],.71,.034)
        stroke([(.571,-.01,0),(.735,-.045,.04),(.834,.10,.018),
                (.955,.366,0)], [100,148,65],.82)
    if kind == "floss":
        # Cool crescent over the shoulder, green on the inside of the roll.
        stroke([(.235,.39,0),(.399,.29,.135),(.518,.20,.182),(.65,-.04,.04),
                (.70,.03,0)], [136,165,83], .72,.08)
        stroke([(.39,.762,0),(.494,.693,.091),(.543,.43,.20),(.608,.30,.31),
                (.683,.21,.23),(.807,-.21,0)], [213,226,242],.84,.045)
        stroke([(.451,.472,0),(.501,.375,.047),(.546,.38,.085),
                (.664,.36,.176),(.762,.058,.19),(.867,-.053,0)],
               [231,239,250],.70,.022)
        stroke([(.388,.151,0),(.46,.129,.026),(.559,.056,.046),(.60,-.021,0)],
               [187,200,130],.86,.023)
        stroke([(.539,.681,0),(.623,.434,.04),(.678,.217,.078),
                (.763,.16,.031),(.90,-.14,0)], [245,249,255],.87)
    if kind == "bib":
        stroke([(.281,.79,0),(.416,.846,.076),(.55,.704,.149),
                (.606,.716,.21),(.68,.647,.114),(.824,.55,0)],
               [131,163,78],.86,.046)
        stroke([(.436,.54,0),(.514,.603,.075),(.58,.569,.136),
                (.648,.635,.172),(.722,.599,.108),(.854,.42,0)],
               [201,214,220],.87,.041)
        stroke([(.479,.59,0),(.57,.60,.061),(.651,.68,.122),
                (.74,.56,.052),(.837,.46,0)], [235,241,248],.89,.02)
    return rgb


class LockPalette:
    """One material, including the returns. No projected rear view or live shader."""
    def __init__(self, pixels, data):
        self.master = pixels[::-1]
        self.parts = data["parts"]
        self.scale = data["artScale"]
        self.tiles = {}
        self.study = None
        self.atlas = np.ones((ROWS*(H+2*PAD), COLS*(W+2*PAD), 4), dtype=np.float32)
        self.angle = np.linspace(-np.pi, np.pi, W, dtype=np.float32)[None, :]
        self.t = np.linspace(0,1,H,dtype=np.float32)[:,None]

    def from_study(self, element):
        """Keep the original paint of a particular rear lock clear of its neighbours."""
        def wrap(_points):
            def mural(rgb, t, angle):
                if self.study is None:
                    image = bpy.data.images.load(str(Path(__file__).with_name("jade-profil-dos.png")))
                    self.study = pixels(image)
                    bpy.data.images.remove(image)
                guide = np.asarray(STUDIES[element])
                lines = np.array([spline(guide, v) for v in t[:,0]])
                a, b, c, d = (values[:,None] for values in lines.T)
                u = .5 + .5*np.sin(angle)
                x = 740 + .5*(a + (c-a)*u)
                y = 52 + .5*(b + (d-b)*u)
                native = sample(self.study,x,y)
                color = 255*native[...,:3]/np.maximum(.85,native[...,3:4])
                opacity = step(.82,.99,native[...,3]) * step(-3,14,color[...,1]-color[...,2])
                facing = step(-.1,.68,np.cos(angle))
                strength = .88 if element in ("part","arch","overear") else .73
                return mix(rgb, color, strength*opacity*(.20+.80*facing))
            return mural
        return wrap

    def feathers(self, rgb, t, angle):
        # The white plane in the 2D element is partly occluded by a white
        # cheek lock. Trace the uninterrupted arc to its pointed outer end.
        p = self.parts["ear.L"]
        ax,ay,w,h = p["atlas"]
        u = np.array([0,.27,.39,.50,.61,.72,.84,.93,1])
        x = np.interp(t,u,[430,431,433,443,471,514,556,587,606])
        hi = np.interp(t,u,[516,515,519,523,548,577,598,606,610])
        lo = np.interp(t,u,[714,719,722,736,726,699,669,644,618])
        v = .5+.5*np.sin(angle)
        y = hi+(lo-hi)*v
        x0,y0 = p["crop"][:2]
        native = sample(self.master[ay:ay+h,ax:ax+w],(1920+x-x0)*self.scale-.5,(y-y0)*self.scale-.5)
        use = step(.58,.98,native[...,3])*step(.22,.44,t)*.91
        color = native[...,:3]/np.maximum(.85,native[...,3:4])*255
        # On the fur, keep the value from the registered drawing and lay
        # the tufts across it. Following t alone would send them *up* the ear.
        pale = step(.36,.78,v) * step(.22,.40,t)
        rgb = mix(rgb, color, use*(1-.64*pale))
        # The fur fans out from under the green rim. Place its values and
        # tapered strokes in drawing units, bending them into the bowl on
        # both sides. A lower tuft has its own shadow, not a single band
        # turning up and down along the outline of the entire ear.
        x, y, _, _ = pinna_section(t, v)
        vline = np.interp(x, [330,373,403,442,470,510,559,586,630],
                         [481,534,584,611,621,624,614,611,600])
        field = y-vline

        def stroke(knots, tone, strength, feather=1.6):
            nonlocal rgb
            xs, ys, rs = np.transpose(knots)
            arc = np.interp(x,xs,ys)
            width = np.interp(x,xs,rs)
            flow = step(width+feather,width-feather,abs(y-arc))*step(0,2,width)
            rgb = mix(rgb,np.array(tone),strength*flow)

        base = mix(np.array([222.,235.,242.]),np.array([142.,151.,184.]),
                   step(625,759,y+16*step(468,380,x)))
        base = mix(base,np.array([249.,250.,252.]), .8*step(405,602,x))
        shade = 1.0-step(.30,.60,v)
        base -= 9*shade[...,None]
        rgb = mix(rgb,base,step(-6,4,field)*step(304,376,x)*.96)
        # Forest, pearl and blue-grey at the break between hair and fur.
        stroke([(352,480,0),(392,554,21),(418,578,20),(455,601,15),
                (494,620,6),(510,627,0)], [59,111,85],.89)
        stroke([(384,517,0),(410,551,7),(439,566,7),(475,581,0)], [91,145,111],.69)
        stroke([(399,536,0),(432,576,16),(474,594,15),(512,608,8),
                (550,623,0)], [94,143,112],.76)
        stroke([(425,548,0),(464,581,9),(514,597,13),(560,605,8),
                (602,606,0)], [69,123,97],.82)
        stroke([(438,571,0),(476,586,3),(517,594,4),(558,606,0)], [144,177,142],.66)
        stroke([(355,507,0),(383,562,5),(414,592,7),(449,611,4),
                (473,617,0)], [33,86,79],.78)
        stroke([(418,595,0),(452,610,4),(473,614,3),(496,617,0)], [152,183,143],.80)
        stroke([(369,554,0),(405,598,5),(435,620,11),(468,630,0)], [146,170,194],.93)
        stroke([(369,554,0),(405,607,7),(424,620,5),(450,645,0)], [245,251,253],.97)
        stroke([(414,602,0),(442,618,5),(457,621,4),(469,620,0)], [243,252,251],.92)

        # The first long lock turns up towards the outer point.
        stroke([(406,607,0),(447,638,15),(485,652,22),(527,659,23),
                (564,650,15),(601,628,9),(629,602,0)], [236,244,249],.96)
        stroke([(429,605,0),(451,628,4),(469,642,6),(495,650,0)], [138,165,184],.92)
        stroke([(439,614,0),(460,628,5),(483,634,4),(501,635,0)], [182,202,220],.96)
        stroke([(482,622,0),(498,628,4),(518,630,5),(541,628,0)], [160,186,202],.79)
        stroke([(454,644,0),(491,655,9),(528,659,9),(556,651,6),
                (583,639,0)], [251,252,254],.87)
        stroke([(548,655,0),(577,649,4),(596,640,6),(620,616,0)],
               [89,140,159],.72)
        stroke([(566,652,0),(586,644,2),(601,634,3),(613,619,0)],
               [42,91,117],.85)
        stroke([(523,661,0),(555,652,6),(599,627,6),(625,607,0)],
               [248,253,254],.93)
        stroke([(561,614,0),(594,612,3),(622,606,0)], [255,254,249],.95)

        # A second, shorter curl overlaps the violet lower layer.
        stroke([(385,585,0),(409,641,11),(441,673,19),(475,689,13),
                (510,696,8),(541,696,0)], [141,158,188],.93)
        stroke([(386,586,0),(416,631,7),(442,651,11),(463,662,0)], [157,183,205],.87)
        stroke([(398,595,0),(420,633,7),(451,662,9),(491,684,3),
                (510,688,0)], [233,242,250],.98)
        stroke([(432,642,0),(467,661,11),(507,673,13),(540,673,10),
                (576,663,0)], [223,235,244],.98)
        stroke([(456,662,0),(494,674,6),(530,677,6),(566,666,0)], [247,249,250],.88)
        stroke([(471,679,0),(495,688,4),(519,690,5),(545,697,0)], [107,120,164],.62)
        stroke([(505,690,0),(519,692,2),(530,693,4),(542,699,0)], [95,81,125],.55)
        stroke([(445,667,0),(476,687,3),(510,699,4),(538,700,0)], [204,223,237],.93)
        stroke([(410,666,0),(446,697,10),(477,706,11),(517,708,0)], [216,227,240],.93)
        stroke([(437,684,0),(461,706,4),(493,713,0)], [238,244,250],.90)
        stroke([(405,675,0),(442,718,10),(476,731,0)], [154,173,201],.90)
        stroke([(413,696,0),(434,721,5),(456,732,0)], [214,222,238],.93)
        stroke([(415,711,0),(435,737,3),(451,742,0)], [133,129,169],.90)
        stroke([(392,589,0),(415,637,5),(431,670,3),(448,687,0)],
               [253,252,254],.87)
        stroke([(453,686,0),(481,692,4),(503,696,2),(531,703,0)],
               [230,235,245],.90)
        stroke([(412,680,0),(427,705,3),(445,719,4),(458,724,0)],
               [242,244,249],.83)
        stroke([(446,712,0),(452,720,3),(467,727,0)], [103,119,164],.79)
        stroke([(510,689,0),(539,683,3),(575,663,3),(596,648,0)],
               [197,216,232],.83)
        stroke([(557,666,0),(583,651,4),(592,644,0)], [254,255,255],.87)
        stroke([(463,631,0),(487,634,2),(496,632,0)], [249,253,254],.95)
        rgb = mix(rgb,np.array([121,144,177]),.37*step(.97,1,v)*step(.97,.82,t))
        return rgb

    def drawing(self, part, influence=.9):
        """Only borrow from the actual frontal element, never across adjacent hair layers."""
        p = self.parts[part]
        x0,y0 = p["crop"][:2]
        ax,ay,w,h = p["atlas"]

        def place(points):
            rings = np.concatenate((points, points[:,:1]),axis=1)
            source = self.master[ay:ay+h, ax:ax+w]
            def mural(rgb, t, angle):
                xyz = sample(rings,(angle+np.pi)/(2*np.pi)*(rings.shape[1]-1),t*(len(rings)-1))
                x = (1920+xyz[...,0]-x0)*self.scale-.5
                y = (xyz[...,1]-y0)*self.scale-.5
                native = sample(source,x,y)
                solid = step(.58,.98,native[...,3])
                # Fade out across missing paint on the cropped borders.
                # This also removes the tiny square of the under-lock that
                # otherwise interrupts the pale arc on the temple.
                for dy, dx in ((0,3),(0,-3),(3,0),(-3,0)):
                    solid = np.minimum(solid, step(.18,.93,sample(source,x+dx,y+dy)[...,3]))
                front = step(.14, .72, np.cos(angle))
                inside = (x>0)&(x<w-1)&(y>0)&(y<h-1)
                color = 255*native[...,:3]/np.maximum(.85,native[...,3:4])
                blend = solid * front * inside * influence
                if part == "fringe":
                    blend *= step(.97,.82,t)
                if part.startswith("hair."):
                    blend *= step(.11,.35,t) * (.8 + .2*step(.74,.50,t))
                return mix(rgb, color, blend)
            return mural
        return place

    def swatch(self, kind, mural=None):
        if kind in self.tiles:
            return self.tiles[kind]
        i = len(self.tiles)
        if i >= ROWS*COLS:
            raise ValueError("Too many painted islands")
        x, y = (i%COLS)*(W+2*PAD), (i//COLS)*(H+2*PAD)
        name = kind[0] if isinstance(kind, tuple) else kind
        angle = self.angle
        if isinstance(kind,tuple) and kind[1] in TURNS:
            # Follow the outward plane as a lock curls back. This only rolls
            # the paint around its own UV cylinder. It doesn't twist the
            # section or change the trajectory and contact of the lock.
            stations = TURNS[kind[1]]
            turn = np.interp(self.t,np.linspace(0,1,len(stations)),stations)
            angle = angle - np.radians(turn)
        rgb = paint(name, list(PALETTES).index(name),
                    np.sin(angle), self.t, np.abs(np.cos(angle)))
        if mural is not None:
            rgb = mural(rgb, self.t, angle)
        rgb = filaments(kind, rgb, self.t, angle)
        self.atlas[y:y+H+2*PAD,x:x+W+2*PAD,:3] = np.pad(
            np.clip(rgb/255,0,1), ((PAD,PAD),(PAD,PAD),(0,0)), mode="edge"
        )
        def uv(u, v):
            return ((x+PAD+.5+u*(W-1))/self.atlas.shape[1], 1-(y+PAD+.5+v*(H-1))/self.atlas.shape[0])
        self.tiles[kind] = uv
        return uv

    def assign(self, mat):
        h,w = self.atlas.shape[:2]
        image = bpy.data.images.new("Jade | traits de chevelure", w, h, alpha=False)
        image.pixels.foreach_set(np.ascontiguousarray(self.atlas[::-1]).ravel())
        image.file_format = "PNG"
        image.pack()
        next(n for n in mat.node_tree.nodes if n.type=="TEX_IMAGE").image = image
