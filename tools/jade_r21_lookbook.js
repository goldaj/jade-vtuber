/* Offline export only. Draw the same model with JadeDressing on transparent
 * WebGL. Shared passes are saved once, even when thousands of outfits use them. */
async ({local, clothing, width, height}) => {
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
  function record(look) {
    fit(look);
    const order = c.getDrawableRenderOrders();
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
  for (const style of [0,1]) for (const top of items) for (const bottom of items)
    for (let extras=0;extras<64;extras++) {
      if ((extras & 9) === 9 || (extras & 18) === 18) continue; // two knits or two belts
      for (const pair of shoes) for (let gems=0;gems<4;gems++)
        record([top,bottom,extras,pair,style,gems]);
    }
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
