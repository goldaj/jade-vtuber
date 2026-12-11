/* Jade AR Lite floor tracking. Numerical port of AR Pet V5 (d0b4504): floor plane, retained keyframes, perspective patches, scale fit. No ARCore or external dependency. */
"use strict";
(function(root){ const api = (function createCore() {
  "use strict";
  const HEIGHT = 1.30, DEG = Math.PI / 180;
  const finite = Number.isFinite, clamp = (x,a,b) => Math.max(a,Math.min(b,x));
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
  function sample(f,x,y) {
    const ix=Math.floor(x),iy=Math.floor(y);
    if(ix<0||iy<0||ix+1>=f.w||iy+1>=f.h)return -1;
    const a=x-ix,b=y-iy,i=iy*f.w+ix;
    return (1-b)*((1-a)*f.grey[i]+a*f.grey[i+1])+b*((1-a)*f.grey[i+f.w]+a*f.grey[i+f.w+1]);
  }
  function texture(f,x,y) {
    let xx=0,yy=0,xy=0;
    for(let j=-1;j<=1;j++)for(let i=-1;i<=1;i++){
      const k=(y+j)*f.w+x+i,dx=f.grey[k+1]-f.grey[k-1],dy=f.grey[k+f.w]-f.grey[k-f.w];
      xx+=dx*dx;yy+=dy*dy;xy+=dx*dy;
    }
    return (xx+yy-Math.sqrt((xx-yy)**2+4*xy*xy))/18;
  }
  function features(f) {
    const out=[];
    for(let gy=0;gy<7;gy++)for(let gx=0;gx<5;gx++){
      const left=5+Math.floor(gx*(f.w-10)/5),right=5+Math.floor((gx+1)*(f.w-10)/5);
      const top=5+Math.floor(gy*(f.h-10)/7),bottom=5+Math.floor((gy+1)*(f.h-10)/7);
      let best=105,selected=null;
      for(let y=top;y<bottom;y+=3)for(let x=left;x<right;x+=3){
        const p=ground(f,x,y);if(!p)continue;
        const score=texture(f,x,y);
        if(score>best){best=score;selected={x,y,p};}
      }
      if(selected)out.push(selected);
    }
    return out;
  }
  function template(f,x,y) {
    const t=[];let sum=0;
    for(let j=-2;j<=2;j++)for(let i=-2;i<=2;i++){
      const v=sample(f,x+i,y+j);if(v<0)return null;t.push(v);sum+=v;
    }
    let variance=0;
    for(let i=0;i<25;i++){t[i]-=sum/25;variance+=t[i]*t[i];}
    if(variance<250)return null;
    return t.map(v=>v/Math.sqrt(variance));
  }
  const IDENTITY=[1,0,0,1];
  function cost(t,f,x,y,w) {
    let sum=0,square=0,d=0,k=0;
    for(let j=-2;j<=2;j++)for(let i=-2;i<=2;i++){
      const v=sample(f,x+w[0]*i+w[1]*j,y+w[2]*i+w[3]*j);
      if(v<0)return 2;sum+=v;square+=v*v;d+=t[k++]*v;
    }
    const variance=square-sum*sum/25;
    return variance<150?2:Math.max(0,1-d/Math.sqrt(variance));
  }
  function search(t,f,center,w,radius) {
    if(!center||!finite(center.x)||!finite(center.y))return null;
    const x0=Math.max(3,Math.round(center.x)-radius),x1=Math.min(f.w-4,Math.round(center.x)+radius);
    const y0=Math.max(3,Math.round(center.y)-radius),y1=Math.min(f.h-4,Math.round(center.y)+radius);
    if(x0>x1||y0>y1)return null;
    const width=x1-x0+1,values=new Float32Array(width*(y1-y0+1));
    let best=2,bx=0,by=0,second=2;
    for(let y=y0;y<=y1;y++)for(let x=x0;x<=x1;x++){
      const c=cost(t,f,x,y,w);values[(y-y0)*width+x-x0]=c;
      if(c<best){best=c;bx=x;by=y;}
    }
    if(best>.31)return null;
    for(let y=y0;y<=y1;y++)for(let x=x0;x<=x1;x++)
      if((x-bx)**2+(y-by)**2>9)second=Math.min(second,values[(y-y0)*width+x-x0]);
    if(second-best<.045)return null;
    function offset(a,b,c){const curve=a+c-2*b;return curve<.02||a>=2||c>=2?0:clamp(.5*(a-c)/curve,-.5,.5);}
    if(best<1e-8)return {x:bx,y:by,cost:best};
    return {x:bx+offset(cost(t,f,bx-1,by,w),best,cost(t,f,bx+1,by,w)),
      y:by+offset(cost(t,f,bx,by-1,w),best,cost(t,f,bx,by+1,w)),cost:best};
  }
  function patchMatch(old,f,cur,prior,scalePrior) {
    const t=template(old,f.x,f.y);if(!t)return null;
    let best=null,warp=null;
    for(const multiplier of [1,.88,1.12]){
      const scale=clamp(scalePrior*multiplier,.70,1.30);
      const projected=(x,y)=>{const p=ground(old,x,y);return p?pixel(cur,mul(sub(p,prior),1/scale)):null;};
      const c=projected(f.x,f.y),r=projected(f.x+1,f.y),u=projected(f.x,f.y+1);
      if(!c||!r||!u)continue;
      const w=[r.x-c.x,u.x-c.x,r.y-c.y,u.y-c.y],det=w[0]*w[3]-w[1]*w[2];
      if(det<.30||det>2.6)continue;
      const h=search(t,cur,c,w,multiplier===1?12:8);
      if(h&&(!best||h.cost<best.cost)){best=h;warp=w;}
      if(best&&best.cost<.018)break;
    }
    const reverse=(candidate,w,radius,tolerance)=>{
      if(!candidate)return null;
      const back=template(cur,candidate.x,candidate.y);if(!back)return null;
      const d=w[0]*w[3]-w[1]*w[2];
      const inverse=[w[3]/d,-w[1]/d,-w[2]/d,w[0]/d];
      const h=search(back,old,f,inverse,radius);
      return h&&Math.hypot(h.x-f.x,h.y-f.y)<=tolerance?candidate:null;
    };
    if(best){const checked=reverse(best,warp,4,1.8);if(checked)return checked;}
    // Rotation-only window as a second chance, never a new world origin.
    const p=pixel(cur,mul(sub(f.p,prior),1/clamp(scalePrior,.7,1.3)));
    const s=pixel(cur,f.p);
    const a=search(t,cur,p,IDENTITY,14),b=s&&(!p||Math.hypot(p.x-s.x,p.y-s.y)>3)?search(t,cur,s,IDENTITY,14):null;
    const candidate=a&&b?(a.cost<b.cost?a:b):a||b;
    return reverse(candidate,IDENTITY,5,2.25);
  }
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
  function spreadOnGround(points){
    let x=0,z=0;
    for(const {p} of points){x+=p.x;z+=p.z;}
    x/=points.length;z/=points.length;
    let xx=0,zz=0,xz=0;
    for(const {p} of points){const dx=p.x-x,dz=p.z-z;xx+=dx*dx;zz+=dz*dz;xz+=dx*dz;}
    return (xx+zz-Math.hypot(xx-zz,2*xz))/(2*points.length)>=.010;
  }
  function unchangedPixels(a,b){
    if(a.w!==b.w||a.h!==b.h)return false;
    let total=0,samples=0;
    // Sample the whole frame, with tolerance for one luma quantisation step.
    // A genuine camera turn moves high-contrast floor details across pixels.
    for(let i=11;i<a.grey.length;i+=31){
      const difference=Math.abs(a.grey[i]-b.grey[i]);
      if(difference>3)return false;
      total+=difference;samples++;
    }
    return samples>0&&total/samples<.65;
  }
  // Patches are projected through the calibrated axes of EACH frame. A screen
  // rotation or new camera dimensions do not by themselves move the origin.
  function estimate(key,frame,prior=key.prior,scale=key.scale) {
    const old=key.frame;
    if(Math.abs(old.heightMetres-frame.heightMetres)>.005||
       dot3(old.basis.back,frame.basis.back)<.91)return null;
    const pairs=[];
    for(const f of key.features){
      const m=patchMatch(old,f,frame,prior,scale);
      if(!m)continue;const p=ground(frame,m.x,m.y);if(p)pairs.push({old:f.p,next:p,x:m.x,y:m.y});
    }
    const result=fit(pairs);
    if(result){
      result.features=pairs.filter(p=>norm(sub(p.old,add(result.translation,mul(p.next,result.scale))))<=.043)
        .map(p=>({x:p.x,y:p.y,p:p.next}));
    }
    return result;
  }
  function makeTracker() {
    // A small local map lets the owner revisit the side or back after a dropout
    // on a walk around Jade. Keep the placement reference until an explicit tap.
    const maxKeys=24;
    let keys=[],root=null,active=null,lastRootAttempt=-Infinity,recent=[],placement=null,verified=null,waitingForVideo=false;
    function separation(a,b) {
      return Math.hypot(a.pose.x-b.pose.x,a.pose.z-b.pose.z,a.pose.height-b.pose.height)
        + 2*(1-dot3(a.frame.basis.back,b.frame.basis.back));
    }
    function makeKey(frame,pose) {
      const fs=features(frame);
      if(!fit(fs.map(f=>({old:f.p,next:f.p}))))return null;
      return {frame,pose,features:fs,prior:ZERO(),scale:1};
    }
    function addKey(key,protect=false) {
      keys=keys.filter(k=>k.frame.id!==key.frame.id);keys.push(key);active=key;
      if(protect||!root)root=key;
      // root may be an older object with the same id; replace it if needed.
      if(root.frame.id===key.frame.id)root=key;
      if(keys.length>maxKeys){
        let remove=null,nearest=Infinity;
        for(const candidate of keys){
          if(candidate===root||candidate===active)continue;
          const distance=Math.min(...keys.filter(k=>k!==candidate).map(k=>separation(candidate,k)));
          if(distance<nearest){remove=candidate;nearest=distance;}
        }
        keys.splice(keys.indexOf(remove),1);
      }
    }
    function remember(frame,pose,inliers) {
      recent.push({frame,pose});if(recent.length>2)recent.shift();
      return {id:frame.id,pose,inliers,keys:keys.length};
    }
    function observe(frame) {
      waitingForVideo=false;
      // Avoid scanning an entire map of perspective patches behind a covered lens.
      let low=255,high=0;
      for(let i=0;i<frame.grey.length&&high-low<16;i+=7){
        low=Math.min(low,frame.grey[i]);high=Math.max(high,frame.grey[i]);
      }
      if(high-low<16)return null;
      if(!root){
        const pose={x:0,z:0,height:frame.heightMetres},key=makeKey(frame,pose);
        if(!key)return null;addKey(key,true);return remember(frame,pose,0);
      }
      const last=recent.at(-1),previous=recent.at(-2);
      if(last&&(dot3(last.frame.basis.right,frame.basis.right)<.99998||
                dot3(last.frame.basis.back,frame.basis.back)<.99998)&&unchangedPixels(last.frame,frame)){
        waitingForVideo=true;
        return null; // The IMU has turned but the video still shows the last accepted image.
      }
      // When the camera is put down, continually refitting against different
      // keyframes can move the drawn soles by a few millimetres. Check the
      // observed inliers of the last independent fit at their actual pixels.
      // The reference never advances on this path, so slow motion cannot be
      // swallowed frame after frame. A blank image or changed view must refit.
      if(verified&&frame.w===verified.frame.w&&frame.h===verified.frame.h&&
         dot3(verified.frame.basis.right,frame.basis.right)>.999999&&
         dot3(verified.frame.basis.back,frame.basis.back)>.999999){
        const aligned=verified.samples.filter(p=>cost(p.template,frame,p.x,p.y,IDENTITY)<.002);
        if(aligned.length>=Math.max(8,verified.samples.length*.90)&&spreadOnGround(aligned)){
          return remember(frame,verified.pose,aligned.length);
        }
      }
      const ordered=[];
      if(root!==active&&frame.time-lastRootAttempt>700){ordered.push(root);lastRootAttempt=frame.time;}
      if(!ordered.includes(active))ordered.push(active);
      const nearby=keys.filter(k=>!ordered.includes(k))
        .sort((a,b)=>dot3(b.frame.basis.back,frame.basis.back)-dot3(a.frame.basis.back,frame.basis.back));
      ordered.push(...nearby.slice(0,2));
      // A short velocity prediction only chooses the patch search windows.
      // Rendering still requires an observed fit, never an extrapolated position.
      let expected=null,orbit=null;
      if(previous&&frame.time-last.frame.time<400&&last.frame.time>previous.frame.time){
        const ratio=clamp((frame.time-last.frame.time)/(last.frame.time-previous.frame.time),0,1.5);
        expected=add(last.pose,mul(sub(last.pose,previous.pose),ratio));
      }
      if(placement&&last){
        const from=last.frame.basis.back,to=frame.basis.back;
        const lengths=Math.hypot(from[0],from[2])*Math.hypot(to[0],to[2]);
        if(lengths>.25){
          const cos=(from[0]*to[0]+from[2]*to[2])/lengths;
          const sin=(to[0]*from[2]-to[2]*from[0])/lengths;
          const offset=sub(last.pose,placement);
          orbit=add(placement,{x:cos*offset.x+sin*offset.z,z:cos*offset.z-sin*offset.x});
        }
      }
      for(let index=0;index<=ordered.length;index++){
        let k=ordered[index];
        if(!k){
          // A lost frame can leave every long-lived patch too far away. The
          // last accepted image is registered in the same world coordinates.
          if(!last)break;
          if(verified?.pose===last.pose)last.key=verified;
          else if(last.key===undefined)last.key=makeKey(last.frame,last.pose);
          k=last.key;if(!k||ordered.includes(k))break;
        }
        let f;
        if(expected&&norm(sub(expected,k.pose))<.70){
          const prior=mul(sub(expected,k.pose),frame.heightMetres/k.pose.height);
          f=estimate(k,frame,prior,last.pose.height/k.pose.height);
        }
        if(!f)f=estimate(k,frame);
        // After a gap in the stream the owner may have kept walking around
        // Jade. Use that hypothesis only to find image patches. The pose below
        // always comes from a verified fit of physical floor features.
        if(!f&&orbit&&norm(sub(orbit,k.pose))<.70){
          const prior=mul(sub(orbit,k.pose),frame.heightMetres/k.pose.height);
          if(norm(sub(prior,k.prior))>.03)f=estimate(k,frame,prior,last.pose.height/k.pose.height);
        }
        if(!f)continue;
        const scale=k.pose.height/frame.heightMetres;
        const p=add(k.pose,mul(f.translation,scale)),height=k.pose.height*f.scale;
        if(height<.4||height>2.4)continue;
        k.prior=f.translation;k.scale=f.scale;active=k;
        const pose={...p,height};
        const samples=f.features.map(point=>({...point,template:template(frame,point.x,point.y)}))
          .filter(point=>point.template);
        verified={frame,pose,features:f.features,samples,prior:ZERO(),scale:1};
        if(norm(f.translation)>.23||Math.abs(f.scale-1)>.11||
           dot3(k.frame.basis.right,frame.basis.right)<.97||dot3(k.frame.basis.back,frame.basis.back)<.97){
          const next=makeKey(frame,pose);if(next)addKey(next);
        }
        return remember(frame,pose,f.inliers);
      }
      return null; // loss never creates a new coordinate system.
    }
    function pin(id,anchor) {
      if(anchor&&finite(anchor.x)&&finite(anchor.z))placement={x:anchor.x,z:anchor.z};
      const r=recent.find(r=>r.frame.id===id);if(!r)return false;
      const k=makeKey(r.frame,r.pose);if(!k)return false;addKey(k,true);return true;
    }
    return {observe,pin,get keyCount(){return keys.length;},get waitingForVideo(){return waitingForVideo;}};
  }
  function place(b,pose,o,x=.5,y=.5) {
    const point=hit(b,pose,o,x,y);if(!point)return null;
    const yaw=Math.atan2(pose.x-point.x,pose.z-point.z);
    return Object.freeze({...point,yaw});
  }
  return Object.freeze({HEIGHT,basis,optics,crop,ground,project,pixel,hit,fit,makeTracker,place});
})(); if(typeof module==='object'&&module.exports)module.exports=api; else root.JadeARLiteCore=api; })(globalThis);
