/* r21-only intention contract and scheduling, with an inert Cubism adapter.
 * This exercises avatar.js; it is not a visual acceptance of the native rig.
 * Run from the full checkout: the private publication preview deliberately
 * excludes this script and jade-modeling, and does not invoke it in its suite.
 */
"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const {EventEmitter} = require("node:events");
const root = path.join(__dirname, "..");
const web = path.join(root, "src/jade_runtime/mobile_web");
const source = fs.readFileSync(path.join(web, "avatar.js"), "utf8");
const palette = JSON.parse(fs.readFileSync(path.join(web, "intent-visuals.json"), "utf8"));
const bundle = path.join(root, "jade-modeling/assets/live2d/r21_professional_art/livraison/Jade_r21_v45_1/Jade_r21_v45");
const manifest = JSON.parse(fs.readFileSync(path.join(bundle, "Jade_r21_mobile.model3.json"), "utf8"));
const groups = ["Neutral", "Playful", "Excited", "Curious", "Tender", "Reassuring", "Serious", "Sad", "Angry", "Surprised"];
async function flush() { for (let n = 0; n < 25; n++) await Promise.resolve(); }
function deferred() { let resolve; const promise = new Promise(done => { resolve = done; }); return {promise, resolve}; }
function point(x = 0, y = x) { return {x,y,set(a,b = a){this.x=a;this.y=b;}}; }
class Element extends EventEmitter {
  constructor() {
    super(); this.dataset={};this.children=[];this.isConnected=true;this.textContent="";
    const classes = new Set();
    this.classList={add:x=>classes.add(x),remove:x=>classes.delete(x),contains:x=>classes.has(x),
      toggle(x,on){if(on)classes.add(x);else classes.delete(x);}};
  }
  addEventListener(type, callback) { this.on(type, callback); }
  dispatchEvent(event) { this.emit(event.type, event); }
  appendChild(child) { this.children.push(child); child.parentElement=this; }
  getClientRects() { return [{}]; }
}
class Display {
  constructor(width=3840,height=5000) {
    this.naturalWidth=width;this.naturalHeight=height;
    this.scale=point(1);this.position=point();this.anchor=point();this.children=[];
  }
  get width() { return this.naturalWidth * this.scale.x; }
  get height() { return this.naturalHeight * this.scale.y; }
  addChild(child) { this.children.push(child);child.parent=this; }
  removeChild(child) { this.children=this.children.filter(item=>item!==child);child.parent=null; }
  destroy() { this.parent?.removeChild(this); }
}
async function client({enabled=true,nativeFace=false,voluntary=false} = {}) {
  const target=new Element(), room=new Element(), shell=new Element(), mood=new Element();
  target.clientWidth=393;target.clientHeight=873;
  room.dataset.room="bedroom";shell.dataset.view="home";
  const document=new Element();document.hidden=false;
  const elements={"avatar-container":target,"avatar-fallback":new Element(),"avatar-state":new Element(),"mood-line":mood};
  document.getElementById=id=>elements[id];
  document.querySelector=selector=>({".room":room,".shell":shell})[selector]||null;
  const profile={id:"next",label:"Jade r21",available:true,manifestUrl:"/models/next/Jade.model3.json",
    presentation:"full",classicIntents:false,idleMotion:"Idle"};
  let now=0,variant=0,draws=0,timerId=0;
  const timers=new Map(),models=[],warnings=[];
  // Sample the pilot files at their authored keyforms. The production SDK
  // handles the cubic interpolation between these keys in the rendered check.
  class CubismMotionQueueManager {
    startMotion(motion){this.motion=motion;motion.owner.accents.push(motion.File);}
    doUpdateMotion(channels,time){
      this.epoch ??= time;
      const age = time - this.epoch;
      this.motion.updateParameters(channels,age);
      this.done = age >= this.motion.duration;
      return true;
    }
    isFinished(){return this.done;}
    release(){this.motion=null;}
  }
  class Application {
    constructor(){this.view=new Element();this.stage=new Display();this.renderer={resize(){}};
      this.ticker={running:false,start(){this.running=true;},stop(){this.running=false;},add(){}};}
  }
  const window=new Element();
  Object.assign(window,{PIXI:{Application,Container:Display,UPDATE_PRIORITY:{LOW:-50},live2d:{MotionPriority:{IDLE:1},CubismMotionQueueManager}},
    Live2DCubismCore:{},devicePixelRatio:1,
    JadeModelCatalog:{defaultId:"next",ready:Promise.resolve([profile]),get:id=>id==="next"?profile:null},
    JadeAvatarModelLoader:{async load(selected) {
      assert.equal(selected.id,"next","this campaign must never load r20");
      const model=new Display(),values=new Map();
      model.motions=[];model.accents=[];model.loads=[];model.blink=1;model.values=values;
      const parameterIds = ["ParamAngleX", "ParamAngleY", "ParamAngleZ", "ParamBreath",
        "ParamJadeEarFollowL", "ParamJadeEarFollowR"];
      const nativeIds=nativeFace ? ["ParamJadeEarFoldL","ParamJadeEarFoldR","ParamJadeRefusalLidL","ParamJadeRefusalLidR"] : [];
      if(voluntary)nativeIds.push("ParamAngleX","ParamEyeBallX","ParamAngleY","ParamAngleZ",
        "ParamBodyAngleZ","ParamJadeIdleLean","ParamJadeArmFollow");
      const core={getDrawableRenderOrders:()=>[0],getParameterValueById:id=>values.get(id)??0,
        getModel:()=>({parameters:{ids:nativeIds}}),
        getParameterIndex:id=>parameterIds.includes(id)?parameterIds.indexOf(id):parameterIds.length,
        getParameterCount:()=>parameterIds.length,
        getParameterDefaultValue:i=>parameterIds[i] === "ParamBreath" ? .43 : 0,
        getParameterValueByIndex:i=>values.get(parameterIds[i])??0,
        setParameterValueByIndex:(i,value)=>values.set(parameterIds[i],value),
        setParameterValueById(id,value,weight=1){values.set(id,(values.get(id)??0)*(1-weight)+value*weight);},
        addParameterValueById(id,value,weight=1){values.set(id,(values.get(id)??0)+value*weight);},
        multiplyParameterValueById(id,value,weight=1){values.set(id,(values.get(id)??0)*(1+(value-1)*weight));}};
      model.internalModel=Object.assign(new EventEmitter(),{coreModel:core,
        eyeBlink:{updateParameters(){values.set("ParamEyeLOpen",model.blink);values.set("ParamEyeROpen",model.blink);}},
        motionManager:Object.assign(new EventEmitter(),{loadMotion(group,index){
          model.loads.push([group,index]);
          const entry=manifest.FileReferences.Motions[group]?.[index];
          if(!entry?.File.startsWith("mobile/Jade_")) return Promise.resolve(entry||null);
          const json=JSON.parse(fs.readFileSync(path.join(bundle,entry.File),"utf8"));
          return Promise.resolve({...entry,owner:model,duration:json.Meta.Duration,getDuration:()=>json.Meta.Duration,updateParameters(channels,age){
            for(const {Id,Segments} of json.Curves){
              let value=Segments[1];
              for(let i=2;i<Segments.length && Segments[i+5]<=age+.00001;i+=7){
                assert.equal(Segments[i],1);value=Segments[i+6];
              }
              channels.setParameterValueByIndex(channels.getParameterIndex(Id),value);
            }
          }});
        }})});
      model.motion=(group,index,priority)=>{model.motions.push({group,index,priority});return Promise.resolve();};
      model.frame=(inputs={},idleAngles={})=>{
        values.clear();values.set("ParamBreath",.43);
        for(const [id,value] of Object.entries(inputs))values.set(id,value);
        model.internalModel.emit("beforeMotionUpdate");
        for(const [id,value] of Object.entries(idleAngles))core.addParameterValueById(id,value);
        model.internalModel.emit("afterMotionUpdate");
        model.internalModel.emit("beforeModelUpdate");
        return Object.fromEntries(values);
      };
      models.push(model);return {model,dispose:()=>model.destroy()};
    }}});
  const context={window,document,Event:class {constructor(type){this.type=type;}},
    console:{warn:(...args)=>warnings.push(args)},
    fetch:async()=>({ok:true,json:async()=>({...palette,enabled})}),
    ResizeObserver:class {observe(){}},IntersectionObserver:class {observe(){}},
    performance:{now:()=>now},Math:Object.assign(Object.create(Math),{random(){draws++;return variant? .8:.2;}}),
    setTimeout(callback,delay){const id=++timerId;timers.set(id,{callback,delay});return id;},
    clearTimeout:id=>timers.delete(id)};
  vm.runInNewContext(source,context,{filename:"avatar.js"});await flush();
  assert.equal(window.JadeAvatar.state.status,"ready",JSON.stringify(warnings));
  return {window,avatar:window.JadeAvatar,model:models[0],models,room,shell,target,mood,
    advance(ms){now+=ms;},variant(value){variant=value;},get draws(){return draws;},
    run(delay){for(const [id,timer] of [...timers])if(timer.delay===delay){timers.delete(id);timer.callback();}},
    hide(value){document.hidden=value;document.emit("visibilitychange");}};
}

