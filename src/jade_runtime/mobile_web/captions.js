/* Playback owns the subtitle clock. Nothing here opens the mic, starts an
 * animation loop or asks a provider to align a word. */
"use strict";
(() => {
  const box = document.getElementById("jade-captions");
  const option = document.getElementById("captions-enabled");
  if (!box || !option) return;
  const prefs = window.JadePreferences;
  let active = prefs?.get("captionsEnabled", false) === true;
  let classic = null, live = null;
  let visible = "";

  function show(text = "") {
    if (!active || document.hidden) text = "";
    if (text === visible) return;
    visible = text;
    box.textContent = text;
    box.hidden = !text;
  }

  function reset() {
    live = classic = null;
    show();
  }

  // Compact groups with punctuation breaks. Without word times, distribute
  // them by the weight of the written phrase, including a short pause.
  function split(text) {
    const clean = String(text || "").replace(/\[INTENT\s*:[^\]]*(?:\]|$)/gi, "")
      .replace(/\s+/g," ").trim();
    const parts = [];
    let line = "", weight = 0;
    function flush() {
      if (!line) return;
      parts.push({line, start:weight});
      weight += line.length + (/[.!?…]$/u.test(line) ? 5 : 1);
      line = "";
    }
    for (const word of clean.split(" ")) {
      if (line && (line.length + word.length >= 52 ||
        (line.length >= 16 && /[.!?…]$/u.test(line)) ||
        (line.length >= 34 && /[,;:]$/u.test(line)))) flush();
      const chars = Array.from(word);
      while (chars.length > 50) {
        flush();
        line = chars.splice(0, 50).join("");
        flush();
      }
      line += (line ? " " : "") + chars.join("");
    }
    flush();
    return {parts, weight, index:0};
  }

  function advance(track, elapsed, duration) {
    // PCM streaming has no known total until the stream ends. Use a reading
    // estimate while it arrives. Never rewind when real durations arrive.
    const position = duration > 0 ? track.weight * elapsed / duration : elapsed * 18;
    while (track.parts[track.index + 1]?.start <= position) track.index++;
    show(track.parts[track.index]?.line);
  }

  function begin(text) {
    reset();
    classic = {...split(text), clips:[], total:0, closed:false};
  }
  function schedule(start, duration) {
    if (!classic || !(duration > 0)) return;
    classic.clips.push({start, end:start + duration, offset:classic.total});
    classic.total += duration;
  }
  function tick(time) {
    if (!classic) return;
    const queue = classic.clips;
    while (queue.length && time >= queue[0].end) queue.shift();
    const clip = queue[0];
    if (!clip || time < clip.start) return show();
    advance(classic, clip.offset + time - clip.start, classic.closed ? classic.total : 0);
  }
  function complete() {
    if (classic) classic.closed = true;
  }

  function session(id) {
    if (live?.id !== id) {
      reset();
      live = {id, revision:-1, clip:null, start:null, heard:-Infinity};
    }
    return live;
  }

  function transcript(event, id) {
    if (!active || !id || event.session_id !== id || classic) return;
    const s = session(id);
    if (Number.isFinite(event.revision)) {
      if (event.revision < s.revision) return;
      s.revision = event.revision;
    }
    const last = Array.isArray(event.segments) ? event.segments.at(-1) : event;
    if (last?.role !== "assistant" || !last.text || !last.segment_id ||
        ["cancelled","interrupted","complete","delivery_unknown"].includes(last.status)) {
      if (s.clip) s.spoken = s.clip;
      s.start = s.clip = null;
      show();
      return;
    }
    const previous = s.clip;
    const same = previous?.id === last.segment_id;
    // Older turns may reappear in a full chat snapshot. Do not speak their
    // text again on the next audible burst. A merged continuation can still
    // supply a new suffix after a long pause.
    const past = s.spoken?.id === last.segment_id ? s.spoken : null;
    if (past && (past.text === last.text || last.end_ms <= past.end)) return;
    const tail = past && last.text.startsWith(past.text);
    const length = last.end_ms - (tail ? past.end : last.start_ms);
    if (same && last.end_ms < previous.end) return;
    if (same && previous.text === last.text && previous.end === last.end_ms) return;
    const now = performance.now();
    const clip = split(tail ? last.text.slice(past.text.length) : last.text);
    if (same) {
      // A growing segment is already paced by the voice. Once we have shown
      // its last group, follow the next one immediately instead of spreading
      // it over the provider's entire interval (which can include silence).
      // A bulk snapshot still advances by the playback clock.
      const following = s.start !== null && previous.index === previous.parts.length - 1 &&
        last.text.startsWith(previous.text) && clip.parts.length === previous.parts.length + 1;
      clip.index = following ? previous.index + 1 :
        Math.min(previous.index, Math.max(0, clip.parts.length-1));
    } else if (previous) { s.start = null; show(); }
    s.clip = {...clip, id:last.segment_id, text:last.text, end:last.end_ms, received:now,
      duration:Number.isFinite(length) && length > 0 ? length / 1000 : 0};
  }

  function playback(id, speaking) {
    if (!active || !id || classic) return;
    const s = session(id), now = performance.now();
    if (!speaking) {
      if (now - s.heard > 520) {
        if (s.clip && (s.start !== null || now - s.clip.received > 2000)) {
          s.spoken = s.clip;
          s.clip = null;
        }
        s.start = null;
        show();
      }
      return;
    }
    s.start ??= now;
    s.heard = now;
    if (s.clip) advance(s.clip, (now - s.start) / 1000, s.clip.duration);
  }

  option.checked = active;
  option.disabled = false;
  option.addEventListener("change", () => {
    active = option.checked;
    prefs?.set("captionsEnabled", active);
    if (!active) { live = null; show(); }
  });
  document.addEventListener("visibilitychange", () => { if (document.hidden) reset(); });
  window.addEventListener("offline", reset);
  window.JadeCaptions = {begin, schedule, tick, complete, transcript, playback, reset,
    gap() { if (classic) show(); },
    endClassic() { if (classic) reset(); },
    endLive() { if (live) reset(); }};
})();
