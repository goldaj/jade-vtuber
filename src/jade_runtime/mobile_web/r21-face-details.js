/* Small, local deformations on the standing r21's evaluated Cubism meshes.
   The controls here belong to the mobile renderer and are sampled with the
   selected motion's clock. Values at the last key hold until its release. */
(() => {
  "use strict";
  const directions = {
    excited: [null, {depth:[[0,0],[.18,-.20],[.34,-.42],[.46,-.34],[.68,1],[.80,.92],[1.08,.38],[1.55,.18]]}],
    serious: [{depth:[[0,0],[.18,-.30],[.39,-.64],[.63,-.58],[1.1,-.43]]}, null],
    sad: [null, {tear:[[0,0],[.31,0],[.54,.48],[.78,.76],[1.07,1],[1.35,.86],[1.74,.72]]}],
    surprised: [
      {wide:[[0,0],[.10,.10],[.30,1]],
       round:[[0,0],[.12,.15],[.28,1]],
       restOpening:[[0,0],[.12,0],[.28,.68],[.62,.68],[.90,0]]},
      {wide:[[0,0],[.13,.08],[.30,1]],
       holdLips:[[0,0],[.14,0],[.30,1]]},
    ],
  };
  const neutral = () => ({round:0, quietLine:0, wide:0, tear:0, depth:0, restOpening:0, holdLips:0});
  const clip = x => Math.max(0, Math.min(1, x));
  const ease = x => x * x * (3 - 2 * x);
  function sample(intent, index, seconds) {
    const result = neutral();
    const curves = directions[intent]?.[index];
    if (!curves || !Number.isFinite(seconds)) return result;
    if (intent==="surprised") result.quietLine=1;
    for (const [id, keys] of Object.entries(curves)) {
      let value = keys[0][1];
      for (let k=1; k<keys.length; k++) {
        const [t,v] = keys[k], [t0,v0] = keys[k-1];
        if (seconds < t) { value = v0 + (v-v0)*ease(clip((seconds-t0)/(t-t0))); break; }
        value = v;
      }
      result[id] = value;
    }
    return result;
  }

  // Landmark indices are on the published v49.2 topology. Positions are read
  // *after* tracking, physics, the true eyelid and the mouth articulation.
  // Eye frames span both eye corners. The lip frame spans the middle row of
  // the native 21 x 7 grid shared by its teeth, tongue, outline and interior.
  function frame(vertices, left, right) {
    const x0=vertices[left*2], y0=vertices[left*2+1];
    const x1=vertices[right*2], y1=vertices[right*2+1];
    const width=Math.hypot(x1-x0,y1-y0) || .000001;
    return {x:(x0+x1)*.5, y:(y0+y1)*.5, ux:(x1-x0)/width, uy:(y1-y0)/width, width};
  }
  function bind(model) {
    const internal = model?.internalModel, core = internal?.coreModel;
    const raw = core?.getModel?.(), drawables = raw?.drawables;
    const empty = {sample, set() {}, destroy() {}};
    if (!drawables?.ids || !internal.draw || !core.getDrawableVertices ||
        !core.getDrawableDynamicFlagVertexPositionsDidChange) return empty;
    const ids = drawables.ids, ppu = raw.canvasinfo.PixelsPerUnit;
    const mesh = name => ids.indexOf("JAD_R21_"+name);
    const mouth = mesh("MOUTH_OPEN_INTERIOR"), neck = mesh("RESTORED_NECK");
    const mask = ["L","R"].map(side => mesh("EYE_"+side+"_APERTURE_MASK"));
    if (drawables.vertexCounts[mouth] !== 147 || drawables.vertexCounts[neck] !== 64 ||
        mask.some(i => drawables.vertexCounts[i] !== 215)) return empty;
    const eyeMeshes = new Map(), lipMeshes = new Set(), headMeshes = new Set();
    const buffers = new Map();
    for (const [i,id] of ids.entries()) {
      if (/^JAD_R21_(?:RESTORED_(?:FACE|EAR_|NECK|HAIR_)|EYE_|BROW_|MOUTH_|JAW_NECK_)/.test(id)) headMeshes.add(i);
      if (/^JAD_R21_MOUTH_(?:OPEN_|NEUTRAL_CLEAN)/.test(id)) lipMeshes.add(i);
      const eye = /^JAD_R21_EYE_([LR])_(LID_FRAME|APERTURE_MASK|OPEN_MASTER|SOCKET_SKIN)$/.exec(id);
      if (eye && (eye[2]!=="SOCKET_SKIN" || drawables.vertexCounts[i]===9)) {
        eyeMeshes.set(i, {side:eye[1]==="L"?0:1, iris:eye[2]==="SOCKET_SKIN"});
      }
    }
    const closedLip = mesh("MOUTH_NEUTRAL_CLEAN");
    let shape=neutral(), openness=[1,1], lipRounding=0, quietLine=0, changedLastDraw=false, glint=null;
    const originalDraw = internal.draw;

    function updateGlint(positions, amount) {
      if (amount < .012) { if (glint) glint.visible=false; return; }
      if (!glint) {
        if (!window.PIXI?.Graphics || !model.addChild) return;
        glint=new window.PIXI.Graphics();
        glint.interactive=false;
        glint.eventMode="none";
        model.addChild(glint);
      }
      // A bead of moisture on the outer half of the anatomically left lower
      // eyelid. Index 195..204 follows the drawn lower edge even at three-quarter.
      const toLocal = i => {
        const x=positions[i*2]*ppu+internal.originalWidth/2;
        const y=-positions[i*2+1]*ppu+internal.originalHeight/2;
        const t=internal.localTransform;
        return {x:t.a*x+t.c*y+t.tx, y:t.b*x+t.d*y+t.ty};
      };
      const a=toLocal(195), b=toLocal(199), c=toLocal(204);
      const span=Math.hypot(c.x-a.x,c.y-a.y);
      if (!(span>0)) { glint.visible=false; return; }
      const ux=(c.x-a.x)/span, uy=(c.y-a.y)/span, nx=-uy, ny=ux;
      const s=span/36;
      const wet = glint.clear();
      wet.visible=true;
      wet.alpha=amount;
      // The tapered meniscus sits astride the lash. Its specular sliver is
      // narrower than the blue rim and never travels down the cheek.
      wet.beginFill(0x82c9da,.82).moveTo(a.x,a.y)
        .quadraticCurveTo(b.x+nx*1.6*s,b.y+ny*1.6*s,c.x,c.y)
        .quadraticCurveTo(b.x+nx*7*s,b.y+ny*7*s,a.x,a.y).endFill();
      wet.beginFill(0xfffcf4,.98).moveTo(a.x+ux*4*s,a.y+uy*4*s)
        .quadraticCurveTo(b.x+nx*2.7*s,b.y+ny*2.7*s,c.x-ux*5*s,c.y-uy*5*s)
        .quadraticCurveTo(b.x+nx*4.8*s,b.y+ny*4.8*s,a.x+ux*4*s,a.y+uy*4*s).endFill();
      wet.beginFill(0xffffff,.93).drawCircle(b.x+nx*2*s,b.y+ny*2*s,1.8*s).endFill();
    }

    function draw(...args) {
      const active=Boolean(lipRounding || quietLine || shape.wide || shape.depth);
      const showTear=shape.tear*ease(clip((openness[0]-.10)/.42));
      if (!active && !changedLastDraw) {
        updateGlint(showTear ? drawables.vertexPositions[mask[0]] : null,showTear);
        return originalDraw.apply(this,args);
      }
      const originals=drawables.vertexPositions;
      const lips=frame(originals[mouth],63,83);
      // The centre of the painted lip arc lies below the line between its
      // corners. Measure that bend in the evaluated pose, including head roll.
      const midLip=73*2;
      const lipArc=-(originals[mouth][midLip]-lips.x)*lips.uy+
        (originals[mouth][midLip+1]-lips.y)*lips.ux;
      const eyes=[frame(originals[mask[0]],131,169),frame(originals[mask[1]],131,170)];
      const leftHeight=(originals[mouth][20]-originals[mouth][272])*(-lips.uy)+
        (originals[mouth][21]-originals[mouth][273])*lips.ux;
      const mouthScale=Math.max(.35,Math.min(.64,.12+Math.abs(leftHeight)/lips.width));
      const n=originals[neck];
      // The scale center lies near the chin. Geometry is feathered out before
      // the shoulders, including the long rear locks and the base of the neck.
      const centerX=(n[38]+n[40])*.5, centerY=(n[39]+n[41])*.5;
      const rawVertices=core.getDrawableVertices;
      const rawFlag=core.getDrawableDynamicFlagVertexPositionsDidChange;
      const prepared=new Set();
      function vertices(i) {
        const source=rawVertices.call(core,i);
        const eye=eyeMeshes.get(i);
        const widen=eye ? shape.wide*ease(clip((openness[eye.side]-.08)/.65)) : 0;
        const round=lipMeshes.has(i)?lipRounding:0;
        const straighten=i===closedLip ? quietLine : 0;
        const depth=headMeshes.has(i)?shape.depth:0;
        if (!(widen || round || straighten || depth)) return source;
        let result=buffers.get(i);
        if (!result) {result=new Float32Array(source.length); buffers.set(i,result);}
        if (prepared.has(i)) return result;
        prepared.add(i);
        const ef=eye ? eyes[eye.side] : null;
        for (let j=0;j<source.length;j+=2) {
          let x=source[j], y=source[j+1];
          if (round || straighten) {
            const h=(x-lips.x)*lips.ux+(y-lips.y)*lips.uy;
            const v=-(x-lips.x)*lips.uy+(y-lips.y)*lips.ux;
            const dx=(mouthScale-1)*round*h*(i === closedLip ? .58 : 1) - .24*straighten*h;
            const corner=Math.min(1,(2*h/lips.width)**2);
            const dy=.26*round*v + 1.15*straighten*lipArc*(corner-.28);
            x+=dx*lips.ux-dy*lips.uy; y+=dx*lips.uy+dy*lips.ux;
          }
          if (widen) {
            if (eye.iris) {
              // In v49.2 SOCKET_SKIN carries the painted iris, pupil and glints.
              // Vertex 4 is the centre of its tracked 3 × 3 grid, even in profile.
              x+=(source[8]-x)*.37*widen;
              y+=(source[9]-y)*.37*widen;
            } else {
              // Move the sclera, its clipping aperture and the painted lashes
              // together. The corners stay attached to the face.
              const dx=x-ef.x,dy=y-ef.y;
              const v=(-dx*ef.uy+dy*ef.ux)/ef.width;
              const lift=.080*ef.width*ease(clip((v+.025)/.32))*widen;
              x-=lift*ef.uy; y+=lift*ef.ux;
            }
          }
          if (depth) {
            const upperWeight=ease(clip(((y-centerY)*ppu+245)/325));
            const growth=.036*depth*upperWeight;
            x+=(x-centerX)*growth; y+=(y-centerY)*growth;
          }
          result[j]=x; result[j+1]=y;
        }
        return result;
      }
      // Limit these adapters to the actual WebGL draw, including its clip
      // mask pass. The Core's evaluated vertices always remain read-only.
      core.getDrawableVertices=vertices;
      core.getDrawableDynamicFlagVertexPositionsDidChange=function(i) {
        if (mask.includes(i) || i===meshFace) return true;
        return rawFlag.call(this,i);
      };
      try {
        updateGlint(showTear?vertices(mask[0]):null,showTear);
        return originalDraw.apply(this,args);
      } finally {
        core.getDrawableVertices=rawVertices;
        core.getDrawableDynamicFlagVertexPositionsDidChange=rawFlag;
        changedLastDraw=active;
      }
    }
    const meshFace=mesh("RESTORED_FACE");
    internal.draw=draw;
    return {
      sample,
      set(values, eyes) {
        shape=values || neutral();
        openness=[eyes?.leftOpen ?? 1,eyes?.rightOpen ?? 1];
        // The O is the shape of an actual opening (even a soft syllable).
        // Ease it out at contact so the resting lip line remains continuous.
        lipRounding=shape.round*ease(clip((eyes?.jawOpening ?? 0)/.055));
        quietLine=(shape.quietLine ?? 0)*(1-ease(clip((eyes?.jawOpening ?? 0)/.18)));
      },
      destroy() {
        if (internal.draw===draw) internal.draw=originalDraw;
        glint?.parent?.removeChild(glint);
        glint?.destroy();
        glint=null;
        buffers.clear();
      },
    };
  }
  window.JadeR21FaceDetails=Object.freeze({bind,sample});
})();
