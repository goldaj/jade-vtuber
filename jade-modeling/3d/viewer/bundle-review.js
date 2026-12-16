// Produce a single file that can be inspected with networking disabled.
// Only the animated GLB, reference images, player and Three.js are included.
import { readFile, writeFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import { build } from "esbuild";

const [output, model] = process.argv.slice(2);
if (!output?.toLowerCase().endsWith(".html")) {
  throw new Error("npm run build:review -- <destination.html> [jade.glb]");
}
const local = file => new URL(file, import.meta.url);
const [layout, style, master, sheet, glb, license, bundle] = await Promise.all([
  readFile(local("index.html"), "utf8"),
  readFile(local("viewer.css"), "utf8"),
  readFile(local("../../reports/Jade_portrait_frontal_mobile_develop_990dfbe.png")),
  readFile(local("../../reports/Jade_cible_dessinee_trois_quarts_depuis_develop.png")),
  readFile(model ?? local("../model/jade.glb")),
  readFile(local("node_modules/three/LICENSE"), "utf8"),
  build({entryPoints: [fileURLToPath(local("viewer.js"))], format: "esm", bundle: true,
    target: "es2022", minify: true, write: false}),
]);
if (glb.toString("ascii",0,4) !== "glTF" || [master, sheet].some(image => image.toString("ascii",1,4) !== "PNG")) {
  throw new Error("Le GLB et les dessins de référence doivent être hydratés avec Git LFS.");
}
const script = bundle.outputFiles[0].text.replaceAll("</script", "<\\/script");
const document = layout
  .replace('<link rel="stylesheet" href="./viewer.css">', () => "<style>\n" + style + "</style>")
  .replace(/<script type="importmap">[\s\S]+?<\/script>/, "")
  .replace("../qa/portrait-repere.webp", () => "data:image/png;base64," + master.toString("base64"))
  .replace("../qa/trois-quarts-repere.webp", () => "data:image/png;base64," + sheet.toString("base64"))
  .replace('<script type="module" src="./viewer.js"></script>', () =>
    '<script type="application/octet-stream" id="asset">' + glb.toString("base64") +
    '</script>\n  <script type="module">/*\n' + license.trim() + "\n*/\n" + script + "\n</script>");
await writeFile(output, document);
console.log("Atelier hors ligne enregistré dans " + output);
