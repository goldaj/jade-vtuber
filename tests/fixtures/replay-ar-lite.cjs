/* Replay a synthetic-tracker.json.gz saved on a failed mobile browser test.
 * The trace includes the frames, timestamps and pin commands sent to each Worker.
 * Run this file with Node and a trace path; no browser, SDK or GPU is required.
 */
"use strict";
const fs = require("node:fs");
const {gunzipSync} = require("node:zlib");
const {makeTracker} = require("../../src/jade_runtime/mobile_web/ar-lite-core.js");
const trace = JSON.parse(gunzipSync(fs.readFileSync(process.argv[2])));
const images = new Map(Object.entries(trace.images).map(([id, encoded]) => [id, Buffer.from(encoded, "base64")]));
let tracker, seen = 0, changed = 0, good = 0, losses = 0, last;
for (const event of trace.events) {
  if (event.kind === "start") {tracker = makeTracker(); continue;}
  if (event.kind === "pin") {tracker.pin(event.id, event.anchor); continue;}
  const grey = images.get(event.image);
  if (!grey || !Object.hasOwn(event, "result")) continue;
  const now = tracker.observe({...event.frame, grey});
  const expected = event.result;
  if (Boolean(now) !== Boolean(expected) || (now && Math.hypot(now.pose.x-expected.pose.x, now.pose.z-expected.pose.z,
    now.pose.height-expected.pose.height) > .001)) changed++;
  seen++;
  if (now) good++;
  else if (last?.pose) losses++;
  last = {id:event.frame.id, angle:event.angle, pose:now?.pose, image:event.image, source:event.source};
}
console.log(JSON.stringify({seen, good, losses, differentFromRecorded:changed, truncated:trace.truncated, last}, null, 2));
