/* Product integration with an inert Live double: no microphone or network. */
"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const elements = new Map(), windows = {}, documents = {}, requests = [], stops = [], avatarEvents = [];
let serial = 0, liveOptions, toggles = 0, refreshes = 0, pendingClose = null, holdPreference = true;
let visionUnavailable = false, holdVision = false, resolveVision;
let locationTicket = null, deviceTicket = null;
let hairstyleCommand = {style:null, revision:null}, hairstyleFailure = false, holdHairstyle = false, resolveHairstyle;
function node(id) {
  const classes = new Set();
  return {id, value:"", textContent:"", disabled:false, checked:false, hidden:false, children:[], handlers:{}, attrs:{}, dataset:{},
    classList:{add(...values) { values.forEach(value => classes.add(value)); },
      remove(...values) { values.forEach(value => classes.delete(value)); }, contains:value => classes.has(value),
      toggle(value, on) { if (on ?? !classes.has(value)) classes.add(value); else classes.delete(value); }},
    style:{setProperty() {}, removeProperty() {}},
    setAttribute(key, value) { this.attrs[key] = value; }, removeAttribute(key) { delete this.attrs[key]; },
    addEventListener(name, fn) { this.handlers[name] = fn; },
    append(...values) { values.forEach(value => this.appendChild(value)); },
    appendChild(value) { value.remove?.(); value.parentElement = this; this.children.push(value); return value; },
    insertBefore(value) { this.appendChild(value); },
    remove() { if (this.parentElement) this.parentElement.children = this.parentElement.children.filter(value => value !== this); this.parentElement = null; },
    replaceChildren(...values) {
      this.children.forEach(value => { value.parentElement = null; }); this.children = []; this.append(...values);
    },
    querySelector() { return element("fake-submit"); }, focus() {}, getBoundingClientRect() { return {width:640}; }};
}
function element(id) { if (!elements.has(id)) elements.set(id, node(id)); return elements.get(id); }
const shell = element("shell"); shell.dataset.view = "home";
const navigation = ["home", "chat", "profile"].map(view => {
  const value = element("nav-" + view); value.dataset.viewTarget = view; return value;
});
const document = {hidden:false, documentElement:{}, body:element("body"),
  getElementById:element, querySelectorAll:selector => selector === ".app-nav-item" ? navigation : [],
  querySelector:selector => ({".shell":shell, ".room":element("room"),
    ".room-bottom":element("room-bottom"), ".room-plane":element("room-plane")})[selector] || null,
  createElement:tag => node(tag), addEventListener(name, fn) { documents[name] = fn; }};
const state = {mode:"live", revision:0, loaded:false, supported:true, available:true, capture:"closed",
  lease_state:"closed", session_state:"absent", session_id:null, active:false, changing:false, message:"",
  capabilities:{voice:{notice:"Voix de test explicite"}}};
function emitState(change = {}) { Object.assign(state, change); liveOptions.onState({...state}); }
const live = {
  get state() { return {...state}; },
  get mode() { return state.mode; }, get active() { return state.active; },
  async refresh() { refreshes++; if (!holdPreference) emitState(); },
  async setMode(mode) { emitState({mode, revision:state.revision + 1}); return true; },
  async toggleMicrophone() {
    toggles++; emitState({active:!state.active, capture:state.active ? "closed" : "armed",
      lease_state:state.active ? "closed" : "armed", session_state:"absent"});
  },
  stop(reason) {
    stops.push(reason); emitState({active:false, capture:"closed", lease_state:"closed", session_state:"absent", session_id:null});
    return pendingClose || Promise.resolve();
  },
};
const closeTimers = new Map();
let closeTimerId = 0, recoveries = 0;
let now = 0;
live.recover = async () => { recoveries++; return live.refresh(); };
const window = {document, location:{hash:""}, crypto:{randomUUID:() => "thread-" + (++serial)},
  setTimeout(fn, ms) { const id = ++closeTimerId; closeTimers.set(id, {fn, ms}); return id; },
  clearTimeout(id) { closeTimers.delete(id); },
  addEventListener(name, fn) { (windows[name] ||= []).push(fn); },
  JadeAvatar:{setMouth:value => avatarEvents.push(["mouth", value]), setSpeaking:value => avatarEvents.push(["speaking", value]),
    setIntent:(value, config) => avatarEvents.push(["intent", value, config]), resetIntent:() => avatarEvents.push(["reset"]),
    startReplyMotion:value => avatarEvents.push(["motion", value]),
    finishReply:value => avatarEvents.push(["finish", value]), resize() {}},
  AudioContext:class { resume() { return Promise.resolve(); } },
};
const sandbox = {window, document, navigator:{}, crypto:window.crypto, performance:{now:() => now},
  AbortController, btoa, setTimeout, clearTimeout, setInterval:() => 1, clearInterval() {},
  requestAnimationFrame:() => 1, cancelAnimationFrame() {}, URL, Blob, console,
  async fetch(url, options) {
    requests.push({url, options});
    if (url === "/api/chat") return {status:200, ok:true, json:async () => ({reply:"Réponse classique", intent:"neutral"})};
    if (url === "/api/avatar/presentation") {
      assert.equal(options.headers.Authorization, "Bearer in-memory-token");
      assert.ok(options.headers["X-Jade-Session"]);
      if (options.body) return {ok:true, json:async () => ({status:"accepted"})};
      return {ok:true, json:async () => ({device:deviceTicket,position:locationTicket, hairstyle:hairstyleCommand, room:{room:"living", revision:"c".repeat(32)}})};
    }
    if (url === "/api/avatar/hairstyle") {
      assert.equal(options.headers.Authorization, "Bearer in-memory-token");
      if (hairstyleFailure) return {status:401, ok:false};
      const body = options.body && JSON.parse(options.body);
      if (body?.revision) return {ok:true, json:async () => ({status:"accepted"})};
      if (body) hairstyleCommand = {style:body.style, revision:"b".repeat(32)};
      const command = hairstyleCommand;
      const result = {ok:true, json:async () => command};
      if (holdHairstyle) return new Promise(resolve => { resolveHairstyle = () => resolve(result); });
      return result;
    }
    if (url === "/api/perception/image") {
      const result = visionUnavailable
        ? {status:409, ok:false, json:async () => ({error:"Vision indisponible"})}
        : {status:200, ok:true, json:async () => ({source:"local_vision", observation:"Observation synthétique"})};
      if (holdVision) return new Promise(resolve => {resolveVision = () => resolve(result);});
      return result;
    }
    return {status:200, ok:true, json:async () => ({enabled:false, subscriptions:[]})};
  }};
