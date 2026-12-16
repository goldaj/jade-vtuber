/* AR extension contract, no actual camera or browser required. */
"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const core=require("../src/jade_runtime/mobile_web/ar-lite-core.js");
const js=fs.readFileSync("src/jade_runtime/mobile_web/ar-lite.js","utf8");
class Target{
  constructor(){this.events=new Map();this.dataset={};this.hidden=false;this.value="1.25";}
  addEventListener(name,fn){if(!this.events.has(name))this.events.set(name,new Set());this.events.get(name).add(fn);}
  removeEventListener(name,fn){this.events.get(name)?.delete(fn);}
  dispatchEvent(event){for(const fn of [...(this.events.get(event.type)||[])])fn(event);}
  fire(type,extra={}){this.dispatchEvent({type,...extra});}
  setAttribute(name,value){this[name]=value;}
}
const ctx={clearRect(){},drawImage(){},getImageData(x,y,w,h){return {data:new Uint8ClampedArray(w*h*4)};},
  beginPath(){},moveTo(){},lineTo(){},closePath(){},fill(){},stroke(){}};
function canvas(){return Object.assign(new Target(),{width:360,height:640,getContext:()=>ctx,after(layer){this.layer=layer;},remove(){this.removed=true;},getBoundingClientRect:()=>({width:360,height:640,left:0,top:0})});}
const ids={};for(const id of ["ar-lite-toggle","ar-lite-stage","ar-lite-video","ar-lite-status","ar-lite-replace","ar-lite-height","ar-lite-height-value","ar-lite-error"])ids[id]=new Target();
ids["ar-lite-canvas"]=canvas();ids["ar-lite-canvas"].dataset.modelUrl="/assets/jade-provisional.glb";
const video=ids["ar-lite-video"];
Object.assign(video,{srcObject:null,videoWidth:360,videoHeight:640,readyState:2,currentTime:0,pause(){},play:async()=>{}});
const room=new Target(),shell=new Target();shell.dataset.view="home";shell.classList={contains:()=>false};
const document=new Target();document.getElementById=id=>ids[id]||null;document.querySelector=q=>q===".room"?room:shell;document.createElement=()=>canvas();
const window=new Target();Object.assign(window,{JadeARLiteCore:core,isSecureContext:true,DeviceOrientationEvent:{},DeviceMotionEvent:{},Worker:function(){},screen:{orientation:{angle:0}},devicePixelRatio:1});
let now=1000,rafId=0,timerId=0,requests=[],workers=[],rafs=new Map(),timers=new Map();
class Worker{
  constructor(url){assert.equal(url,"/assets/ar-lite-worker.js");this.messages=[];workers.push(this);}
  postMessage(data){this.messages.push(data);}
  terminate(){this.terminated=true;}
  receive(data){this.onmessage?.({data});}
}
const navigator={mediaDevices:{getUserMedia:constraints=>new Promise((resolve,reject)=>requests.push({constraints,resolve,reject}))}};
const frame=(elapsed=120)=>{now+=elapsed;const callbacks=[...rafs.values()];rafs.clear();for(const f of callbacks)f(now);};
let load=async()=>{},views=[],shown=true,acknowledged=[],visibilityChanges=[];
window.JadeAvatar={arMotionState:{clip:"Playful_A",sequence:2},arFrameRendered:id=>acknowledged.push(id)};
room.addEventListener("jade-ar-visibility",()=>visibilityChanges.push(window.JadeARLite.visible));
const renderer={createARView:(layer,options)=>{
  const view={layer,options,states:[],frames:[],async load(request){assert.equal(request.url,ids["ar-lite-canvas"].dataset.modelUrl);this.signal=request.signal;await load();},
    setAvatarState(state){this.states.push(state);},render(data){this.frames.push(data);return shown;},dispose(){this.disposed=true;}};
  views.push(view);return view;
}};
const env={window,document,navigator,Worker,AbortController,renderer,Event:class{constructor(type){this.type=type;}},performance:{now:()=>now},
  requestAnimationFrame:fn=>{rafs.set(++rafId,fn);return rafId;},cancelAnimationFrame:id=>rafs.delete(id),
  setTimeout:fn=>{timers.set(++timerId,fn);return timerId;},clearTimeout:id=>timers.delete(id)};
