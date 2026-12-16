/* Jade PWA worker: network-only for private app data.
 * Push events are OS-driven. No persistent microphone, LLM loop or credentials.
 * Payload contains only an opaque reminder ID, not the reminder's private text.
 */
"use strict";
self.addEventListener("install", () => { self.skipWaiting(); });
self.addEventListener("activate", event => {
  event.waitUntil(self.clients.claim());
});
// Only content-addressed, published avatar binaries can enter the model caches.
// The server reserves this namespace and verifies the exact public SHA-256.
// Everything else, including the catalogue, manifest, salon and API, remains
// network-only. No private model override or credentials are persisted.
const R21_CACHE = "jade-r21-public-assets-v1";
const PUBLIC_R21 = /^\/models\/next\/public-v1\/([0-9a-f]{64})\/[A-Za-z0-9_.-]+\.(png|moc3)$/;
const PUBLIC_AR = /^\/assets\/ar\/public-v1\/([0-9a-f]{64})\/jade\.glb$/;
const AR_CACHE = "jade-ar-public-model-v1";
const PART_BYTES = 1048576;
const MAX_ASSET_BYTES = 40000000;
const MAX_CACHE_ENTRIES = 5; // r21 v50.1 MOC and all four atlases
const PART_TIMEOUT_MS = 60000;

function unavailable(status = 503) {
  const error = new Error("r21 public asset unavailable");
  error.status = status;
  return error;
}

async function readPart(url, start, total, mime) {
  const end = start + PART_BYTES - 1;
  for (let attempt = 0; attempt < 3; attempt++) {
    if (attempt) await new Promise(resolve => setTimeout(resolve, 500 * attempt));
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), PART_TIMEOUT_MS);
    try {
      const response = await fetch(url, {
        method:"GET", mode:"same-origin", credentials:"omit", cache:"no-store",
        redirect:"error", headers:{Range:"bytes=" + start + "-" + end}, signal:controller.signal
      });
      if (![200,206].includes(response.status)) {
        const error = unavailable(response.status);
        if (![429,500,502,503,504].includes(response.status)) error.permanent = true;
        await response.body?.cancel().catch(() => {});
        throw error;
      }
      if ((response.headers.get("Content-Type") || "").split(";")[0].trim() !== mime) {
        await response.body?.cancel().catch(() => {});
        throw unavailable();
      }
      const lengthHeader = response.headers.get("Content-Length");
      const length = lengthHeader === null ? null : Number(lengthHeader);
      if (length !== null && (!Number.isSafeInteger(length) || length < 1 || length > MAX_ASSET_BYTES)) {
        await response.body?.cancel().catch(() => {});
        throw unavailable();
      }
      // A proxy ignoring the Range header can still return a full asset on
      // the first request. It must pass the same final SHA-256 verification.
      if (response.status === 200) {
        if (start !== 0) {
          await response.body?.cancel().catch(() => {});
          throw unavailable();
        }
        const data = new Uint8Array(await response.arrayBuffer());
        if (data.length < 1 || data.length > MAX_ASSET_BYTES ||
            (length !== null && data.length !== length)) throw unavailable();
        return {data,total:data.length};
      }
      const range = /^bytes (\d+)-(\d+)\/(\d+)$/.exec(response.headers.get("Content-Range") || "");
      const size = range ? Number(range[3]) : 0;
      if (!range || !Number.isSafeInteger(size) || size < 1 || size > MAX_ASSET_BYTES ||
          (total !== null && size !== total) || Number(range[1]) !== start ||
          Number(range[2]) !== Math.min(end, size - 1) ||
          (length !== null && length !== Number(range[2]) - start + 1)) {
        await response.body?.cancel().catch(() => {});
        throw unavailable();
      }
      const data = new Uint8Array(await response.arrayBuffer());
      if (data.length !== Number(range[2]) - start + 1 || data.length > PART_BYTES)
        throw unavailable();
      return {data,total:size};
    } catch (error) {
      if (error?.permanent || attempt === 2) throw error;
    } finally { clearTimeout(timeout); }
  }
  throw unavailable();
}

