// Restore the soft edge of r21's small brush strokes without blending the
// whole avatar. All three groups share the face texture. The mouth remains
// an opaque cutout with a physical contact curve.
const project = "#include <project_vertex>";
const output = "#include <colorspace_fragment>";
const alpha = "#include <alphatest_fragment>";

function lidEdge(shader) {
  if (!shader.vertexShader.includes(project) || !shader.fragmentShader.includes(alpha)) return;
  const header = "varying float jadeClosed;\n";
  shader.vertexShader = header + shader.vertexShader.replace(project,`
    ${project}
    #ifdef USE_MORPHTARGETS
      jadeClosed = smoothstep(.54, .91, morphTargetInfluences[0]);
    #else
      jadeClosed = 0.0;
    #endif
  `);
  // In profile a partly transparent closed lash would show a thin strip
  // of blue through its underside. Return to the authored cutout at contact.
  shader.fragmentShader = header + shader.fragmentShader.replace(alpha,`
    float jadeA = diffuseColor.a;
    diffuseColor.a = mix(smoothstep(.22, .80, jadeA), step(.38, jadeA), jadeClosed);
    ${alpha}
  `);
}

function jawLight(shader) {
  if (!shader.vertexShader.includes(project) || !shader.fragmentShader.includes(output)) return;
  const varying = "varying vec2 jadeProfile;\n";
  shader.vertexShader = varying + shader.vertexShader.replace(project, `
    ${project}
    #ifdef USE_SKINNING
      jadeProfile.x = dot(normalize(transformedNormal),normalize(-mvPosition.xyz));
      // Fade the pearl highlight out above the chin in the rest pose.
      jadeProfile.y = (1.0-smoothstep(1.048,1.078,position.y))*smoothstep(-.046,.026,position.z);
    #else
      jadeProfile = vec2(1.0,0.0);
    #endif
  `);
  shader.fragmentShader = varying + shader.fragmentShader.replace(output, `
    ${output}
    float width = clamp(1.75*fwidth(jadeProfile.x),0.14,0.58);
    float glint = 1.0-smoothstep(0.13*width,1.2*width,abs(jadeProfile.x));
    gl_FragColor.rgb = mix(gl_FragColor.rgb,vec3(1.0,.994,.963),.82*glint*jadeProfile.y);
  `);
}

export function paintPortrait(root) {
  let strokes, lids;
  root.traverse(node => {
    const mat = node.material;
    if (!node.isSkinnedMesh || !node.geometry.attributes.normal || !mat?.isMeshBasicMaterial) return;
    if (node.name === "head_|_paint" && mat.name === "Jade | peau continue") {
      // Exclude the neck even though it shares the skin material.
      node.material = mat.clone();
      node.material.onBeforeCompile = jawLight;
      return;
    }
    if (mat.name !== "Jade | iris, paupières et lèvres") return;
    if (/^(?:brow|iris)[LR]_/.test(node.name)) {
      strokes ??= Object.assign(mat.clone(), {alphaTest:.012, transparent:true,
        depthWrite:false, forceSinglePass:true});
      node.material = strokes;
      node.renderOrder = node.name.startsWith("brow") ? 3 : 1;
    } else if (/^lid[LR]_/.test(node.name)) {
      const {blinkLeft, blinkRight} = node.morphTargetDictionary ?? {};
      if ((blinkLeft ?? blinkRight) !== 0) return;
      // Preserve the skin's depth mask. Render the liner after the iris
      // and the brow after both, even when the head is seen edge on.
      lids ??= Object.assign(mat.clone(), {alphaTest:.09, transparent:true,
        depthWrite:true, forceSinglePass:true, onBeforeCompile:lidEdge});
      node.material = lids;
      node.renderOrder = 2;
    }
  });
}
