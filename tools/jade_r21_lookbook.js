/* Offline export only. Draw the same model with JadeDressing on transparent
 * WebGL. Shared passes are saved once, even when thousands of outfits use them. */
async ({local, clothing, width, height, motions=false}) => {
  const app = new PIXI.Application({width, height, autoStart:false, backgroundAlpha:0,
    transparent:true, antialias:true, preserveDrawingBuffer:true});
  const doll = await PIXI.live2d.Live2DModel.from("/models/next/Jade.model3.json",
    {autoUpdate:false, autoInteract:false});
  doll.autoUpdate = false;
  doll.anchor.set(.5,.5);
  doll.scale.set((height-8)/doll.internalModel.originalHeight);
  doll.position.set(width/2,height/2);
  app.stage.addChild(doll);
  const c = doll.internalModel.coreModel, raw = c.getModel(), ids = raw.drawables.ids;
  // Same Cubism 5 draw-order adapter as mountModel in avatar.js.
  if (!c.getDrawableRenderOrders()) c.getDrawableRenderOrders = () => raw.getRenderOrders();
  const clothes = new Set(clothing), pick = {id:"green"};
  let handAtlas = -1;
  if (motions) {
    const img = new Image();
    img.src = "/assets/r21-hands.png";
    const data = await (await fetch("/assets/r21-joints.json")).json();
    await img.decode();
    handAtlas = doll.textures.push(PIXI.Texture.from(ArticulatedMotion.skinAtlas(data,img))) - 1;
  }
  if (local) {
    const img = new Image();
    img.src = "/material";
    await img.decode();
    doll.textures.push(PIXI.Texture.from(img));
  }
  window.JadeAvatar = {outfit:"green"};
  window.JadePreferences = {get:key=>values[key]};
  let values = {avatarShoes:"base", avatarJewelry:[]};
  const originalTexture = c.getDrawableTextureIndices.bind(c);
  const getVertices = c.getDrawableVertices.bind(c);
  const renderer = doll.internalModel.renderer;
  const page = doll.textures.length - Number(local);
  JadeDressing.connect(c, pick, renderer, page);
  if (!JadeDressing.ready) throw Error("Unknown rig");
  const visible = c.getDrawableDynamicFlagIsVisible.bind(c);
  let include = null;
  c.getDrawableDynamicFlagIsVisible = i => (!include || include.has(i)) && visible(i);
  const idsFor = new Map(), layers = [], table = {};
  const identity = array => {
    if (!idsFor.has(array)) idsFor.set(array, idsFor.size);
    return idsFor.get(array);
  };
  let hair = -1, clip = -1;
  function fit([top,bottom,extras,shoes,style,jewels,accessory=0]) {
    const layers = ["cardigan","belt","tights","wrap","ribbon","socks"].filter((_,i)=>extras & 1<<i);
    values = {avatarGarments:{outfit:"green", top,bottom,layers}, avatarShoes:shoes,
      avatarJewelry:["drops","brooch"].filter((_,i)=>jewels & 1<<i)};
    pick.id = top==="local" || bottom==="local" ? "local" : "green";
    if (pick.id==="local") JadeDressing.startLocal(top==="local" ? "top" : "bottom");
    JadeDressing.sync();
    if (style !== hair || clip !== accessory) {
      hair = style;
      clip = accessory;
      raw.parameters.values.set(raw.parameters.defaultValues);
      c.setParameterValueById("ParamJadeHairStyle", hair);
      c.setParameterValueById("ParamJadeHairAccessory", clip);
      c.setParameterValueById("ParamEyeLOpen", 1);
      c.setParameterValueById("ParamEyeROpen", 1);
      c.update();
    }
  }
  const groups = new Map();
  // A direct render and the catalogue can agree on the same occlusion bug.
  // Check visible panels and actual depth independently on every combination.
  const index = new Map(ids.map((id,i)=>[id.slice("JAD_R21_".length),i]));
  const footwear = {green:"GREEN_SHOE",rose:"ROSE_BALLERINE",winter:"HIVER_CHAUSSON",gothic:"NOIR_BOOT"};
  const ranks = new Uint8Array(ids.length);
  function verifyLook(look,order) {
    const [top,bottom,extras,pair,,gems] = look;
    const pants = bottom==="winter", sock = !!(extras & 32), hose = !!(extras & 4);
    const dark = bottom==="gothic" && pair==="gothic" && hose && !sock;
    const open = pair==="green" && (sock || hose);
    const foot = !sock && (pair==="base" || pair==="rose" || (pair==="winter" && !pants) || open);
    const fail = name => { throw Error("Dressing "+look.join("/")+" at "+name); };
    const panel = (name,on) => {
      const i = index.get(name);
      if (i===undefined || visible(i)!==on || Math.abs(c.getDrawableOpacity(i)-Number(on))>.001) fail(name);
    };
    ranks.fill(0);
    for (const z of order) {
      if (z<0 || z>=ids.length || ranks[z]) fail("order");
      ranks[z]=1;
    }
    panel("HIVER_RUBAN",pants);
    panel("HIVER_NOEUD",pants && !(extras & 18));
    panel("HIVER_MAILLE",!!(extras & 1));
    panel("ROSE_CACHECOEUR",!!(extras & 8));
    for (const side of ["L", "R"]) {
      panel("ROSE_MANCHE_"+side,!!(extras & 8) && !(extras & 1));
      panel("HIVER_MANCHE_"+side,!!(extras & 1));
      panel("HIVER_REVERS_"+side,!!(extras & 1));
    }
    panel("NOIR_BELT",!!(extras & 2));
    panel("ROSE_CEINTURE",!!(extras & 16));
    panel("NOIR_BROOCH",!!(gems & 2));
    panel("BASE_WAIST",bottom==="base" || bottom==="local" || top==="base" || top==="local"
      || (top==="winter" && !pants));
    for (const [style,shirt,skirt] of [
      ["green","RESTORED_TORSO","RESTORED_SKIRT"],["rose","ROSE_CARACO","ROSE_JUPE"],
      ["gothic","NOIR_BODICE","NOIR_SKIRT"],["base","BASE_BRA","BASE_BRIEF"]
    ]) {
      panel(shirt,top===style || (style==="base" && top==="local"));
      panel(skirt,bottom===style || (style==="base" && bottom==="local"));
    }
    panel("HIVER_GAUFRE",top==="winter");
    for (const side of ["_L","_R"]) {
      const at = name => order[index.get(name+side)];
      const stack = [];
      const layer = (name,on) => {
        panel(name+side,on);
        if (on) stack.push(at(name));
      };
      panel("NOIR_DROP"+side,!!(gems & 1));
      layer("ROSE_SOCQUETTE_DOS",sock);
      layer("BARE_LEG",!pants && !dark);
      layer("NOIR_TIGHTS",dark);
      layer("BARE_FOOT",foot);
      layer("ROSE_SOCQUETTE",sock);
      for (const [style,name] of Object.entries(footwear)) layer(name,style===pair);
      layer("HIVER_FLANELLE",pants);
      if (stack.some((z,i)=>i && z<=stack[i-1])) fail("ankle"+side);
      if (pair==="green" && (c.getDrawableTextureIndices(index.get("GREEN_SHOE"+side))===
          c.getDrawableTextureIndices(index.get("ROSE_SOCQUETTE"+side)))!==open) fail("strap"+side);
    }
  }
  function record(look) {
    fit(look);
    const order = c.getDrawableRenderOrders();
    verifyLook(look,order);
    const sorted = ids.map((_,i)=>i).filter(i=>visible(i) && c.getDrawableOpacity(i)>.001)
      .sort((a,b)=>order[a]-order[b]);
    const passes = [];
    for (const i of sorted) {
      const editable = clothes.has(ids[i]);
      if (!editable && passes.at(-1)?.base) {
        passes.at(-1).indices.push(i);
        continue;
      }
      const texture = c.getDrawableTextureIndices(i);
      const key = editable ? [i, texture, identity(c.getDrawableVertexUvs(i)),
        c.getDrawableVertices(i)!==getVertices(i),renderer.getModelColor().R] : [hair];
      passes.push({base:!editable,key,indices:[i]});
    }
    table[look.join("/")] = passes.map(({indices,key})=>{
      const tag = JSON.stringify([indices,key]);
      if (!groups.has(tag)) {
        groups.set(tag, layers.length);
        layers.push({look,indices});
      }
      return groups.get(tag);
    });
  }
  const shoes = ["base","winter","green","gothic","rose"], items = local ? [...shoes,"local"] : shoes;
  function enumerate(visit) {
    for (const style of [0,1]) for (const top of items) for (const bottom of items)
      for (let extras=0;extras<64;extras++) {
        if ((extras & 9) === 9 || (extras & 18) === 18) continue; // two knits or two belts
        for (const pair of shoes) for (let gems=0;gems<4;gems++)
          visit([top,bottom,extras,pair,style,gems]);
      }
  }
  if (motions) return window.motionQA({app,doll,c,raw,ids,fit,index,verifyLook,enumerate,handAtlas});
  enumerate(record);
  // Factor the last two meshes out instead of tripling the combination table.
  const clips = {};
  for (const [id, name, value] of [["BOB_BOW","daisy",1],["ROSE_BARRETTE","rose",2]]) {
    const i = ids.indexOf("JAD_R21_"+id);
    for (const style of [0,1]) {
      const look = ["green","green",0,"green",style,0,value];
      fit(look);
      if (i < 0 || !visible(i) || c.getDrawableOpacity(i) < .99 ||
          c.getDrawableRenderOrders()[i] < ids.length - 2) throw Error("Unexpected hair clip ordering");
      clips[style+"/"+name] = layers.length;
      layers.push({look,indices:[i]});
    }
  }
  window.pass = input => {
    const {look,indices} = typeof input==="number" ? layers[input] : {look:input};
    fit(look);
    include = indices ? new Set(indices) : null;
    if (!indices) {
      // Independently check the same pose with the selector used by the app.
      const id = pick.id === "local" ? "base" : look[0];
      c.setParameterValueById("ParamJadeOutfit", ["green","base","gothic","winter","rose"].indexOf(id));
      c.update();
    }
    app.render();
    return app.view.toDataURL("image/png").split(",")[1];
  };
  // Legacy Local selected the complete registered page. Its full outfit must
  // be identical with the new independent top and bottom bindings.
  window.originalLocal = () => {
    const original = c.getDrawableTextureIndices;
    c.getDrawableTextureIndices = i => {
      const index = originalTexture(i);
      return index === 4 ? page : index;
    };
    try { return window.pass(["local","local",0,"base",0,0]); }
    finally { c.getDrawableTextureIndices = original; }
  };
  return {table,clips,count:layers.length};
}
