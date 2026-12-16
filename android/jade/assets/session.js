// Packaged in the APK. The application opens one origin-bound message port
// to the renderer. No Java object, token getter or generic code execution API.
(() => {
  "use strict";
  if (window.JadeAndroid) return;
  function connect(event) {
    if (event.data !== "jade-android/1" || event.ports.length !== 1) return;
    window.removeEventListener("message",connect);
    const port=event.ports[0], $=id=>document.getElementById(id);
    const send=(type,fields={})=>port.postMessage(JSON.stringify({type,...fields}));
    const original = new Map();
    function changed(type,fields) {
      const current=JSON.stringify(fields);
      if (original.get(type)!==current) {
        original.set(type,current);
        send(type,fields);
      }
    }
    const checks=["live-mode-toggle","stream-mode-enabled","sound-toggle","captions-enabled",
      "portrait-motion-enabled","avatar-shake-enabled"];
    const choices=["avatar-model-selector","avatar-hairstyle-selector","room-selector"];
    const panels=["room-world-panel","notes-panel","discord-live-panel","reports-panel","context-panel",
      "billing-panel","deployment-panel","identity-panel","device-panel","android-package"];
    const buttons=["ar-lite-toggle","avatar-recenter","new-chat","recent-chat","live-mode-retry",
      "device-dismiss","device-link","android-get","device-forget"];
    let api, activePanel, shell, pending=false, uiTimer=0, remindersVersion=0, files=[], observer;
    const listen=(id,config={attributes:true,childList:true,subtree:true,characterData:true})=>{
      const el=$(id);
      if(el) observer.observe(el,config);
    };
    function queue() {
      if(uiTimer) return;
      uiTimer=setTimeout(()=>{uiTimer=0;update();},40);
    }
    const visible=(id)=>!!$(id) && !$(id).hidden;
    const value=(id)=>visible(id)?$(id).textContent.trim():"";
    function watch() {
      shell=document.querySelector(".shell");
      observer=new MutationObserver(queue);
      observer.observe(shell,{attributes:true,attributeFilter:["class","data-view"]});
      for (const id of ["live-mode-status","live-mode-retry","phone-position-status","stream-mode-status",
        "avatar-model-status","avatar-shake-status","portrait-motion-status","avatar-hairstyle-choice",
        "android-status","device-offer","ar-lite-toggle","avatar-recenter","status","mic","send","recent-chat",
        "live-indicator","vision-pick","voice-boost-value",...choices,...checks]) listen(id);
      for(const id of panels) listen(id,{attributes:true,attributeFilter:["hidden"]});
      let timer=0;
      const chats=new MutationObserver(()=>{
        if(!timer) timer=setTimeout(()=>{ timer=0; renderChat(); },65);
      });
      chats.observe($("messages"),{childList:true,characterData:true,subtree:true});
      document.addEventListener("change",queue);
      document.addEventListener("input",queue);
      document.addEventListener("jade-body-state",queue);
      document.querySelector(".room")?.addEventListener("jade-avatar-state",queue);
      $("message").setAttribute("inputmode","none");
      document.documentElement.classList.add("jade-native");
      $("device-forget").textContent="Déconnecter cet appareil";
      $("android-copy").hidden=true;
      $("device-link").addEventListener("click",ev=>{
        ev.preventDefault(); send("external",{url:ev.currentTarget.href});
      },true);
    }
    function renderChat(){
      if(!api?.signedIn) return;
      files=[];
      const lines=Array.from($("messages").children).slice(-100).map(bubble=>{
        const parts=[], meta=[], actions=[];
        for(const child of bubble.children){
          if(child.tagName==="BUTTON") {
            actions.push({label:child.textContent,key:files.length});
            files.push(child);
          } else if (child.tagName==="SMALL") meta.push(child.textContent);
          else if (child.textContent) parts.push(child.textContent);
        }
        return {who:bubble.classList.contains("me")?"me":bubble.classList.contains("jade")?"jade":"history",
          body:parts.join("\n"),meta:meta.join(" · "),actions};
      }).filter(msg=>msg.body || msg.actions.length);
      changed("chat",{lines});
    }
    function panel(name) {
      if (activePanel) {
        activePanel.open=false;
        activePanel.classList.remove("jade-detail");
      }
      activePanel=panels.includes(name) && visible(name) ? $(name) : null;
      document.documentElement.classList.toggle("jade-details",!!activePanel);
      if(activePanel) {
        activePanel.classList.add("jade-detail");
        activePanel.open=true;
        document.querySelector(".conversation").scrollTop=0;
      }
    }
    function update(){
      if(!window.JadeMobileApp || !$("auth-modal").classList.contains("hidden")){
        if(!$("auth-form")) return;
        const authorized=$("auth-form").dataset.authDevice==="on";
        const busy=$("auth-form").querySelector('button[type="submit"]').disabled;
        if(!busy)pending=false;
        changed("login",{device:authorized,busy,notice:value("auth-feedback")});
        original.delete("state");original.delete("chat");
        return;
      }
      if(!api) {
        if(!window.JadeMobileApp.androidControls) {send("failure",{message:"Mets à jour Jade sur le PC."});return;}
        api=window.JadeMobileApp.androidControls();
        watch();
      }
      if(!api.signedIn) return;
      const controls={};
      for (const id of checks) controls[id]={checked:$(id).checked,disabled:$(id).disabled};
      for (const id of choices) {
        const el=$(id);
        controls[id]={value:el.value,disabled:el.disabled,options:Array.from(el.options)
          .filter(x=>!x.disabled).map(x=>[x.value,x.textContent.trim()])};
      }
      const mic=$("mic"), live=$("live-indicator");
      const state={
        view:shell.dataset.view, fullscreen:shell.classList.contains("is-room-only"),
        live:api.live, disabled:mic.disabled, busy:$("send").disabled,
        pressed:mic.classList.contains("recording") || mic.getAttribute("aria-pressed")==="true",
        color:live.hidden?"classic":live.classList.contains("live-on-air")?"red":
          live.classList.contains("live-standby")?"standby":"idle",
        arReady:!$("ar-lite-toggle").disabled, ar:$("ar-lite-toggle").getAttribute("aria-pressed")==="true",
        recenter:visible("avatar-recenter"), vision:!!$("vision-pick"), image:api.image,
        status:value("status"), recent:value("recent-chat"), hair:visible("avatar-hairstyle-choice"),
        offer:visible("device-offer") ? (value("device-detail")+" · "+value("device-link")):"",
        boost:Number($("voice-boost-level").value), controls, retry:visible("live-mode-retry"),
        notices:["live-mode-status","stream-mode-status","avatar-model-status","avatar-shake-status",
          "portrait-motion-status","phone-position-status","android-status"].map(value).filter(Boolean).join("\n"),
        panels:panels.filter(visible).map(id=>[id,$(id).querySelector("summary").textContent]),
        version:$("android-package").dataset.version || ""
      };
      const first=!original.has("state");
      original.delete("login");
      changed("state",state);
      if(first) renderChat();
      if(activePanel && shell.dataset.view!=="profile"){
        panel("");
        if(shell.dataset.view==="chat") send("draft",{text:api.draft});
        if(shell.dataset.view==="reminders") {
          send("reminderDraft",{title:$("reminder-title").value, due:$("reminder-date").value});
          $("reminder-form").reset();
        }
      }
    }
    async function reminders(cmd) {
      const version=++remindersVersion;
      try {
        if(cmd.action && cmd.action!=="list") {
          await api.reminders(cmd.action,cmd.id,cmd.title,cmd.due);
          send("reminderSaved",{action:cmd.action});
        }
        const data=await api.reminders("list");
        if(version===remindersVersion)send("reminders",{items:data.items});
      }catch(e){send("reminderError",{message:e.message});}
    }
    async function save(blob,name) {
      if(blob.size>16000000)throw new Error("Document trop grand pour cette version.");
      const bytes=new Uint8Array(await blob.arrayBuffer());
      send("saveStart",{name,size:bytes.length,mime:blob.type});
      for(let index=0;index<bytes.length;index+=32768)
        send("savePart",{part:btoa(String.fromCharCode(...bytes.subarray(index,index+32768)))});
      send("saveEnd");
    }
    let chunks=[];
    async function command(c) {
      if(c.type==="login") {
        if(pending||$("auth-form").querySelector("button[type=submit]").disabled) return;
        const kind=["otp","recovery"].includes(c.kind)?c.kind:"token";
        if($("auth-form").dataset.authDevice==="on")
          document.querySelector('#auth-methods [data-kind="'+kind+'"]').click();
        $("auth-token").value=c.value;
        $("auth-remember").checked=!!c.keep;
        pending=true;
        $("auth-form").dispatchEvent(new Event("submit",{cancelable:true}));
        queue();
        return;
      }
      if(!api?.signedIn) return;
      switch(c.type) {
        case "view":
          panel("");
          api.show(c.name);
          if(c.name==="profile") setTimeout(queue,350);
          break;
        case "detail":panel(c.name);break;
        case "click":
          if(buttons.includes(c.id) || checks.includes(c.id)) $(c.id).click();
          break;
        case "choice":
          if(choices.includes(c.id) && !$(c.id).disabled &&
             Array.from($(c.id).options).some(o=>o.value===c.value && !o.disabled)) {
            $(c.id).value=c.value;
            $(c.id).dispatchEvent(new Event("change",{bubbles:true}));
          }
          break;
        case "boost":
          $("voice-boost-level").value=c.value;
          $("voice-boost-level").dispatchEvent(new Event("input",{bubbles:true}));
          break;
        case "fullscreen":api.fullscreen(c.on); break;
        case "speak":await api.speak(c.action); break;
        case "pause":api.stop(); break;
        case "draft":api.setDraft(c.text); break;
        case "send":
          if (api.send(c.text)) send("sent",{text:c.text});
          break;
        case "attachment": {
          const el=files[c.key];
          if (el?.isConnected && el.textContent===c.label){
            el.click();
            if(el.classList.contains("image-draft") && api.draft)send("draft",{text:api.draft});
          }
          break;
        }
        case "removeImage":if(api.image)$("vision-pick").click();break;
        case "imageStart":chunks=[];break;
        case "imagePart":chunks.push(Uint8Array.from(atob(c.part),s=>s.charCodeAt(0)));break;
        case "imageEnd":{
          const dt=new DataTransfer();
          dt.items.add(new File(chunks, "image", {type:c.mime}));
          chunks=[];
          $("vision-file").files=dt.files;
          $("vision-file").dispatchEvent(new Event("change"));
          break;
        }
        case "reminders":await reminders(c);break;
        case "sync":send("schedule",{items:await api.schedule()});break;
        case "posted": {
          const posted=await api.posted(c.id,c.due);
          send("posted",{id:c.id,due:c.due,posted});
          break;
        }
      }
      queue();
    }
    window.JadeAndroid={save};
    const loginObserver=new MutationObserver(queue);
    if($("notes-fallback")){send("notebook");return;}
    if(!$("auth-modal")) {send("failure",{message:"Jade est indisponible sur le PC."});return;}
    // Keep the underlying login form out of the first frame after native sign-in.
    $("auth-modal").classList.add("native-auth");
    loginObserver.observe($("auth-modal"),{subtree:true,attributes:true,childList:true,characterData:true});
    port.onmessage=event=>{
      const c=JSON.parse(event.data);
      command(c).catch(e=>{
        if(c.type!=="sync" && c.type!=="posted")send("notice",{message:e.message||"Action indisponible."});
      });
    };
    update();
  }
  window.addEventListener("message",connect);
})();
