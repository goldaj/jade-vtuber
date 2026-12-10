"use strict";
const assert=require("node:assert/strict");
const c=require("../src/jade_runtime/mobile_web/ar-lite-core.js");
const b=c.basis(0,65,0),p={x:0,z:0,height:1.25},o=c.optics(120,160);
assert.equal(c.HEIGHT,1.30);
assert.equal(c.basis(null,65,0),null);
const h=c.hit(b,p,o,.5,.5);
assert(h);
const q=c.project(b,p,o,{...h,y:0});
assert(Math.abs(q.x-.5)<1e-9&&Math.abs(q.y-.5)<1e-9);
assert.equal(c.hit(c.basis(0,90,0),p,o,.5,.5),null);
const crop=c.crop(1920,1080,360,640);
assert(Math.abs(crop.sw/crop.sh-360/640)<1e-8);
const pairs=[];
for(let x=-1;x<=1;x+=.5)for(let z=-2;z<=-1;z+=.5)
  pairs.push({next:{x,z},old:{x:.08+1.09*x,z:-.05+1.09*z}});
pairs.push({next:{x:1,z:1},old:{x:9,z:9}});
const f=c.fit(pairs);assert(f);assert(Math.abs(f.scale-1.09)<1e-8);assert(Math.abs(f.translation.x-.08)<1e-8);
assert.equal(c.fit(pairs.slice(0,7)),null);
const anchor=c.place(b,p,o);assert(Object.isFrozen(anchor));
const old=JSON.stringify(anchor);
assert.equal(c.faces(anchor,b,p,o).length,36);
c.faces(anchor,b,{x:.1,z:0,height:1.36},o);
assert.equal(JSON.stringify(anchor),old);
assert.notDeepEqual(c.place(b,p,o,.65,.6),anchor);
function frame(id,grey,basis=b){
  return {id,time:id*120,w:120,h:160,grey,basis,optics:o,heightMetres:1.25};
}
const tex=new Uint8Array(120*160);
let rng=123;for(let i=0;i<tex.length;i++){rng=(Math.imul(rng,1664525)+1013904223)>>>0;tex[i]=rng>>>24;}
const track=c.makeTracker();
assert.equal(track.observe(frame(0,new Uint8Array(tex.length))),null,"textureless image must not seed");
assert(track.observe(frame(1,tex)),"textured floor seeds");
const same=track.observe(frame(2,tex));
assert(same&&Math.abs(same.pose.x)<.01&&Math.abs(same.pose.z)<.01,"same scene remains fixed");
assert(track.pin(2),"registered frame can be protected");
assert.equal(track.observe(frame(3,new Uint8Array(tex.length))),null,"loss must not reset");
const recovered=track.observe(frame(4,tex));assert(recovered,"return to known reference");
assert(Math.abs(recovered.pose.height-1.25)<.02);
assert(track.keyCount<=4);assert(!track.pin(999));
console.log("AR Lite geometry, metric scale, static mesh, pin/loss/recovery OK");

/* Continuous synthetic floor: actual height changes while calibration stays 1.25m. */
function floor(x,z){
  const grid=.075,ix=Math.floor(x/grid),iz=Math.floor(z/grid),a=x/grid-ix,b=z/grid-iz;
  function v(i,j){let n=(Math.imul(i,374761393)+Math.imul(j,668265263))|0;n=Math.imul(n^(n>>>13),1274126177);return (n^(n>>>16))>>>24;}
  return (1-a)*(1-b)*v(ix,iz)+a*(1-b)*v(ix+1,iz)+(1-a)*b*v(ix,iz+1)+a*b*v(ix+1,iz+1);
}
function image(id,pose,basis){
  const w=120,h=160,optics=c.optics(w,h),f={id,time:id*120,w,h,optics,basis,heightMetres:1.25,grey:new Uint8Array(w*h)};
  for(let y=0;y<h;y++)for(let x=0;x<w;x++){
    const p=c.ground(f,x,y);
    f.grey[y*w+x]=p?floor(pose.x+p.x*pose.height/1.25,pose.z+p.z*pose.height/1.25):80;
  }
  return f;
}
const floorTracker=c.makeTracker(),initial=c.basis(0,60,0),raised=c.basis(3,62,0);
assert(floorTracker.observe(image(10,{x:0,z:0,height:1.25},initial)));
const up=floorTracker.observe(image(11,{x:.03,z:-.015,height:1.36},raised));
assert(up,"same floor with perspective and vertical motion is registered");
assert(Math.abs(up.pose.height-1.36)<.025,"11 cm vertical shift, estimated within 2.5 cm");
assert(Math.hypot(up.pose.x-.03,up.pose.z+.015)<.025,"horizontal shift within 2.5 cm");
const back=floorTracker.observe(image(12,{x:0,z:0,height:1.25},initial));
assert(back&&Math.abs(back.pose.height-1.25)<.02&&Math.hypot(back.pose.x,back.pose.z)<.02);
console.log("AR Lite V5 synthetic floor: vertical + horizontal + rotation and return passed");
