// Assemble only real screenshots. Keep the 2D references at their native
// aspect ratio. Avoid optical flow, frame reuse and speed changes in movies.
"use strict";
const assert = require("node:assert/strict");
const path = require("node:path");
const fs = require("node:fs");
const { execFileSync } = require("node:child_process");

const [source, output] = process.argv.slice(2);
if (!output) throw new Error("Usage: node revue-art-ar.cjs CAPTURES SORTIE");
const image = (folder, name) => path.join(source, folder, name + ".png");
const proof = name => path.join(output, name);
const reference = name => path.resolve(__dirname, "../../reports", name + ".png");
const sample = folder => JSON.parse(fs.readFileSync(path.join(source, folder, "captures.json"), "utf8"));
const current = sample("apres-art");
const baseline = sample("avant-art");
const verified = new Map();
for (const suffix of ["art", "tour", "silhouette", "parole", "atelier", "dessins", "jeu", "details", "mobile"]) {
  const view = sample("apres-" + suffix);
  const size = ["atelier","dessins"].includes(suffix) ? [1440,1920] : suffix === "mobile" ? [432,960] : [720,960];
  assert.deepEqual([view.width,view.height], size);
  for (const key of ["glbSha256", "rendererSha256", "chromium", "angle", "defaultClip", "defaultTimeMs"]) {
    assert.equal(view[key], current[key], suffix + " / " + key);
  }
  if (["tour", "silhouette", "parole"].includes(suffix)) {
    assert.equal(view.cameras.length, 360);
    view.cameras.forEach((v, i) => {
      assert.equal(v.timeMs, 1000*i/30);
      if (suffix !== "parole") assert.ok(Math.abs(v.yaw - i) < 1e-8);
    });
  }
  if (suffix === "art" || suffix === "tour") {
    const old = sample("avant-" + suffix);
    for (const key of ["glbSha256", "rendererSha256"]) assert.equal(old[key], baseline[key]);
    for (const key of ["chromium","angle","cameras","framing","width","height","defaultClip","defaultTimeMs"]) {
      assert.deepEqual(old[key], view[key], suffix + " / " + key);
    }
  }
  for (const pose of view.cameras) fs.accessSync(image("apres-" + suffix, pose.name));
  verified.set(suffix, view.cameras);
}
assert.deepEqual(verified.get("atelier"),current.cameras);
assert.deepEqual([current.defaultClip, current.defaultTimeMs], ["Idle",0]);

fs.mkdirSync(output, {recursive:true});
const font = process.env.JADE_QA_FONT || (process.platform === "win32" ?
  "C:/Windows/Fonts/segoeuib.ttf" : "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf");
fs.accessSync(font);
const type = "drawtext=fontfile='" + font.replaceAll("\\","/").replace(":", "\\:") + "'";
const run = args => execFileSync(process.env.FFMPEG || "ffmpeg", [
  "-hide_banner", "-loglevel", "error", "-y", "-filter_complex_threads", "3", ...args,
], {stdio:"inherit", windowsHide:true});
function legend(i, desc, w, h, bar, name) {
  const [, text, tag, role = "current", crop] = desc;
  const paper = {reference:"0xefe9dc", old:"0x4c5c58", current:"0x174d3d"}[role];
  const ink = role === "reference" ? "0x26473a" : "0xfffdf5";
  const pad = Math.round(bar*.32);
  const caption = (label,x,size) => "," + type + ":text='" + label + "':x=" + x +
    ":y=(" + bar + "-text_h)/2:fontsize=" + Math.round(bar*size) + ":fontcolor=" + ink;
  const filters = ["format=rgb24", crop, "scale=" + w + ":-2:flags=lanczos", "setsar=1",
    "crop=" + w + ":" + h + ":0:0", "pad=" + w + ":" + (h+bar) + ":0:" + bar + ":" + paper];
  return "[" + i + ":v]" + filters.filter(Boolean).join(",") + caption(text,pad,.415) +
    caption(tag,"w-text_w-" + pad,.326) + "[" + name + "]";
}
function board(filename, columns, w, h, items) {
  const bar = 2*Math.round(Math.max(34,Math.min(w*.104,66))/2);
  assert.equal(items.length%columns,0);
  const filters = items.map((v,i)=>legend(i,v,w,h,bar,"p"+i));
  const xy = items.map((_,i)=>((w+6)*(i%columns))+"_"+((h+bar+6)*Math.floor(i/columns)));
  filters.push(items.map((_,i)=>"[p"+i+"]").join("") + "xstack=inputs=" + items.length +
    ":layout=" + xy.join("|") + ":fill=0xfaf8f3[sheet]");
  const format = filename.endsWith(".jpg") ? ["-q:v","2","-pix_fmt","yuvj444p"] : [];
  run([...items.flatMap(([file])=>["-i",file]), "-filter_complex",filters.join(";"), "-map","[sheet]",
    "-frames:v","1", ...format, proof(filename)]);
}

const still = name => image("apres-atelier",name);
const drawing = reference("Jade_portrait_frontal_mobile_develop_990dfbe");
const drawing3q = reference("Jade_cible_dessinee_trois_quarts_depuis_develop");
board("jade-portrait.png", 2, 840, 890, [
  [drawing, "Jade en 2D", "Portrait de référence", "reference"],
  [still("portrait0"), "Jade en 3D", "De face"],
]);
board("jade-trois-quarts.jpg", 2, 612, 816, [
  [drawing3q, "Dessin", "Pose de parole", "reference", "crop=768:1024:0:0"],
  [image("apres-dessins","left"), "Modèle 3D", "Parole"],
  [drawing3q, "Dessin", "Sourire", "reference", "crop=768:1024:768:0"],
  [image("apres-dessins","right"), "Modèle 3D", "Sourire"],
]);
const angles = [["portrait0","De face"],["portrait40","Trois-quarts"],["portrait90","Profil"],
                ["portrait180","De dos"]];
