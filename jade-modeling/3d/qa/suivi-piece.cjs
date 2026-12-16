/* Numeric output only. Never pass ground-truth translations to the tracker. */
"use strict";
const readline = require("node:readline");
const {makeTracker} = require("../../../src/jade_runtime/mobile_web/ar-lite-core.js");
const tracker = makeTracker();
const reader = readline.createInterface({input:process.stdin, crlfDelay:Infinity});
let n = 0, valid = 0, first = null, last, gap = 0, longestGap = 0, initialFrame;
const errors = [];
reader.on("line", line => {
  const {centre, basis, time, pixels, motion} = JSON.parse(line);
  const frame = {
    id: ++n, time, basis, motion, w:160, h:120,
    grey: Buffer.from(pixels,"base64"), optics:{tx:80/144, ty:60/144},
    heightMetres: first ? first[1] : centre[1],
  };
  if (frame.grey.length !== 160*120) throw new Error("Invalid frame");
  const sample = tracker.observe(frame);
  if (sample) {
    if (!first) {
      initialFrame = n;
      first = centre;
      tracker.pin(frame.id);
    }
    valid++;
    gap = 0;
    last = sample.pose;
  } else {
    longestGap = Math.max(longestGap, ++gap);
  }
  // Score a held translation on every lost exposure after initialization.
  if (first) errors.push(Math.hypot(last.x-(centre[0]-first[0]), last.height-centre[1], last.z-(centre[2]-first[2])));
});
reader.once("close", () => {
  if (!errors.length) throw new Error("No pose measured");
  errors.sort((a,b) => a-b);
  const cm = p => +(errors[Math.floor((errors.length-1)*p)]*100).toFixed(1);
  console.log(JSON.stringify({name:process.argv[2], frames:n, valid, initialFrame, longestGap,
    medianCm:cm(.50), p95Cm:cm(.95), worstCm:cm(1)}));
});