async function publicAsset(url, match, isAR) {
  let cache;
  try {
    cache = await caches.open(isAR ? AR_CACHE : R21_CACHE);
    const cached = await cache.match(url);
    if (cached) return cached;
  } catch (_) { /* Quota/storage failure must not block network loading. */ }
  try {
    const mime = isAR ? "model/gltf-binary" : match[2] === "png" ? "image/png" : "application/octet-stream";
    const first = await readPart(url, 0, null, mime);
    const bytes = new Uint8Array(first.total);
    bytes.set(first.data);
    for (let offset = first.data.length; offset < bytes.length;) {
      const part = await readPart(url, offset, bytes.length, mime);
      bytes.set(part.data, offset);
      offset += part.data.length;
    }
    const digest = new Uint8Array(await crypto.subtle.digest("SHA-256", bytes));
    const hex = Array.from(digest, value => value.toString(16).padStart(2, "0")).join("");
    if (hex !== match[1]) throw unavailable();
    const response = new Response(bytes, {status:200, headers:{
      "Content-Type":mime, "Content-Length":String(bytes.length),
      "Cache-Control":"no-store", "X-Content-Type-Options":"nosniff"
    }});
    if (cache) {
      try {
        await cache.put(url, response.clone());
        const keys = await cache.keys();
        const limit = isAR ? 1 : MAX_CACHE_ENTRIES;
        for (const key of keys.slice(0, Math.max(0, keys.length - limit))) {
          await cache.delete(key);
        }
      } catch (_) { /* Return the verified asset even when storage is full. */ }
    }
    return response;
  } catch (error) {
    // Preserve final access/missing-file errors, without leaking private data.
    const status = [400,401,403,404,416].includes(error?.status) ? error.status : 503;
    return new Response(null, {status, headers:{"Cache-Control":"no-store"}});
  }
}

// The explicit offline option stores only this small static shell. Never
// replay the salon, API, model, authentication, authored text or notifications.
const NOTES = "jade-notes-shell-v1";
const NOTE_FILES = ["/assets/carnet.html", "/assets/carnet.css", "/assets/carnet.js"];
async function notesOrNetwork(request, page) {
  const network = () => fetch(request, {cache:"no-store"});
  let cached;
  try {
    if (await caches.has(NOTES)) {
      cached = await (await caches.open(NOTES)).match(page ? NOTE_FILES[0] : request);
    }
  } catch (_) { /* A missing cache does not affect online requests. */ }
  if (!cached) return network();
  if (!page) return cached;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 6500);
  try {
    const response = await fetch(request, {cache:"no-store", signal:controller.signal});
    // A real access denial must reach the browser unchanged.
    if (response.status < 500) return response;
    await response.body?.cancel().catch(() => {});
  } catch (_) { /* The computer may be asleep. */ }
  finally { clearTimeout(timer); }
  return cached;
}

self.addEventListener("fetch", event => {
  if (event.request.method !== "GET") return;
  const url = new URL(event.request.url);
  if (url.origin !== self.location.origin) return;
  const page = event.request.mode === "navigate" && url.pathname === "/";
  if ((page || NOTE_FILES.includes(url.pathname)) && !url.search &&
      !event.request.headers.has("Authorization") && !event.request.headers.has("Range")) {
    event.respondWith(notesOrNetwork(event.request, page));
    return;
  }
  const ar = PUBLIC_AR.exec(url.pathname);
  const match = ar || PUBLIC_R21.exec(url.pathname);
  if (match && !url.search && !url.hash && !event.request.headers.has("Authorization") &&
      !event.request.headers.has("Range") && typeof crypto !== "undefined" && crypto.subtle) {
    event.respondWith(publicAsset(url.href, match, Boolean(ar)));
  } else {
    event.respondWith(fetch(event.request, {cache:"no-store"}));
  }
});
self.addEventListener("push", event => {
  let payload = {};
  try { payload = event.data ? event.data.json() : {}; } catch (_) { /* generic fallback */ }
  const id = typeof payload.id === "string" && /^[0-9a-f]{24}$/.test(payload.id)
    ? payload.id : null;
  event.waitUntil(self.registration.showNotification("Jade · Rappel", {
    body:"Jade a un rappel pour toi.",
    icon:"/icon-192.png",
    badge:"/icon-192.png",
    tag:id ? "jade-reminder-" + id : "jade-reminder",
    renotify:false,
    data:{id},
  }));
});
self.addEventListener("notificationclick", event => {
  event.notification.close();
  const id = event.notification.data && event.notification.data.id;
  const valid = typeof id === "string" && /^[0-9a-f]{24}$/.test(id);
  const target = valid ? "/#reminder-" + id : "/";
  event.waitUntil((async () => {
    const windows = await self.clients.matchAll({type:"window", includeUncontrolled:true});
    const existing = windows.find(client => client.url.startsWith(self.registration.scope));
    if (existing) {
      await existing.focus();
      if (valid) existing.postMessage({type:"jade-open-reminder", id});
      return;
    }
    await self.clients.openWindow(target);
  })());
});
