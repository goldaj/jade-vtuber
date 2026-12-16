// Assemble the actual salon renders. No temporal interpolation, camera
// correction or retiming. Run after the souffle and souffle-anime suites.
"use strict";
const assert = require("node:assert/strict");
const { execFileSync } = require("node:child_process");
const fs = require("node:fs");
const path = require("node:path");

const [before, after, beforeMotion, afterMotion, output] = process.argv.slice(2);
if (!output) throw new Error("Usage: node revue-souffle-ar.cjs AVANT APRES ANIM_AVANT ANIM_APRES SORTIE");
const manifest = dir => JSON.parse(fs.readFileSync(path.join(dir, "captures.json"), "utf8"));
const [oldViews, newViews, oldFilm, newFilm] = [before, after, beforeMotion, afterMotion].map(manifest);
for (const [a, b] of [[oldViews, newViews], [oldFilm, newFilm]]) {
  for (const key of ["cameras", "chromium", "framing", "defaultClip", "width", "height"]) {
    assert.deepEqual(a[key], b[key], "Mismatched " + key);
  }
  assert.deepEqual([a.width, a.height, a.defaultClip], [480, 640, "Idle"]);
}
for (const [views, film] of [[oldViews, oldFilm], [newViews, newFilm]]) {
  assert.equal(views.glbSha256, film.glbSha256);
  assert.equal(views.rendererSha256, film.rendererSha256);
}
assert.equal(newFilm.cameras.length, 246);
newFilm.cameras.forEach((v, i) => assert.equal(v.timeMs, 40 * i));

fs.mkdirSync(output, {recursive: true});
const font = process.env.JADE_QA_FONT || (process.platform === "win32"
  ? "C:/Windows/Fonts/segoeuib.ttf" : "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf");
fs.accessSync(font);
const type = "drawtext=fontfile='" + font.replaceAll("\\", "/").replace(":", "\\:") + "'";
function label(input, next, text, tag, fresh) {
  const paper = fresh ? "0x194f3e" : "0xf9f7f2";
  const ink = fresh ? "0xfffdf5" : "0x384b43";
  return "[" + input + ":v]format=rgb24,pad=480:696:0:56:" + paper +
    "," + type + ":text='" + text + "':x=19:y=(56-text_h)/2:fontsize=23:fontcolor=" + ink +
    "," + type + ":text='" + tag + "':x=w-text_w-19:y=(56-text_h)/2:fontsize=18:fontcolor=" + ink +
    "[" + next + "]";
}
const run = args => execFileSync(process.env.FFMPEG || "ffmpeg", [
  "-hide_banner", "-loglevel", "error", "-y", ...args,
], {stdio: "inherit", windowsHide: true});
const proof = suffix => path.join(output, "souffle" + suffix);
const stills = [
  [beforeMotion, afterMotion, "souffle-000", "Trois quarts"],
  [before, after, "buste90-2250", "Profil"],
  [before, after, "taille-2250", "Dos et taille"],
];
const inputs = [], filters = [];
for (const row of [0, 1]) {
  for (const [column, pair] of stills.entries()) {
    const index = row * 3 + column;
    inputs.push("-i", path.join(pair[row], pair[2] + ".png"));
    filters.push(label(index, "s" + index, row ? "Après" : "Avant", pair[3], row));
  }
}
filters.push("[s0][s1][s2][s3][s4][s5]xstack=inputs=6:" +
  "layout=0_0|488_0|976_0|0_704|488_704|976_704:fill=0xffffff[board]");
run([...inputs, "-filter_complex", filters.join(";"), "-map", "[board]", "-frames:v", "1",
  "-q:v", "2", "-pix_fmt", "yuvj444p", proof("-angles.jpg")]);

const film = [beforeMotion, afterMotion].flatMap(dir =>
  ["-framerate", "25", "-i", path.join(dir, "souffle-%03d.png")]);
const panels = [
  label(0, "a", "Avant", "Jade 3D", false),
  label(1, "b", "Après", "Respiration sur place", true),
  "[a][b]xstack=inputs=2:layout=0_0|488_0:fill=0xffffff,split=2[mobile][web]",
];
run([...film, "-filter_complex", panels.join(";"),
  "-map", "[mobile]", "-c:v", "libx264", "-threads", "3", "-crf", "15",
  "-pix_fmt", "yuv420p", "-movflags", "+faststart", proof(".mp4"),
  "-map", "[web]", "-c:v", "libwebp_anim", "-quality", "86", "-loop", "0", proof(".webp")]);
