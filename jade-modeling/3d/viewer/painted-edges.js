import { ShaderChunk } from "three";

// Jade's GLB already carries the painted colours and soft occlusion. Add only
// the last stroke at grazing angles. The normal comes from Three's skinned
// vertex path, so the line follows the cloth and moving locks in one draw.
export function applyPaintedEdges(root) {
  const materials = new Set();
  const bare = new Map();
  root.traverse(node => {
    const mat = node.material;
    if (!node.isSkinnedMesh || !node.geometry.attributes.normal ||
        !mat?.isMeshBasicMaterial || mat.transparent || mat.alphaTest) return;
    // The face already has a sculpted jaw outline. Grazing angles on a
    // turned nose and cheek would otherwise draw a second, dotted contour.
    if (mat.name === "Jade | peau continue") return;
    // The bangs and limbs share the same pigments. Keep the thin, overlapping
    // painted tips clear of artificial seam lines. Share the texture itself.
    if (node.morphTargetDictionary?.fringeFlexQuick !== undefined &&
        (mat.name === "Jade | frange et membres" || !mat.map)) {
      if (!bare.has(mat)) bare.set(mat, mat.clone());
      node.material = bare.get(mat);
      return;
    }
    materials.add(mat);
  });
  for (const material of materials) {
    material.onBeforeCompile = shader => {
      const project = "#include <project_vertex>";
      const output = "#include <colorspace_fragment>";
      if (!shader.vertexShader.includes(project) || !shader.fragmentShader.includes(output)) return;
      const varying = "varying float jadeFacing;\n";
      shader.vertexShader = varying + shader.vertexShader.replace(project, `
        ${project}
        #ifdef USE_SKINNING
          jadeFacing = dot(normalize(transformedNormal), normalize(-mvPosition.xyz));
        #else
          jadeFacing = 1.0;
        #endif
      `);
      // A derivative measured in screen pixels keeps the stroke fine when
      // Jade fills the camera. Tint the line with the paint under it.
      shader.fragmentShader = varying + shader.fragmentShader.replace(output, `
        ${output}
        float width = clamp(1.43 * fwidth(jadeFacing), 0.073, 0.42);
        float edge = 1.0 - smoothstep(0.18 * width, 1.38 * width, abs(jadeFacing));
        vec3 base = gl_FragColor.rgb;
        float warmth = smoothstep(0.025, 0.125, base.r - base.g);
        vec3 ink = mix(vec3(0.085, 0.196, 0.159), vec3(0.47, 0.209, 0.162), warmth);
        gl_FragColor.rgb = mix(base, min(0.74 * base, ink), 0.62 * edge);
      `);
    };
  }
}

// The standard trilinear footprint softened the hair strokes and daisies.
// Keep Three's colour handling and existing portrait/contour shaders. The
// quarter mip-level adjustment adds no new texture read of its own.
export function tunePaint(materials, maxAnisotropy) {
  const mapChunk = ShaderChunk.map_fragment.replace(
    /texture2D\(\s*map\s*,\s*vMapUv\s*\)/, "texture2D( map, vMapUv, -0.25 )",
  );
  for (const mat of materials) {
    if (!mat.isMeshBasicMaterial || !mat.map) continue;
    if (maxAnisotropy >= 2) mat.map.anisotropy = 2;
    const compile = mat.onBeforeCompile.bind(mat);
    // The default key uses the source of onBeforeCompile. Capture it
    // before wrapping so the jaw, lid, rim and plain paths stay distinct.
    const key = mat.customProgramCacheKey();
    mat.customProgramCacheKey = () => key + "|jade-paint-025";
    mat.onBeforeCompile = (shader, renderer) => {
      compile(shader, renderer);
      shader.fragmentShader = shader.fragmentShader.replace("#include <map_fragment>", mapChunk);
    };
  }
}
