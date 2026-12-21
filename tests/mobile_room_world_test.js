/* Exercise the salon's ambience switch with the real device preferences. */
"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const {test} = require("node:test");
const web = path.join(__dirname, "../src/jade_runtime/mobile_web");
const read = name => fs.readFileSync(path.join(web, name), "utf8");
const settle = () => new Promise(resolve => setImmediate(resolve));
const city = {label:"Strasbourg", latitude:48.58, longitude:7.75, time_zone:"Europe/Paris"};

function openSalon(storage = new Map(), savedPlace) {
  let offset = 0;
  class Clock extends Date {
    static now() { return Date.now() + offset; }
  }
  const elements = new Map();
  for (const [tag, id] of read("salon.html").matchAll(/<[^>]+\bid="(room-world-[^"]+)"[^>]*>/g)) {
    const element = Object.assign(new EventTarget(), {
      checked:/\bchecked\b/.test(tag), hidden:/\bhidden\b/.test(tag), value:"", textContent:"",
      replaceChildren(...children) { this.children = children; }
    });
    elements.set(id, element);
  }
  const find = id => elements.get("room-world-" + id);
  const room = Object.assign(new EventTarget(), {dataset:{room:"bedroom"}});
  const exterior = {dataset:{}};
  elements.set("bedroom-exterior", exterior);
  elements.set("side-exterior", {dataset:{}});
  const document = Object.assign(new EventTarget(), {
    hidden:false, querySelector:selector => selector === ".room" ? room : null,
    getElementById:id => elements.get(id)
  });
  const timers = new Set(), positions = [], reports = [], requests = [];
  const window = {
    localStorage:{getItem:key => storage.get(key) ?? null, setItem:(key, value) => storage.set(key, value)},
    setTimeout(callback) { timers.add(callback); return callback; },
    clearTimeout:handle => timers.delete(handle)
  };
  const navigator = {geolocation:{getCurrentPosition:success => positions.push(success)}};
  class Option {
    constructor(label, value) { this.label = label; this.value = value; }
  }
  const context = vm.createContext({window, document, navigator, AbortController, Option, Date:Clock});
  vm.runInContext(read("preferences.js"), context);
  if (savedPlace) window.JadePreferences.set("worldPlace", savedPlace);
  vm.runInContext(read("room-world.js"), context);
  function request(_route, body, signal) {
    if (body.action === "report") {
      reports.push(body);
      return Promise.resolve({status:"ready"});
    }
    return new Promise(resolve => requests.push({body, signal, resolve}));
  }
  const world = window.JadeRoomWorld.mount(request, "test-instance");
  assert.ok(world, "salon.html contains the controls required to mount room-world.js");
  function toggle(enabled) {
    find("enabled").checked = enabled;
    find("enabled").dispatchEvent(new Event("change"));
  }
  function advance(ms) {
    offset += ms;
    Array.from(timers).forEach(callback => callback());
  }
  return {world, toggle, find, room, document, timers, positions, reports, requests, exterior, advance};
}

function observed(condition) {
  const now = Math.floor(Date.now() / 1000);
  return {status:"ready", condition, observed_at:now, expires_at:now + 900};
}

test("Jade only reports the new weather when the matching bedroom is on screen", async () => {
  const salon = openSalon(new Map(), city);
  const last = () => salon.reports.at(-1);
  salon.world.start();
  salon.requests[0].resolve(observed("storm"));
  await settle();
  assert.equal(last().condition, null, "image not yet decoded");
  const {worldSeason, worldPhase} = salon.room.dataset;
  for (const w of ["rain", "storm"]) {
    salon.exterior.dataset.scene = [worldSeason, w, worldPhase].join("/");
    salon.room.dispatchEvent(new Event("jade-exterior-changed"));
    assert.equal(last().condition, w === "storm" ? "storm" : null);
  }
  salon.room.dataset.arActive = "true";
  salon.room.dispatchEvent(new Event("jade-ar-changed"));
  assert.equal(last().visible, false);
  delete salon.room.dataset.arActive;
  salon.room.dispatchEvent(new Event("jade-ar-changed"));
  assert.equal(last().visible, true);
  assert.equal(last().condition, "storm");
  salon.toggle(false);
  salon.room.dispatchEvent(new Event("jade-exterior-changed"));
  assert.equal(last().condition, null);
  assert.equal(salon.requests.length, 1, "painting a window does not query the weather provider");
});

test("weather refresh avoids a sunny flash but expires the reported observation immediately", async () => {
  const salon = openSalon(new Map(), city);
  salon.world.start();
  salon.requests[0].resolve(observed("snow"));
  await settle();
  const d = salon.room.dataset;
  salon.exterior.dataset.scene = [d.worldSeason, "snow", d.worldPhase].join("/");
  salon.room.dispatchEvent(new Event("jade-exterior-changed"));
  assert.equal(salon.reports.at(-1).condition, "snow");
  salon.advance(900000);
  assert.equal(salon.requests.length, 2);
  assert.equal(d.worldWeather, "snow");
  assert.equal(salon.reports.at(-1).condition, null);
  salon.advance(2100);
  assert.equal(d.worldWeather, undefined, "a slow provider cannot freeze the old weather");
  salon.world.stop();
});