(async()=>{
  const session=await client({nativeFace:true});const {avatar,model}=session;
  assert.equal(session.models.length,1);
  assert.deepEqual(Object.keys(palette.intents),groups.map(group=>group.toLowerCase()));
  const signatures=new Map();
  const heldChannels=["ParamMouthForm","ParamEyeLOpen","ParamEyeROpen","ParamBrowLY","ParamBrowRY",
    "ParamBrowLAngle","ParamBrowRAngle","ParamJadeEarFollowL","ParamJadeEarFollowR",
    "ParamJadeEarFoldL","ParamJadeEarFoldR","ParamJadeRefusalLidL","ParamJadeRefusalLidR"];
  for(const group of groups) {
    const files=manifest.FileReferences.Motions[group];
    assert.equal(files?.length,2,`${group}: the served r21 manifest must provide A and B`);
    for(const file of files)assert(fs.existsSync(path.join(bundle,file.File)),`${group}: missing exported motion`);
    for(let variant=0;variant<2;variant++) {
      session.variant(variant);avatar.setMouth(0);
      const before=model.motions.length,accents=model.accents.length;
      assert.equal(avatar.setIntent(group.toLowerCase(),{deferMotion:true}),true);
      session.advance(200);model.frame();
      assert.equal(model.motions.length,before);
      avatar.startReplyMotion(200);session.run(200);await flush();
      assert.equal(model.accents.at(-1),files[variant].File);
      assert.equal(model.motions.length,before,"Idle remains the only full-body motion");
      avatar.setSpeaking(true);avatar.setMouth(.67);
      model.frame();
      for(const dt of [140,240,310,420,670,550,3000]) {
        session.advance(dt);
        const pose=model.frame();
        assert(Math.abs(pose.ParamMouthOpenY-.67)<1e-8,"speech drives the jaw throughout each gesture");
        assert.equal(pose.ParamBodyAngleX,undefined);
      }
      const late=model.frame();
      const held=heldChannels.map(id=>late[id]);
      assert(late.ParamEyeLOpen>.65 && late.ParamEyeROpen>.65,`${group}: a brief blink or wink must reopen`);
      session.advance(8000);
      const later=model.frame();
      assert.deepEqual(heldChannels.map(id=>later[id]),held,`${group}: hold the pose throughout a long reply`);
      signatures.set(files[variant].File,JSON.stringify(held));
      model.blink=0;const closed=model.frame();
      assert.equal(closed.ParamEyeLOpen,0);assert.equal(closed.ParamEyeROpen,0);
      assert(Math.abs(closed.ParamMouthOpenY-.67)<1e-8);
      model.blink=1;avatar.setMouth(0);const hold=model.frame();
      avatar.setSpeaking(false);avatar.setMouth(0);avatar.finishReply(true);
      session.advance(450);const pause=model.frame();
      assert.equal(pause.ParamMouthForm,hold.ParamMouthForm,`${group}: the audio gap keeps its expression`);
      avatar.setSpeaking(true);avatar.startReplyMotion();session.run(600);await flush();
      assert.equal(model.motions.length+model.accents.length,before+accents+1,
        `${group}: a new PCM fragment must not replay the gesture`);
      avatar.setSpeaking(false);avatar.finishReply(true);session.advance(600);session.run(600);
      if (group==="Curious" && variant===0) {
        const beginning=model.frame();
        assert(beginning.ParamJadeEarFoldR<-.80 && Math.abs(beginning.ParamJadeEarFoldL)<.001,
          "the display-left ear stays up until the real exit");
        session.advance(230);
        const exchange=model.frame();
        assert(Math.abs(exchange.ParamJadeEarFoldR)<.001 && Math.abs(exchange.ParamJadeEarFoldL)<.001,
          "the first ear reaches rest before the second rises");
        session.advance(250);
        const ending=model.frame();
        assert(ending.ParamJadeEarFoldL<-.80 && Math.abs(ending.ParamJadeEarFoldR)<.001,
          "only the display-right ear is raised at the end");
        session.advance(220);session.run(700);
      } else {
        session.advance(220);session.run(220);
      }
      const idle=model.frame();
      assert.equal(idle.ParamMouthOpenY,0);
      assert.equal(idle.ParamMouthForm,undefined,"the finished face releases its held shape");
      assert.equal(idle.ParamEyeLOpen,1);assert.equal(idle.ParamEyeROpen,1);
    }
  }
  assert.equal(session.draws,20,"one random draw per reply regardless of the intention");
  // An independent draw allows natural repeats, including for previous pilots.
  const automatic = await client({nativeFace:true});
  for (const group of groups) {
    for (const index of [0,0,1,1]) {
      automatic.variant(index);
      automatic.avatar.setIntent(group.toLowerCase());
      await flush();
      automatic.model.frame();
      assert.equal(automatic.model.accents.at(-1),manifest.FileReferences.Motions[group][index].File);
      automatic.avatar.resetIntent();
    }
  }
  assert.equal(automatic.draws,40,"repeated cues still draw each time");
  assert.equal(new Set(signatures.values()).size,20,"all A/B faces have distinct held poses");

  // The retimed channels still show their gesture through the middle beat.
  const timing=await client({nativeFace:true});
  const middleBeats=[
    ["neutral","A",pose=>pose.ParamEyeBallX>.85],
    ["playful","A",pose=>pose.ParamAngleZ>6],
    ["playful","B",pose=>pose.ParamEyeBallX<-.80],
    ["curious","B",pose=>pose.ParamJadeEarFoldL>.60 && pose.ParamJadeEarFoldR>.60 &&
      pose.ParamBrowLY>.50 && pose.ParamBrowRY<-.10 && pose.ParamMouthForm<-.40],
    ["tender","A",pose=>pose.ParamAngleZ>6 && pose.ParamJadeEarFoldL>.40 && pose.ParamMouthForm>.25],
    ["tender","B",pose=>pose.ParamEyeBallY<-.50 && pose.ParamEyeLOpen<.79 &&
      pose.ParamBrowLY>.20 && pose.ParamJadeEarFoldR<-.40],
    ["reassuring","A",pose=>pose.ParamAngleY< -6 && pose.ParamEyeLOpen<.85 &&
      pose.ParamBrowLY>.16 && pose.ParamJadeEarFoldL>.48],
    ["reassuring","B",pose=>pose.ParamEyeLOpen<.87 && pose.ParamEyeROpen<.87],
    ["serious","B",pose=>pose.ParamJadeEarFoldL>.33 && pose.ParamJadeEarFoldR>.33],
    ["angry","A",pose=>pose.ParamJadeEarFoldL<-.90 && pose.ParamJadeEarFoldR<-.90],
    ["surprised","A",pose=>pose.ParamJadeEarTwitchL>.95 && pose.ParamJadeEarFoldL<-.94],
    ["surprised","B",pose=>pose.ParamJadeEarFollowL<-.20 && pose.ParamJadeEarFoldL>.23],
  ];
  for (const [intent,variant,check] of middleBeats) {
    timing.avatar.resetIntent();
    timing.avatar.setIntent(intent,{variant});
    timing.avatar.setSpeaking(true);
    await flush();
    timing.model.frame();
    timing.advance(750);
    assert(check(timing.model.frame()),`${intent} ${variant}: accent remains legible at 750 ms`);
  }

  // Follow the physical head through both live pilots. Cubism saves the main
  // motion's result and restores it after drawing each frame.
  const live=await client({nativeFace:true}), local=live.avatar, rig=live.model;
  const tracking={ParamAngleX:21,ParamAngleY:-11,ParamAngleZ:8};
  live.variant(1); // The explicit A must win even if the random draw would pick B.
  let visible=0;
  local.applyBodyCommand({version:1,kind:"intent",value:"playful"},
    {deferMotion:true,variant:"A",onPrepared:()=>visible++});
  live.advance(200);local.startReplyMotion();await flush();
  rig.frame(tracking);assert.equal(visible,0,"the neutral first frame is too early to release speech");
  live.advance(400);
  const wink=rig.frame(tracking,{ParamAngleX:2});
  assert.equal(visible,1,"the real wink pose is prepared before the outgoing audio is released");
  assert.equal(local.bodyState.phase,"started");
  assert.equal(wink.ParamEyeROpen,0);assert.equal(wink.ParamEyeLOpen,1);
  assert(wink.ParamJadeEarFollowR>.92 && wink.ParamJadeEarTwitchR>.85);
  assert.equal(wink.ParamJadeEarFoldL,0);assert(wink.ParamJadeEarFoldR<-.30);
  assert.equal(wink.ParamAngleX,23);assert.equal(wink.ParamAngleY,-11);
  assert(wink.ParamAngleZ>14 && wink.ParamAngleZ<17);
  const next=rig.frame({...tracking,ParamAngleX:23},{ParamAngleX:2});
  assert.equal(visible,1,"one visible receipt per expression");
  assert.equal(next.ParamAngleX,23,"the idle displacement cannot accumulate from the last saved Core pose");
  const otherTurn={ParamAngleX:-24,ParamAngleY:12,ParamAngleZ:-9};
  const moved=rig.frame(otherTurn);assert.equal(moved.ParamAngleX,-24);
  assert.equal(moved.ParamAngleY,12);assert(moved.ParamAngleZ<0);
  live.variant(0);
  local.applyBodyCommand({version:1,kind:"intent",value:"angry"},{deferMotion:true,variant:"B"});
  local.startReplyMotion();await flush();
  assert.equal(live.draws,0,"an explicit demonstration never redraws a variant");
  const departure=rig.frame(otherTurn);
  assert.equal(departure.ParamEyeROpen,0,"direct replacement starts from the rendered wink");
  live.advance(320);const recoil=rig.frame(otherTurn);
  assert.equal(recoil.ParamAngleZ,-9);assert.equal(recoil.ParamAngleX,-24);
  assert(recoil.ParamEyeLOpen<recoil.ParamEyeROpen && recoil.ParamEyeLOpen<.60);
  assert(recoil.ParamJadeEarFoldL>.96 && recoil.ParamJadeEarFoldR>.89);
  assert(recoil.ParamJadeRefusalLidL>.95 && recoil.ParamJadeRefusalLidR>.75);
  assert.equal(recoil.ParamJadeEarFollowL,0,"the native fold leaves physics independent");
  local.setSpeaking(true);local.setMouth(.62);
  live.advance(1500);const hold=rig.frame(otherTurn);
  assert(Math.abs(hold.ParamEyeLOpen-.76)<1e-6 && Math.abs(hold.ParamEyeROpen-.88)<1e-6);
  assert(hold.ParamJadeEarFoldL>.96 && hold.ParamJadeEarFoldR>.89);
  assert.equal(hold.ParamMouthOpenY,.62);
  assert.deepEqual(rig.motions.map(({group})=>group),["Idle"]);
  local.resetIntent();
  assert.equal(rig.frame(otherTurn).ParamJadeRefusalLidL,undefined);
  const cold=await client({nativeFace:true});
  const manager=cold.model.internalModel.motionManager;
  const loadColdMotion=manager.loadMotion.bind(manager);
  const realClip=await loadColdMotion("Playful",0), download=deferred();
  manager.loadMotion=()=>download.promise;
  let ready=0;
  cold.avatar.setIntent("playful",{variant:"A",onPrepared:()=>{
    ready++;
    cold.avatar.finishReply(false);
  }});
  cold.advance(2200);cold.run(1500);cold.model.frame();
  assert.equal(ready,0,"a cold clip cannot authorize speech or consume its silent hold");
  download.resolve(realClip);await flush();
  cold.model.frame();cold.advance(850);
  const delayedWink=cold.model.frame();
  assert.equal(ready,1);assert.equal(delayedWink.ParamEyeROpen,0);
  cold.advance(260);
  assert.equal(cold.model.frame().ParamEyeROpen,0,"keep the wink recognizable as audio starts");
  cold.avatar.setSpeaking(true);cold.avatar.setMouth(.62);cold.advance(140);
  assert.equal(cold.model.frame().ParamMouthOpenY,.62);
  cold.advance(420);
  assert.equal(cold.model.frame().ParamEyeROpen,1,"the remainder of the gesture plays during speech");
  cold.avatar.setMouth(.68);
  manager.loadMotion=loadColdMotion;
  let midWord=0;
  cold.avatar.setIntent("angry",{variant:"B",onPrepared:()=>midWord++});
  await flush();cold.model.frame();cold.advance(320);
  const refusalInSpeech=cold.model.frame();
  assert.equal(midWord,1);
  assert(refusalInSpeech.ParamJadeEarFoldL>.96 && refusalInSpeech.ParamJadeRefusalLidL>.95);
  assert.equal(refusalInSpeech.ParamMouthOpenY,.68,"a new face composed mid-word preserves articulation");
  cold.avatar.resetIntent();cold.avatar.setMouth(.37);
  const released=cold.model.frame();
  assert.equal(released.ParamJadeRefusalLidL,undefined);
  assert.equal(released.ParamMouthOpenY,.37,"canceling the old face never truncates the voice envelope");
  const fallback=await client();fallback.variant(1);
  fallback.avatar.setIntent("angry");await flush();fallback.model.frame();
  fallback.advance(320);const older=fallback.model.frame();
  assert(older.ParamJadeEarFollowL<-.80 && older.ParamJadeEarFollowR<-.74);
  assert.equal(older.ParamJadeEarFoldL,undefined);
  // All scene layouts keep the r21 loaded; the emotion is independent of framing.
  for(const room of ["bedroom","kitchen","living","dressing"])for(const [view,width,height,full] of
      [["home",393,650,false],["profile",393,220,false],["home",393,873,true]]) {
    session.room.dataset.room=room;session.shell.dataset.view=view;
    session.shell.classList.toggle("is-room-only",full);
    session.target.clientWidth=width;session.target.clientHeight=height;avatar.resize();
    avatar.setIntent("angry",{variant:"A"});await flush();model.frame();session.advance(550);
    assert(model.frame().ParamBrowLY<-.3,`${room}/${view}: the angry pose survives resizing`);
    assert.equal(avatar.state.modelId,"next");assert.equal(session.models.length,1);
  }

  // Cancellation and rapid replacement must also invalidate downloaded clips.
  const stale=deferred(), current=deferred();
  const loader=model.internalModel.motionManager.loadMotion.bind(model.internalModel.motionManager);
  const oldClip=await loader("Sad",0), newClip=await loader("Angry",0);
  model.internalModel.motionManager.loadMotion=group=>group==="Sad"?stale.promise:current.promise;
  const before=model.accents.length;
  avatar.setIntent("sad",{variant:"A"});avatar.resetIntent();avatar.setIntent("angry",{variant:"A"});
  stale.resolve(oldClip);await flush();assert.equal(model.accents.length,before);
  current.resolve(newClip);await flush();assert.equal(model.accents.at(-1),newClip.File);
  assert.equal(model.accents.length,before+1);
  model.internalModel.motionManager.loadMotion=loader;
  avatar.setSpeaking(false);avatar.setMouth(0);avatar.finishReply(false);
  session.advance(1500);session.run(1500);
  avatar.setIntent("curious",{variant:"B"});await flush();model.frame();session.advance(600);session.run(220);
  const question=model.frame();
  assert(Math.max(question.ParamBrowLY??0,question.ParamBrowRY??0)>.1,"an obsolete fade cannot erase the next reply");
  avatar.resetIntent();session.hide(true);session.run(600);session.run(220);session.hide(false);
  assert.equal(model.frame().ParamMouthForm,undefined,"background cancellation resumes at rest");

  // The face stays usable if its optional motion fails to download.
  model.internalModel.motionManager.loadMotion=()=>Promise.reject(new Error("offline motion"));
  avatar.setIntent("sad");session.advance(200);await flush();
  assert.equal(model.frame().ParamMouthForm,-1);
  avatar.resetIntent();avatar.setIntent("actually_unknown");await flush();session.advance(200);
  assert.equal(model.frame().ParamMouthForm,.06,"an unknown intention falls back to neutral");
  avatar.resetIntent();

  // A real, complete r21 rig can layer three independent movements, including
  // an expression mid-sentence. A short frame gap never starts a second clip.
  const body = await client({nativeFace:true,voluntary:true});
  const screen = body.avatar, phases = [];
  const play = (kind,value) => screen.applyBodyCommand({version:1,kind,value},
    {onComplete:status=>phases.push([kind,status])}).status;
  assert.equal(screen.bodyCapabilities.join(","),"intent,reset,gaze,gesture,posture");
  assert.equal(play("gesture","wave"),"unavailable");
  assert.equal(play("posture","sit"),"unavailable");
  assert.equal(screen.setOccupation("reading"),true);
  body.advance(1050);
  assert(body.model.frame().ParamAngleY < -5);
  screen.setSpeaking(true); screen.setMouth(.63);
  assert.equal(screen.setOccupation("tea"),false);
  assert.equal(body.model.frame().ParamMouthOpenY,.63);
  assert.equal(play("gaze","left"),"accepted");
  assert.equal(play("gesture","nod"),"accepted");
  assert.equal(play("posture","rest"),"accepted");
  body.model.frame(); body.advance(310);
  const mid=body.model.frame();
  assert(mid.ParamEyeBallX < -.5 && mid.ParamAngleX < -3 && mid.ParamAngleY < -6);
  assert(mid.ParamJadeIdleLean>0);
  assert.equal(mid.ParamMouthOpenY,.63);
  body.advance(820); body.model.frame();
  assert.deepEqual(phases,[["gesture","confirmed"]]);
  assert.equal(play("gaze","right"),"accepted");
  assert.deepEqual(phases.at(-1),["gaze","interrupted"]);
  body.hide(true);
  assert.equal(phases.length,4);
  assert.equal(play("gesture","nod"),"unavailable");
  body.hide(false); body.advance(4000);
  assert.equal(body.model.frame().ParamMouthOpenY,.63);
  assert.equal(play("gesture","shake_head"),"accepted");
  body.advance(2000); body.model.frame();
  assert.deepEqual(phases.at(-1),["gesture","unknown"]);

  // Portable commands use the same r21 arbiter and reject unknown vocabulary.
  assert.equal(avatar.applyBodyCommand({version:2,kind:"intent",value:"angry"}).status,"refused");
  assert.equal(avatar.applyBodyCommand({version:1,kind:"reset",value:"angry"}).status,"refused");
  assert.equal(avatar.applyBodyCommand({version:1,kind:"gaze",value:"invalid"}).status,"refused");
  assert.equal(avatar.applyBodyCommand({version:1,kind:"invented",value:"neutral"}).status,"refused");
  const motionCount=model.motions.length;
  for(const [kind,value] of [["gaze","left"],["gesture","wave"],["posture","sit"],["movement","stop"]])
    assert.equal(avatar.applyBodyCommand({version:1,kind,value}).status,"unavailable");
  assert.equal(model.motions.length,motionCount);
  for(const group of groups) {
    assert.equal(avatar.applyBodyCommand({version:1,kind:"intent",value:group.toLowerCase()},
      {deferMotion:true}).status,"accepted");
    assert.equal(avatar.bodyState.intent,group.toLowerCase());
    assert.equal(avatar.bodyState.phase,"accepted");
  }
  assert.equal(avatar.applyBodyCommand({version:1,kind:"reset",value:"neutral"}).status,"accepted");
  const disabled=await client({enabled:false});
  assert.equal(avatar.bodyCapabilities.join(","),"intent,reset");
  assert.equal(disabled.avatar.bodyCapabilities.join(","),"reset");
  assert.equal(disabled.avatar.applyBodyCommand({version:1,kind:"intent",value:"angry"}).status,"unavailable");
  assert.equal(disabled.avatar.applyBodyCommand({version:1,kind:"reset",value:"neutral"}).status,"accepted");
  for(const intent of groups.map(group=>group.toLowerCase()))disabled.avatar.setIntent(intent);
  await flush();
  assert.equal(disabled.model.motions.length,1,"visuals OFF leaves only Idle");
  disabled.avatar.setMouth(.55);
  assert.equal(disabled.model.frame().ParamMouthOpenY,.55,"visuals OFF still articulates played audio");
  assert.equal(disabled.draws,0);
  session.window.JadeARLite = {active:true, visible:true};
  session.room.dataset.arActive = "true";
  session.room.emit("jade-ar-changed");
  assert.equal(avatar.bodyState.model, "jade-3d");
  assert.equal(avatar.bodyState.visible, true);
  const beforeAR = model.accents.length;
  for (const group of groups) {
    for (const variant of ["A","B"]) {
      let receipts = 0;
      avatar.setIntent(group.toLowerCase(), {variant, deferMotion:true, onPrepared:() => receipts++});
      assert.equal(avatar.arMotionState.clip, "Idle");
      avatar.startReplyMotion();
      const state = avatar.arMotionState;
      assert.equal(state.clip, group + "_" + variant);
      assert.equal(state.phase, "playing");
      assert.ok(state.heldFace.eyes);
      session.advance(300);
      avatar.arFrameRendered(state.sequence - 1);
      assert.equal(receipts, 0);
      avatar.arFrameRendered(state.sequence);
      avatar.arFrameRendered(state.sequence);
      assert.equal(receipts, 1);
      assert.equal(avatar.bodyState.phase, "started");
    }
  }
  avatar.setSpeaking(true); avatar.setMouth(.72);
  assert.equal(avatar.arMotionState.mouthOpen, .72);
  avatar.setSpeaking(false); avatar.setMouth(0); avatar.finishReply(true);
  session.advance(600); session.run(600);
  assert.equal(avatar.arMotionState.phase, "return");
  session.advance(220); session.run(220);
  assert.equal(avatar.arMotionState.clip, "Idle");
  assert.equal(model.accents.length, beforeAR);
  session.window.JadeARLite.visible = false;
  session.room.emit("jade-ar-visibility");
  assert.equal(avatar.bodyState.visible, false);
  session.window.JadeARLite.active = false;
  delete session.room.dataset.arActive;
  session.room.emit("jade-ar-changed");
  assert.equal(avatar.bodyState.model, "r21");
  console.log("r21 intentions: 10 intentions / 20 variants; held poses, blink, lip-sync, PCM gaps, layouts, cancellation, missing clips and OFF passed");
})().catch(error=>{console.error(error);process.exitCode=1;});