// Keep the real controller running in the VM. Chromium integration separately
// imports the bundled WebGL renderer through the actual public asset route.
vm.runInNewContext(js.replace('import("/assets/ar-lite-renderer.js")','Promise.resolve(renderer)'),env);
const flush=()=>new Promise(resolve=>setImmediate(resolve));
const button=ids["ar-lite-toggle"],ar=window.JadeARLite;
function stream(){const track=new Target();track.stop=()=>{track.stopped=true;};return {track,getTracks:()=>[track],getVideoTracks:()=>[track]};}
function orientation(){window.fire("deviceorientation",{alpha:0,beta:65,gamma:0});}
function tap(x,y){const e={pointerId:1,isPrimary:true,button:0,clientX:x,clientY:y};ids["ar-lite-canvas"].fire("pointerdown",e);ids["ar-lite-canvas"].fire("pointerup",e);}
(async()=>{
  assert.equal(ar.phase,"off");assert.equal(requests.length,0);
  button.fire("click");assert.equal(ar.phase,"starting");assert.equal(requests.length,1);
  assert.equal(requests[0].constraints.audio,false);assert.equal(requests[0].constraints.video.facingMode.exact,"environment");
  button.fire("click");const late=stream();requests[0].resolve(late);await flush();
  assert(late.track.stopped,"cancelled camera grant is released");assert.equal(ar.phase,"off");
  button.fire("click");const live=stream();requests[1].resolve(live);await flush();
  assert(ar.active);assert.equal(room.dataset.arActive,"true");assert.equal(video.srcObject,live);assert.equal(workers.length,1);
  const worker=workers[0];orientation();video.currentTime=1;frame();
  const first=worker.messages.find(x=>x.kind==="frame");assert(first);
  worker.receive({kind:"result",id:first.frame.id,result:{pose:{x:0,z:0,height:1.25},inliers:20,keys:1}});
  orientation();frame();
  assert(worker.messages.some(x=>x.kind==="pin"&&x.id===first.frame.id),"centre placement pins displayed frame");
  const firstView = views[0];
  const rendered = firstView.frames.length;
  frame(6);
  assert.equal(firstView.frames.length,rendered,"display bursts do not redraw an unchanged frame");
  video.currentTime=2;orientation();frame();
  const second=worker.messages.filter(x=>x.kind==="frame").at(-1);assert.notEqual(first.frame.id,second.frame.id);
  worker.receive({kind:"result",id:second.frame.id,result:{pose:{x:.08,z:0,height:1.25},inliers:18,keys:1}});
  tap(200,380);
  assert.equal(worker.messages.filter(x=>x.kind==="pin").at(-1).id,first.frame.id);
  const view=views[0],placed=JSON.stringify(ar.placement.anchor);
  orientation();video.currentTime=2.5;frame();
  assert.equal(ar.visible,true);assert.equal(view.states.at(-1),window.JadeAvatar.arMotionState);assert(acknowledged.includes(2));
  assert.equal(JSON.stringify(ar.placement.anchor),placed);
  const delayed=worker.messages.filter(x=>x.kind==="frame").at(-1);
  worker.receive({kind:"result",id:delayed.frame.id,result:null,waitingForVideo:true});
  window.fire("deviceorientation",{alpha:9,beta:65,gamma:0});frame(30);
  assert(ar.placement.tracking);assert.deepEqual(view.frames.at(-1).basis,core.basis(0,65,0,0));
  frame(65);assert(!ar.placement.tracking&&ar.visible,"late video may only hold its paired view for 200 ms");
  video.currentTime=3;frame();
  const third=worker.messages.filter(x=>x.kind==="frame").at(-1);
  worker.receive({kind:"result",id:third.frame.id,result:null});
  const latestPosition=JSON.stringify(ar.placement.pose),frameCount=view.frames.length;
  window.fire("deviceorientation",{alpha:12,beta:65,gamma:1});frame();
  assert(view.frames.length>frameCount&&ar.visible,"model still drawn after optical tracking loss");
  assert.equal(JSON.stringify(ar.placement.anchor),placed);assert.equal(JSON.stringify(ar.placement.pose),latestPosition);
  assert.deepEqual(view.frames.at(-1).basis,core.basis(12,65,1,0));assert.equal(ar.placement.tracking,false);
  shown=false;frame();assert.equal(ar.visible,false);shown=true;
  const lateAck=acknowledged.length;frame();assert.equal(ar.visible,true);assert(acknowledged.length>lateAck);
  ids["ar-lite-height"].value="1.60";ids["ar-lite-height"].fire("change");
  assert.equal(JSON.stringify(ar.placement.anchor),placed,"calibration changes only on deliberate replacement");
  video.currentTime=4;orientation();frame();
  const fourth=worker.messages.filter(x=>x.kind==="frame").at(-1);
  worker.receive({kind:"result",id:fourth.frame.id,result:{pose:{x:.08,z:0,height:1.25},inliers:18,keys:1}});
  frame();assert(ar.placement.tracking&&ar.visible);assert.equal(JSON.stringify(ar.placement.anchor),placed);
  document.hidden=true;document.fire("visibilitychange");
  assert(live.track.stopped);assert(worker.terminated);assert(!ar.active);assert.equal(video.srcObject,null);assert.equal(rafs.size,0);
  assert(view.disposed&&view.signal.aborted&&view.layer.removed);assert(!ar.visible);
  assert(visibilityChanges.includes(true)&&visibilityChanges.at(-1)===false);assert(!("arActive" in room.dataset));
  document.hidden=false;button.fire("click");requests[2].reject(new Error("denied"));await flush();
  assert.equal(ar.phase,"off");assert(!ids["ar-lite-error"].hidden);
  button.fire("click");const resumed=stream();requests[3].resolve(resumed);await flush();
  orientation();video.currentTime=5;frame();
  const resumedWorker=workers.at(-1),candidate=resumedWorker.messages.find(x=>x.kind==="frame");
  resumedWorker.receive({kind:"result",id:candidate.frame.id,result:{pose:{x:0,z:0,height:1.60},inliers:0,keys:1}});
  frame();assert.equal(ar.placement,null,"no silent placement in a new room coordinate system on resume");
  tap(160,400);frame();assert(ar.visible&&ar.placement);ar.stop();
  let resolveLoad;load=()=>new Promise(resolve=>{resolveLoad=resolve;});
  button.fire("click");const interrupted=stream();requests[4].resolve(interrupted);await flush();
  assert.equal(ar.phase,"starting");button.fire("click");const cancelledView=views.at(-1);
  assert(interrupted.track.stopped&&cancelledView.disposed&&cancelledView.signal.aborted);resolveLoad();await flush();
  assert.equal(ar.phase,"off");assert.equal(rafs.size,0);
  load=async()=>{throw Error("model unavailable");};button.fire("click");const unavailable=stream();requests[5].resolve(unavailable);await flush();
  assert.equal(ar.phase,"off");assert(unavailable.track.stopped&&views.at(-1).disposed);
  assert.match(ids["ar-lite-error"].textContent,/3D de Jade/);
  let nextVideoFrame=null,videoCallback=0,cancelledVideoFrame=false;load=async()=>{};
  video.requestVideoFrameCallback=fn=>{nextVideoFrame=fn;return ++videoCallback;};
  video.cancelVideoFrameCallback=id=>{assert.equal(id,videoCallback);cancelledVideoFrame=true;};
  button.fire("click");requests[6].resolve(stream());await flush();
  assert.equal(window.events.get("devicemotion").size,1);
  const exposure=now;orientation();
  const upright=core.basis(0,65,0);
  window.fire("devicemotion",{acceleration:{x:null,y:null,z:null},timeStamp:now-5});
  // Physical axes carry gravity even for a pitched device. Do not feed g into scale estimation.
  window.fire("devicemotion",{accelerationIncludingGravity:{
    x:0,y:9.80665*upright.up[1],z:9.80665*upright.back[1]},timeStamp:now-2});
  window.fire("devicemotion",{acceleration:{x:1,y:0,z:0},timeStamp:exposure});
  now+=35;
  window.fire("devicemotion",{acceleration:{x:2,y:0,z:0},timeStamp:now});
  window.fire("deviceorientation",{alpha:14,beta:65,gamma:1,timeStamp:now});
  nextVideoFrame(now,{mediaTime:7,captureTime:exposure,presentationTime:now-5});
  const captured=workers.at(-1).messages.find(x=>x.kind==="frame").frame;
  assert.equal(captured.time,exposure);assert.deepEqual(captured.basis,core.basis(0,65,0));
  assert.equal(captured.candidates,undefined,"a hardware exposure timestamp takes precedence");
  assert.equal(captured.motion.length,2,"exclude missing values and samples later than exposure");
  assert(Math.hypot(...captured.motion[0].a)<1e-6);
  assert.deepEqual(Array.from(captured.motion[1].a),[1,0,0]);
  ar.stop();assert(cancelledVideoFrame);
  assert.equal(window.events.get("deviceorientation").size,0);
  assert.equal(window.events.get("devicemotion").size,0);
  // No motion permission or linear acceleration must be required.
  delete window.DeviceMotionEvent;
  button.fire("click");requests[7].resolve(stream());await flush();
  orientation();now+=80;
  window.fire("deviceorientation",{alpha:12,beta:65,gamma:1,timeStamp:now});
  nextVideoFrame(now,{mediaTime:8,presentationTime:now});
  const optical=workers.at(-1).messages.find(x=>x.kind==="frame").frame;
  assert.equal(optical.motion.length,0);
  assert.deepEqual(optical.basis,core.basis(12,65,1));
  assert.deepEqual(optical.candidates[4],core.basis(0,65,0));
  workers.at(-1).receive({kind:"result",id:optical.id,result:{pose:{x:0,z:0,height:1.60},inliers:29,lag:4}});
  frame(15);tap(180,420);frame(15);
  assert.deepEqual(views.at(-1).frames.at(-1).basis,core.basis(0,65,0),"render with the attitude chosen for this image");
  assert(Math.abs(ar.placement.anchor.x)<1e-8,"touch must use the same matched attitude as the preview");
  ar.stop();assert.equal(window.events.get("devicemotion").size,0);
  console.log("AR lifecycle: fixed and deliberate placement, optical loss/recovery, motion acknowledgements, new origin after lock, denied/cancelled camera and model load passed");
})().catch(error=>{console.error(error);process.exitCode=1;});
