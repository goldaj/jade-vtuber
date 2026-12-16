/* Simulated cellular transport: only verified public r21 art is cached. */
"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const {createHash,webcrypto} = require("node:crypto");
const source = fs.readFileSync(path.join(__dirname,
  "../src/jade_runtime/mobile_web/sw.js"),"utf8");
const origin = "https://jade.example";
const size = 1048576;
const asset = new Uint8Array(size * 2 + 17).fill(42);
const digest = createHash("sha256").update(asset).digest("hex");
const url = origin + "/models/next/public-v1/" + digest + "/texture.png";

function client({failOffset = -1, corrupt = false, denied = false, quota = false,
  truncated = false, fullResponse = false, omitLength = false, ar = false} = {}) {
  const handlers = {}, records = new Map(), calls = [];
  let interrupted = false;
  const cache = {
    async match(key) { return records.get(key)?.clone(); },
    async put(key,value) {
      if (quota) throw Error("quota");
      records.set(key,value.clone());
    },
    async keys() { return Array.from(records.keys()); },
    async delete(key) { return records.delete(key); }
  };
  const ctx = {
    self:{location:{origin},addEventListener(name,fn){handlers[name]=fn;}},
    URL,Response,Request,Headers,Uint8Array,AbortController,crypto:webcrypto,
    caches:{async open(name) { assert.equal(name,ar ? "jade-ar-public-model-v1" : "jade-r21-public-assets-v1"); return cache; }},
    setTimeout(fn,ms) { return ms === 60000 ? setTimeout(fn,ms) : setTimeout(fn,0); },
    clearTimeout,
    async fetch(input,options) {
      const href = typeof input === "string" ? input : input.url;
      const range = options.headers?.Range;
      calls.push({href,range,cache:options.cache});
      assert.equal(options.cache,"no-store");
      if (!range) return new Response("network only");
      if (denied) return new Response(null,{status:403});
      const match = /^bytes=(\d+)-(\d+)$/.exec(range);
      const start = Number(match[1]), end = Math.min(Number(match[2]),asset.length-1);
      if (start === failOffset && !interrupted) {
        interrupted = true;
        return new Response(null,{status:502});
      }
      if (fullResponse) return new Response(asset,{status:200,headers:{"Content-Type":"image/png"}});
      let data = asset.slice(start,end+1);
      if (corrupt && start === 0) data[0] = 17;
      const headers = {"Content-Type":ar ? "model/gltf-binary" : "image/png",
        "Content-Range":"bytes "+start+"-"+end+"/"+asset.length};
      if (!omitLength) headers["Content-Length"] = String(data.length);
      if (truncated && start === size && !interrupted) {
        interrupted = true;
        data = data.slice(0,42);
      }
      return new Response(data,{status:206,headers});
    }
  };
  vm.runInNewContext(source,ctx,{filename:"sw.js"});
  function request(href,headers) {
    let result;
    handlers.fetch({request:new Request(href,{headers}),respondWith(value){result=value;}});
    return result;
  }
  return {request,records,calls};
}

(async () => {
  const slow = client({failOffset:size});
  const response = await slow.request(url);
  assert.equal(response.status,200);
  assert.deepEqual(new Uint8Array(await response.arrayBuffer()),asset);
  assert.deepEqual(slow.calls.map(x=>x.range),[
    "bytes=0-1048575","bytes=1048576-2097151",
    "bytes=1048576-2097151","bytes=2097152-3145727"
  ],"only the interrupted block is repeated");
  assert.equal(slow.records.size,1);
  const cached = await slow.request(url);
  assert.deepEqual(new Uint8Array(await cached.arrayBuffer()),asset);
  assert.equal(slow.calls.length,4,"a Wi-Fi download is reused without a cellular transfer");
  for (const suffix of ["/assets/avatar-models.json","/assets/salon.html","/api/documents/secret",
    "/api/live/control","/models/next/Jade.model3.json","/models/next/private.png"]) {
    assert.equal(await (await slow.request(origin+suffix)).text(),"network only");
  }
  assert.equal(await (await slow.request(url,{Authorization:"Bearer private"})).text(),"network only");
  assert.equal(await (await slow.request(url,{Range:"bytes=0-3"})).text(),"network only");
  assert.equal(await (await slow.request(url+"?private=1")).text(),"network only");
  assert.equal(slow.records.size,1,"other routes or authenticated requests never enter the asset cache");
  // Simulate an update. A previous revision must yield room for the entire new package.
  const current = Array.from({length:5}, (_, i) => url.replace("texture.png", "current-" + i + ".png"));
  for (const item of current) {
    const file = await slow.request(item);
    assert.equal(file.status, 200);
    await file.arrayBuffer();
  }
  assert.deepEqual([...slow.records.keys()], current, "retain a complete five-file r21 release");
  const transfers = slow.calls.length;
  for (const item of current) await (await slow.request(item)).arrayBuffer();
  assert.equal(slow.calls.length, transfers);
  const partial = client({truncated:true,omitLength:true});
  assert.deepEqual(new Uint8Array(await (await partial.request(url)).arrayBuffer()),asset);
  assert.deepEqual(partial.calls.map(x=>x.range),slow.calls.slice(0,4).map(x=>x.range),
    "a truncated chunk is retried even when the proxy omits Content-Length");
  const noRange = client({fullResponse:true});
  assert.deepEqual(new Uint8Array(await (await noRange.request(url)).arrayBuffer()),asset);
  assert.equal(noRange.calls.length,1,"a proxy ignoring Range can return a hash-verified full file");
  const bad = client({corrupt:true});
  assert.equal((await bad.request(url)).status,503);
  assert.equal(bad.records.size,0,"a corrupt transfer is never cached");
  const denied = client({denied:true});
  assert.equal((await denied.request(url)).status,403);
  assert.equal(denied.calls.length,1,"permission errors are not retried");
  assert.equal(denied.records.size,0);
  const noStorage = client({quota:true});
  assert.deepEqual(new Uint8Array(await (await noStorage.request(url)).arrayBuffer()),asset);
  assert.equal(noStorage.records.size,0,"a full cache does not block r21");
  const ar = client({ar:true,failOffset:size});
  const model = origin + "/assets/ar/public-v1/" + digest + "/jade.glb";
  const glb = await ar.request(model);
  assert.equal(glb.headers.get("Content-Type"), "model/gltf-binary");
  assert.deepEqual(new Uint8Array(await glb.arrayBuffer()), asset);
  await ar.request(model);
  assert.equal(ar.calls.length, 4, "subsequent AR activation uses the verified GLB");
  assert.equal(await (await ar.request(model.replace("jade.glb", "local.glb"))).text(), "network only");
  console.log("Public r21 assets: ranges, retry, verified cache, private-route isolation PASS");
})().catch(error=>{console.error(error);process.exitCode=1;});