test("turn off the rendered effects, remember the switch and restore the selected city", async () => {
  const storage = new Map();
  const salon = openSalon(storage, city);
  salon.world.start();
  assert.equal(salon.find("enabled").checked, true, "existing installations retain their ambience");
  salon.requests[0].resolve(observed("rain"));
  await settle();
  assert.equal(salon.room.dataset.worldWeather, "rain");
  assert.ok(salon.room.dataset.worldPhase && salon.room.dataset.worldSeason);

  salon.toggle(false);
  assert.deepEqual(salon.room.dataset, {room:"bedroom"});
  const original = salon.reports.at(-1);
  assert.equal(original.visible, true);
  for (const field of ["phase", "season", "condition", "observed_at", "expires_at"])
    assert.equal(original[field], null, field + " cleared in the report for Jade");
  const controls = salon.find("controls");
  assert.ok(controls.hidden || controls.disabled || controls.inert);
  salon.room.dataset.room = "kitchen";
  salon.room.dispatchEvent(new Event("jade-room-changed"));
  assert.equal(salon.reports.at(-1).room, "kitchen");
  assert.equal(salon.reports.at(-1).condition, null);
  salon.document.hidden = true;
  salon.document.dispatchEvent(new Event("visibilitychange"));
  assert.equal(salon.reports.at(-1).visible, false);
  assert.equal(salon.timers.size, 0);
  salon.document.hidden = false;
  salon.document.dispatchEvent(new Event("visibilitychange"));
  assert.equal(salon.reports.at(-1).visible, true);
  salon.world.stop();
  assert.equal(salon.reports.at(-1).visible, false);
  assert.equal(salon.timers.size, 0);
  salon.world.start();
  assert.equal(salon.requests.length, 1);
  assert.equal(salon.reports.at(-1).condition, null);

  const reopened = openSalon(storage);
  reopened.world.start();
  assert.equal(reopened.find("enabled").checked, false);
  assert.equal(reopened.requests.length, 0);
  assert.equal(reopened.positions.length, 0);
  reopened.toggle(true);
  assert.equal(reopened.requests.length, 1);
  const lookup = reopened.requests[0];
  assert.deepEqual([lookup.body.action, lookup.body.latitude, lookup.body.longitude],
                   ["weather", city.latitude, city.longitude]);
  assert.equal(reopened.positions.length, 0);
  lookup.resolve(observed("snow"));
  await settle();
  for (const name of ["bedroom", "kitchen", "living"]) {
    reopened.room.dataset.room = name;
    reopened.room.dispatchEvent(new Event("jade-room-changed"));
    assert.equal(reopened.room.dataset.worldWeather, "snow");
    assert.equal(reopened.reports.at(-1).room, name);
    assert.equal(reopened.reports.at(-1).visible, true);
    assert.equal(reopened.reports.at(-1).condition, null, "wait for the actual room and landscape");
    if (name !== "bedroom") {
      const side = reopened.document.getElementById("side-exterior");
      const d = reopened.room.dataset;
      side.dataset.scene = [d.worldSeason, "snow", d.worldPhase].join("/");
      side.dataset.room = name;
      reopened.room.dispatchEvent(new Event("jade-exterior-changed"));
      assert.equal(reopened.reports.at(-1).condition, "snow");
    }
  }
  reopened.room.dataset.room = "dressing";
  reopened.room.dispatchEvent(new Event("jade-room-changed"));
  assert.equal(reopened.room.dataset.worldWeather, undefined);
  assert.equal(reopened.reports.at(-1).room, "dressing");
  assert.equal(reopened.reports.at(-1).condition, null);
  assert.equal(reopened.reports.at(-1).phase, null);
  reopened.room.dataset.room = "bedroom";
  reopened.room.dispatchEvent(new Event("jade-room-changed"));
  assert.equal(reopened.room.dataset.worldWeather, "snow");
  assert.equal(reopened.requests.length, 1, "changing rooms reuses the current observation");
  const again = openSalon(storage);
  again.world.start();
  assert.equal(again.find("enabled").checked, true);
  assert.equal(again.requests.length, 1);
});

test("late location, weather and city search cannot reactivate a disabled ambience", async () => {
  const salon = openSalon();
  const position = {coords:{latitude:city.latitude, longitude:city.longitude}};
  salon.world.start();
  assert.equal(salon.positions.length, 1);
  salon.toggle(false);
  salon.room.dispatchEvent(new Event("jade-room-changed"));
  salon.document.dispatchEvent(new Event("visibilitychange"));
  salon.positions[0](position);
  assert.equal(salon.requests.length, 0);
  assert.equal(salon.positions.length, 1);

  salon.toggle(true);
  salon.positions[1](position);
  salon.find("city").value = city.label;
  salon.find("search").dispatchEvent(new Event("submit", {cancelable:true}));
  const [weather, search] = salon.requests;
  assert.equal(weather.body.action, "weather");
  assert.equal(search.body.action, "search");
  salon.toggle(false);
  assert.equal(weather.signal.aborted, true);
  assert.equal(search.signal.aborted, true);
  weather.resolve(observed("rain"));
  search.resolve({status:"ready", places:[city]});
  await settle();
  assert.deepEqual(salon.room.dataset, {room:"bedroom"});
  assert.equal(salon.find("places").hidden, true);
  assert.equal(salon.reports.at(-1).visible, true);
  assert.equal(salon.reports.at(-1).condition, null);
});
