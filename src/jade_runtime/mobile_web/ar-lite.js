/* Fixed static AR POC, private Jade salon only. Never requests microphone/GPS or uploads frames. */
"use strict";
(()=>{
  const button=document.getElementById("ar-lite-toggle"),room=document.querySelector(".room"),
    shell=document.querySelector(".shell"),stage=document.getElementById("ar-lite-stage"),
    video=document.getElementById("ar-lite-video"),canvas=document.getElementById("ar-lite-canvas"),
    info=document.getElementById("ar-lite-status"),replace=document.getElementById("ar-lite-replace"),
    height=document.getElementById("ar-lite-height"),heightValue=document.getElementById("ar-lite-height-value");
  const C=window.JadeARLiteCore;
  if(!button||!room||!shell||!stage||!video||!canvas||!info||!replace||!height||!heightValue||!C)return;
  const ctx=canvas.getContext("2d",{alpha:true});
  if(!ctx){button.title="Rendu AR indisponible";return;}
  const MAX_AGE=650,INTERVAL=100;
  let session=null,phase="off",sequence=0,notice="",noticeUntil=0,lastText="",lastDiagnostic=-Infinity;
  const eligible=()=>!document.hidden&&(shell.dataset.view==="home"||shell.classList.contains("is-room-only"));
  const supported=()=>Boolean(window.isSecureContext&&navigator.mediaDevices?.getUserMedia&&window.DeviceOrientationEvent&&window.Worker);
  function status(s){if(s!==lastText){lastText=s;info.textContent=s;}}
  function notify(s){notice=s;noticeUntil=performance.now()+2200;status(s);}
  function change(next){
    const was=phase==="on";phase=next;const on=next==="on";
    button.textContent=on?"AR ON":next==="starting"?"Annuler AR":"AR OFF";
    button.setAttribute("aria-pressed",String(on));
    stage.hidden=!on;
    if(on)room.dataset.arActive="true";else delete room.dataset.arActive;
    if(was!==on)room.dispatchEvent(new Event("jade-ar-changed",{bubbles:true}));
  }
  function stopTracks(stream){for(const t of stream?.getTracks?.()||[])try{t.stop();}catch(_){}}
  function stop(message=""){
    const s=session;session=null;notice="";noticeUntil=0;lastDiagnostic=-Infinity;change("off");
    if(s){
      if(s.raf!==null)cancelAnimationFrame(s.raf);
      if(s.orientation)window.removeEventListener("deviceorientation",s.orientation);
      if(s.worker){s.worker.onmessage=null;s.worker.onerror=null;s.worker.terminate();}
      stopTracks(s.stream);
      if(s.timeout!==null)clearTimeout(s.timeout);
      s.pending=s.matched=s.displayed=s.anchor=null;
      for(const buffer of [...s.buffers,s.greyCanvas]){buffer.width=0;buffer.height=0;}
    }
    video.pause();video.srcObject=null;ctx.clearRect(0,0,canvas.width,canvas.height);
    button.title=message||"Activer la réalité augmentée Lite";
    if(message){
      // AR errors are shown in the existing scene, never via a new navigation.
      const error=document.getElementById("ar-lite-error");
      if(error){error.textContent=message;error.hidden=false;}
    }
  }
  function createWorker(s){
    if(s.worker){s.worker.onmessage=null;s.worker.onerror=null;s.worker.terminate();}
    const worker=new Worker("/assets/ar-lite-worker.js");
    s.worker=worker;s.pending=null;s.matched=null;s.displayed=null;s.anchor=null;s.lastCapture=-Infinity;
    s.lastVideoTime=-1;
    worker.onmessage=({data})=>{
      if(session!==s||s.worker!==worker)return;
      if(data.kind==="pin"){if(!data.ok)notify("Emplacement fixé ; référence précédente conservée.");return;}
      if(data.kind==="error"){stop("Suivi AR indisponible. Retour à la chambre.");return;}
      if(data.kind!=="result"||!s.pending||data.id!==s.pending.id)return;
      const pending=s.pending;s.pending=null;
      if(!data.result||performance.now()-pending.time>MAX_AGE){s.matched=null;return;}
      s.matched={...pending,pose:data.result.pose,inliers:data.result.inliers,keys:data.result.keys};
      // Placement is computed from the exact image/crop actually drawn in draw().
    };
    worker.onerror=()=>{if(session===s&&s.worker===worker)stop("Suivi AR indisponible. Retour à la chambre.");};
  }
  function dimensions(s){
    const w=video.videoWidth,h=video.videoHeight;
    if(!(w>0&&h>0))return null;
    const scale=Math.min(1,640/Math.max(w,h)),sw=Math.max(1,Math.round(w*scale)),sh=Math.max(1,Math.round(h*scale));
    return {w,h,sw,sh};
  }
  function capture(s,now){
    if(s.pending||now-s.lastCapture<INTERVAL||video.readyState<2||video.currentTime===s.lastVideoTime)return;
    const d=dimensions(s),b=s.basis;
    if(!d||!b||now-s.basisTime>500)return;
    const image=s.buffers.find(buffer=>buffer!==s.matched?.image);
    image.width=d.sw;image.height=d.sh;
    image.getContext("2d",{alpha:false}).drawImage(video,0,0,d.sw,d.sh);
    const scale=Math.min(1,160/Math.max(d.sw,d.sh)),w=Math.round(d.sw*scale),h=Math.round(d.sh*scale);
    s.greyCanvas.width=w;s.greyCanvas.height=h;
    const g=s.greyCanvas.getContext("2d",{willReadFrequently:true});
    g.drawImage(image,0,0,w,h);
    const rgba=g.getImageData(0,0,w,h).data,grey=new Uint8Array(w*h);
    for(let i=0,j=0;i<grey.length;i++,j+=4)grey[i]=(rgba[j]*77+rgba[j+1]*150+rgba[j+2]*29)>>8;
    const id=++sequence,frame={id,time:now,w,h,grey,basis:b,optics:C.optics(w,h),heightMetres:s.height};
    s.pending={id,time:now,image,basis:b,w:d.sw,h:d.sh};
    s.lastCapture=now;s.lastVideoTime=video.currentTime;
    s.worker.postMessage({kind:"frame",frame},[grey.buffer]);
  }
  function viewCrop(m){return C.crop(m.w,m.h,canvas.width,canvas.height);}
  function tryPlace(s,m,x,y){
    if(!m||performance.now()-m.time>MAX_AGE)return false;
    const anchor=C.place(m.basis,m.pose,m.crop,x,y);
    if(!anchor){notify("Vise un sol dégagé à moins de 4 m.");return false;}
    s.anchor=anchor;s.target=null;s.placedAt={x:m.pose.x,z:m.pose.z};
    s.worker.postMessage({kind:"pin",id:m.id});
    notify("Emplacement fixé.");return true;
  }
  function reset(s,target={x:.5,y:.5}){
    if(session!==s)return;
    s.target=target;s.placedAt=null;notify("Vise le sol pour fixer le gabarit.");
    try{createWorker(s);}catch(_){stop("Moteur AR indisponible.");}
  }
  function draw(s,now){
    const rect=canvas.getBoundingClientRect();
    const scale=Math.min(window.devicePixelRatio||1,1.5,960/Math.max(1,rect.width,rect.height));
    const w=Math.max(1,Math.round(rect.width*scale)),h=Math.max(1,Math.round(rect.height*scale));
    if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;}
    ctx.clearRect(0,0,w,h);
    const m=s.matched,valid=m&&now-m.time<=MAX_AGE&&now-s.basisTime<=500;
    if(!valid){
      s.displayed=null;
      if(s.anchor)status("Repère perdu · retrouve le décor ou Replacer");
      else status("AR Lite fixe · vise un sol texturé au centre");
      return;
    }
    const o=viewCrop(m);if(!o){s.displayed=null;return;}
    ctx.drawImage(m.image,o.sx,o.sy,o.sw,o.sh,0,0,w,h);
    s.displayed={...m,crop:o};
    if(s.target&&!s.anchor)tryPlace(s,s.displayed,s.target.x,s.target.y);
    if(!s.anchor){status(notice||"Vise le sol au centre");return;}
    for(const face of C.faces(s.anchor,m.basis,m.pose,o)){
      ctx.beginPath();
      face.points.forEach((v,i)=>{if(i===0)ctx.moveTo(v.x*w,v.y*h);else ctx.lineTo(v.x*w,v.y*h);});
      ctx.closePath();ctx.fillStyle=face.color;ctx.fill();ctx.strokeStyle="#163c2f";ctx.lineWidth=.8;ctx.stroke();
    }
    const distance=Math.hypot(m.pose.x-s.placedAt.x,m.pose.z-s.placedAt.z);
    if(now<noticeUntil)status(notice);
    else if(now-lastDiagnostic>=500){lastDiagnostic=now;
      status("Fixe · 130 cm · "+m.inliers+" repères · ancre 0 cm · caméra "+Math.round(distance*100)+" cm · h "+m.pose.height.toFixed(2)+" m");}
  }
  function tick(s,now){
    if(session!==s||phase!=="on")return;
    if(!eligible()){stop();return;}
    try{
      if(s.pending&&now-s.pending.time>3000){stop("Analyse AR trop lente. Retour à la chambre.");return;}
      if(!s.basis&&now-s.started>5000){stop("Capteurs d’orientation indisponibles sur ce navigateur.");return;}
      capture(s,now);draw(s,now);
    }catch(_){stop("Rendu AR indisponible. Retour à la chambre.");return;}
    s.raf=requestAnimationFrame(t=>tick(s,t));
  }
  async function start(){
    if(phase!=="off"||!eligible())return;
    const error=document.getElementById("ar-lite-error");if(error)error.hidden=true;
    if(!supported()){stop("AR Lite nécessite une caméra et des capteurs dans un contexte HTTPS.");return;}
    const s={stream:null,worker:null,raf:null,timeout:null,orientation:null,basis:null,basisTime:-Infinity,
      height:Number(height.value),target:{x:.5,y:.5},placedAt:null,
      buffers:[document.createElement("canvas"),document.createElement("canvas")],greyCanvas:document.createElement("canvas")};
    session=s;change("starting");
    let permission,media;
    try{
      // Both requests originate from the explicit activation gesture.
      permission=typeof window.DeviceOrientationEvent.requestPermission==="function"?
        window.DeviceOrientationEvent.requestPermission():Promise.resolve("granted");
      media=navigator.mediaDevices.getUserMedia({audio:false,video:{facingMode:{exact:"environment"},width:{ideal:1280},height:{ideal:720}}});
      // Late results from cancelled activations are stopped immediately.
      media=Promise.resolve(media).then(stream=>{if(session!==s){stopTracks(stream);return null;}s.stream=stream;return stream;});
      // Attach rejection handlers to both concurrently, including cancellation.
      const [allowed,stream]=await Promise.all([permission,media]);
      if(session!==s){stopTracks(stream);return;}
      if(allowed!=="granted"||!stream){stop("Permission d’orientation refusée.");return;}
      s.orientation=event=>{
        if(session!==s)return;
        const angle=window.screen?.orientation?.angle??window.orientation??0;
        const b=C.basis(event.alpha,event.beta,event.gamma,angle);
        if(b){s.basis=b;s.basisTime=performance.now();}
      };
      window.addEventListener("deviceorientation",s.orientation,{passive:true});
      for(const track of stream.getVideoTracks())track.addEventListener("ended",()=>{if(session===s)stop("Caméra interrompue.");},{once:true});
      video.srcObject=stream;
      // The timeout is owned by this session; it also releases a hung playback.
      s.timeout=setTimeout(()=>{if(session===s&&phase==="starting")stop("Ouverture caméra trop lente.");},8000);
      await video.play();
      if(session!==s)return;
      clearTimeout(s.timeout);s.timeout=null;
      createWorker(s);s.started=performance.now();change("on");
      status("AR Lite fixe · vise un sol texturé au centre");
      s.raf=requestAnimationFrame(t=>tick(s,t));
    }catch(_){if(session===s)stop("Caméra arrière ou capteurs indisponibles/refusés.");}
  }
  button.addEventListener("click",()=>phase==="off"?void start():stop());
  replace.addEventListener("click",()=>{if(session&&phase==="on")reset(session);});
  height.addEventListener("change",()=>{
    heightValue.textContent=Number(height.value).toFixed(2)+" m";
    if(session&&phase==="on"){session.height=Number(height.value);reset(session);}
  });
  let tap=null;
  canvas.addEventListener("pointerdown",event=>{
    if(!session||phase!=="on"||event.isPrimary===false||event.button!==0){tap=null;return;}
    tap={session,id:event.pointerId,x:event.clientX,y:event.clientY,time:performance.now()};
  });
  canvas.addEventListener("pointermove",event=>{
    if(tap&&tap.id===event.pointerId&&Math.hypot(event.clientX-tap.x,event.clientY-tap.y)>12)tap=null;
  });
  canvas.addEventListener("pointercancel",()=>{tap=null;});
  canvas.addEventListener("pointerup",event=>{
    const start=tap;tap=null;
    const s=session;if(!start||start.session!==s||phase!=="on"||start.id!==event.pointerId||event.isPrimary===false||performance.now()-start.time>500||Math.hypot(event.clientX-start.x,event.clientY-start.y)>12)return;
    const rect=canvas.getBoundingClientRect();
    if(!(rect.width>0&&rect.height>0))return;
    const x=(event.clientX-rect.left)/rect.width,y=(event.clientY-rect.top)/rect.height;
    if(x<0||x>1||y<0||y>1)return;
    if(s.displayed&&performance.now()-s.displayed.time<=MAX_AGE)tryPlace(s,s.displayed,x,y);
    else reset(s,{x,y}); // Explicit tap authorizes a new origin after loss.
  });
  document.addEventListener("visibilitychange",()=>{if(document.hidden)stop();});
  window.addEventListener("pagehide",()=>stop());
  window.JadeARLite=Object.freeze({stop,get active(){return phase==="on";},get phase(){return phase;}});
  button.disabled=!supported();
  if(button.disabled)button.title="AR Lite indisponible sur ce navigateur";
})();
