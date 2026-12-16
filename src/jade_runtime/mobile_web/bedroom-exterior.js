/* One continuous landscape per room. Shared seasonal animation for the
 * bedroom's 19 panes and the 12 panes of each of the other windows. */
"use strict";
(() => {
  const LEFT = 590, TOP = 230, W = 270, H = 570;
  // Traced on the original AVIF at 3x, relative to the window patch above.
  // Leave the curved surround, shutter highlights, latch and curtain intact.
  const panes = [
    // Fanlight above and below its thin, slanted crossbar.
    "M123 442 Q150 304 297 210 L297 371 Z",
    "M320 195 Q390 154 485 116 L485 304 L320 362 Z",
    "M511 105 Q585 74 662 50 Q655 138 655 235 L511 290 Z",
    "M109 565 Q108 507 116 462 L297 390 L297 504 Z",
    "M320 382 L485 323 L485 438 L320 493 Z",
    "M511 311 L655 257 L659 385 L511 430 Z",
    // Narrow opening on the left, central sash and two columns on the right.
    "M81 645 L117 633 L117 863 L81 870 Z",
    "M81 896 L117 887 L117 1072 L81 1078 Z",
    "M81 1095 L117 1091 L117 1342 L81 1343 Z",
    "M81 1357 L117 1357 L117 1586 L81 1583 Z",
    "M161 607 L456 515 L456 1613 L161 1590 Z",
    "M511 512 L644 470 L644 720 L511 748 Z",
    "M511 778 L644 750 L644 995 L511 1012 Z",
    "M511 1040 L644 1023 L644 1321 L511 1321 Z",
    "M511 1347 L644 1347 L644 1631 L511 1620 Z",
    // The curtain curves across the last panes and gathers at the tie.
    "M677 494 Q684 613 697 706 L677 711 Z",
    "M677 746 L700 740 Q719 888 747 987 L677 992 Z",
    "M677 1021 L752 1017 L783 1093 Q767 1099 753 1122 L751 1176 L767 1170 Q740 1282 734 1321 L677 1321 Z",
    "M677 1348 L728 1348 Q691 1530 677 1623 Z"
  ];
  // Original AVIF coordinates (941 × 1672), local origin (0,217).
  // Glass only. The hanging vine, hydrangea, drawn curtain and moon lamp
  // remain part of the foreground, including when a landscape is moving.
  const sidePanes = {
    kitchen: [
      "M0 56 L11 62 Q0 73 0 94 Z M0 116 Q17 82 28 90 L28 100 Q18 116 5 129 L0 120 Z",
      "M63 84 L94 99 L94 208 L57 195 Q64 180 49 170 L49 132 L60 142 Q71 120 52 106 L52 88 Q60 93 63 84 Z",
      "M105 105 L146 126 Q147 184 150 227 L105 212 Z",
      "M0 121 L4 130 L27 105 L27 165 Q13 162 0 185 Z M0 193 Q2 200 11 193 Q20 177 28 178 L28 215 Q7 207 27 242 L28 290 L0 284 Z",
      "M50 207 L94 223 L94 305 L50 295 Z",
      "M105 226 L152 242 Q155 278 157 318 L105 307 Z",
      "M0 298 L28 304 L28 403 L0 401 Z",
      "M50 309 L94 319 L94 408 L50 405 Z",
      "M105 321 L155 331 L155 411 L105 409 Z",
      "M0 414 L28 416 L28 512 L0 514 Z",
      "M50 417 L94 418 L94 505 L50 511 Z",
      "M105 419 L133 420 Q120 420 118 432 Q111 431 108 446 L105 447 Z M105 469 L111 471 L109 487 L120 486 L121 503 L105 505 Z"
    ],
    living: [
      "M0 35 L25 51 L25 160 L0 149 Z",
      "M46 64 L87 91 L87 188 L46 169 Z",
      "M100 100 L130 119 L132 206 L100 193 Z",
      "M0 168 L25 178 L25 275 L0 269 Z",
      "M46 187 L87 205 L87 290 L46 280 Z",
      "M100 211 L132 224 L133 302 L100 293 Z",
      "M0 284 L25 290 L25 386 L0 385 Z",
      "M46 296 L87 306 L87 387 L46 386 Z",
      "M100 309 L133 317 L133 390 L100 388 Z",
      "M0 399 L25 400 L25 495 L0 499 Z",
      "M46 401 L87 401 L87 475 Q61 475 46 494 Z",
      "M100 402 L133 403 L133 480 L111 484 L100 478 Z"
    ],
  };
  function sideKey(data) {
    return Object.hasOwn(sidePanes, data.room) ? windowKey({...data,room:"bedroom"}) : "";
  }
  const clamp = (x, lo, hi) => Math.min(hi, Math.max(lo, x));
  const tau = Math.PI * 2;
  const mod = (x, n) => ((x % n) + n) % n;
  const windowKey = data => {
    const {room, arActive, worldSeason:s, worldWeather:w, worldPhase:p} = data;
    if (room !== "bedroom" || arActive === "true" ||
        !["spring","summer","autumn","winter"].includes(s) ||
        !["clear","cloud","fog","rain","snow","storm"].includes(w) ||
        !["dawn","day","dusk","night"].includes(p)) return "";
    return [s,w,p].join("/");
  };

  // Stable trajectories across visibility changes, independent of frame rate.
  function stormPulse(t) {
    const p = mod(t, 26);
    return Math.exp(-(((p - 5.3) / .42) ** 2)) + .66 * Math.exp(-(((p - 20) / .76) ** 2));
  }
  if (typeof module !== "undefined" && module.exports) {
    module.exports = {windowKey, panes, stormPulse, sideKey, sidePanes};
    return;
  }
  const room = document.querySelector(".room");
  const backdrop = document.getElementById("portrait-bedroom");
  const layer = document.getElementById("bedroom-exterior");
  const out = layer?.getContext("2d");
  if (!room || !out || !backdrop) return;

  function surface(width = W, height = H) {
    const c = document.createElement("canvas");
    c.width = width;
    c.height = height;
    return c.getContext("2d");
  }

  // Cut out the 19 pieces of glass only once. The painted wood and curtain
  // are then put back over the complete weather layer on every frame.
  const opening = new Path2D(panes.join(" "));
  function foreground(interior) {
    const c = surface();
    c.drawImage(interior, LEFT, TOP, W, H, 0, 0, W, H);
    c.scale(1/3, 1/3);
    c.globalCompositeOperation = "destination-out";
    c.fill(opening);
    return c.canvas;
  }

  function glow(c, x, y, rx, ry, color, alpha) {
    c.save();
    c.translate(x,y);
    c.scale(rx,ry);
    const g = c.createRadialGradient(0,0,0,0,0,1);
    g.addColorStop(0, color);
    g.addColorStop(1, "transparent");
    c.globalAlpha = alpha;
    c.fillStyle = g;
    c.fillRect(-1,-1,2,2);
    c.restore();
  }

  // The reference paintings include tiny bright flecks. Suppress isolated
  // highlights in patches of sky once, before animating falling particles.
  // Keep the edges of branches, roof tiles and settled snow intact.
  function quietSky(c, snow) {
    const data=c.getImageData(0,0,W,270), src=data.data.slice();
    const stride=4*W;
    for (let y=15;y<262;y++) for (let x=4;x<W-4;x++) {
      const i=y*stride+4*x;
      const left=i-8, right=i+8, top=i-2*stride, bottom=i+2*stride;
      const a=src[left+1], b=src[right+1], d=src[top+1], e=src[bottom+1];
      if (Math.max(a,b,d,e)-Math.min(a,b,d,e)>22) continue;
      if (src[i+1] <= (snow ? Math.max(a,b,d,e)+4 : Math.max(a,b)+3)) continue;
      for (let k=0;k<3;k++) {
        data.data[i+k]=snow ? (src[left+k]+src[right+k]+src[top+k]+src[bottom+k])/4 :
          (src[left+k]+src[right+k])/2;
      }
    }
    c.putImageData(data,0,0);
  }

  function landscape(image, scene) {
    const c = surface();
    c.imageSmoothingQuality = "high";
    // Overscan on all sides. The horizon is continuous across the mullions.
    c.drawImage(image, -28, 8, 320, 552);
    if (["snow","rain","storm"].includes(scene.weather)) quietSky(c,scene.weather==="snow");
    if (scene.phase === "night" && ["clear","fog"].includes(scene.weather)) {
      // The original moon lies behind the top-left arch at this crop.
      // Give it a common, visible centre across all eight night skies.
      glow(c,82,103,23,23,"#bde6ff",.36);
      c.fillStyle = "#fffae5";
      c.beginPath(); c.arc(82,103,5.4,0,tau); c.fill();
      c.fillStyle = "#bdcbd87a";
      c.beginPath(); c.arc(80,102,2,0,tau); c.arc(83,105,1.3,0,tau); c.fill();
    }
    return c.canvas;
  }

  // Sample the lower edge of the painted leaves once. Small hinged tips
  // follow the gusts without stretching the landscape or moving a building.
  function tips(sky, season) {
    if (season === "winter") return [];
    const pixels = sky.getContext("2d").getImageData(0,0,W,205).data;
    const anchors = [];
    for (let x=74; x<232; x+=9) {
      for (let y=Math.min(197,106+Math.floor((x-74)*.62)); y>75; y--) {
        const k = (y*W+x)*4;
        const r=pixels[k], g=pixels[k+1], b=pixels[k+2];
        const leaf = season === "autumn" ? r>g*1.35 && r>b*1.7 :
          season === "spring" ? (g>r*1.14 && g>b*1.18) || (r>180 && r>g*1.23 && r>b) :
          g>r*1.08 && g>b*1.15;
        if (!leaf) continue;
        anchors.push({x,y,color:"rgb("+r+","+g+","+b+")"});
        break;
      }
    }
    return anchors;
  }

  function flutter(c, scene, t, wind) {
    c.lineWidth=.8;
    for (const {x,y,color} of scene.tips) {
      c.save();
      c.translate(x,y-2);
      c.rotate(.42*Math.sin(x) + wind*.82 + .23*Math.sin(2.6*t+.04*x));
      c.fillStyle=c.strokeStyle=color;
      c.beginPath(); c.moveTo(0,0); c.quadraticCurveTo(-2,3,0,9); c.stroke();
      for (const side of [-1,1]) {
        c.beginPath();
        c.moveTo(0,4);
        c.quadraticCurveTo(6*side,3,6*side,11);
        c.quadraticCurveTo(0,9,0,4);
        c.fill();
      }
      c.restore();
    }
  }

  // Textured banks of fine mist. Their translucent lobes cross the ridge
  // at different rates. No scrolling of the underlying painting.
  function makeMist(scene) {
    const c=surface(360,100);
    const color=({night:"#a2baf4",dusk:"#ffcdba",dawn:"#ffdcdf"})[scene.phase] || "#f4fbff";
    for (let i=0;i<36;i++) {
      glow(c,43+(i*73%274),50+18*Math.sin(i*3.8),26+i*7%34,10+i*13%21,color,.46);
    }
    return c.canvas;
  }
  function atmosphere(c, scene, t, wind, flash) {
    const {phase,weather,mist} = scene;
    const night=phase==="night", fog=weather==="fog", storm=weather==="storm";
    if (mist) {
      for (let i=0;i<3;i++) {
        const f=mod(t*(storm ? .063:fog ? .024:.017)+i/3,1);
        const x=(i===1 && fog?1-f:f)*640-360;
        const y=(fog ? 228+i*29 : 64+i*53)+5*Math.sin(t*.4+i);
        c.globalAlpha=(fog ? .53:storm ? .19:.25)*(night ? .6:1);
        c.drawImage(mist,x,y,360,fog?71:99);
      }
      c.globalAlpha=1;
    }
    if (flash) glow(c,86,163,208,210,"#ded6ff",.52*flash);
    if (weather==="clear" && !night) {
      const x=phase==="dusk"?218:phase==="dawn"?29:135;
      glow(c,x+wind*13,211,154,120,"#ffe5ac",.12+.07*Math.sin(t*.55));
      // Narrow shafts travel across the fields as the treetop moves.
      glow(c,105+59*Math.sin(.36*t)+wind*21,303,85,32,"#fff0ac",.19);
    }
    if (night && (weather==="clear" || fog)) {
      for(let i=0;i<19;i++) {
        const a=Math.pow(.5+.5*Math.sin(t*(.67+i*.05)+i*2.35),3);
        glow(c,27+(i*71%190),91+(i*43%124),1.9,1.9,"#f0f8ff",a);
      }
    }
  }

  // Wing beats follow the rise and fall of the flock across the open sky.
  function flock(c, t) {
    const p=(mod(t,31)-3)/6.7;
    if (p<0 || p>1) return;
    c.lineWidth=1.2;
    c.strokeStyle="rgba(38,48,68,.79)";
    c.lineCap="round";
    for(let i=0;i<3;i++){
      const x=330*p-12-17*i, y=206-39*p+3*Math.sin(p*7+i)+9*i;
      const beat=4*Math.sin(t*(11+i*.32)+i), span=6-i*.65;
      c.beginPath(); c.moveTo(x-span,y-beat);
      c.quadraticCurveTo(x-span*.43,y-2,x,y);
      c.quadraticCurveTo(x+span*.43,y-2,x+span,y-beat);
      c.stroke();
    }
  }
  function seasonDetails(c, scene, t, wind) {
    const {season, weather, phase}=scene;
    if (phase==="night" && season!=="spring") {
      // The near window is lit on these paintings.
      glow(c,85,484,29,30,"#ffb349",.22+.14*Math.sin(.92*t+wind));
    }
    if (season==="winter" && weather==="clear") {
      // Cold air catching the light just above the ridge.
      glow(c,107+75*Math.sin(.27*t)+wind*11,244,99,15,"#d1ebff",.13+.05*Math.sin(t*.72));
    }
    if (weather==="snow") return;
    if (season==="summer" && (phase==="night" || phase==="dusk") &&
        (weather==="clear" || weather==="fog")) {
      for(let i=0;i<9;i++){
        const a=Math.pow(.5+.5*Math.sin(1.7*t+i*2.5),4);
        const x=18+i*28+14*Math.sin(.82*t+i), y=450+57*Math.sin(.41*t+2*i);
        glow(c,x,y,6,6,"#ffe965",.6*a);
        glow(c,x,y,2,2,"#ffffc3",a);
      }
    }
    const spring=season==="spring";
    if (!spring && season!=="autumn") return;
    const storm=weather==="storm";
    const count=storm?12:6;
    for(let i=0;i<count;i++){
      const progress=mod(t*(storm ? .137:.055)*(1+.09*(i%4))+i*.618,1);
      const x=217+(i*47%150)-progress*(storm?465:294)+
        26*Math.sin(progress*tau*2+i)+wind*24;
      const y=45+progress*522+7*Math.sin(progress*22+1.5*i);
      const size=(spring?3.4:5.8)*(.65+.2*(i%3));
      c.save();
      c.translate(x,y);
      c.rotate(t*(1.3+i*.16)+i);
      c.scale(.34+.66*Math.abs(Math.cos(t*2.7+i)),1);
      c.globalAlpha=phase==="night" ? .55:.88;
      c.fillStyle=spring ? (i%2?"#ffd9e2":"#fff7e7") : (i%2?"#e86c21":"#ffb631");
      c.beginPath(); c.moveTo(0,-size);
      c.quadraticCurveTo(size*1.05,0,0,size);
      c.quadraticCurveTo(-size,0,0,-size); c.fill();
      c.restore();
    }
  }

  // Each particle falls through a full cycle from above the window to
  // below the sill. Near flakes fall faster and drift farther than distant ones.
  function precipitation(c, scene, t, wind) {
    const snow=scene.weather==="snow", storm=scene.weather==="storm";
    const count=snow?105:storm?156:93;
    c.strokeStyle="#cbe5ff";
    c.fillStyle="#fffaff";
    c.lineCap="round";
    for (let i=0;i<count;i++) {
      const depth=.33+.67*(i*37%97)/97;
      const speed=(snow?56:storm?740:445)*(.5+depth);
      const y=mod(i*173.33+speed*t,620)-26;
      const drift=snow?17*wind+Math.sin(.9*t+i)*depth*26:
        -speed*t*(storm ? .47:.12)+wind*y*.035;
      const x=mod(i*97.81+drift,314)-22;
      c.globalAlpha=(snow ? .94:storm ? .62:.5)*depth;
      c.beginPath();
      if (snow) {
        c.arc(x,y,2.1*depth,0,tau);
        c.fill();
      } else {
        const len=(storm?25:16)*depth;
        c.lineWidth=.45+.65*depth;
        c.moveTo(x,y); c.lineTo(x+len*(storm ? .47:.12),y-len); c.stroke();
      }
    }
    c.globalAlpha=1;
    if (snow) return;
    // Beads on the glass hold, coalesce and accelerate, with a bright lip.
    for(let i=0;i<16;i++){
      const age=mod(t*(storm ? .22:.14)+i*.75488,1);
      const r=2.1*Math.sin(age*Math.PI), slide=Math.max(0,age-.42);
      const x=28+(i*61%211)+slide*Math.sin(19*age+i)*2.5;
      const y=115+(i*83%339)+slide*slide*350;
      c.fillStyle="#193c5952";
      c.beginPath(); c.ellipse(x,y,r,r*(1+slide*2),0,0,tau); c.fill();
      c.fillStyle="#e9faffbf";
      c.beginPath(); c.arc(x-r*.28,y+r*.48,r*.46,0,tau); c.fill();
    }
  }

  const view=surface();
  let active=null, pending=null, fade=null;

  function prepareSky(image,key) {
    const [season,weather,phase]=key.split("/");
    const scene={season,weather,phase,key};
    scene.sky=landscape(image,scene);
    scene.tips=tips(scene.sky,season);
    if (["cloud","fog","storm"].includes(weather)) scene.mist=makeMist(scene);
    return scene;
  }

  function prepare(image,key) {
    const scene=prepareSky(image,key);
    scene.interior=window.JadeBedroomLight?.prepare(backdrop,scene) || backdrop;
    scene.front=foreground(scene.interior);
    return scene;
  }

  function skyFrame(scene,t,wind,moving) {
    const {weather,phase}=scene;
    const flash=moving && weather==="storm" ? stormPulse(t) : 0;
    view.drawImage(scene.sky,0,0);
    if (moving) {
      atmosphere(view,scene,t,wind,flash);
      if (phase!=="night" && ["cloud","clear"].includes(weather)) flock(view,t);
      flutter(view,scene,t,wind);
      seasonDetails(view,scene,t,wind);
      if (["rain","storm","snow"].includes(weather)) precipitation(view,scene,t,wind);
    }
    return flash;
  }

  function paint(t, wind, reduced) {
    if (!active) return 0;
    const moving=t!==undefined && !reduced;
    if (!moving && active.still && !fade) return 0;
    active.still=!moving;
    const flash=skyFrame(active,t,wind,moving);
    view.drawImage(active.front,0,0);
    if (fade) out.drawImage(active.interior,0,0,layer.width,layer.height);
    out.drawImage(view.canvas,LEFT,TOP);
    if (fade) {
      const remaining=1-(performance.now()-fade.start)/900;
      if (remaining>0 && moving) {
        out.globalAlpha=remaining;
        out.drawImage(fade.image,0,0);
        out.globalAlpha=1;
      } else fade=null;
    }
    return flash;
  }

  function display(next) {
    const transition=active && next && room.dataset.portraitMotion==="active" &&
      !matchMedia("(prefers-reduced-motion: reduce)").matches;
    fade=null;
    if (transition) {
      const copy=surface(layer.width,layer.height);
      copy.drawImage(layer,0,0);
      fade={image:copy.canvas,start:performance.now()};
    }
    active=next;
    if (next) {
      if (transition) paint(0,0,false);
      else {
        out.drawImage(next.interior,0,0,layer.width,layer.height);
        paint();
      }
      layer.dataset.scene=next.key;
    } else {
      delete layer.dataset.scene;
      out.clearRect(0,0,layer.width,layer.height);
    }
    layer.hidden=!next;
    room.dispatchEvent(new Event("jade-exterior-changed"));
  }

  // Both side windows use the bedroom's weather painter. The canvas covers
  // only the window patch. Freeze it on demand or when the tab is hidden.
  const patch=document.getElementById("side-exterior");
  const sideOut=patch?.getContext("2d");
  const toggle=document.getElementById("portrait-motion-enabled");
  const staticRoom=document.getElementById("portrait-static-room");
  const calm=matchMedia("(prefers-reduced-motion: reduce)");
  let side=null, waiting=null, timer=null, crossfade=null;
  const mobileMotion=()=>!calm.matches && (toggle?.checked??true);
  function paintSide() {
    clearTimeout(timer);
    timer=null;
    if (!side || document.hidden || room.dataset.room!==side.room || room.dataset.arActive==="true") return;
    const moving=mobileMotion();
    const t=performance.now()/1000;
    const wind=Math.sin(t*.83)*.6+Math.sin(t*1.77)*.28;
    const flash=skyFrame(side,t,wind,moving);
    sideOut.clearRect(0,0,patch.width,patch.height);
    sideOut.save();
    sideOut.clip(side.clip);
    sideOut.drawImage(view.canvas,side.room==="kitchen"?17:28,12,180,548,0,0,180,558);
    if (moving && crossfade) {
      const remaining=1-(t-crossfade.at)/.85;
      if (remaining>0) {
        sideOut.globalAlpha=remaining;
        sideOut.drawImage(crossfade.canvas,0,0);
      } else crossfade=null;
    } else crossfade=null;
    sideOut.restore();
    const next=moving?"on":"off";
    if (room.dataset.sideMotion!==next) room.dataset.sideMotion=next;
    const pulse=flash>.02?(flash*.17).toFixed(2):"";
    if (room.style.getPropertyValue("--side-flash")!==pulse)
      room.style.setProperty("--side-flash",pulse);
    if (moving) timer=setTimeout(paintSide,side.weather==="clear"?120:84);
  }
  function hideSide() {
    clearTimeout(timer);
    side=null; timer=null; crossfade=null;
    patch.hidden=true;
    delete patch.dataset.scene;
    delete patch.dataset.room;
    delete room.dataset.sideMotion;
    room.style.removeProperty("--side-flash");
    room.dispatchEvent(new Event("jade-exterior-changed"));
  }
  async function syncSide() {
    if (!sideOut || !staticRoom) return;
    const name=room.dataset.room;
    const key=sideKey(room.dataset);
    if (waiting && (waiting.key!==key || waiting.room!==name)) {
      waiting.image.removeAttribute("src");
      waiting=null;
    }
    if (side && (!key || side.room!==name)) hideSide();
    if (!key || document.hidden || !staticRoom.complete || !staticRoom.naturalWidth) return;
    if (side?.key===key || waiting) return;
    const image=new Image();
    waiting={room:name,image,key};
    try {
      image.src="/assets/exterior/"+key+".webp";
      await image.decode();
      if (document.hidden || waiting?.image!==image || sideKey(room.dataset)!==key || room.dataset.room!==name) return;
      if (side && mobileMotion()) {
        const previous=surface(patch.width,patch.height);
        previous.drawImage(patch,0,0);
        crossfade={canvas:previous.canvas,at:performance.now()/1000};
      }
      side={...prepareSky(image,key),room:name,clip:new Path2D(sidePanes[name].join(" "))};
      paintSide();
      patch.dataset.scene=key;
      patch.dataset.room=name;
      patch.hidden=false;
      room.dispatchEvent(new Event("jade-exterior-changed"));
    } catch (error) {
      if (waiting?.image!==image) return;
      hideSide();
      console.warn("Room exterior unavailable:",name,key,error);
    } finally {
      if (waiting?.image===image) waiting=null;
    }
  }
  if (sideOut && staticRoom) {
    staticRoom.addEventListener("load",syncSide);
    toggle?.addEventListener("change",paintSide);
    calm.addEventListener?.("change",paintSide);
    document.addEventListener("visibilitychange",()=>{
      if (!document.hidden) void syncSide();
      paintSide();
    });
  }

  async function sync() {
    void syncSide();
    const key=windowKey(room.dataset);
    if (pending && pending.key!==key) {
      pending.image.removeAttribute("src");
      pending=null;
    }
    if (!key) {
      if (active) display(null);
      return;
    }
    if (active?.key===key || pending || !backdrop.naturalWidth || document.hidden) return;
    const image=new Image();
    pending={key,image};
    try {
      image.src="/assets/exterior/"+key+".webp";
      await image.decode();
      if (pending?.image!==image || windowKey(room.dataset)!==key) return;
      display(prepare(image,key));
    } catch (error) {
      if (pending?.image!==image) return;
      display(null);
      console.warn("Bedroom exterior unavailable:",key,error);
    } finally {
      if (pending?.image===image) pending=null;
    }
  }

  window.JadeBedroomExterior=Object.freeze({
    sync, paint,
    get scene() { return active; }
  });
  backdrop.addEventListener("load",sync);
  void sync();
})();