vm.runInNewContext(fs.readFileSync(path.join(__dirname, "../src/jade_runtime/mobile_web/app.js"), "utf8"), sandbox);
const tick = () => new Promise(resolve => setImmediate(resolve));
const mic = element("mic"), indicator = element("live-indicator");
const press = () => mic.handlers.pointerdown({button:0, isPrimary:true, pointerId:1, preventDefault() {}});
const controlLive = () => mic.handlers.click();
const chooseView = view => navigation.find(value => value.dataset.viewTarget === view).handlers.click();
function expectLiveColor(phase) {
  const onAir = phase === "on-air";
  assert.equal(mic.classList.contains("live-mode-indicator"), true);
  assert.equal(mic.classList.contains("live-on-air"), onAir);
  assert.equal(indicator.hidden, false);
  assert.equal(indicator.classList.contains("live-on-air"), onAir);
  assert.equal(indicator.classList.contains("live-standby"), phase === "standby");
  assert.equal(indicator.attrs["aria-label"], {
    inactive:"Live inactif", standby:"Live en veille", "on-air":"Live en cours",
  }[phase]);
}

(async () => {
  window.JadeMobileApp.login("in-memory-token"); await tick();
  const installed = window.JadeMobileApp.androidControls();
  assert.equal(installed.signedIn, true);
  await installed.speak("tap");
  assert.equal(toggles, 0, "Android waits for the same Live selection as the salon");
  installed.setDraft("Brouillon Android");
  assert.equal(installed.draft, "Brouillon Android");
  assert.equal(installed.send("x".repeat(1201)), false);
  assert.equal(installed.draft, "Brouillon Android", "rejected submissions preserve shared drafts");
  installed.setDraft("");
  assert.equal(element("mic").disabled, true, "no classic capture while the default Live module is loading");
  await press(); assert.equal(toggles, 0);
  assert.equal(element("message").disabled, false, "voice initialization never blocks written chat");
  window.JadeMobileApp.liveModuleFailed();
  assert.match(element("live-mode-status").textContent, /n’a pas pu charger/);
  assert.equal(element("live-mode-retry").hidden, false);
  window.JadeLogin = {async retryLive() {
    window.JadeLive = {create(options) { liveOptions = options; return live; }};
    window.JadeMobileApp.liveModuleReady();
    return true;
  }};
  await element("live-mode-retry").handlers.click();
  assert.equal(element("mic").disabled, true, "loading the module is not yet a verified preference");
  await press(); assert.equal(toggles, 0);
  holdPreference = false; state.loaded = true; await live.refresh();
  assert.equal(shell.dataset.view, "home", "the default Live choice is ready without visiting Profile");
  assert.equal(element("live-mode-retry").hidden, true);
  assert.equal(toggles, 0, "persisted Live preference after login never arms the microphone");
  assert.equal(element("live-mode-toggle").checked, true);
  assert.equal(element("live-mode-status").hidden, true, "normal Live state adds no explanatory paragraph");
  assert.equal(mic.attrs["aria-label"], "Micro Live");
  assert.equal(mic.attrs["aria-pressed"], "false");
  assert.equal(mic.disabled, false);
  expectLiveColor("inactive");
  await press(); assert.equal(toggles, 0, "Live uses the native click rather than the classic hold");
  mic.handlers.keydown({key:"Enter", preventDefault() { throw new Error("Live must allow the native keyboard click"); }});
  await controlLive(); assert.equal(toggles, 1); assert.equal(state.active, true);
  assert.equal(mic.attrs["aria-pressed"], "true");
  expectLiveColor("standby");
  emitState({session_state:"opening"});
  expectLiveColor("on-air");
  emitState({session_state:"active"});
  expectLiveColor("on-air");
  emitState({session_state:"standby"});
  expectLiveColor("standby");
  assert.equal(mic.attrs["aria-pressed"], "true", "provider standby keeps the explicit capture armed");
  for (let turn = 0; turn < 2; turn++) {
    emitState({speech_active:true});
    expectLiveColor("on-air");
    emitState({speech_active:false});
    expectLiveColor("standby");
    emitState({playback_active:true});
    expectLiveColor("on-air");
    emitState({playback_active:false});
    expectLiveColor("standby");
  }
  const stopCount = stops.length;
  assert.equal(installed.live, true);
  installed.show("chat");
  installed.show("reminders");
  assert.equal(state.active, true, "Android tabs retain the same Live call");
  installed.show("home");
  for (const value of navigation) value.handlers.click();
  await controlLive();
  assert.equal(toggles, 1, "Live voice is controlled from the stage");
  await element("fullscreen").handlers.click();
  assert.equal(mic.disabled, false);
  expectLiveColor("standby");
  emitState({playback_active:true});
  expectLiveColor("on-air");
  const mute = controlLive();
  assert.equal(mic.attrs["aria-pressed"], "false");
  expectLiveColor("inactive");
  await mute;
  emitState({lease_state:"draining", session_state:"active", playback_active:true});
  expectLiveColor("inactive");
  emitState({lease_state:"closed", session_state:"closing", playback_active:false});
  expectLiveColor("inactive");
  emitState({session_state:"absent"});
  assert.equal(toggles, 2, "the second click cuts capture in fullscreen");
  assert.equal(state.active, false);
  await controlLive();
  assert.equal(toggles, 3, "the fullscreen microphone can also start Live");
  await element("fullscreen").handlers.click();
  assert.equal(stops.length, stopCount, "navigation, profile refresh and fullscreen keep the same Live capture");
  assert.equal(state.active, true); assert(refreshes >= 2);
  element("sound-toggle").checked = false;
  element("sound-toggle").handlers.change();
  assert.equal(stops.at(-1), "sound_off"); assert.equal(state.active, false);
  element("sound-toggle").checked = true;
  element("sound-toggle").handlers.change();
  assert.equal(toggles, 3, "sound ON does not restart Live");
  chooseView("home");
  await controlLive();

  liveOptions.onTranscript({session_id:"s1", replace:true, segments:[
    {segment_id:"user", role:"user", text:"Bonjour"},
    {segment_id:"reply", role:"assistant", text:"[INTENT:happy] Salut", status:"received"},
  ]});
  const log = element("messages");
  assert.equal(log.children.length, 2);
  assert.equal(log.children[1].children[0].textContent, "Salut");
  const reply = log.children[1];
  liveOptions.onTranscript({session_id:"s1", replace:true, segments:[
    {segment_id:"user", role:"user", text:"Bonjour Jade"},
    {segment_id:"reply", role:"assistant", text:"Salut, Goldaj", status:"interrupted"},
  ]});
  assert.equal(log.children.length, 2); assert.equal(log.children[1], reply, "fragments update a single bubble");
  assert.equal(reply.children[2].textContent, "Réponse interrompue");
  liveOptions.onTranscript({session_id:"s1", replace:true, segments:[
    {segment_id:"merged", role:"user", text:"Bonjour Jade"},
    {segment_id:"reply", role:"assistant", text:"Salut, Goldaj", status:"delivery_unknown"},
  ]});
  assert.equal(log.children.length, 2, "replacement removes a merged segment's old ghost bubble");
  liveOptions.onAttachments({session_id:"s1", attachments:[
    {name:"résumé.txt", url:"/api/documents/" + "a".repeat(32)},
    {name:"unsafe", url:"https://outside.test/private"},
  ]});
  assert.equal(reply.children.length, 3, "documents do not get attributed to the previous spoken reply");
  assert.equal(log.children.length, 3); assert.match(log.children[2].children[0].textContent, /résumé.txt/);
  liveOptions.onAttachments({session_id:"s1", attachments:[{name:"résumé.txt", url:"/api/documents/" + "a".repeat(32)}]});
  assert.equal(log.children[2].children.length, 1, "replayed action results do not duplicate download controls");
  liveOptions.onPlayback(.4, true);
  assert.deepEqual(avatarEvents.at(-1), ["speaking", true]);
  liveOptions.onIntent("tender");
  assert.equal(avatarEvents.at(-1)[0], "intent");
  assert.equal(avatarEvents.at(-1)[2].deferMotion, false, "Live does not add the classic 200 ms facial delay");
  liveOptions.onPlayback(0, false);
  assert.deepEqual(avatarEvents.at(-1), ["finish", true], "a Live gesture relaxes after speech");
  const livesFinished = avatarEvents.filter(event => event[0] === "finish").length;
  liveOptions.onPlayback(0, false);
  assert.equal(avatarEvents.filter(event => event[0] === "finish").length, livesFinished);
  for (const intent of ["playful", "angry"]) {
    const first = avatarEvents.length;
    liveOptions.onIntent(intent);
    assert.equal(avatarEvents[first][1], intent);
    assert.equal(avatarEvents[first][2].deferMotion, false, "a late transcript starts its gesture in silence");
    assert(!Object.hasOwn(avatarEvents[first][2], "variant"), "spontaneous replies retain their A/B draw");
    assert.deepEqual(avatarEvents[first + 1], ["finish", false], "the silent pose has a bounded hold");
    liveOptions.onPlayback(0, false);
    liveOptions.onPlayback(.5, true);
    liveOptions.onPlayback(.3, true);
    liveOptions.onPlayback(0, false);
    const received = avatarEvents.slice(first);
    assert.equal(received.filter(event => event[0] === "intent").length, 1, "one variant draw per cue");
    assert(!received.some(event => event[0] === "motion"), "later speech never starts the old cue");
    assert.deepEqual(received.at(-1), ["finish", true], "speech resumes ownership of the hold until it ends");
  }
  liveOptions.onIntent("angry");
  liveOptions.onInterruption("s1", "interrupted");
  assert.deepEqual(avatarEvents.at(-1), ["reset"], "interruption cancels even a silent cue");
  emitState({session_state:"active", session_id:"s1"});
  liveOptions.onIntent("playful");
  emitState({session_state:"active", session_id:"s2"});
  assert.deepEqual(avatarEvents.at(-1), ["reset"], "replacing the session clears its expression");
  const bodyCommands = [];
  window.JadeAvatar.bodyState = {model:"r21"};
  window.JadeAvatar.applyBodyCommand = (command, options) => {
    bodyCommands.push({command, options});
    return {status:"accepted"};
  };
  for (const [intent, variant] of [["playful","A"], ["angry","B"]]) {
    const receipt = liveOptions.onIntent(intent, {variant});
    const received = bodyCommands.at(-1);
    assert.equal(received.command.value, intent);
    assert(!Object.hasOwn(received.options, "variant"), "a live cue cannot override the local random draw");
    assert.equal(received.options.deferMotion, false);
    received.options.onPrepared();
    assert.equal(await receipt, true);
  }
  const spontaneous = liveOptions.onIntent("playful");
  assert(!Object.hasOwn(bodyCommands.at(-1).options, "variant"), "a regular cue also selects randomly");
  const beforeEarlyPose = avatarEvents.length;
  bodyCommands.at(-1).options.onPrepared();
  assert.equal(await spontaneous, true);
  now += 4500;
  liveOptions.onPlayback(0,false);
  assert(!avatarEvents.slice(beforeEarlyPose).some(ev => ev[0] === "finish"),
    "the prepared standing model holds its pose across a late first syllable");

  const renderer = window.JadeAvatar;
  delete window.JadeAvatar;
  const performed = [];
  renderer.performGesture = (gesture, options) => { performed.push([gesture.value,gesture.side,options.phrase]); };
  const oldCue = liveOptions.onIntent("playful", {variant:"A",gesture:{value:"victory"}});
  const coldCue = liveOptions.onIntent("angry", {variant:"B",gesture:{value:"hand_to_heart",side:"left"}});
  assert.equal(await oldCue, false, "only the latest request survives SDK bootstrap");
  const total = bodyCommands.length;
  renderer.state = {status:"loading",requestedId:"next"};
  window.JadeAvatar = renderer;
  documents["jade-body-state"]();
  assert.equal(bodyCommands.length, total, "a loading model cannot accept an expression");
  renderer.state = {status:"ready",modelId:"next"};
  documents["jade-body-state"]();
  documents["jade-body-state"]();
  assert.equal(bodyCommands.length, total+1, "readiness delivers one command");
  assert.deepEqual(performed, [["hand_to_heart","left",true]], "the current gesture starts immediately without waiting for a face receipt");
  assert.equal(bodyCommands.at(-1).command.value,"angry");
  assert(!Object.hasOwn(bodyCommands.at(-1).options, "variant"));
  let visible = false;
  coldCue.then(result=>{visible=result;});
  await tick();
  assert.equal(visible,false,"acceptance alone cannot open the audio gate");
  bodyCommands.at(-1).options.onPrepared();
  assert.equal(await coldCue,true);
  window.JadeARLite = {active:true,visible:true};
  renderer.bodyState = {model:"jade-3d"};
  renderer.state = {status:"error",modelId:"classic"};
  const arCue = liveOptions.onIntent("surprised", {turnId:"ar-visible"});
  const arCommand = bodyCommands.at(-1);
  assert.equal(arCommand.command.value, "surprised", "AR plays independently of Cubism readiness");
  arCommand.options.onPrepared();
  assert.equal(await arCue,true);
  window.JadeARLite.visible = false;
  assert.equal(await liveOptions.onIntent("curious", {turnId:"ar-offscreen"}), false);
  assert.equal(bodyCommands.at(-1).command.value,"curious","an offscreen body keeps up with the current reply");
  delete window.JadeARLite;
  renderer.bodyState = {model:"r21"};
  renderer.state = {status:"loading",requestedId:"next"};
  const lateCue = liveOptions.onIntent("angry");
  emitState({speech_active:true});
  assert.equal(await lateCue,false,"the next input cannot inherit an old pending reaction");
  emitState({speech_active:false});
  const timedOut = liveOptions.onIntent("playful");
  const expiry = [...closeTimers.values()].find(timer=>timer.ms===6000);
  expiry.fn();
  assert.equal(await timedOut,false, "the voice gate receives explicit failure if r21 never mounts");
  const interrupted = liveOptions.onIntent("angry");
  liveOptions.onInterruption("s2","interrupted");
  assert.equal(await interrupted,false);
  const changed = liveOptions.onIntent("playful");
  emitState({session_state:"standby",session_id:null});
  assert.equal(await changed,false);
  renderer.state = {status:"ready",modelId:"next"};
  documents["jade-body-state"]();
  assert.equal(bodyCommands.length,total+3,"a timeout or interruption cannot replay on remount");
  const interruptedFrame = liveOptions.onIntent("playful", {turnId:"turn-3"});
  const preparingFrame = bodyCommands.at(-1).options.onPrepared;
  const beforeCancel = avatarEvents.length;
  liveOptions.onIntentCancelled("turn-2");
  assert.equal(avatarEvents.length,beforeCancel,"a stale network cancellation cannot reset the next turn");
  liveOptions.onIntentCancelled("turn-3");
  assert.equal(await interruptedFrame,false);
  assert.deepEqual(avatarEvents.at(-1),["reset"]);
  const afterCancel = avatarEvents.length;
  preparingFrame();
  assert.equal(avatarEvents.length,afterCancel,"a late draw cannot release or replay an interrupted turn");
  liveOptions.onPlayback(.65,true);
  const commandCount = bodyCommands.length;
  const midSpeech = liveOptions.onIntent("playful", {turnId:"turn-4",variant:"A"});
  assert.equal(bodyCommands.length,commandCount+1,"a late decision starts immediately while Jade is speaking");
  const activeFace = bodyCommands.at(-1);
  assert.equal(activeFace.options.deferMotion,false);
  liveOptions.onPlayback(.48,true);
  assert.deepEqual(avatarEvents.at(-2),["mouth",.48],"lip-sync continues through preparation");
  const beforeDraw = avatarEvents.length;
  activeFace.options.onPrepared();
  assert.equal(await midSpeech,true);
  assert.equal(avatarEvents.length,beforeDraw,"the active voice keeps ownership of the displayed pose");
  liveOptions.onPlayback(0,false);
  for (const pause of [1500, 2000]) {
    now += pause;
    liveOptions.onPlayback(0,false);
    liveOptions.onPlayback(.4,true);
    assert.deepEqual(avatarEvents.at(-2),["mouth",.4],"the next word drives the lips immediately");
    now += 7000;
    liveOptions.onPlayback(.3,true);
    liveOptions.onPlayback(0,false);
  }
  now += 2999;
  liveOptions.onPlayback(0,false);
  assert(!avatarEvents.slice(beforeDraw).some(ev => ev[0] === "finish" || ev[0] === "reset"),
    "two long breaths and continued speech keep the original gesture");
  assert.equal(bodyCommands.length,commandCount+1,"resumption does not draw another variant");
  liveOptions.onPlayback(.004,false);
  now += 2500;
  liveOptions.onPlayback(0,false);
  assert.deepEqual(avatarEvents.at(-1),["speaking",false],"even a soft last word extends the gesture");
  now += 500;
  liveOptions.onPlayback(0,false);
  assert.deepEqual(avatarEvents.at(-1),["finish",true],"continuous silence finally releases the reply");
  now += 450;
  liveOptions.onPlayback(.004,false);
  assert.deepEqual(avatarEvents.slice(-2),[["mouth",.004],["speaking",true]],
    "a quiet syllable during the 600 ms hold cancels release without exaggerating lip-sync");
  assert.equal(bodyCommands.length,commandCount+1);
  const afterSpeech = avatarEvents.length;
  liveOptions.onIntentCancelled("turn-3");
  assert.equal(avatarEvents.length,afterSpeech);
  liveOptions.onIntentCancelled("turn-4");
  assert.deepEqual(avatarEvents.at(-1),["reset"],"the new turn releases an already rendered face");
  const afterRelease = avatarEvents.length;
  liveOptions.onPlayback(.28,true);
  assert.deepEqual(avatarEvents.slice(afterRelease),[["mouth",.28],["speaking",true]]);
  assert.equal(bodyCommands.length,commandCount+1,"a new syllable cannot revive the old gesture");
  const lastWord = liveOptions.onIntent("angry",{turnId:"turn-5",variant:"B"});
  liveOptions.onPlayback(0,false);
  const beforeLastDraw = avatarEvents.length;
  bodyCommands.at(-1).options.onPrepared();
  assert.equal(await lastWord,true);
  assert.equal(avatarEvents.length,beforeLastDraw,"a pause coinciding with the drawn frame is not an ending");
  now += 3000;
  liveOptions.onPlayback(0,false);
  assert.deepEqual(avatarEvents.at(-1),["finish",true],"a final word ending during preparation gets the audio release");
  emitState({speech_active:true});
  const earlyTurn = liveOptions.onIntent("curious",{turnId:"early"});
  const earlyFrame = bodyCommands.at(-1).options.onPrepared;
  const earlyCount = bodyCommands.length;
  const sinceEarly = avatarEvents.length;
  // The local VAD can rise repeatedly across small pauses in one user utterance.
  emitState({speech_active:false});
  emitState({speech_active:true});
  earlyFrame();
  assert.equal(await earlyTurn,true,"user speech can resume while the matching face is preparing");
  emitState({speech_active:false});
  emitState({speech_active:true});
  assert(!avatarEvents.slice(sinceEarly).some(e=>e[0]==="reset"),"the current identified cue survives a local VAD edge");
  liveOptions.onPlayback(.4,true);
  assert.deepEqual(avatarEvents.at(-1),["speaking",true]);
  assert.equal(bodyCommands.length,earlyCount,"the first syllable does not replay the expression");
  liveOptions.onIntentCancelled("early");
  assert.deepEqual(avatarEvents.at(-1),["reset"],"a different confirmed turn still releases this face");
  emitState({speech_active:false});
  delete renderer.state;
  delete window.JadeAvatar.bodyState;
  delete window.JadeAvatar.applyBodyCommand;

  let resolveClose;
  pendingClose = new Promise(resolve => { resolveClose = resolve; });
  element("message").value = "Par écrit";
  const text = element("composer").handlers.submit({preventDefault() {}});
  assert.equal(stops.at(-1), "text");
  assert.equal(requests.filter(value => value.url === "/api/chat").length, 0, "text waits for the bounded close request");
  pendingClose = null; resolveClose(); await text;
  assert.equal(requests.filter(value => value.url === "/api/chat").length, 1);
  assert.equal(toggles, 4, "a written reply never rearms Live");
  // Private visual question: explicit selection and submit, no filename,
  // no classic or voice fallback, late result ignored on cancellation.
  const visionInput = element("vision-file"), visionButton = element("vision-pick");
  const visionRequests = () => requests.filter(value => value.url === "/api/perception/image");
  const selectImage = (size = 3, type = "image/png") => {
    visionInput.files = [{size, type, name:"private.png",
      arrayBuffer:async () => Uint8Array.from([1, 2, 3]).buffer}];
    visionInput.handlers.change();
  };
  const liveStopsBeforeImage = stops.length;
  selectImage(1000001);
  assert.equal(visionButton.attrs["aria-pressed"], "false");
  assert.equal(visionRequests().length, 0);
  selectImage();
  assert.equal(visionButton.attrs["aria-pressed"], "true");
  visionButton.handlers.click();
  assert.equal(visionButton.attrs["aria-pressed"], "false");
  selectImage();
  assert.equal(visionRequests().length, 0);
  element("message").value = "Que vois-tu ?";
  await element("composer").handlers.submit({preventDefault() {}});
  const imageRequest = visionRequests()[0];
  assert.equal(visionRequests().length, 1);
  assert.equal(imageRequest.options.headers.Authorization, "Bearer in-memory-token");
  assert.deepEqual(JSON.parse(imageRequest.options.body), {
    session:liveOptions.getThread(), question:"Que vois-tu ?", png_b64:"AQID"});
  assert.equal(visionButton.attrs["aria-pressed"], "false");
  assert.equal(log.children.at(-1).children[0].textContent, "Observation synthétique");
  assert.equal(stops.length, liveStopsBeforeImage);
  const draftImage = log.children.at(-1).children.at(-1);
  assert.equal(draftImage.textContent, "Préparer un message");
  element("message").value = "À conserver";
  draftImage.handlers.click();
  assert.equal(element("message").value, "À conserver");
  element("message").value = "";
  draftImage.handlers.click();
  assert.match(element("message").value, /Que vois-tu.*[\s\S]*Observation synthétique/);
  assert.equal(requests.filter(value => value.url === "/api/chat").length, 1);
  visionUnavailable = true;
  selectImage();
  element("message").value = "Et cette image ?";
  await element("composer").handlers.submit({preventDefault() {}});
  assert.equal(visionRequests().length, 2);
  assert.equal(requests.filter(value => value.url === "/api/chat").length, 1);
  assert.equal(element("status").textContent, "Vision indisponible");
  visionUnavailable = false; holdVision = true;
  selectImage();
  element("message").value = "Résultat tardif";
  const lateVision = element("composer").handlers.submit({preventDefault() {}});
  await tick();
  assert.equal(visionRequests().length, 3);
  const modelDone = window.JadeConversation.stopForModelChange();
  modelDone();
  assert.equal(visionRequests().at(-1).options.signal.aborted, true);
  const beforeLate = log.children.length;
  resolveVision(); await lateVision;
  assert.equal(log.children.length, beforeLate);
  holdVision = false;
  assert.equal(toggles, 4, "visual questions never rearm Live");
  const previousThread = liveOptions.getThread();
  element("new-chat").handlers.click();
  assert.equal(stops.at(-1), "new_thread"); assert.notEqual(liveOptions.getThread(), previousThread);
  assert.equal(log.children.length, 0);
  chooseView("home");
  await controlLive(); document.hidden = true; documents.visibilitychange();
  assert.equal(stops.at(-1), "background"); document.hidden = false; documents.visibilitychange();
  assert.equal(toggles, 5, "returning foreground requires a new gesture");
  await controlLive();
  assert.equal(toggles, 6, "a microphone click supplies the explicit resume gesture");
  const finishModel = window.JadeConversation.stopForModelChange();
  assert.equal(stops.at(-1), "model_change"); finishModel();
  emitState({available:false});
  assert.equal(element("live-mode-toggle").disabled, false, "OFF remains accessible after an admission failure");
  element("live-mode-toggle").checked = false;
  element("live-mode-toggle").handlers.change(); await tick();
  assert.equal(state.mode, "classic"); assert.equal(element("mic").disabled, false);
  assert.equal(element("mic").attrs["aria-label"], "Maintenir pour parler");
  assert.equal(element("mic").classList.contains("live-mode-indicator"), false);
  assert.equal(element("live-indicator").hidden, true);
  assert.equal(mic.classList.contains("live-on-air"), false);
  const resets = avatarEvents.filter(event => event[0] === "reset").length;
  await live.refresh();
  assert.equal(avatarEvents.filter(event => event[0] === "reset").length, resets,
    "a read-only Profile refresh must not reset r21's current classic-voice reply");
  emitState({mode:"classic", supported:false, available:false,
    availability_message:"Ce navigateur ne permet pas le mode Live : AudioWorklet manque."});
  assert.match(element("live-mode-status").textContent, /navigateur.*AudioWorklet/,
    "an incompatible browser is explained before enabling Live");
  assert.equal(element("live-mode-toggle").disabled, true);
  assert.equal(element("mic").disabled, false, "the explicit classic choice remains usable");
  emitState({supported:true, availability_message:"La connexion OpenAI n’est pas configurée sur Jade."});
  assert.match(element("live-mode-status").textContent, /connexion OpenAI.*pas configurée/);
  assert.equal(element("live-mode-retry").hidden, false);
  const beforeRetry = refreshes;
  await element("live-mode-retry").handlers.click();
  assert.equal(refreshes, beforeRetry + 1);
  assert.equal(state.mode, "classic", "retry never overwrites the stored OFF choice");
  assert.equal(toggles, 6, "diagnostic refresh never captures or reconnects audio");
  emitState({available:true, availability_message:""});
  element("live-mode-toggle").checked = true;
  await element("live-mode-toggle").handlers.change();
  assert.equal(state.mode, "live");
  assert.equal(toggles, 6, "selecting Live in Config changes only the preference");
  assert.equal(state.active, false);
  expectLiveColor("inactive");

  chooseView("home");
  emitState({available:false, waiting_for_close:true, session_state:"closing"});
  assert.equal(mic.disabled, false, "the stage microphone can check a closing conversation");
  assert.match(mic.attrs["aria-label"], /Vérifier la fermeture/);
  for (let i = 0; i < 8; i++) {
    assert.equal(closeTimers.size, 1, "one bounded foreground status check at a time");
    const [id, timer] = closeTimers.entries().next().value;
    closeTimers.delete(id); timer.fn();
    await tick();
  }
  assert.equal(closeTimers.size, 0, "status checks stop after the waiting window");
  const beforeCloseClick = refreshes;
  await controlLive();
  assert.equal(refreshes, beforeCloseClick + 1);
  assert.equal(recoveries, 0, "an ordinary pending close only reads state");
  emitState({session_state:"close_unconfirmed"});
  await controlLive();
  assert.equal(recoveries, 1, "the microphone can request explicit recovery");
  assert.equal(toggles, 6, "status checks and recovery never activate capture");
  emitState({available:true, waiting_for_close:false, session_state:"absent"});
  assert.equal(closeTimers.size, 0);
  assert.equal(mic.attrs["aria-label"], "Micro Live");

  const hairstyleOptions = [
    {id:"classic", label:"Longs ébouriffés"}, {id:"floral-long-bob", label:"Carré long"},
  ];
  const hairstyleControl = element("avatar-hairstyle-selector"), hairstyleChoice = element("avatar-hairstyle-choice");
  const publishAvatar = () => element("room").handlers["jade-avatar-state"]();
  const hairstyleCalls = () => requests.filter(call => call.url === "/api/avatar/hairstyle").map(({options}) =>
    options.body ? JSON.parse(options.body) : "GET");
  const runHairstyleTimer = async delay => {
    const timer = [...closeTimers].find(([, scheduled]) => scheduled.ms === delay);
    assert(timer, "the next hairstyle sync is scheduled");
    closeTimers.delete(timer[0]);
    timer[1].fn();
    await tick();
  };
  assert.equal(hairstyleChoice.hidden, true, "hide the control until the loaded rig supports switching");
  const currentAvatar = window.JadeAvatar;
  const outfit = element("avatar-outfit-selector"), outfitChoice = element("avatar-outfit-choice");
  assert.equal(outfitChoice.hidden, true);
  Object.assign(currentAvatar, {outfits:[{id:"green", label:"Robe verte"},
    {id:"base", label:"Sous-vêtements"}, {id:"gothic", label:"Robe rétro gothique"}],
    outfit:"green", setOutfit(id) { if (this.outfits.some(item => item.id === id)) this.outfit = id; }});
  publishAvatar();
  assert.equal(outfitChoice.hidden, false);
  assert.deepEqual(outfit.children.map(opt => opt.value), ["green", "base", "gothic"]);
  assert.equal(outfit.value, "green");
  const requestCount = requests.length;
  outfit.value = "gothic";
  outfit.handlers.change();
  assert.equal(currentAvatar.outfit, "gothic");
  assert.equal(requests.length, requestCount, "a local choice sends no server command");
  outfit.value = "unknown";
  outfit.handlers.change();
  assert.equal(outfit.value, "gothic");
  Object.assign(currentAvatar, {hairstyles:hairstyleOptions, hairstyle:"classic",
    setHairstyle(style) {
      assert(this.hairstyles.some(candidate => candidate.id === style));
      this.hairstyle = style;
      return true;
    }});
  publishAvatar();
  assert.equal(hairstyleChoice.hidden, false);
  assert.deepEqual(hairstyleControl.children.map(option => option.value), ["classic", "floral-long-bob"]);
  assert.equal(hairstyleControl.value, "classic");
  await controlLive();
  const stopsBeforeHair = stops.length;
  const revision = "a".repeat(32);
  hairstyleCommand = {style:"floral-long-bob", revision};
  await runHairstyleTimer(0);
  assert.equal(hairstyleControl.value, "floral-long-bob", "a request by Jade updates both model and selector");
  assert.equal(outfit.value, "gothic", "the manual outfit survives unrelated server changes");
  assert.deepEqual(hairstyleCalls(), ["GET", {style:"floral-long-bob", revision}]);

  holdHairstyle = true;
  await runHairstyleTimer(1500);
  hairstyleControl.value = "classic";
  hairstyleControl.handlers.change();
  assert.equal(currentAvatar.hairstyle, "classic", "a manual choice never waits on the server");
  resolveHairstyle(); holdHairstyle = false;
  await tick();
  assert.equal(currentAvatar.hairstyle, "classic", "a late response cannot undo the manual choice");
  await runHairstyleTimer(0);
  assert.deepEqual(hairstyleCalls().slice(-2), [{style:"classic"}, {style:"classic", revision:"b".repeat(32)}]);

  hairstyleFailure = true;
  await runHairstyleTimer(1500);
  assert.equal(state.active, true, "switching style leaves the connected microphone running");
  assert.equal(stops.length, stopsBeforeHair, "an appearance request cannot reset a conversation");
  assert.equal(element("auth-modal").classList.contains("hidden"), true);
  currentAvatar.hairstyles = [];
  publishAvatar();
  assert.equal(hairstyleChoice.hidden, true);
  assert.equal(closeTimers.size, 0, "an unavailable renderer is not polled");
  let roomChoice;
  window.JadeRooms = {ready:() => true, sync:async command => {roomChoice = command.room;}};
  documents["jade-rooms-ready"]();
  await runHairstyleTimer(0);
  assert.equal(roomChoice, "living", "room selection also works without a hairstyle rig");
  assert.equal(stops.length, stopsBeforeHair);
  let lookups = 0;
  sandbox.navigator.geolocation = {getCurrentPosition(ok, fail, options) {
    ++lookups;
    assert.equal(options.enableHighAccuracy, true);
    if (lookups === 3) return fail({code:1});
    ok({coords:{latitude:0.000124,longitude:0.000142,accuracy:6},timestamp:Date.now()});
  }};
  const reports = () => requests.filter(r => r.url === "/api/avatar/presentation" && r.options.body)
    .map(r => JSON.parse(r.options.body).position);
  locationTicket = {id:"1".repeat(32),display_only:false};
  await runHairstyleTimer(1500);
  await runHairstyleTimer(1500);
  assert.equal(lookups,1,"one measurement per ticket, no background GPS");
  assert.equal(reports()[0].latitude,0.000124);
  locationTicket = {id:"2".repeat(32),display_only:true};
  await runHairstyleTimer(1500);
  assert.deepEqual(reports()[1],{id:locationTicket.id,status:"displayed"});
  locationTicket = {id:"3".repeat(32),display_only:false};
  await runHairstyleTimer(1500);
  assert.deepEqual(reports()[2],{id:locationTicket.id,status:"denied"});
  assert.equal(state.active,true);
  assert.equal(stops.length,stopsBeforeHair);
  deviceTicket = {kind:"route", value:"Paris & Banlieue", id:"4".repeat(32), expires_in:90};
  await runHairstyleTimer(1500);
  assert.equal(element("device-offer").hidden, false);
  assert.equal(element("device-link").href, "https://www.google.com/maps/dir/?api=1&destination=Paris%20%26%20Banlieue");
  element("device-dismiss").onclick();
  await runHairstyleTimer(1500);
  assert.equal(element("device-offer").hidden, true, "a dismissed offer cannot reopen on a late refresh");
  assert.deepEqual(requests.filter(r => r.url === "/api/avatar/presentation" && r.options.body)
    .map(r => JSON.parse(r.options.body).device?.status).filter(Boolean), ["displayed", "dismissed"]);
  assert.equal(stops.length, stopsBeforeHair);
  deviceTicket = null;
  delete sandbox.navigator.geolocation;
  delete window.JadeRooms;
  publishAvatar();
  await controlLive();

  // Exercise reauthentication with the real Live client. The old instance has
  // a verified classic choice and a second GET in flight; the new login must
  // ignore both its late preference and its expired-token callback.
  const oldCallbacks = liveOptions;
  const reads = [];
  let audioContexts = 0, captureRequests = 0;
  window.AudioContext = class { constructor() { audioContexts++; } };
  window.AudioWorkletNode = class {};
  window.RTCPeerConnection = class {};
  window.WebSocket = class {};
  window.isSecureContext = true;
  window.navigator = {mediaDevices:{getUserMedia() { captureRequests++; throw new Error("unexpected capture"); }}};
  window.fetch = (url, options) => {
    assert.equal(options.method, "GET", "reauthentication never writes preferences or creates sessions");
    assert(["/api/live/capabilities", "/api/voice/preferences"].includes(url));
    return new Promise(resolve => reads.push({url, bearer:options.headers.Authorization, resolve}));
  };
  const answer = (bearer, url, index, body, status = 200) => {
    const read = reads.filter(value => value.bearer === "Bearer " + bearer && value.url === url)[index];
    assert(read, "the expected authenticated read exists");
    read.resolve({status, ok:status < 400, json:async () => body});
  };
  const capabilities = {enabled:true, available:true, state:{session_state:"absent"}};
  vm.runInNewContext(fs.readFileSync(path.join(__dirname, "../src/jade_runtime/mobile_web/live-client.js"), "utf8"), sandbox);
  window.JadeMobileApp.login("previous-auth-token"); await tick();
  answer("previous-auth-token", "/api/live/capabilities", 0, capabilities);
  answer("previous-auth-token", "/api/voice/preferences", 0, {mode:"classic", revision:4});
  await tick();
  assert.equal(element("mic").disabled, false);
  assert.equal(element("mic").attrs["aria-label"], "Maintenir pour parler");
  navigation.find(value => value.dataset.viewTarget === "profile").handlers.click();
  await tick();
  assert.equal(reads.length, 4, "an old authenticated refresh is now in flight");
  window.JadeMobileApp.login("replacement-auth-token"); await tick();
  assert.equal(element("mic").disabled, true, "old classic choice cannot authorize capture after another login");
  assert.equal(element("live-mode-toggle").disabled, true);
  await press();
  assert.equal(captureRequests, 0);
  assert.equal(reads.length, 6, "the new authentication has independent fresh reads");
  assert.equal(oldCallbacks.getToken(), "in-memory-token", "an old client never inherits the replacement bearer");
  const avatarCount = avatarEvents.length;
  oldCallbacks.onPlayback(.8, true);
  oldCallbacks.onIntent("tender");
  oldCallbacks.onAuthFailure();
  assert.equal(avatarEvents.length, avatarCount, "old playback, intent and login errors have no UI effects");
  answer("previous-auth-token", "/api/voice/preferences", 1, {mode:"classic", revision:999});
  answer("previous-auth-token", "/api/live/capabilities", 1, {error:"authentication_required"}, 401);
  await tick();
  assert.equal(element("mic").disabled, true, "a late old preference cannot verify the new login");
  assert.equal(element("auth-modal").classList.contains("hidden"), true,
    "an old 401 cannot disconnect the replacement authentication");
  navigation.find(value => value.dataset.viewTarget === "profile").handlers.click();
  await tick();
  assert.equal(reads.length, 6, "old refresh cleanup cannot clear the new client's in-flight refresh");
  answer("replacement-auth-token", "/api/live/capabilities", 0, capabilities);
  answer("replacement-auth-token", "/api/voice/preferences", 0, {mode:"live", revision:5});
  await tick();
  assert.equal(element("live-mode-toggle").checked, true);
  assert.equal(mic.disabled, false);
  assert.equal(mic.attrs["aria-label"], "Micro Live");
  assert.equal(mic.attrs["aria-pressed"], "false");
  expectLiveColor("inactive");
  assert.equal(audioContexts, 0); assert.equal(captureRequests, 0);
  assert.equal(reads.length, 6);
  console.log("Mobile Live app: profile, navigation, exclusive text/audio, transcripts and lifecycle PASS (inert client)");
})().catch(error => { console.error(error); process.exitCode = 1; });

