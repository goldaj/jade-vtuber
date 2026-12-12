/* Lighting of the illustrated room only. The exterior renderer restores the
 * view through the glass afterwards. All coordinates refer to the 864×1536 AVIF. */
"use strict";
(() => {
  const W = 864, H = 1536;
  // The warm bedside pool has its own falloff, independent of the window.
  const light = {
    dawn:  {ambient:"#c1c5f3", sky:"#ffe4c5", shadows:"#664fa0", lamp:.48},
    day:   {ambient:"#fffaf8", sky:"#fffbe9", shadows:"#f7edd1", lamp:.10},
    dusk:  {ambient:"#cd9bbe", sky:"#ffcb81", shadows:"#764799", lamp:.66},
    night: {ambient:"#494c92", sky:"#9ac6ff", shadows:"#3853a0", lamp:1}
  };
  // Sky transmittance and direct sunlight are different under snow or fog.
  const weather = {
    clear: {cover:"#ffffff", sun:1},
    cloud: {cover:"#d0d5ef", sun:.38},
    fog:   {cover:"#d3d9f0", sun:.25},
    rain:  {cover:"#a1b5df", sun:.19},
    storm: {cover:"#868fc5", sun:.10},
    snow:  {cover:"#c9ddff", sun:.27}
  };
  const season = {spring:"#ffe5bf", summer:"#fff2bd", autumn:"#ffb268", winter:"#acdfff"};

  // Ellipses taper smoothly into the surrounding material. Avoid a hard edge
  // where the pool of light ends, even on a dark background.
  function pool(c, x, y, rx, ry, color, strength, angle = 0) {
    if (strength <= 0) return;
    c.save();
    c.translate(x,y);
    if (angle) c.rotate(angle);
    c.scale(rx,ry);
    const g = c.createRadialGradient(0,0,0,0,0,1);
    g.addColorStop(0,color);
    g.addColorStop(.5,color+"69");
    g.addColorStop(1,color+"00");
    c.globalAlpha = strength;
    c.fillStyle = g;
    c.fillRect(-1,-1,2,2);
    c.restore();
  }

  function prepare(backdrop,scene) {
    const canvas = document.createElement("canvas");
    canvas.width = W;
    canvas.height = H;
    const c = canvas.getContext("2d", {alpha:false});
    c.drawImage(backdrop,0,0,W,H);
    const {ambient, sky, shadows, lamp} = light[scene.phase];
    const {cover, sun} = weather[scene.weather];
    const night = scene.phase === "night";
    const warmth = lamp + (1 - lamp) * (1 - sun);
    const reflected = reflection(scene);

    // The AVIF has baked-in patches of sun. Limit only the brightest paint
    // on the pink plaster behind them, preserving the beams and furniture.
    const shade = night ? 1 : 1 - sun;
    if (shade > 0) {
      c.globalCompositeOperation = "darken";
      c.globalAlpha = .93 * shade;
      c.fillStyle = "#dd8586";
      c.fill(new Path2D(
        "M0 0H508L340 144L0 94Z M573 0H851L605 182L397 154Z " +
        "M0 132L294 168L221 248L0 218Z M336 186L568 215L469 277L256 249Z " +
        "M0 304H235V435H81L0 480Z " +
        "M208 576H456V835H360V748H369V736L287 725L208 726Z"
      ));
      c.globalAlpha = 1;
    }

    c.globalCompositeOperation = "multiply";
    const wall = c.createRadialGradient(734,510,60,734,510,815);
    wall.addColorStop(0,sky);
    wall.addColorStop(.71,ambient);
    wall.addColorStop(1,ambient);
    c.fillStyle = wall;
    c.fillRect(0,0,W,H);
    c.globalAlpha = night ? .5 : 1;
    c.fillStyle = cover;
    c.fillRect(0,0,W,H);
    // Preserve the painted luminous shade and its scalloped hem.
    c.save();
    c.globalCompositeOperation = "source-over";
    c.globalAlpha = warmth;
    c.clip(new Path2D(
      "M58 565L108 454C118 440 193 439 205 455L254 565 " +
      "Q247 593 215 576Q192 591 158 578Q126 590 100 576Q63 590 58 565Z"
    ));
    c.drawImage(backdrop,0,0,W,H);
    c.restore();
    c.globalCompositeOperation = "screen";
    pool(c,350,55,700,460,shadows,.23*warmth);
    const scatter = scene.weather === "fog" || scene.weather === "snow";
    pool(c,695,580,318,508,reflected,(night ? .22 : .09)+(scatter ? .15 : 0));
    pool(c,550,1075,456,171,reflected,.06+.11*sun,-.39);
    pool(c,775,1036,138,63,sky,.10+.13*sun,.19);
    // Warm emission through the shade, onto the wall and down to the table.
    pool(c,154,527,302,395,"#f67532",.51*warmth);
    pool(c,157,532,178,129,"#ffbe5e",.51*warmth);
    pool(c,164,730,236,153,"#ff9748",.38*warmth);
    c.globalCompositeOperation = "source-over";
    c.globalAlpha = 1;
    return canvas;
  }

  function reflection(scene) {
    if (scene.phase !== "day") return light[scene.phase].sky;
    if (scene.weather === "snow" || scene.weather === "fog") return "#d9efff";
    if (scene.weather === "rain" || scene.weather === "storm") return "#a1c9ff";
    return season[scene.season];
  }

  function animate(c, scene, t, wind, flash) {
    const {lamp} = light[scene.phase];
    const {sun} = weather[scene.weather];
    const sky = reflection(scene);
    const cloud = Math.sin(.36*t + wind) * .5 + .5;
    const level = .65 + .35*cloud;
    const reflected = (.06+.14*sun)*level*(scene.phase === "night" ? .55 : 1);
    // Reflections fall along the floorboards. Keep moving light clear of
    // the glass, which is animated by the exterior renderer.
    pool(c,471+48*wind,1075-23*wind,236,48,sky,reflected,-.51);
    pool(c,784+18*wind,1025,73,28,sky,reflected,.21);
    pool(c,355+27*wind,656-12*wind,119,38,sky,reflected*.8,-.52);
    pool(c,157,526,146,122,"#ffb553",lamp*(.04+.04*Math.sin(.63*t)));
    if (scene.weather === "cloud" || scene.weather === "rain" || scene.weather === "storm") {
      // The soft shadow of a passing cloud sweeps along the wall and floor.
      const pass = Math.sin(.24*t+wind*.44);
      pool(c,274+134*pass,294,194,336,"#2d2850",.08*(1-sun),.25);
      pool(c,502+178*pass,1103,185,101,"#2d2850",.12*(1-sun),-.46);
    }
    if (flash > 0) {
      pool(c,463,84,446,130,"#cacfff",.31*flash,-.08);
      pool(c,360,518,238,371,"#b7cbff",.24*flash);
      pool(c,530,1055,368,113,"#c6daff",.36*flash,-.33);
    }
  }

  window.JadeBedroomLight = Object.freeze({prepare,animate});
})();
