"use strict";
const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const read = file => fs.readFileSync(path.resolve(__dirname, "../src/jade_runtime/mobile_web/" + file), "utf8");

async function test() {
  const credential = "x".repeat(45);
  const target = "https://notes.example.ts.net:9443";
  const env = {
    document:{getElementById:()=>null}, window:{}, TextEncoder, TextDecoder, btoa, atob,
    crypto:crypto.webcrypto, AbortController, setTimeout, clearTimeout,
    fetch:async (url, opts) => {
      assert.equal(url, target + "/v1/notes");
      assert(!JSON.stringify(opts).includes(credential));
      const proof = crypto.createHmac("sha256", credential).update("jade-notes-v1/access/" + target).digest("hex");
      assert.equal(opts.headers.Authorization, "Bearer " + proof);
      assert.equal(opts.redirect, "error");
      return {ok:true, json:async () => ({notes:[]})};
    }
  };
  vm.runInNewContext(read("carnet.js"), env);
  const {connect} = env.window.JadeNotebook;
  await assert.rejects(connect("https://elsewhere.invalid", credential));
  const link = await connect(target, credential), data = {text:"Un message à reprendre", due:Date.now(), created:Date.now()};
  const row = await link.seal(data);
  assert(!JSON.stringify(row).includes(data.text));
  assert.equal(JSON.stringify(await link.open(row)), JSON.stringify(data));
  await assert.rejects(link.open({...row, id:"0".repeat(32)}));
  await assert.rejects((await connect(target, "y".repeat(45))).open(row));
  assert.deepEqual(await link.call({action:"list"}), {notes:[]});
  const listeners = {};
  let status = 200, active = true;
  const origin = "https://jade.example.ts.net";
  vm.runInNewContext(read("sw.js"), {
    self:{location:{origin}, addEventListener:(name, fn) => {listeners[name] = fn;}},
    caches:{has:async name => name === "jade-notes-shell-v1" && active,
      open:async () => ({match:async request => ({status:200, cached:request})})},
    URL, AbortController, setTimeout, clearTimeout,
    fetch:async () => { if (!status) throw Error("offline"); return {status}; }
  });
  const navigate = (url = "/") => {
    let result;
    listeners.fetch({request:{mode:"navigate", method:"GET", url:origin + url, headers:{has:()=>false}},
      respondWith:p => {result=p;}});
    return result;
  };
  for (status of [200,401,403]) assert.equal((await navigate()).status, status);
  for (status of [503,0]) assert.equal((await navigate()).cached, "/assets/carnet.html");
  await assert.rejects(navigate("/api/chat"));
  active = false;
  await assert.rejects(navigate());
  console.log("Carnet · scoped access, encrypted drafts, fallback and refusal PASS");
}

test().catch(error => { console.error(error); process.exitCode = 1; });
