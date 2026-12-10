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
function canvas(){return Object.assign(new Target(),{width:360,height:640,getContext:()=>ctx,getBoundingClientRect:()=>({width:360,height:640,left:0,top:0})});}
const ids={};for(const id of ["ar-lite-toggle","ar-lite-stage","ar-lite-video","ar-lite-status","ar-lite-replace","ar-lite-height","ar-lite-height-value","ar-lite-error"])ids[id]=new Target();
ids["ar-lite-canvas"]=canvas();
const video=ids["ar-lite-video"];
Object.assign(video,{srcObject:null,videoWidth:360,videoHeight:640,readyState:2,currentTime:0,pause(){},play:async()=>{}});
const room=new Target(),shell=new Target();shell.dataset.view="home";shell.classList={contains:()=>false};
const document=new Target();document.getElementById=id=>ids[id]||null;document.querySelector=q=>q===".room"?room:shell;document.createElement=()=>canvas();
const window=new Target();Object.assign(window,{JadeARLiteCore:core,isSecureContext:true,DeviceOrientationEvent:{},Worker:function(){},screen:{orientation:{angle:0}},devicePixelRatio:1});
let now=1000,rafId=0,timerId=0,requests=[],workers=[],rafs=new Map(),timers=new Map();
class Worker{
  constructor(url){assert.equal(url,"/assets/ar-lite-worker.js");this.messages=[];workers.push(this);}
  postMessage(data){this.messages.push(data);}
  terminate(){this.terminated=true;}
  receive(data){this.onmessage?.({data});}
}
const navigator={mediaDevices:{getUserMedia:constraints=>new Promise((resolve,reject)=>requests.push({constraints,resolve,reject}))}};
const frame=()=>{now+=120;const callbacks=[...rafs.values()];rafs.clear();for(const f of callbacks)f(now);};
const env={window,document,navigator,Worker,Event:class{constructor(type){this.type=type;}},performance:{now:()=>now},
  requestAnimationFrame:fn=>{rafs.set(++rafId,fn);return rafId;},cancelAnimationFrame:id=>rafs.delete(id),
  setTimeout:fn=>{timers.set(++timerId,fn);return timerId;},clearTimeout:id=>timers.delete(id)};
vm.runInNewContext(js,env);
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
  video.currentTime=2;orientation();frame();
  const second=worker.messages.filter(x=>x.kind==="frame").at(-1);assert.notEqual(first.frame.id,second.frame.id);
  worker.receive({kind:"result",id:second.frame.id,result:{pose:{x:.08,z:0,height:1.25},inliers:18,keys:1}});
  tap(200,380);
  assert.equal(worker.messages.filter(x=>x.kind==="pin").at(-1).id,first.frame.id);
  document.hidden=true;document.fire("visibilitychange");
  assert(live.track.stopped);assert(worker.terminated);assert(!ar.active);assert.equal(video.srcObject,null);assert.equal(rafs.size,0);
  assert(!("arActive" in room.dataset));
  document.hidden=false;button.fire("click");requests[2].reject(new Error("denied"));await flush();
  assert.equal(ar.phase,"off");assert(!ids["ar-lite-error"].hidden);
  console.log("AR Lite lifecycle: OFF, late grants, local rear camera, displayed-frame placement, background and refusal passed");
})().catch(error=>{console.error(error);process.exitCode=1;});
