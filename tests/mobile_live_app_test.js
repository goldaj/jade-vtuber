/* Product integration with an inert Live double: no microphone or network. */
"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const elements = new Map(), windows = {}, documents = {}, requests = [], stops = [], avatarEvents = [];
let serial = 0, liveOptions, toggles = 0, refreshes = 0, pendingClose = null, holdPreference = true;
let visionUnavailable = false, holdVision = false, resolveVision;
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
    replaceChildren() { this.children.forEach(value => { value.parentElement = null; }); this.children = []; },
    querySelector() { return element("fake-submit"); }, focus() {}, getBoundingClientRect() { return {width:640}; }};
}
function element(id) { if (!elements.has(id)) elements.set(id, node(id)); return elements.get(id); }
const shell = element("shell"); shell.dataset.view = "home";
const navigation = ["home", "chat", "profile"].map(view => {
  const value = element("nav-" + view); value.dataset.viewTarget = view; return value;
});
const document = {hidden:false, documentElement:{}, body:element("body"),
  getElementById:element, querySelectorAll:selector => selector === ".app-nav-item" ? navigation : [],
  querySelector:selector => ({".shell":shell, ".room-bottom":element("room-bottom"), ".room-plane":element("room-plane")})[selector] || null,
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
const sandbox = {window, document, navigator:{}, crypto:window.crypto, performance:{now:() => 0},
  AbortController, btoa, setTimeout, clearTimeout, setInterval:() => 1, clearInterval() {},
  requestAnimationFrame:() => 1, cancelAnimationFrame() {}, URL, Blob, console,
  async fetch(url, options) {
    requests.push({url, options});
    if (url === "/api/chat") return {status:200, ok:true, json:async () => ({reply:"Réponse classique", intent:"neutral"})};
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
  liveOptions.onIntent("excited");
  assert.equal(avatarEvents.at(-1)[2].deferMotion, true, "the next reply waits for audible audio");
  liveOptions.onPlayback(.5, true);
  assert.deepEqual(avatarEvents.at(-1), ["motion", 0], "the next reply in the same session animates when audible");
  liveOptions.onPlayback(.4, true);
  assert.deepEqual(avatarEvents.at(-1), ["speaking", true], "audio frames never restart the gesture");

  for (const intent of ["sad", "angry"]) {
    liveOptions.onPlayback(0, false);
    liveOptions.onIntent(intent);
    assert.equal(avatarEvents.at(-1)[1], intent, "new intentions reach the same avatar path as the original seven");
    assert.equal(avatarEvents.at(-1)[2].deferMotion, true);
    const motions = avatarEvents.filter(event => event[0] === "motion").length;
    liveOptions.onPlayback(.5, true);
    liveOptions.onPlayback(.3, true);
    assert.equal(avatarEvents.filter(event => event[0] === "motion").length, motions + 1,
      `${intent}: one r21 motion starts when its audio is played`);
  }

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
