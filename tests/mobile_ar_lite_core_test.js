"use strict";
const assert=require("node:assert/strict");
const c=require("../src/jade_runtime/mobile_web/ar-lite-core.js");
const b=c.basis(0,65,0),p={x:0,z:0,height:1.25},o=c.optics(120,160);
assert.equal(c.HEIGHT,1.30);
const uniform = (r,g,b,a=255) => c.sampleAmbient(Uint8Array.from(Array(108).fill([r,g,b,a]).flat()),12,9);
assert.equal(uniform(0,0,0,0),null);
assert.equal(uniform(255,255,255).light,215);
assert.equal(uniform(0,0,0).light,24);
assert.equal(uniform(0,0,255).warmth,0,"a blue object is not the illuminant");
assert(uniform(162,145,128).warmth>0 && uniform(128,145,162).warmth<0);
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
assert.notDeepEqual(c.project(b,p,o,{...anchor,y:0}),c.project(b,{x:.1,z:0,height:1.36},o,{...anchor,y:0}));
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
assert(track.keyCount<=24);assert(!track.pin(999));
const unrelated=Uint8Array.from(tex,()=>{rng=(Math.imul(rng,1664525)+1013904223)>>>0;return rng>>>24;});
assert.equal(track.observe(frame(5,unrelated)),null,"an unrelated textured room must not register");
assert(track.observe(frame(6,tex)),"rejecting the foreign room keeps the floor map");
const tiles=Uint8Array.from(tex,(_,i)=>((Math.floor((i%120)/4)+Math.floor(Math.floor(i/120)/4))%2)*220);
const repeating=c.makeTracker();
assert(repeating.observe(frame(7,tiles)));
assert.equal(repeating.observe(frame(8,tiles)),null,"ambiguous repeating tiles must not provide a camera translation");
console.log("AR Lite geometry, metric scale, fixed feet, pin/loss/recovery OK");