board("jade-avant-apres.jpg", 4, 466, 512, ["avant-art","apres-art"].flatMap((f,i) =>
  angles.map(([view,name])=>[image(f,view), i ? "Après" : "Avant", name, i ? "current" : "old"])));
board("jade-en-pied.jpg", 4, 456, 908, [
  ["pied0","De face"],["pied35","Trois-quarts"],["pied90","Profil"],["pied180","De dos"],
].map(([view,name])=>[still(view),"Jade",name,"current","crop=960:1920:240:0"]));
board("jade-angles.jpg", 3, 464, 586, [
  ["haut0","Depuis le haut","0°"],["haut-40","Depuis le haut","−40°"],["haut135","Depuis le haut","135°"],
  ["bas0","Depuis le bas","0°"],["bas40","Depuis le bas","40°"],["bas180","Depuis le bas","180°"],
].map(([view,name,tag])=>[still(view),name,tag]));
board("jade-expressions.jpg", 4, 415, 358, [
  ["Neutral_A-0","Repos"],["Playful_A-0","Clin d’œil"],["Excited_A-30","Joie"],["Surprised_A-0","Surprise"],
  ["Serious_A-0","Sérieux"],["Angry_A-0","Colère"],["Sad_A--30","Tristesse"],["Tender_A-0","Tendresse"],
].map(([view,name])=>[image("apres-jeu",view),name,"","current","crop=512:444:104:130"]));
board("jade-details.jpg", 3, 432, 496, [
  ["manche-L-55","Dessin de manche"],["main-40","Doigts"],["main-140","Pli du poignet"],
  ["taille-40","Plis de la robe"],["souliers-40","Souliers"],["souliers-140","Talons"],
].map(([view,name])=>[image("apres-details",view),name,"","current","crop=720:830:0:60"]));
board("jade-mobile.jpg",4,364,808,[["-42-15","−42°"],["0-0","0°"],["42-15","+42°"],["90-0","+90°"]]
  .map(([view,tag])=>[image("apres-mobile","mobile-"+view),"Vue rapprochée",tag]));

// The two angles of the same instant are displayed at the actual capture
// cadence. A single-frame dropout invalidates the movie.
const mp4 = name => ["-c:v","libx264","-pix_fmt","yuv420p","-threads","3",
  "-crf","15","-movflags","+faststart",proof(name+".mp4")];
function film(folder, prefix) {
  return ["-framerate","30","-i",image(folder,prefix+"-%03d")];
}
function pair(a,b,out,web=false) {
  const filters = [legend(0,a,720,960,58,"left"),legend(1,b,720,960,58,"right"),
    "[left][right]hstack=inputs=2:shortest=1[split]"];
  if (web) filters.push("[split]split=2[mobile][large]", "[large]scale=800:-2:flags=lanczos[web]");
  const args = [...film(...a[0]),...film(...b[0]),"-filter_complex",filters.join(";"),"-map",
    web ? "[mobile]" : "[split]","-frames:v","360",...mp4(out)];
  if (web) args.push("-map","[web]","-an","-frames:v","360","-c:v","libwebp_anim","-quality","82","-loop","0",proof(out+".webp"));
  run(args);
}
pair([["apres-tour","tour"],"Portrait","360°"],[["apres-silhouette","silhouette"],"En pied","360°"],
  "jade-rotation", true);
pair([["avant-tour","tour"],"Avant","Jade 3D","old"],[["apres-tour","tour"],"Après","Jade 3D"],
  "jade-comparaison");
run([...film("apres-parole","jeu"),"-frames:v","360",...mp4("jade-jeu")]);

function stationary() {
  const view = sample("apres-repos");
  const names = ["face", "pied", "profil"];
  for (const key of ["glbSha256", "rendererSha256", "chromium", "angle", "defaultClip", "defaultTimeMs",
                     "width", "height"]) assert.equal(view[key], current[key], "repos / " + key);
  assert.equal(view.cameras.length, 3 * 36 * 30);
  const first = [];
  view.cameras.forEach(({name, timeMs, ...pose}, i) => {
    const frame = Math.floor(i/3), shot = i%3;
    assert.equal(name, names[shot] + "-" + String(frame).padStart(4, "0"));
    assert.equal(timeMs, 1000*frame/30);
    if (!frame) first.push(pose);
    assert.deepEqual(pose, first[shot]);
    fs.accessSync(image("apres-repos", name));
  });
  const panels = [
    legend(0, [null,"Respiration","36 s"],720,960,64,"face"),
    legend(1, [null,"Appuis","De face","current","crop=480:960:120:0"],480,960,64,"pied"),
    legend(2, [null,"Profil","Temps réel"],720,960,64,"profil"),
    "[face][pied][profil]hstack=inputs=3:shortest=1[idle]",
  ];
  const feeds = names.flatMap(key => [
    "-framerate","30","-i", image("apres-repos", key+"-%04d"),
  ]);
  run([...feeds, "-filter_complex", panels.join(";"), "-map", "[idle]", "-frames:v", "1080",
    ...mp4("jade-respiration")]);
}
if (fs.existsSync(path.join(source,"apres-repos","captures.json"))) stationary();