// Synthetic clocks and inert DOM, no audio device or server.
function testCaptions() {
  let now = 0;
  const box = node("caption"), toggle = node("toggle");
  box.hidden = true;
  const page = {getElementById:id=>id === "jade-captions" ? box : toggle,
    addEventListener(){}, hidden:false};
  const frame = {addEventListener(){}};
  const js = path.join(__dirname, "../src/jade_runtime/mobile_web/captions.js");
  vm.runInNewContext(fs.readFileSync(js, "utf8"), {
    window:frame, document:page, performance:{now:()=>now}
  });
  const c = frame.JadeCaptions, a = "Regarde par la fenêtre.", b = "La neige commence à tomber.";
  c.begin(a + " " + b);
  c.schedule(.3, 1); c.schedule(4, 1); c.complete(); c.tick(.5);
  assert(box.hidden, "opt-in only");
  toggle.checked = true; toggle.handlers.change();
  c.tick(.2); assert(box.hidden);
  c.tick(.6); assert.equal(box.textContent, a);
  c.tick(2); assert(box.hidden, "the gap between PCM buffers is not speech");
  c.tick(4.8); assert.equal(box.textContent, b);
  c.tick(5); assert(box.hidden);
  c.endClassic();
  const live = (id, role="assistant", text=a, rev=1, status="received", end=1200) =>
    c.transcript({session_id:id, revision:rev, segments:[{
      role, text, segment_id:"one", start_ms:0, end_ms:end, status
    }]}, "s1");
  live("s2"); c.playback("s1", true); assert(box.hidden, "other session");
  live("s1","user"); c.playback("s1",true); assert(box.hidden, "no microphone captions");
  live("s1","assistant","[INTENT:tender] " + a + " " + b, 2);
  assert(box.hidden, "transcript alone is not playback");
  c.playback("s1",true); assert.equal(box.textContent,a);
  now = 950; c.playback("s1",true); assert.equal(box.textContent,b);
  live("s1","assistant","Ancien",1); c.playback("s1",true);
  assert.equal(box.textContent,b);
  now = 1700; c.playback("s1",false); assert(box.hidden);
  live("s1","assistant","[INTENT:tender] " + a + " " + b, 3);
  c.playback("s1",true); assert(box.hidden, "no replay on a new audio burst");
  live("s1","assistant","[INTENT:tender] " + a + " " + b + " La suite.",4,"received",2000);
  c.playback("s1",true); assert.equal(box.textContent,"La suite.");
  live("s1","assistant","La suite.",5,"interrupted"); assert(box.hidden);
  c.reset(); c.playback("s1",true); assert(box.hidden);

  // The closing words must still be reached after a long, expanding reply.
  const text = (a + " ").repeat(24) + b;
  c.begin(text); c.schedule(0, 30); c.complete(); c.tick(29.95);
  assert.equal(box.textContent, b);
  c.endClassic();
  now = 0;
  live("s1","assistant", a, 1); c.playback("s1", true);
  live("s1","assistant", text, 2, "received", 30000);
  now = 29950; c.playback("s1", true);
  assert.equal(box.textContent, b);
  c.endLive(); assert(box.hidden);

  // The provider can append to the same segment after a long silent gap.
  // Never redistribute words already arriving at speech speed over that gap.
  now = 0;
  live("s1","assistant", a, 1); c.playback("s1", true);
  now = 1500; c.playback("s1", false);
  now = 12000;
  live("s1","assistant", a + " " + b, 2, "received", 12000);
  c.playback("s1", true);
  assert.equal(box.textContent, b);
  now = 13600;
  live("s1","assistant", a + " " + b + " La suite.", 3, "received", 13600);
  c.playback("s1", true);
  assert.equal(box.textContent, "La suite.");
  c.endLive(); assert(box.hidden);
}
testCaptions();