/* Continuous synthetic floor: actual height changes while calibration stays 1.25m. */
function floor(x,z){
  const grid=.075,ix=Math.floor(x/grid),iz=Math.floor(z/grid),a=x/grid-ix,b=z/grid-iz;
  function v(i,j){let n=(Math.imul(i,374761393)+Math.imul(j,668265263))|0;n=Math.imul(n^(n>>>13),1274126177);return (n^(n>>>16))>>>24;}
  return (1-a)*(1-b)*v(ix,iz)+a*(1-b)*v(ix+1,iz)+(1-a)*b*v(ix,iz+1)+a*b*v(ix+1,iz+1);
}
function image(id,pose,basis,w=120,h=160){
  const optics=c.optics(w,h),f={id,time:id*120,w,h,optics,basis,heightMetres:1.25,grey:new Uint8Array(w*h)};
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

// Walk a full circle on a continuous, fixed floor, looking towards the statue.
// The input describes only camera pixels/orientation. The estimator never sees the true path.
const orbit=c.makeTracker(),radius=1.6,feet={x:0,z:-radius,y:0};
let worldAnchor,peakError=0,peakPixels=0,last;
for(let step=0;step<=90;step++){
  const degrees=step*4,theta=degrees*Math.PI/180;
  const pose={x:radius*Math.sin(theta),z:radius*(Math.cos(theta)-1),height:1.25};
  const basis=c.basis(degrees,55,0);
  const frame=image(100+step,pose,basis);
  const result=orbit.observe(frame);
  assert(result,"registered floor at "+degrees+" degrees");
  const trueFeet=c.project(basis,pose,frame.optics,feet);
  if(!worldAnchor){worldAnchor=c.place(basis,result.pose,frame.optics,trueFeet.x,trueFeet.y);assert(orbit.pin(frame.id));}
  const displayed=c.project(basis,result.pose,frame.optics,{...worldAnchor,y:0});
  peakError=Math.max(peakError,Math.hypot(result.pose.x-pose.x,result.pose.z-pose.z,result.pose.height-pose.height));
  peakPixels=Math.max(peakPixels,Math.hypot((displayed.x-trueFeet.x)*frame.w,(displayed.y-trueFeet.y)*frame.h));
  assert.equal(worldAnchor.yaw,0);
  last=result;
}
assert(peakError<.13,"peak 3D error "+peakError+" m");
assert(peakPixels<5,"projected sole error "+peakPixels+" px");
assert(Math.hypot(last.pose.x,last.pose.z,last.pose.height-1.25)<.04,"return to placement reference");
assert(orbit.keyCount<=24);
console.log("Full textured-floor orbit: 91 poses, max "+peakError.toFixed(3)+" m, soles "+peakPixels.toFixed(2)+" px at 120x160");

// With the phone rolled by 90 degrees, the display rotates its axes in the
// opposite direction. Pixel patches can be recovered in a transposed frame.
const rot=c.basis(0,55,0,90),portrait=c.basis(0,55,0);
assert.deepEqual(rot.right,portrait.up.map(v=>-v));assert.deepEqual(rot.up,portrait.right);
const acrossOrientation=c.makeTracker();
assert(acrossOrientation.observe(image(201,p,portrait)));
const afterRotate=acrossOrientation.observe(image(202,p,rot,160,120));
assert(afterRotate && Math.hypot(afterRotate.pose.x,afterRotate.pose.z,afterRotate.pose.height-p.height)<.03);

// A late Android camera frame may still show the previous direction. The owner
// has moved another 23 cm before a synchronized image becomes available.
const scene=require("./fixtures/ar-lite-camera.js")(),gapTracker=c.makeTracker();
let gapId=0;
function observeAt(angle,sensorAngle=angle){
  const {grey}=scene.frame(angle);
  const f={id:++gapId,time:gapId*150,w:scene.width,h:scene.height,grey,basis:c.basis(sensorAngle,60,0),
    optics:c.optics(scene.width,scene.height),heightMetres:scene.cameraHeight};
  return gapTracker.observe(f);
}
const startAngle=132,origin=scene.frame(startAngle);
for(let degrees=startAngle;degrees<=156;degrees+=3){
  assert(observeAt(degrees));const settled=observeAt(degrees);assert(settled);
  if(degrees===startAngle){
    const placement=c.place(c.basis(degrees,60,0),settled.pose,c.optics(scene.width,scene.height));
    assert(gapTracker.pin(gapId,placement));
  }
}
assert.equal(observeAt(156,159),null);assert.equal(observeAt(156,159),null);
const realigned=observeAt(162),truePose=scene.frame(162);
assert(realigned&&realigned.inliers>=8,"first aligned frame after the missed orbit step must resolve visually");
assert(Math.hypot(realigned.pose.x-(truePose.x-origin.x),realigned.pose.z-(truePose.z-origin.z))<.02);
for(let degrees=164;degrees<180;degrees+=2)assert(observeAt(degrees));
const standing=observeAt(180);assert(standing);
for(let i=0;i<12;i++){
  const observed=observeAt(180);
  assert(observed&&observed.inliers>=8,"continued visual confirmation while the phone is still");
  assert.deepEqual(observed.pose,standing.pose,"a stationary camera must not alternate between fits");
}
const creep=c.makeTracker(),towardsBack=c.basis(180,60,0);
assert(creep.observe(image(400,p,towardsBack)));assert(creep.observe(image(401,p,towardsBack)));
let moving;
for(let i=1;i<=30;i++)moving=creep.observe(image(401+i,{x:i*.001,z:0,height:p.height},towardsBack));
assert(moving&&Math.abs(moving.pose.x-.030)<.008,"successive 1 mm moves add up against a fixed visual reference");

// Video and orientation have independent clocks. Neither arrival order may
// register the wrong pose or poison the reference used for the next frame.
const asynchronous=c.makeTracker();
let sequence=0;
function sampleCamera(imageAngle,imuAngle){
  return asynchronous.observe({id:++sequence,time:sequence*120,w:scene.width,h:scene.height,
    grey:scene.frame(imageAngle).grey,basis:c.basis(imuAngle,60,0),optics:c.optics(scene.width,scene.height),
    heightMetres:scene.cameraHeight});
}
assert(sampleCamera(0,0));assert(sampleCamera(0,0));
assert(asynchronous.pin(sequence,c.place(c.basis(0,60,0),p,c.optics(scene.width,scene.height))));
assert.equal(sampleCamera(0,2),null);assert(asynchronous.waitingForVideo);
const pair2=sampleCamera(2,2);assert(pair2&&pair2.inliers>=8);assert(!asynchronous.waitingForVideo);
assert.equal(sampleCamera(4,2),null,"a frame leading the orientation must not become a reference");
const pair4=sampleCamera(4,4),position4=scene.frame(4);
assert(pair4&&pair4.inliers>=8&&Math.hypot(pair4.pose.x-position4.x,pair4.pose.z-position4.z)<.02);
