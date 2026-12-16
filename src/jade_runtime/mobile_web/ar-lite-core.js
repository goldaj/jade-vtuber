/* Projection, screen rotation and gesture geometry shared by the AR salon and its numerical checks. */
"use strict";
(function(root){ const api = (function createCore() {
  "use strict";
  const HEIGHT = 1.30, DEG = Math.PI / 180;
  const finite = Number.isFinite;
  const add = (a,b) => ({x:a.x+b.x,z:a.z+b.z});
  const sub = (a,b) => ({x:a.x-b.x,z:a.z-b.z});
  const mul = (a,s) => ({x:a.x*s,z:a.z*s});
  const dot = (a,b) => a.x*b.x+a.z*b.z;
  const norm = a => Math.hypot(a.x,a.z);
  const ZERO = () => ({x:0,z:0});
  const dot3 = (a,b) => a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
  const neg3 = a => a.map(x=>-x);
  function basis(alpha,beta,gamma,angle=0) {
    if (![alpha,beta,gamma,angle].every(finite)) return null;
    const a=alpha*DEG,b=beta*DEG,g=gamma*DEG;
    const c=Math.cos(a),s=Math.sin(a),d=Math.cos(b),t=Math.sin(b),e=Math.cos(g),u=Math.sin(g);
    // W3C device-to-ENU Rz(alpha) Rx(beta) Ry(gamma); world x=E,y=up,z=-N.
    const x=[c*e-s*t*u,-d*u,-(s*e+c*t*u)];
    const y=[-s*d,t,-c*d];
    const z=[c*u+s*t*e,d*e,-(s*u-c*t*e)];
    switch (((angle%360)+360)%360) {
      case 90:return {right:neg3(y),up:x,back:z};
      case 180:return {right:neg3(x),up:neg3(y),back:z};
      case 270:return {right:y,up:neg3(x),back:z};
      default:return {right:x,up:y,back:z};
    }
  }
  // Interpolate the axes, not Euler angles (359° -> 1°). Keep the original
  // measurement for large gaps or orientation resets. Orthonormalise the
  // result so the renderer and the worker share the same rigid transform.
  function basisAt(samples, time, angle=0) {
    if (!samples.length || !finite(time)) return null;
    let before, after;
    for (const sample of samples) {
      if (sample.time <= time && (!before || sample.time >= before.time)) before = sample;
      if (sample.time > time && (!after || sample.time < after.time)) after = sample;
    }
    const nearest = !after || (before && time-before.time <= after.time-time) ? before : after;
    const fallback = () => nearest ? basis(...nearest.angles, angle) : null;
    if (!before || !after || before.time === time || after.time-before.time > 50) return fallback();
    const a=basis(...before.angles,angle), b=basis(...after.angles,angle);
    if (!a || !b || dot3(a.back,b.back)<.94 || dot3(a.up,b.up)<.94) return fallback();
    const t=(time-before.time)/(after.time-before.time);
    const mix=(p,q)=>p.map((v,i)=>v+(q[i]-v)*t);
    const unit=v=>{const n=Math.hypot(...v);return v.map(x=>x/n);};
    const back=unit(mix(a.back,b.back)), horizontal=mix(a.right,b.right);
    const axial=dot3(horizontal,back);
    const right=unit(horizontal.map((v,i)=>v-axial*back[i]));
    const up=[0,1,2].map(i=>back[(i+1)%3]*right[(i+2)%3]-back[(i+2)%3]*right[(i+1)%3]);
    return {right,up,back};
  }
  function optics(w,h) {
    if (!(w>0&&h>0)) return null;
    // Browser camera API provides dimensions but not calibrated focal lengths.
    // 70° long-axis field of view is provisional, not measured optics.
    const t=Math.tan(35*DEG),m=Math.max(w,h);
    return {tx:t*w/m,ty:t*h/m};
  }
  function crop(w,h,vw,vh) {
    if (![w,h,vw,vh].every(x=>finite(x)&&x>0)) return null;
    const o=optics(w,h),scale=Math.max(vw/w,vh/h),sw=vw/scale,sh=vh/scale;
    return {sx:(w-sw)/2,sy:(h-sh)/2,sw,sh,tx:o.tx*sw/w,ty:o.ty*sh/h};
  }
  function ray(b,nx,ny) {
    return [0,1,2].map(i=>b.right[i]*nx+b.up[i]*ny-b.back[i]);
  }
  function hit(b,pose,o,x,y,max=4,minDown=.06) {
    if (!b||!pose||!o||![x,y,pose.x,pose.z,pose.height,o.tx,o.ty].every(finite)||
        x<0||x>1||y<0||y>1||pose.height<=0) return null;
    const r=ray(b,(2*x-1)*o.tx,(1-2*y)*o.ty);
    if(r[1]>=-minDown)return null;
    const t=-pose.height/r[1],delta={x:r[0]*t,z:r[2]*t};
    return norm(delta)<=max?add(pose,delta):null;
  }
  function project(b,pose,o,p) {
    const delta=[p.x-pose.x,p.y-pose.height,p.z-pose.z],depth=-dot3(b.back,delta);
    if (!(depth>.06))return null;
    return {x:(1+dot3(b.right,delta)/(depth*o.tx))/2,
      y:(1-dot3(b.up,delta)/(depth*o.ty))/2,depth};
  }
  function ground(f,x,y) {
    const p=hit(f.basis,{x:0,z:0,height:f.heightMetres},f.optics,
      (x+.5)/f.w,(y+.5)/f.h,3.8,.16);
    return p&&norm(p)>=.30?p:null;
  }
  function pixel(f,p) {
    const q=project(f.basis,{x:0,z:0,height:f.heightMetres},f.optics,{...p,y:0});
    return q?{x:q.x*f.w-.5,y:q.y*f.h-.5}:null;
  }
  // Independent metric checks on pairs of floor coordinates.
  function fit(pairs) {
    if(pairs.length<8)return null;
    let bestCount=0,bestError=Infinity,bestT=ZERO(),bestS=1;
    for(let i=0;i<pairs.length;i++)for(let j=i+1;j<pairs.length;j++){
      const a=pairs[i],b=pairs[j],u=sub(a.next,b.next),v=sub(a.old,b.old),n=dot(u,u);
      if(n<.10)continue;
      const s=dot(u,v)/n;if(s<.70||s>1.30)continue;
      const t=sub(a.old,mul(a.next,s));if(norm(t)>.70)continue;
      let count=0,error=0;
      for(const p of pairs){const e=norm(sub(p.old,add(t,mul(p.next,s))));if(e<=.043){count++;error+=e*e;}}
      if(count>bestCount||(count===bestCount&&error<bestError)){bestCount=count;bestError=error;bestS=s;bestT=t;}
    }
    if(bestCount<8||bestCount<pairs.length*.68)return null;
    const ins=pairs.filter(p=>norm(sub(p.old,add(bestT,mul(p.next,bestS))))<=.043);
    let om=ZERO(),nm=ZERO();for(const p of ins){om=add(om,p.old);nm=add(nm,p.next);}
    om=mul(om,1/ins.length);nm=mul(nm,1/ins.length);
    let num=0,cross=0,den=0,xx=0,zz=0,xz=0;
    for(const p of ins){
      const a=sub(p.old,om),b=sub(p.next,nm);
      num+=dot(a,b);cross+=a.x*b.z-a.z*b.x;den+=dot(b,b);
      xx+=b.x*b.x;zz+=b.z*b.z;xz+=b.x*b.z;
    }
    const eigen=(xx+zz-Math.sqrt((xx-zz)**2+4*xz*xz))/(2*ins.length);
    if(eigen<.010||den<.15)return null;
    // The IMU has already rotated both sets of rays into world coordinates.
    // A coherent residual yaw means pixels and orientation disagree. Otherwise
    // translation alone can fit many points and register a false keyframe.
    if(Math.abs(Math.atan2(cross,num))>1.25*DEG)return null;
    let scale=num/den;if(scale<.70||scale>1.30)return null;
    let translation=sub(om,mul(nm,scale));
    const residual=ins.reduce((n,p)=>n+norm(sub(p.old,add(translation,mul(p.next,scale)))),0)/ins.length;
    if(residual>.027||norm(translation)>.65)return null;
    if(norm(translation)<.0015)translation=ZERO();
    if(Math.abs(scale-1)<.0015)scale=1;
    return {translation,scale,inliers:ins.length,matches:pairs.length,residual};
  }
  function place(b,pose,o,x=.5,y=.5) {
    const point=hit(b,pose,o,x,y);if(!point)return null;
    const yaw=Math.atan2(pose.x-point.x,pose.z-point.z);
    return Object.freeze({...point,yaw});
  }
  // Reuse a sparse grid in the tracking exposure. No second camera read.
  // Bright windows and saturated objects are poor white-balance references.
  function sampleAmbient(rgba,w,h) {
    if (!rgba || w<4 || h<4 || rgba.length!==4*w*h) return null;
    let light=0,count=0,colour=0,neutrals=0;
    for(let y=1;y<h;y+=Math.ceil(h/9)) for(let x=1;x<w;x+=Math.ceil(w/12)) {
      const i=4*(y*w+x), r=rgba[i], g=rgba[i+1], b=rgba[i+2];
      if(rgba[i+3]!==255) continue;
      const l=(77*r+150*g+29*b)/256;
      light+=Math.max(24,Math.min(215,l));count++;
      if(l>42 && l<218 && Math.max(r,g,b)-Math.min(r,g,b)<58) {
        colour+=(r-b)/Math.max(72,l);neutrals++;
      }
    }
    if(count<12) return null;
    return {light:light/count, warmth:neutrals>=count/5 ?
      Math.max(-1,Math.min(1,colour/neutrals*3)) : 0};
  }

  // Node replay uses exactly the worker's implementation. The page itself
  // only needs projection and cannot accidentally run vision on its UI thread.
  const geometry={HEIGHT,basis,basisAt,optics,crop,ground,project,pixel,hit,fit,place,sampleAmbient};
  if(typeof module==="object" && module.exports) geometry.makeTracker=require("./ar-lite-worker.js").makeTracker;
  return Object.freeze(geometry);
})(); if(typeof module==='object'&&module.exports)module.exports=api; else root.JadeARLiteCore=api; })(globalThis);
