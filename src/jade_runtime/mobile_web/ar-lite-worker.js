/* One visual task at a time, camera samples never leave this worker. */
"use strict";
importScripts("/assets/ar-lite-core.js");
const tracker=JadeARLiteCore.makeTracker();
self.onmessage=({data})=>{
  if(data.kind==="pin"){self.postMessage({kind:"pin",id:data.id,ok:tracker.pin(data.id,data.anchor)});return;}
  if(data.kind!=="frame")return;
  try{
    const result=tracker.observe(data.frame);
    self.postMessage({kind:"result",id:data.frame.id,result,waitingForVideo:tracker.waitingForVideo});
  }catch(_){self.postMessage({kind:"error",id:data.frame.id});}
};
