"use strict";
(() => {
  const room = document.querySelector(".room");
  const scene = document.querySelector(".room-art");
  const roomSelect = document.getElementById("room-selector");
  if (!room || !scene || !roomSelect) return;

  const staticImage = scene.querySelector(".room-plane > img");
  if (!staticImage) return;
  const staticSources = Object.freeze({
    kitchen: "/assets/room-kitchen-portrait.avif",
    living: "/assets/room-living-portrait.avif"
  });
  const rooms = ["bedroom", ...Object.keys(staticSources)];
  const loads = new Map();
  let activeRoom = "bedroom";
  let selectionRevision = 0;

  function loadStaticRoom(next) {
    if (!loads.has(next)) {
      const image = new Image();
      image.src = staticSources[next];
      const pending = image.decode().then(() => {
        if (!image.naturalWidth || !image.naturalHeight) throw new Error("room unavailable");
        return image.src;
      }).catch(error => {
        loads.delete(next);
        throw error;
      });
      loads.set(next, pending);
    }
    return loads.get(next);
  }

  async function changeRoom(next, manualChoice = false, current = () => true) {
    if (!rooms.includes(next)) return;
    const revision = ++selectionRevision;
    loading = true;
    let source = null;
    try {
      if (next !== "bedroom") source = await loadStaticRoom(next);
    } catch (_) {
      if (revision === selectionRevision) { roomSelect.value = activeRoom; loading = false; }
      return;
    }
    // A previous decode must never replace a more recently selected room.
    if (revision !== selectionRevision) return;
    loading = false;
    if (!current()) return;
    if (manualChoice) {
      pending = true;
      window.JadePreferences?.set("roomPending", true);
    }
    if (source !== null) staticImage.src = source;
    activeRoom = next;
    window.JadePreferences?.set("room", next);
    room.dataset.room = next;
    roomSelect.value = next;
    room.dispatchEvent(new Event("jade-room-changed"));
    const url = new URL(window.location.href);
    if (next === "bedroom") url.searchParams.delete("room");
    else url.searchParams.set("room", next);
    window.history.replaceState(window.history.state, "", url.pathname + url.search + url.hash);
    return true;
  }

  // The existing appearance timer drives both selectors. Never let a slow
  // image, a late acknowledgment or a stale GET undo a local choice.
  let pending = window.JadePreferences?.get("roomPending", false);
  let acknowledged = null, loading = false;
  const ready = () => !document.hidden && room.dataset.arActive !== "true";
  const revisionOK = value => typeof value === "string" && /^[a-f0-9]{32}$/.test(value);
  function manual(next) {
    void changeRoom(next, true);
  }
  window.JadeRooms = Object.freeze({
    ready,
    async sync(command, report, connected) {
      if (!ready() || !connected() || loading || !command) return;
      const {room:requested, revision} = command;
      if (revision !== null && (!revisionOK(revision) || !rooms.includes(requested))) return;
      if (!pending && revision && revision === acknowledged && requested === activeRoom) return;
      const current = () => ready() && connected();
      if (!pending && requested && requested !== activeRoom) {
        if (!await changeRoom(requested, false, current)) return;
      }
      if (!current() || loading) return;
      const at = selectionRevision;
      const ack = await report(pending ? {room:activeRoom} : {room:activeRoom, revision});
      if (current() && at === selectionRevision && ack?.status === "accepted" &&
          ack.room === activeRoom && revisionOK(ack.revision)) {
        acknowledged = ack.revision;
        if (pending) window.JadePreferences?.set("roomPending", false);
        pending = false;
      }
    },
  });
  roomSelect.addEventListener("change", () => manual(roomSelect.value));
  const fromUrl = new URLSearchParams(window.location.search).get("room");
  const saved = window.JadePreferences?.get("room", "bedroom");
  if (rooms.includes(fromUrl) && fromUrl !== saved) manual(fromUrl);
  else if (rooms.includes(saved) && saved !== "bedroom") void changeRoom(saved);
  document.dispatchEvent?.(new Event("jade-rooms-ready"));
})();
