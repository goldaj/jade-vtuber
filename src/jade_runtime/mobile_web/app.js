/* Jade owner-only phone client. Only non-sensitive interface preferences are
 * persisted by JadePreferences; tokens, conversations and media stay in memory.
 * No analytics, third-party servers, remote libraries or alternative AI engines.
 * Classic voice uses Jade's existing STT; optional Live uses its own WebRTC
 * client. Only one of those paths may own capture and audible output.
 */
"use strict";
(() => {
  const $ = (id) => document.getElementById(id);
  const form = $("composer"), input = $("message"), log = $("messages");
  if (form?.dataset?.imageReader === "on") {
    const template = $("vision-controls-paused");
    if (template?.content) template.replaceWith(template.content);
  }
  const visionPick = $("vision-pick"), visionFile = $("vision-file");
  let selectedVision = null;
  const mic = $("mic"), send = $("send"), status = $("status");
  const modal = $("auth-modal"), authForm = $("auth-form"), authInput = $("auth-token");
  const authFeedback = $("auth-feedback"), authSubmit = authForm.querySelector('button[type="submit"]');
  let authPending = false;
  const connection = $("connection-status"), soundToggle = $("sound-toggle");
  const voiceBoostSlider = $("voice-boost-level"), voiceBoostValue = $("voice-boost-value");
  const newChat = $("new-chat"), recentChat = $("recent-chat");
  let recentRead = null, recentCard = null;
  const liveModeToggle = $("live-mode-toggle"), liveModeStatus = $("live-mode-status");
  const liveModeRetry = $("live-mode-retry");
  const liveIndicator = $("live-indicator");
  const preferences = window.JadePreferences;
  let liveClient = null, liveState = null, liveSpeaking = false;
  let liveCue = null;
  let displayedLiveTurn = null;
  let lastLiveVoiceAt = null;
  // Matches the backend's gap between autonomous utterances. The WebRTC
  // analyser reports brief articulation pauses even inside a single sentence.
  const LIVE_REPLY_GAP_MS = 3000;
  // onPlayback supplies RMS × 7. Use the same quiet floor as the remote
  // track drain so a soft word can keep the expression after articulation stops.
  const LIVE_QUIET_LEVEL = 7 * .0004;
  const LIVE_CUE_WAIT_MS = 6000;
  let liveLoadMessage = "", liveRetrying = false;
  let liveAuthentication = 0;
  let liveCloseTimer = null, liveCloseChecks = 0;
  const liveTranscripts = new Map();
  const linkForm = $("identity-link-form"), linkResult = $("identity-result");
  const linkCopy = $("identity-copy");
  let linkCommand = "";
  let linkPending = false;
  const avatar = () => window.JadeAvatar || {setMouth() {}, setIntent() {}, setSpeaking() {}, resetIntent() {}};
  let token = "", roomWorld = null;
  let busy = false;
  let recording = null;
  let starting = null;
  let micPress = null;
  let voicePending = false;
  let conversationGeneration = 0;
  let modelChanging = false;
  let soundEnabled = preferences?.get("soundEnabled", true) ?? true;
  soundToggle.checked = soundEnabled;
  let voiceBoostLevel = preferences?.get("voiceBoostLevel", 100) ?? 100;
  function renderVoiceBoost() {
    if (voiceBoostSlider) voiceBoostSlider.value = String(voiceBoostLevel);
    if (voiceBoostValue) voiceBoostValue.textContent = voiceBoostLevel + " %";
    voiceBoostSlider?.setAttribute("aria-valuetext", voiceBoostLevel === 0 ? "0 %, sans forçage" :
      voiceBoostLevel === 100 ? "100 %, amplification maximale" : voiceBoostLevel + " %");
  }
  renderVoiceBoost();
  let audioContext = null;
  let playFrame = null;
  let playbackGeneration = 0;
  let replyPlayback = null;
  const REPLY_FACE_LEAD_MS = 200;
  let streamController = null;
  let activeDuplex = null;
  const audioSources = new Set();
  let playbackAnalyser = null, playbackVoiceBoost = null, stopPlaybackRouting = null;
  let nextAudioTime = 0;
  let thread = newThread();
  const shell = document.querySelector(".shell");
  const navItems = Array.from(document.querySelectorAll(".app-nav-item"));
  // Move the existing control, preserving its recording and disabled states.
  function syncMicPlacement() {
    if (shell.dataset.view === "home" || shell.classList.contains("is-room-only")) {
      const dock = document.querySelector?.(".room-bottom");
      if (dock && mic.parentElement !== dock) dock.appendChild?.(mic);
    } else if (mic.parentElement !== form && typeof form.insertBefore === "function") {
      form.insertBefore(mic, input);
    }
  }
  function showView(view) {
    if (!["home", "chat", "reminders", "profile"].includes(view)) return;
    if (view !== shell.dataset.view) {
      finishMicPress(false);
      if (view !== "chat") clearVisionSelection();
    }
    shell.dataset.view = view;
    syncMicPlacement();
    window.JadeDressing?.refresh();
    if (view !== "home" && !shell.classList.contains("is-room-only")) window.JadeARLite?.stop?.();
    window.JadeAvatar?.resize?.();
    navItems.forEach(button => {
      const active = button.dataset.viewTarget === view;
      button.classList.toggle("is-active", active);
      if (active) button.setAttribute("aria-current", "page");
      else button.removeAttribute("aria-current");
    });
    if (view === "reminders" && token && !window.JadeAndroid) loadReminders();
    if (view === "profile" && token) {
      refreshNotificationChoice();
      liveClient?.refresh();
      if (discordLivePanel?.open) refreshDiscordLive();
      refreshStreamMode();
    }
  }
  navItems.forEach(button => button.addEventListener("click", () =>
    showView(button.dataset.viewTarget)));

  function newThread() {
    // The opaque session is not identity/authentication. Only the Tailscale
    // connection and the API bearer token authenticate Goldaj's private client.
    if (window.crypto && crypto.randomUUID) return "m-" + crypto.randomUUID().replace(/-/g, "").slice(0, 24);
    const bytes = new Uint8Array(16);
    crypto.getRandomValues(bytes);
    return "m-" + Array.from(bytes, b => b.toString(16).padStart(2,"0")).join("");
  }

  // The HTTP/WS answer can finish before the speaker has played its
  // final samples. Hold the classic thread until the scheduled audio drains.
  function classicReplyPlaying() {
    return replyPlayback !== null;
  }

  function setStatus(message, working = false) {
    working = working || modelChanging || classicReplyPlaying();
    status.textContent = message;
    send.disabled = working;
    newChat.disabled = working;
    input.disabled = working;
    if (visionPick) visionPick.disabled = working;
    if (visionFile) visionFile.disabled = working;
    mic.disabled = modelChanging || (working && !micPress && !voicePending);
    renderLiveMic();
  }

  function resetLiveAuthentication(reason) {
    // Stop the previous media owner before discarding its reference. Each
    // authentication gets a fresh preference read and its own pending reads.
    window.JadeARLite?.stop?.();
    cancelConversation(reason);
    liveAuthentication++;
    liveClient = liveState = null;
    liveLoadMessage = "";
    liveRetrying = false;
    clearLiveCloseChecks();
    if (liveModeToggle) liveModeToggle.disabled = true;
    resetDiscordLivePanel();
    resetContextPanel();
    resetReports();
    resetStreamMode();
    resetHairstyleSync();
    clearPhonePosition();
    clearDeviceOffer();
    closeNotebook?.();
  }

  function authorizeAgain() {
    resetLiveAuthentication("auth_lost");
    roomWorld?.stop();
    token = "";
    linkCommand = "";
    linkResult.textContent = "";
    linkCopy.disabled = true;
    authInput.value = "";
    authFeedback.textContent = "";
    modal.classList.remove("hidden");
    connection.classList.remove("online");
    connection.textContent = "Hors connexion";
    setStatus("Accès expiré. Reconnecte-toi au salon.");
    window.JadeLogin?.show();
  }

  function addBubble(text, kind, when = new Date()) {
    const entry = document.createElement("article");
    entry.className = "bubble " + kind;
    // textContent is intentional; model/user input cannot inject HTML.
    const content = document.createElement("span");
    content.textContent = text;
    const info = document.createElement("small");
    info.textContent = (kind === "jade" ? "Jade" : "Goldaj") + " · " +
      when.toLocaleTimeString("fr-FR", {hour:"2-digit",minute:"2-digit"});
    entry.append(content, info);
    log.appendChild(entry);
    log.scrollTop = log.scrollHeight;
    return entry;
  }

  function addJadeReply(text, files, turnRef) {
    const entry = addBubble(text, "jade");
    if (turnRef) entry.dataset.turnRef = turnRef;
    appendAttachments(entry, files);
    return entry;
  }

  function appendAttachments(entry, files) {
    if (!entry) return;
    const attached = entry.jadeAttachmentUrls || (entry.jadeAttachmentUrls = new Set());
    for (const item of Array.isArray(files) ? files.slice(0, 4) : []) {
      if (!item || !/^\/api\/documents\/[a-f0-9]{32}$/.test(item.url)) continue;
      if (attached.has(item.url)) continue;
      attached.add(item.url);
      const control = document.createElement("button");
      control.type = "button";
      control.className = "attachment-button";
      control.textContent = "Télécharger " + item.name + " · 24 h";
      control.addEventListener("click", async () => {
        if (!token) { authorizeAgain(); return; }
        control.disabled = true;
        try {
          const response = await fetch(item.url, {method:"GET", mode:"same-origin",
            credentials:"omit", cache:"no-store",
            headers:{"Authorization":"Bearer " + token}});
          if (response.status === 401) { authorizeAgain(); return; }
          if (!response.ok) throw new Error("Pièce jointe expirée ou indisponible.");
          const file = await response.blob();
          if (window.JadeAndroid?.save) {
            await window.JadeAndroid.save(file, item.name);
            return;
          }
          const url = URL.createObjectURL(file);
          const link = document.createElement("a");
          link.href = url;
          link.download = item.name;
          document.body.appendChild(link);
          link.click();
          link.remove();
          setTimeout(() => URL.revokeObjectURL(url), 10000);
        } catch (error) {
          setStatus(error.message || "Téléchargement impossible.");
        } finally {
          control.disabled = false;
        }
      });
      entry.appendChild(control);
    }
  }

  function liveOnAir() {
    return liveState?.capture === "armed" &&
      (["opening", "active"].includes(liveState.session_state) ||
        liveState.media_state === "connecting" ||
        liveState.speech_active === true || liveState.playback_active === true);
  }

  function liveDescription() {
    if (liveLoadMessage) return liveLoadMessage;
    if (!liveState) return "Vérification du mode vocal…";
    if (!liveState.supported) return liveState.availability_message ||
      "Ce navigateur ne permet pas le mode Live.";
    if (liveState.waiting_for_close && !liveState.active) return liveState.availability_message ||
      "La conversation Live précédente se ferme encore. Réessaie dans quelques instants.";
    if (liveState.message) return liveState.message;
    if (!liveState.loaded) return "Vérification du mode vocal…";
    if (!liveState.available && !liveState.active) return liveState.availability_message ||
      "Le mode Live est momentanément indisponible.";
    if (liveState.mode !== "live") return "";
    if (liveState.lease_state === "draining") return "Micro coupé. Jade termine sa réponse.";
    if (liveState.capture === "requesting") return "Ouverture du micro…";
    if (liveState.capture === "closed" && liveState.session_state === "closing") return "Micro coupé · Fermeture du Live…";
    if (liveState.capture === "armed") {
      if (liveState.session_state === "opening" || liveState.media_state === "connecting") return "Micro actif · Connexion à Jade…";
      return liveOnAir() ? "Live en cours." : "Micro actif · Jade en veille. Parle quand tu veux.";
    }
    return "";
  }

  function renderLiveMic() {
    const enabled = Boolean(token && liveState?.loaded && liveState.mode === "live");
    const capturing = enabled && liveState.capture !== "closed";
    const onAir = enabled && liveOnAir();
    if (liveIndicator) {
      const standby = enabled && liveState.capture === "armed" && !onAir;
      liveIndicator.hidden = !enabled;
      liveIndicator.classList.toggle("live-on-air", onAir);
      liveIndicator.classList.toggle("live-standby", standby);
      liveIndicator.setAttribute("aria-label", onAir ? "Live en cours" :
        standby ? "Live en veille" : "Live inactif");
    }
    mic.classList.toggle("live-mode-indicator", enabled);
    mic.classList.toggle("live-on-air", onAir);
    if (!liveState?.loaded) {
      // Until the owner's persisted choice is known, a tap cannot fall through
      // to classic capture while the default Live module is still loading.
      if (token) {
        mic.disabled = true;
        mic.setAttribute("aria-label", "Vérification du mode vocal");
      }
    } else if (!enabled) {
      mic.disabled = modelChanging || ((busy || classicReplyPlaying()) && !micPress && !voicePending);
    } else {
      const draining = liveState.lease_state === "draining";
      const canCheckClose = !liveState.active && liveState.supported && liveState.waiting_for_close &&
        liveState.session_state !== "opening_unknown";
      mic.classList.remove("recording");
      mic.disabled = modelChanging || busy || liveState.changing || (canCheckClose ? liveRetrying :
        ((liveState.capture === "closed" && liveState.session_state === "closing" && !draining) ||
         (!liveState.active && (!liveState.available || !soundEnabled))));
      mic.setAttribute("aria-pressed", String(capturing));
      mic.setAttribute("aria-label", canCheckClose ? "Vérifier la fermeture de la conversation Live" :
        draining ? "Interrompre la réponse Live" : "Micro Live");
    }
  }

  function renderLiveAvailability() {
    if (liveModeStatus) {
      const description = liveDescription();
      liveModeStatus.textContent = description;
      liveModeStatus.hidden = !description;
    }
    if (liveModeRetry) {
      liveModeRetry.hidden = !(liveLoadMessage || (!liveState?.loaded && liveState?.message) ||
        (liveState?.loaded && (!liveState.available || liveState.waiting_for_close) && liveState.supported));
      liveModeRetry.disabled = liveRetrying;
      liveModeRetry.textContent = liveRetrying ? "Vérification…" : "Réessayer";
    }
    renderLiveMic();
  }

  function liveModuleFailed() {
    liveLoadMessage = "Le mode Live n’a pas pu charger. Réessaie depuis Config.";
    if (liveModeToggle) liveModeToggle.disabled = true;
    renderLiveAvailability();
  }

  function clearLiveCloseChecks() {
    if (liveCloseTimer !== null) window.clearTimeout(liveCloseTimer);
    liveCloseTimer = null;
    liveCloseChecks = 0;
  }

  function scheduleLiveCloseCheck() {
    if (!token || !liveClient || document.hidden || liveState?.mode !== "live" ||
        !liveState.waiting_for_close || liveState.active) {
      clearLiveCloseChecks();
      return;
    }
    // Short foreground capability checks only. A user action owns recovery
    // and a later, separate microphone gesture still owns capture.
    if (liveCloseTimer !== null || liveCloseChecks >= 8) return;
    const client = liveClient;
    liveCloseTimer = window.setTimeout(() => {
      liveCloseTimer = null;
      liveCloseChecks++;
      if (client === liveClient && !document.hidden) void client.refresh();
    }, 2000);
  }

  function renderLiveState(value) {
    const wasLive = liveState?.mode === "live";
    const hadPreference = liveState?.loaded;
    const wasActive = liveState?.active;
    const hadSession = liveState?.session_id;
    // Pauses in one utterance produce fresh microphone activity without a new
    // turn. Correlated faces follow the server's turn change or interruption.
    if (value.speech_active) window.JadeRooms?.interrupt?.();
    if (value.speech_active && !liveState?.speech_active && !liveCue?.turnId && !displayedLiveTurn) cancelLiveFace();
    liveState = value;
    liveLoadMessage = "";
    if (liveModeToggle) {
      liveModeToggle.checked = Boolean(value.loaded && value.mode === "live");
      // Turning OFF remains possible after a kill switch, provider refusal
      // or loss of browser capability. Admission restrictions only gate ON.
      liveModeToggle.disabled = value.changing || !value.loaded ||
        (value.mode !== "live" && !value.available && !(value.supported && value.waiting_for_close));
    }
    if (value.loaded && value.mode !== "live" && (wasLive || !hadPreference)) {
      resetMicButton();
      mic.disabled = modelChanging || ((busy || classicReplyPlaying()) && !micPress && !voicePending);
    }
    renderLiveAvailability();
    scheduleLiveCloseCheck();
    if (((wasActive && !value.active) || (hadSession && hadSession !== value.session_id)) && !busy && !voicePending)
      resetLiveAvatar();
  }

  function resetLiveAvatar() {
    window.JadeCaptions?.endLive();
    displayedLiveTurn = null;
    lastLiveVoiceAt = null;
    settleLiveCue(false);
    liveSpeaking = false;
    avatar().setMouth(0);
    avatar().setSpeaking(false);
    avatar().resetIntent();
  }

  function receiveLiveTranscript(event) {
    const sessionId = String(event.session_id || "");
    if (!sessionId) return;
    window.JadeCaptions?.transcript(event, liveState?.session_id);
    let session = liveTranscripts.get(sessionId);
    if (!session) {
      session = {entries:new Map(), documents:null, lastJade:null};
      liveTranscripts.set(sessionId, session);
    }
    const segments = Array.isArray(event.segments) ? event.segments : [event];
    const present = new Set();
    for (const segment of segments) {
      const id = String(segment.segment_id || "");
      const text = String(segment.text || "").replace(/\[INTENT\s*:[^\]]*\]/gi, "").trim();
      if (!id || !text || !["user", "assistant"].includes(segment.role)) continue;
      present.add(id);
      let item = session.entries.get(id);
      if (!item) {
        const entry = addBubble(text, segment.role === "assistant" ? "jade" : "me");
        const delivery = document.createElement("small");
        delivery.className = "live-transcript-status";
        entry.appendChild(delivery);
        item = {entry, content:entry.firstElementChild || entry.children[0], delivery, role:segment.role};
        session.entries.set(id, item);
      }
      item.content.textContent = text;
      const labels = {interrupted:"Réponse interrompue", cancelled:"Tour annulé", delivery_unknown:"Lecture non confirmée"};
      item.delivery.textContent = labels[segment.status] || "Transcription Live";
      item.entry.setAttribute("data-live-status", segment.status || "received");
      if (segment.role === "assistant") session.lastJade = item.entry;
      if (segment.attachments) receiveLiveAttachments(session, segment.attachments);
    }
    if (event.replace) {
      for (const [id, item] of session.entries) {
        if (present.has(id)) continue;
        item.entry.remove();
        session.entries.delete(id);
      }
      // Snapshot order can change when a late fragment joins two segments.
      for (const segment of segments) {
        const item = session.entries.get(String(segment.segment_id));
        if (item) log.appendChild(item.entry);
      }
      session.lastJade = [...segments].reverse().map(segment => session.entries.get(String(segment.segment_id)))
        .find(item => item?.role === "assistant")?.entry || null;
    }
    if (event.attachments) receiveLiveAttachments(session, event.attachments);
    if (session.documents) log.appendChild(session.documents);
    log.scrollTop = log.scrollHeight;
  }

  function receiveLiveAttachments(session, files) {
    const valid = (Array.isArray(files) ? files : []).filter(item => item && /^\/api\/documents\/[a-f0-9]{32}$/.test(item.url));
    if (!valid.length) return;
    // An action can finish before Jade's spoken reply. Display its documents
    // immediately without inventing another assistant message or attaching
    // them to the preceding, unrelated transcript segment.
    if (!session.documents) {
      session.documents = document.createElement("article");
      session.documents.className = "bubble jade live-attachments";
      session.documents.setAttribute("aria-label", "Documents de la conversation Live");
    }
    appendAttachments(session.documents, valid);
    log.appendChild(session.documents);
  }

  function initializeLive() {
    if (!window.JadeLive || !token) return;
    try {
      if (!liveClient) {
      const generation = liveAuthentication, authenticatedToken = token;
      const options = {
      getToken:() => authenticatedToken, getThread:() => thread, getSoundEnabled:() => soundEnabled,
      getVoiceBoostLevel:() => voiceBoostLevel,
      beforeArm:() => cancelConversation("live_arm", {keepLive:true}),
      onState:renderLiveState,
      onTranscript:receiveLiveTranscript,
      onInterruption:(sessionId, status) => {
        resetLiveAvatar();
        const session = liveTranscripts.get(sessionId);
        const item = session && [...session.entries.values()].find(value => value.entry === session.lastJade);
        if (!item) return;
        item.entry.setAttribute("data-live-status", status);
        item.delivery.textContent = status === "interrupted" ? "Réponse interrompue" : "Lecture non confirmée";
      },
      onAttachments:event => {
        let session = liveTranscripts.get(event.session_id);
        if (!session) {
          session = {entries:new Map(), documents:null, lastJade:null};
          liveTranscripts.set(event.session_id, session);
        }
        receiveLiveAttachments(session, event.attachments);
      },
      onIntent:prepareLiveCue,
      onIntentCancelled:(turnId, change) => cancelLiveFace(turnId || "", change?.next),
      onPlayback:(level, speaking) => {
        window.JadeCaptions?.playback(liveState?.session_id, speaking);
        const target = avatar(), standing = hasAnimatedBody(target);
        const voicePresent = speaking || level > LIVE_QUIET_LEVEL;
        target.setMouth(level);
        target.setSpeaking(standing ? voicePresent : speaking);
        if (voicePresent) {
          window.JadeRooms?.interrupt?.();
          lastLiveVoiceAt = performance.now();
        } else if (displayedLiveTurn !== null && lastLiveVoiceAt !== null &&
                   performance.now() - lastLiveVoiceAt >= LIVE_REPLY_GAP_MS) {
          lastLiveVoiceAt = null;
          target.finishReply?.(true);
        }
        if (liveSpeaking && !speaking && !liveCue && !standing) target.finishReply?.(true);
        liveSpeaking = speaking;
      },
      onAuthFailure:() => { if (token) authorizeAgain(); },
      };
      for (const name of ["beforeArm", "onState", "onTranscript", "onInterruption", "onAttachments", "onIntent", "onIntentCancelled", "onPlayback", "onAuthFailure"]) {
        const callback = options[name];
        options[name] = (...args) => {
          if (generation === liveAuthentication) return callback(...args);
        };
      }
      liveClient = window.JadeLive.create(options);
      }
      if (liveClient.state) renderLiveState(liveClient.state);
      if (token) void liveClient.refresh();
    } catch (_) { liveModuleFailed(); }
  }
  window.addEventListener("jade-live-ready", initializeLive);
  async function retryLiveAvailability() {
    if (liveRetrying || !token) return;
    const generation = liveAuthentication;
    liveRetrying = true;
    liveLoadMessage = "";
    clearLiveCloseChecks();
    renderLiveAvailability();
    try {
      if (liveClient) await (liveState?.session_state === "close_unconfirmed"
        ? liveClient.recover() : liveClient.refresh());
      else {
        const ready = await window.JadeLogin?.retryLive?.();
        if (generation === liveAuthentication && !ready) liveModuleFailed();
      }
    } catch (_) { if (generation === liveAuthentication) liveModuleFailed(); }
    finally {
      if (generation === liveAuthentication) { liveRetrying = false; renderLiveAvailability(); }
    }
  }
  liveModeRetry?.addEventListener("click", retryLiveAvailability);
  liveModeToggle?.addEventListener("change", () => {
    if (!liveClient || !liveState?.loaded || liveState.changing) return;
    const mode = liveModeToggle.checked ? "live" : "classic";
    cancelConversation("mode_change");
    return liveClient.setMode(mode);
  });

  // A proposal never navigates the phone by itself. Use a normal user-activated
  // link so the OS can hand it to its preferred map or video application.
  const offerCard = $("device-offer"), offerLink = $("device-link"), offerClose = $("device-dismiss");
  let offerId = "", offerTimer = null;
  function clearDeviceOffer() {
    if (offerTimer !== null) window.clearTimeout(offerTimer);
    offerTimer = null;
    if (offerCard) offerCard.hidden = true;
    if (offerLink) {
      offerLink.onclick = null;
      offerLink.removeAttribute?.("href");
    }
    if (offerClose) offerClose.onclick = null;
    const label = $("device-detail");
    if (label) label.textContent = "";
  }
  function showDeviceOffer(ticket, session) {
    if (!offerCard || !offerLink || !offerClose || session !== thread || document.hidden || !token) return;
    if (!ticket) { if (!offerCard.hidden) clearDeviceOffer(); return; }
    const {id, kind, value, expires_in:seconds} = ticket;
    if (id === offerId || !/^[a-f0-9]{32}$/.test(id) || typeof value !== "string" ||
        !Number.isInteger(seconds) || seconds < 1 || seconds > 90) return;
    const map = kind === "route";
    if (!(map && value.length <= 330) &&
        !(kind === "playlist" && /^[a-zA-Z0-9_-]{10,90}$/.test(value))) return;
    clearDeviceOffer();
    offerId = id;
    const credential = token, until = Date.now() + seconds * 1000;
    const current = () => token === credential && thread === session && !document.hidden &&
      id === offerId && !offerCard.hidden && Date.now() < until;
    const report = status => fetch("/api/avatar/presentation", {
      method:"POST", mode:"same-origin", credentials:"omit", cache:"no-store", keepalive:true,
      headers:{"Authorization":"Bearer " + credential,"Content-Type":"application/json","X-Jade-Session":session},
      body:JSON.stringify({device:{id,status}}),
    }).catch(() => {});
    $("device-detail").textContent = map ? value : "Playlist YouTube · " + value;
    offerLink.textContent = map ? "Voir l’itinéraire" : "Ouvrir la playlist";
    offerLink.href = map ? "https://www.google.com/maps/dir/?api=1&destination=" + encodeURIComponent(value)
                         : "https://www.youtube.com/playlist?list=" + value;
    offerLink.onclick = event => {
      if (!current()) { event.preventDefault(); clearDeviceOffer(); return; }
      void report("selected");
      // Keep href until the browser has handled the click.
      offerCard.hidden = true;
      window.setTimeout(() => { if (id === offerId) clearDeviceOffer(); }, 0);
    };
    offerClose.onclick = () => {
      if (current()) void report("dismissed");
      clearDeviceOffer();
    };
    offerCard.hidden = false;
    offerTimer = window.setTimeout(clearDeviceOffer, seconds * 1000);
    void report("displayed");
  }

  // A location request is attached to one authenticated conversation. Do not
  // use the rounded weather position, a chosen city, or continuous GPS.
  const phoneStatus = $("phone-position-status");
  let lastPositionId = "", positionRender = 0, positionTimer = null, positionPermission = null;
  function clearPhonePosition() {
    ++positionRender;
    if (positionPermission) positionPermission.onchange = null;
    positionPermission = null;
    if (positionTimer !== null) window.clearTimeout(positionTimer);
    positionTimer = null;
    if (phoneStatus) { phoneStatus.hidden = true; phoneStatus.textContent = ""; }
  }
  function handlePhonePosition(command, session) {
    if (!command || session !== thread || document.hidden || !token ||
        typeof command.id !== "string" || !/^[a-f0-9]{32}$/.test(command.id) ||
        typeof command.display_only !== "boolean" || command.id === lastPositionId) return;
    clearPhonePosition();
    lastPositionId = command.id;
    const generation = positionRender, credential = token;
    const current = () => generation === positionRender && session === thread &&
      !document.hidden && token === credential;
    const show = text => {
      if (!current() || !phoneStatus) return;
      phoneStatus.hidden = false;
      phoneStatus.textContent = text;
    };
    let done = false;
    async function send(position) {
      if (!current() || done) return;
      done = true;
      if (positionTimer !== null) window.clearTimeout(positionTimer);
      const controller = new AbortController();
      const timeout = window.setTimeout(() => controller.abort(), 3500);
      try {
        const response = await fetch("/api/avatar/presentation", {
          method:"POST", mode:"same-origin", credentials:"omit", cache:"no-store", signal:controller.signal,
          headers:{"Authorization":"Bearer " + credential, "Content-Type":"application/json", "X-Jade-Session":session},
          body:JSON.stringify({position:{id:command.id, ...position}}),
        });
        if (!response.ok || (await response.json()).status !== "accepted")
          show("Position non transmise. La demande a expiré.");
      } catch (_) {
        show("Transmission de la position interrompue.");
      } finally {
        window.clearTimeout(timeout);
        if (current()) positionTimer = window.setTimeout(clearPhonePosition, 120000);
      }
    }
    const fail = code => {
      if (done || !current()) return;
      show(code === "denied" ? "Localisation refusée sur cet appareil." :
        code === "stale" ? "Position trop ancienne." : "Position indisponible.");
      void send({status:code});
    };
    const success = ({coords, timestamp}) => {
      if (done || !current()) return;
      const age = Date.now() - timestamp;
      if (!coords || ![coords.latitude,coords.longitude,coords.accuracy,timestamp].every(Number.isFinite) ||
          Math.abs(coords.latitude)>90 || Math.abs(coords.longitude)>180 || coords.accuracy<0) return fail("unavailable");
      if (age < -15000 || age > 120000) return fail("stale");
      show(`Position à ${new Date(timestamp).toLocaleTimeString("fr-FR")} · ${coords.latitude.toFixed(6)}, ${coords.longitude.toFixed(6)} · précision ±${Math.ceil(coords.accuracy)} m`);
      void send(command.display_only ? {status:"displayed"} :
        {status:"ok",latitude:coords.latitude,longitude:coords.longitude,accuracy_m:coords.accuracy,timestamp_ms:timestamp});
    };
    try {
      if (!navigator.geolocation?.getCurrentPosition) return fail("unavailable");
      show("Jade consulte la position du téléphone…");
      positionTimer = window.setTimeout(() => fail("timeout"), 8000);
      if (navigator.permissions?.query) {
        void navigator.permissions.query({name:"geolocation"}).then(status => {
          if (!current()) return;
          positionPermission = status;
          const changed = () => {
            if (current() && status.state === "denied") {
              if (done) clearPhonePosition();
              else fail("denied");
            }
          };
          status.onchange = changed;
          changed();
        }).catch(() => {});
      }
      navigator.geolocation.getCurrentPosition(success, err =>
        fail(err.code === 1 ? "denied" : err.code === 3 ? "timeout" : "unavailable"),
        {enableHighAccuracy:true, timeout:7000, maximumAge:15000});
    } catch (_) { fail("unavailable"); }
  }

  const hairstyleChoice = $("avatar-hairstyle-choice"), hairstyleSelector = $("avatar-hairstyle-selector");
  const outfitChoice = $("avatar-outfit-choice"), outfitSelector = $("avatar-outfit-selector");
  let outfitOptions = null;
  const OUTFIT_TTL = 5500;
  const localToggle = $("local-outfit-enabled");
  let localEnabled = preferences?.get("localOutfitEnabled", true) ?? true;
  const canAskLocal = () => localEnabled && avatar().allowLocalOutfit && avatar().outfits?.length;
  let localOffer = null, localRequest = null, localTimer = null, localEpoch = 0;
  if (localToggle) {
    localToggle.checked = localEnabled;
    localToggle.addEventListener("change", () => {
      localEnabled = localToggle.checked;
      preferences?.set("localOutfitEnabled", localEnabled);
      if (localEnabled) scheduleHairstyleSync();
      else forgetLocalOutfit();
    });
  }
  function cancelLocalRequest() {
    localRequest?.abort();
    localRequest = null;
    outfitSelector?.removeAttribute?.("aria-busy");
  }
  function forgetLocalOutfit() {
    localEpoch++;
    if (localTimer !== null) window.clearTimeout(localTimer);
    localTimer = null;
    localOffer = null;
    cancelLocalRequest();
    avatar().allowLocalOutfit?.(null);
    renderOutfitSelector();
  }
  function refreshLocalOutfit(offer, started) {
    // Presentation also refreshes the room and hairstyle while Local is off.
    if (!localEnabled) return;
    const remaining = started + OUTFIT_TTL - Date.now();
    if (!offer || !/^[0-9a-f]{64}$/.test(offer.sha256) || !/^[0-9a-f]{64}$/.test(offer.moc) ||
        !Number.isInteger(offer.bytes) || offer.bytes < 32 || offer.bytes > 17000000 ||
        remaining <= 0 || remaining > OUTFIT_TTL || document.hidden || !token) {
      if (localOffer) forgetLocalOutfit();
      return;
    }
    if (localOffer && (offer.sha256 !== localOffer.sha256 || offer.moc !== localOffer.moc ||
        offer.bytes !== localOffer.bytes || Date.now() >= localOffer.until)) forgetLocalOutfit();
    if (!avatar().allowLocalOutfit?.(offer.moc)) {
      if (localOffer) forgetLocalOutfit();
      return;
    }
    localOffer = {...offer, until:started + OUTFIT_TTL};
    if (localTimer !== null) window.clearTimeout(localTimer);
    localTimer = window.setTimeout(forgetLocalOutfit, remaining);
    renderOutfitSelector();
  }
  async function wearLocalOutfit(section = "outfit", stillSelected = () => true) {
    const offer = localOffer, renderer = avatar();
    if (!offer || document.hidden || !token || Date.now() >= offer.until) return forgetLocalOutfit();
    if (renderer.outfit === "local") {
      window.JadeDressing?.startLocal(section);
      window.JadeDressing?.sync();
      renderOutfitSelector();
      return true;
    }
    cancelLocalRequest();
    const controller = new AbortController();
    localRequest = controller;
    outfitSelector.setAttribute("aria-busy", "true");
    renderOutfitSelector();
    const current = () => controller === localRequest && localOffer?.sha256 === offer.sha256 &&
      Date.now() < localOffer.until && !document.hidden && renderer === avatar();
    const timeout = window.setTimeout(() => controller.abort(), 15000);
    try {
      const response = await fetch("/api/avatar/outfit-local", {
        method:"GET", mode:"same-origin", credentials:"omit", cache:"no-store", redirect:"error",
        headers:{"Authorization":"Bearer " + token}, signal:controller.signal,
      });
      if (!current()) return;
      if (!response.ok || response.headers.get("Content-Type") !== "image/png" ||
          Number(response.headers.get("Content-Length")) !== offer.bytes) throw new Error("atlas");
      const png = await response.arrayBuffer();
      if (png.byteLength !== offer.bytes || !current()) throw new Error("size");
      const hash = new Uint8Array(await crypto.subtle.digest("SHA-256", png));
      if (Array.from(hash, n => n.toString(16).padStart(2, "0")).join("") !== offer.sha256)
        throw new Error("revision");
      if (!current()) return;
      const url = URL.createObjectURL(new Blob([png], {type:"image/png"}));
      const image = new Image();
      try { image.src = url; await image.decode(); }
      finally { URL.revokeObjectURL(url); }
      if (!current() || !stillSelected()) return false;
      if (!renderer.useLocalOutfit(image, offer.moc, section)) throw new Error("rig");
      return true;
    } catch (_) {
      if (controller === localRequest) {
        forgetLocalOutfit();
        setStatus("Tenue locale indisponible. Ta tenue précédente est conservée.");
      }
    } finally {
      window.clearTimeout(timeout);
      if (controller === localRequest) {
        cancelLocalRequest();
        renderOutfitSelector();
      }
    }
  }
  let lastFitting = "";
  async function acceptFitting(command) {
    const dressing = window.JadeDressing;
    if (!command?.id || command.id === lastFitting || !dressing?.ready || localRequest) return;
    lastFitting = command.id;
    const selected = () => {
      const v = dressing.wardrobe();
      if (!v) return false;
      return command.before === dressing.fitKey(v);
    };
    if (!selected()) return;
    const next = dressing.fitting(command.after);
    if (!next) return;
    const {fit, shoes, jewels} = next;
    if (fit.top === "local" || fit.bottom === "local") {
      if (!await wearLocalOutfit(fit, selected)) return;
    } else if (!avatar().setOutfit(fit.outfit, fit)) return;
    window.JadePreferences.set("avatarShoes", shoes);
    window.JadePreferences.set("avatarJewelry", jewels);
    if (next.decoration) window.JadePreferences.set("avatarDecoration", next.decoration);
    dressing.sync();
    renderOutfitSelector();
    queueBodyReport(0);
  }
  function renderOutfitSelector() {
    if (!outfitChoice || !outfitSelector) return;
    const renderer = avatar();
    const options = renderer.outfits;
    outfitChoice.hidden = !options?.length;
    if (outfitChoice.hidden) return;
    if (outfitOptions !== options) {
      outfitOptions = options;
      outfitSelector.replaceChildren(...options.map(({id, label}) => {
        const option = document.createElement("option");
        option.value = id;
        option.textContent = label;
        return option;
      }));
    }
    const selected = localRequest ? "local" : window.JadeDressing?.selection?.() ?? renderer.outfit;
    const mixed = outfitSelector.querySelector?.('option[value=""]');
    if (!selected && !mixed) {
      const current = new Option("Tenue personnalisée", "");
      current.disabled = current.hidden = true;
      outfitSelector.prepend(current);
    } else if (selected) mixed?.remove();
    outfitSelector.value = selected;
    window.JadeDressing?.refresh();
  }
  document.addEventListener("jade-garments", () => {
    cancelLocalRequest();
    renderOutfitSelector();
  });
  outfitSelector?.addEventListener("change", event => {
    if (outfitSelector.value === "local") { void wearLocalOutfit(event.detail?.section); return; }
    cancelLocalRequest();
    avatar().setOutfit?.(outfitSelector.value);
    renderOutfitSelector();
  });
  const HAIRSTYLE_SYNC_MS = 1500;
  let hairstyleOptions = null, hairstyleTimer = null, hairstyleRequest = null, pendingHairstyle = null;

  function renderHairstyleSelector() {
    if (!hairstyleChoice || !hairstyleSelector) return;
    const renderer = avatar();
    const options = renderer.hairstyles;
    hairstyleChoice.hidden = !options?.length;
    if (hairstyleChoice.hidden) return;
    if (hairstyleOptions !== options) {
      hairstyleOptions = options;
      hairstyleSelector.replaceChildren(...options.map(({id, label}) => {
        const option = document.createElement("option");
        option.value = id;
        option.textContent = label;
        return option;
      }));
    }
    hairstyleSelector.value = renderer.hairstyle;
    window.JadeDressing?.refresh();
  }

  function playMotionTickets(tickets, session) {
    if (!Array.isArray(tickets) || !token || session !== thread) return;
    const credential = token;
    for (const ticket of tickets.slice(0, 3)) {
      if (!/^[0-9a-f]{32}$/.test(ticket?.id) ||
          !["gaze", "gesture", "posture"].includes(ticket?.command?.kind)) continue;
      let done = false;
      const report = async status => {
        if (done || credential !== token) return;
        done = true;
        const controller = new AbortController();
        const timer = setTimeout(() => controller.abort(), 3500);
        try {
          await fetch("/api/avatar/presentation", {method:"POST", cache:"no-store",
            mode:"same-origin", credentials:"omit", keepalive:true, signal:controller.signal,
            headers:{"Authorization":"Bearer " + credential, "Content-Type":"application/json",
              "X-Jade-Session":session, "X-Jade-Body":bodyInstance},
            body:JSON.stringify({motion:{id:ticket.id, status}})});
        } catch (_) { /* A missing acknowledgement cannot replay a gesture. */ }
        finally { clearTimeout(timer); }
      };
      try {
        const response = avatar().applyBodyCommand?.(ticket.command, {onComplete:report, focus:ticket.focus});
        if (response?.status !== "accepted") void report("unavailable");
      } catch (_) { void report("unknown"); }
    }
  }

  function canSyncHairstyle() {
    return token && !document.hidden && (canAskLocal() || avatar().bodyState?.visible || avatar().hairstyles?.length || window.JadeRooms?.ready() ||
      (phoneStatus && navigator.geolocation?.getCurrentPosition));
  }

  function resetHairstyleSync() {
    forgetLocalOutfit();
    pendingHairstyle = null;
    if (hairstyleTimer !== null) window.clearTimeout(hairstyleTimer);
    hairstyleTimer = null;
    hairstyleRequest?.abort();
  }

  function scheduleHairstyleSync(delay = 0) {
    if (hairstyleTimer !== null) window.clearTimeout(hairstyleTimer);
    hairstyleTimer = null;
    if (!canSyncHairstyle()) hairstyleRequest?.abort();
    else if (!hairstyleRequest) hairstyleTimer = window.setTimeout(syncHairstyle, delay);
  }

  async function syncHairstyle() {
    hairstyleTimer = null;
    if (!canSyncHairstyle()) return;
    const controller = new AbortController();
    hairstyleRequest = controller;
    const timeout = window.setTimeout(() => controller.abort(), 4000);
    const sent = pendingHairstyle, session = thread;
    const headers = {"Authorization":"Bearer " + token, "Content-Type":"application/json"};
    const current = () => !controller.signal.aborted && canSyncHairstyle();
    async function request(body, url = "/api/avatar/hairstyle") {
      if (url === "/api/avatar/presentation") {
        headers["X-Jade-Session"] = session;
        if (avatar().bodyState?.visible) headers["X-Jade-Body"] = bodyInstance;
      }
      const response = await fetch(url, {
        method:body ? "POST" : "GET", headers, body:body ? JSON.stringify(body) : undefined,
        mode:"same-origin", credentials:"omit", cache:"no-store", signal:controller.signal,
      });
      return response.ok ? response.json() : null;
    }
    try {
      let command;
      if (!sent && (canAskLocal() || avatar().bodyState?.visible || window.JadeRooms?.ready() || (phoneStatus && navigator.geolocation?.getCurrentPosition))) {
        const route = "/api/avatar/presentation";
        const started = Date.now(), epoch = localEpoch;
        const selection = await request(undefined, route);
        if (!current()) return;
        if (epoch === localEpoch) refreshLocalOutfit(selection?.localOutfit, started);
        if (selection) {
          command = selection.hairstyle;
          if (epoch === localEpoch) void acceptFitting(selection.fitting);
          if (Date.now() - lastLookAt > 45000 && avatar().bodyState?.visible &&
              window.JadeDressing?.wardrobe?.()) queueBodyReport();
          handlePhonePosition(selection.position, session);
          showDeviceOffer(selection.device, session);
          playMotionTickets(selection.motions, session);
          if (window.JadeRooms?.ready()) {
            await window.JadeRooms.sync(selection.room, body => request(body, route), current);
            if (current()) window.JadeRooms.showOccupation?.(
              busy || recording || liveState?.speech_active || classicReplyPlaying() ? null : selection.occupation);
          }
        } else if (avatar().hairstyles?.length) {
          command = await request(); // An older server may only know hairstyles.
        }
      } else if (avatar().hairstyles?.length) {
        command = await request(sent ? {style:sent} : undefined);
      }
      // Manual changes take effect immediately. A GET or POST already in
      // flight must never undo a more recent selection.
      if (!current() || pendingHairstyle !== sent || !command ||
          typeof command.revision !== "string" || !/^[a-f0-9]{32}$/.test(command.revision) ||
          !avatar().hairstyles?.some(({id}) => id === command.style) || (sent && command.style !== sent)) return;
      pendingHairstyle = null;
      // Keep local preference after reopening, including a manual selection
      // made while offline after this server revision was already handled.
      if (preferences?.get("avatarHairstyleRevision") === command.revision) return;
      if (avatar().setHairstyle(command.style)) {
        renderHairstyleSelector();
        const ack = await request({style:command.style, revision:command.revision});
        if (current() && ack?.status === "accepted")
          preferences?.set("avatarHairstyleRevision", command.revision);
      }
    } catch (_) {
      if (localOffer && hairstyleRequest === controller) forgetLocalOutfit();
      // Network failures in appearance sync cannot interrupt the conversation.
    } finally {
      window.clearTimeout(timeout);
      hairstyleRequest = null;
      scheduleHairstyleSync(pendingHairstyle && pendingHairstyle !== sent ? 0 : HAIRSTYLE_SYNC_MS);
    }
  }

  document.addEventListener?.("jade-rooms-ready", () => scheduleHairstyleSync());
  hairstyleSelector?.addEventListener("change", () => {
    const requested = hairstyleSelector.value;
    if (avatar().setHairstyle?.(requested)) {
      pendingHairstyle = requested;
      scheduleHairstyleSync();
    }
    renderHairstyleSelector();
  });

  // A single, low-frequency observational channel. No audio, transcript,
  // images, inference or commands. The existing presentation sync refreshes
  // a visible outfit before it expires, even when the camera is still.
  const bodyInstance = ("body_" + (window.crypto?.randomUUID?.() ||
    (Date.now().toString(36) + Math.random().toString(36).slice(2)))).replace(/[^A-Za-z0-9_-]/g, "");
  let bodySequence = 0, bodyTimer = null, bodySending = false, bodyDirty = false, lastLookAt = 0;
  function queueBodyReport(delay = 250) {
    bodyDirty = true;
    if (!token || bodyTimer !== null || bodySending) return;
    bodyTimer = setTimeout(async () => {
      bodyTimer = null;
      if (!token || !bodyDirty) return;
      const state = avatar().bodyState;
      if (!state) return;
      bodyDirty = false;
      bodySending = true;
      const credential = token;
      const controller = typeof AbortController === "function" ? new AbortController() : null;
      const timeout = controller ? setTimeout(() => controller.abort(), 4000) : null;
      try {
        const wardrobe = state.visible && state.model === "r21" ? window.JadeDressing?.wardrobe?.() : undefined;
        const response = await fetch("/api/body-state", {method:"POST", mode:"same-origin", credentials:"omit",
          signal:controller?.signal,
          cache:"no-store", headers:{"Authorization":"Bearer " + credential, "Content-Type":"application/json",
            "X-Jade-Session":thread},
          body:JSON.stringify({...state, wardrobe, canDress:wardrobe && window.JadeDressing?.fitting ? true : undefined,
            instance:bodyInstance, sequence:++bodySequence})});
        if (response.ok && wardrobe) lastLookAt = Date.now();
      } catch (_) { /* Observations cannot delay a conversation or force reauthentication. */ }
      finally {
        if (timeout !== null) clearTimeout(timeout);
        bodySending = false;
        if (bodyDirty && token) queueBodyReport();
      }
    }, delay);
  }
  document.addEventListener?.("jade-wardrobe", () => {
    lastLookAt = 0;
    queueBodyReport(60);
  });
  document.addEventListener?.("jade-body-state", () => { dispatchLiveCue(); queueBodyReport(); });

  document.addEventListener?.("jade-gesture-state", () => queueBodyReport(40));

  function settleLiveCue(shown, keepGesture = false) {
    if (!liveCue) return;
    const cue = liveCue;
    liveCue = null;
    window.clearTimeout(cue.timer);
    if (!shown && cue.renderer) cue.renderer.resetIntent({keepGesture});
    cue.resolve(shown);
  }

  function cancelLiveFace(turnId, keepGesture = false) {
    if (turnId === undefined || displayedLiveTurn === turnId || liveCue?.turnId === turnId) lastLiveVoiceAt = null;
    if (liveCue && (turnId === undefined || liveCue.turnId === turnId)) settleLiveCue(false, keepGesture);
    if (displayedLiveTurn !== null && (turnId === undefined || displayedLiveTurn === turnId)) {
      displayedLiveTurn = null;
      avatar().resetIntent({keepGesture});
    }
  }

  function prepareLiveCue(intent, {turnId = "", gesture} = {}) {
    settleLiveCue(false);
    displayedLiveTurn = null;
    return new Promise(resolve => {
      liveCue = {intent, turnId, gesture, resolve, sent:false, expires:performance.now() + LIVE_CUE_WAIT_MS,
        timer:window.setTimeout(() => settleLiveCue(false), LIVE_CUE_WAIT_MS)};
      dispatchLiveCue();
    });
  }

  function hasAnimatedBody(target) {
    return target?.bodyState?.model === "r21" || target?.bodyState?.model === "jade-3d";
  }

  function dispatchLiveCue() {
    const cue = liveCue;
    if (!cue || cue.sent) return;
    const target = window.JadeAvatar;
    const ar = window.JadeARLite?.active;
    if (performance.now() >= cue.expires || (!ar && target?.state?.status === "error")) return settleLiveCue(false);
    // Voice and the SDK load independently. Keep only the current turn
    // until the standing model can actually accept an intent.
    if (!target || (ar ? target.bodyState?.model !== "jade-3d" : ["loading","idle"].includes(target.state?.status))) {
      cue.waitingForR21 = true;
      return;
    }
    if (!ar && target.state?.modelId === "next" && target.bodyState?.model !== "r21") return;
    cue.sent = true; // accepted/started can synchronously publish a body-state event.
    if (!hasAnimatedBody(target) || !target.applyBodyCommand) {
      // The legacy model does not expose a frame receipt.
      if (!cue.waitingForR21) {
        applyAvatarIntent(cue.intent, false);
        if (!liveSpeaking) target.finishReply?.(false);
      }
      settleLiveCue(false);
      return;
    }
    if (ar && !window.JadeARLite.visible) {
      // Keep time with speech before placement or while the camera faces away.
      if (applyAvatarIntent(cue.intent, false)) displayedLiveTurn = cue.turnId;
      settleLiveCue(false);
      return;
    }
    cue.renderer = target;
    if (cue.gesture && !ar) target.performGesture?.(cue.gesture, {phrase:true});
    const prepared = applyAvatarIntent(cue.intent, false, () => {
      if (liveCue !== cue) return;
      displayedLiveTurn = cue.turnId;
      settleLiveCue(true);
    });
    if (!prepared) settleLiveCue(false);
  }

  function applyAvatarIntent(intent, deferMotion, onPrepared) {
    const target = avatar();
    const options = {deferMotion};
    if (onPrepared) options.onPrepared = onPrepared;
    // r21 owns motion arbitration, lip-sync and the existing animation path.
    // The archived renderer retains its old compatibility path, unmaintained.
    if (hasAnimatedBody(target) && typeof target.applyBodyCommand === "function")
      return target.applyBodyCommand({version:1, kind:"intent", value:intent || "neutral"}, options).status === "accepted";
    return target.setIntent(intent || "neutral", options);
  }

  // Independent of the dialogue. Never retry a turn or change the UI on a
  // missed receipt. A Web Audio end event cannot attest to human hearing.
  async function sendReceipt(reply, event) {
    if (!token || !reply.ref || reply.thread !== thread || !/^[a-f0-9]{24}$/.test(reply.ref)) return;
    try {
      await fetch("/api/chat/receipt", {method:"POST", mode:"same-origin", credentials:"omit",
        cache:"no-store", signal:window.AbortSignal?.timeout?.(5000),
        headers:{"Authorization":"Bearer " + token, "Content-Type":"application/json", "X-Jade-Session":reply.thread},
        body:JSON.stringify({ref:reply.ref, event})});
    } catch (_) { /* Network failure leaves the last known status in place. */ }
  }

  function setReplyIntent(intent, text, ref, gesture) {
    if (gesture) avatar().performGesture?.(gesture, {phrase:soundEnabled, ref});
    window.JadeCaptions?.begin(text);
    const prepared = applyAvatarIntent(intent, soundEnabled);
    replyPlayback = {
      faceReadyAt:prepared && soundEnabled ? performance.now() + REPLY_FACE_LEAD_MS : 0,
      started:false, sealed:false, completed:false, ref, thread,
    };
    void sendReceipt(replyPlayback, "text_received");
  }

  async function makeRequest(path, body, extraHeaders, signal) {
    const headers = Object.assign({"Authorization":"Bearer " + token}, extraHeaders);
    const response = await fetch(path, {
      method: body === undefined ? "GET" : "POST", mode: "same-origin", credentials: "omit",
      cache: "no-store", headers, body, signal
    });
    if (signal?.aborted) return null;
    if (response.status === 401) {
      authorizeAgain();
      throw new Error("Jeton mobile incorrect : ressaisis-le.");
    }
    if (response.status === 403) {
      throw new Error("Accès réservé au propriétaire Tailscale : vérifie ton VPN et ton identité.");
    }
    const result = await response.json().catch(() => ({}));
    if (signal?.aborted) return null;
    if (!response.ok) {
      const messages = {
        429: "Jade est occupée. Réessaie dans quelques instants.",
        504: "La réponse a pris trop de temps."
      };
      throw new Error(result.message || messages[response.status] || result.error || "Erreur de communication avec Jade.");
    }
    connection.textContent = "Connectée à Jade";
    connection.classList.add("online");
    return result;
  }

  function ensureAudioContext() {
    if (!audioContext) {
      const AudioConstructor = window.AudioContext || window.webkitAudioContext;
      if (!AudioConstructor) throw new Error("La lecture audio n'est pas prise en charge.");
      audioContext = new AudioConstructor();
    }
    return audioContext.resume().then(() => audioContext);
  }

  function primeVoicePlayback() {
    if (!soundEnabled) return;
    try { ensureAudioContext().catch(() => {}); }
    catch (_) { /* A failed output device must not block the user's message. */ }
  }

  function stopMouthPlayback() {
    window.JadeCaptions?.gap();
    if (playFrame) cancelAnimationFrame(playFrame);
    playFrame = null;
    stopPlaybackRouting?.(); stopPlaybackRouting = null;
    playbackAnalyser?.disconnect();
    playbackVoiceBoost?.disconnect();
    playbackAnalyser = playbackVoiceBoost = null;
    avatar().setMouth(0);
  }

  function stopPlayback() {
    window.JadeCaptions?.reset();
    playbackGeneration++;
    replyPlayback = null;
    for (const source of audioSources) {
      source.onended = null;
      try { source.stop(); } catch (_) {}
      source.disconnect();
    }
    audioSources.clear();
    nextAudioTime = 0;
    stopMouthPlayback();
    avatar().setSpeaking(false);
    avatar().resetIntent();
  }

  function finishDrainedReply() {
    if (!replyPlayback?.sealed || audioSources.size) return;
    window.JadeCaptions?.endClassic();
    const hadAudio = replyPlayback.started;
    if (hadAudio && replyPlayback.completed) void sendReceipt(replyPlayback, "audio_ended");
    replyPlayback = null;
    nextAudioTime = 0;
    if (hadAudio) avatar().setSpeaking(false);
    avatar().finishReply?.(hadAudio);
    if (!busy) setStatus(status.textContent);
  }

  function sealReplyAudio(completed = false) {
    if (!replyPlayback || replyPlayback.sealed) return;
    replyPlayback.completed = completed;
    replyPlayback.sealed = true;
    finishDrainedReply();
  }

  function cancelConversation(reason = "conversation_cancelled", {keepLive = false} = {}) {
    resetRecentChat();
    displayedLiveTurn = null;
    lastLiveVoiceAt = null;
    settleLiveCue(false);
    liveSpeaking = false;
    const liveStopped = keepLive ? null : liveClient?.stop(typeof reason === "string" ? reason : "pagehide");
    conversationGeneration++;
    clearVisionSelection();
    clearMicPress();
    cancelRecordingStart();
    cancelRecording();
    streamController?.abort();
    streamController = null;
    activeDuplex?.cancel();
    activeDuplex = null;
    busy = false;
    voicePending = false;
    resetMicButton();
    stopPlayback();
    setStatus(status.textContent);
    return liveStopped;
  }

  function stopForModelChange() {
    modelChanging = true;
    cancelConversation("model_change");
    setStatus("Chargement du modèle…");
    return () => {
      modelChanging = false;
      setStatus(token ? "Prête." : status.textContent);
    };
  }

  function createMobileAudioTiming(transport) {
    const startedAt = performance.now();
    let firstReceivedAt = null, firstScheduledAt = null;
    let gapCount = 0, gapMs = 0;
    return {
      received() {
        if (firstReceivedAt === null) firstReceivedAt = performance.now();
      },
      scheduled(result) {
        if (!result) return;
        if (firstScheduledAt === null) firstScheduledAt = result.scheduledAt;
        if (result.gapMs >= 1) {
          gapCount++;
          gapMs += result.gapMs;
        }
      },
      done() {
        const endedAt = performance.now();
        const ms = value => value === null ? null : Math.round(value - startedAt);
        console.info("jade.mobile.audio", JSON.stringify({
          event: "rec029_mobile_pcm_client", transport,
          first_pcm_received_ms: ms(firstReceivedAt),
          first_play_scheduled_ms: ms(firstScheduledAt),
          stream_finished_ms: ms(endedAt),
          playback_gaps: gapCount,
          playback_gap_ms: Math.round(gapMs),
          play_scheduled_before_stream_finished:
            firstScheduledAt === null ? null : firstScheduledAt < endedAt
        }));
      }
    };
  }

  async function playPcm(base64Audio, rate) {
    if (!soundEnabled || document.hidden) return null;
    if (rate !== 24000 || base64Audio.length > 12000) throw new Error("Fragment audio invalide.");
    const binary = atob(base64Audio);
    if (!binary.length || binary.length % 2) throw new Error("Fragment audio incomplet.");
    const generation = playbackGeneration;
    const context = await ensureAudioContext();
    if (generation !== playbackGeneration || !replyPlayback) return null;
    const buffer = context.createBuffer(1, binary.length / 2, rate);
    const samples = buffer.getChannelData(0);
    for (let i = 0; i < samples.length; i++) {
      let value = binary.charCodeAt(i * 2) | (binary.charCodeAt(i * 2 + 1) << 8);
      if (value >= 32768) value -= 65536;
      samples[i] = value / 32768;
    }
    return scheduleAudio(context, buffer);
  }

  function scheduleAudio(context, buffer) {
    const reply = replyPlayback;
    if (!reply || reply.sealed) return null;
    const now = performance.now(), audioNow = context.currentTime;
    const gapMs = reply.started ? Math.max(0, audioNow - nextAudioTime) * 1000 : 0;
    // Keep adjacent fragments contiguous. A depleted queue can resume
    // immediately if audio already ran, without adding another 50 ms gap.
    const start = reply.started ? Math.max(audioNow, nextAudioTime)
      : audioNow + Math.max(.05, (reply.faceReadyAt - now) / 1000);
    const newAnalyser = !playbackAnalyser;
    if (newAnalyser) {
      playbackAnalyser = context.createAnalyser();
      playbackAnalyser.fftSize = 1024;
      playbackVoiceBoost = window.JadeLive?.createVoiceBoost?.(context, playbackAnalyser, 2, voiceBoostLevel) || null;
      if (!playbackVoiceBoost) playbackAnalyser.connect(context.destination);
      const currentAnalyser = playbackAnalyser;
      stopPlaybackRouting = window.JadeLive?.watchAndroidSpeaker?.(context, navigator, () =>
        playbackAnalyser === currentAnalyser && soundEnabled && !document.hidden) || null;
    }
    const source = context.createBufferSource();
    source.buffer = buffer;
    source.connect(playbackAnalyser);
    source.onended = () => {
      if (!audioSources.delete(source)) return;
      source.disconnect();
      if (!audioSources.size) stopMouthPlayback();
      finishDrainedReply();
    };
    try {
      source.start(start);
    } catch (error) {
      source.disconnect();
      if (newAnalyser) stopMouthPlayback();
      throw error;
    }
    audioSources.add(source);
    window.JadeCaptions?.schedule(start, buffer.duration);
    nextAudioTime = start + buffer.duration;
    const delayMs = (start - audioNow) * 1000;
    if (!reply.started) {
      reply.started = true;
      avatar().setSpeaking(true);
      avatar().startReplyMotion?.(delayMs);
    }
    if (newAnalyser) {
      const analyser = playbackAnalyser, data = new Uint8Array(analyser.fftSize);
      const animate = () => {
        if (playbackAnalyser !== analyser) return;
        window.JadeCaptions?.tick(context.currentTime);
        analyser.getByteTimeDomainData(data);
        let sum = 0;
        for (const value of data) sum += ((value - 128) / 128) ** 2;
        avatar().setMouth(Math.min(1, Math.sqrt(sum / data.length) * 7));
        playFrame = requestAnimationFrame(animate);
      };
      animate();
    }
    return {scheduledAt:now + delayMs, gapMs};
  }

  async function makeStreamingRequest(path, body, extraHeaders) {
    const generation = conversationGeneration;
    const isCurrent = () => generation === conversationGeneration;
    const controller = typeof AbortController === "undefined" ? null : new AbortController();
    streamController = controller;
    // Choose the legacy format before sending anything: retrying afterward
    // could produce a second billable conversation and voice synthesis.
    try {
      if (!controller || typeof ReadableStream === "undefined" || typeof TextDecoder === "undefined") {
        const result = await makeRequest(path, body, extraHeaders, controller?.signal);
        if (isCurrent()) await present(result, generation);
        return;
      }
      const headers = Object.assign({"Authorization":"Bearer " + token, "X-Jade-Stream":"1"}, extraHeaders);
      const response = await fetch(path, {method:"POST", mode:"same-origin", credentials:"omit",
        cache:"no-store", headers, body, signal:controller.signal});
      if (!isCurrent()) return;
      if (response.status === 401) { authorizeAgain(); throw new Error("Jeton mobile incorrect : ressaisis-le."); }
      if (response.status === 403) throw new Error("Accès réservé au propriétaire Tailscale.");
      if (!response.ok) {
        const result = await response.json().catch(() => ({}));
        throw new Error(result.message || result.error || "Erreur de communication avec Jade.");
      }
      if (!response.body) throw new Error("La lecture progressive est indisponible sur ce navigateur.");
      connection.textContent = "Connectée à Jade";
      connection.classList.add("online");
      const reader = response.body.getReader(), decoder = new TextDecoder();
      let pending = "", receivedReply = false, done = false, audioFailed = false;
      let audioFailureReason = null;
      const audioTiming = createMobileAudioTiming("http_ndjson");
      async function consume(line) {
        if (done) throw new Error("Données reçues après la fin de réponse.");
        const event = JSON.parse(line);
        if (event.type === "reply") {
          if (receivedReply) throw new Error("Réponse multiple inattendue.");
          receivedReply = true;
          if (event.transcript) addBubble(event.transcript, "me");
          addJadeReply(String(event.reply || "…"), event.attachments, event.turn_ref);
          setReplyIntent(event.intent, event.reply, event.turn_ref, event.gesture);
        } else if (event.type === "pcm") {
          if (!receivedReply) throw new Error("Audio reçu avant la réponse.");
          audioTiming.received();
          try {
            const chunk = await playPcm(event.pcm_b64, event.sample_rate);
            if (chunk) audioTiming.scheduled(chunk);
            else audioFailed = true;
          } catch (_) { audioFailed = true; }
        } else if (event.type === "wav") {
          if (!receivedReply) throw new Error("Audio reçu avant la réponse.");
          if (!soundEnabled || document.hidden || !(await playWav(event.audio_wav_b64))) audioFailed = true;
        } else if (event.type === "audio_error") {
          audioFailed = true;
          audioFailureReason = event.incident_code || null;
        }
        else if (event.type === "done") {
          done = true;
          audioTiming.done();
          if (!audioFailed) window.JadeCaptions?.complete();
        }
        else throw new Error("Réponse audio inattendue.");
      }
      while (true) {
        const part = await reader.read();
        if (!isCurrent()) return;
        pending += decoder.decode(part.value || new Uint8Array(), {stream:!part.done});
        if (pending.length > 10_000_000) throw new Error("Réponse audio trop volumineuse.");
        let newline;
        while ((newline = pending.indexOf("\n")) !== -1) {
          const line = pending.slice(0, newline); pending = pending.slice(newline + 1);
          if (line) await consume(line);
          if (!isCurrent()) return;
        }
        if (part.done) break;
      }
      if (!isCurrent()) return;
      if (pending || !done || !receivedReply) throw new Error("Réponse audio interrompue.");
      sealReplyAudio(!audioFailed);
      setStatus(audioFailed && soundEnabled ? audioUnavailableStatus(audioFailureReason) : "Prête.");
    } finally {
      if (isCurrent()) {
        streamController = null;
        sealReplyAudio();
      }
    }
  }

  async function playWav(base64Audio) {
    if (!base64Audio || !soundEnabled || document.hidden) return true;
    const generation = playbackGeneration;
    try {
      const context = await ensureAudioContext();
      if (generation !== playbackGeneration || !replyPlayback) return true;
      // Limit the size of an untrusted API response.
      if (base64Audio.length > 10_000_000) throw new Error("audio too large");
      const binary = atob(base64Audio);
      const bytes = Uint8Array.from(binary, c => c.charCodeAt(0));
      const decoded = await context.decodeAudioData(bytes.buffer.slice(0));
      if (generation !== playbackGeneration) return true;
      scheduleAudio(context, decoded);
      window.JadeCaptions?.complete();
      return true;
    } catch (_) {
      if (generation !== playbackGeneration) return true;
      avatar().setMouth(0);
      return false;
    }
  }

  function audioUnavailableStatus(code) {
    if (code === "timeout") return "Réponse écrite reçue, mais la synthèse vocale a dépassé son délai.";
    if (code === "connection") return "Réponse écrite reçue, mais la connexion au service vocal a échoué.";
    if (code === "provider_limit") return "Réponse écrite reçue, mais le service vocal est temporairement limité.";
    if (code === "permission") return "Réponse écrite reçue, mais le service vocal n'est pas autorisé.";
    return "Réponse écrite reçue, mais la voix est indisponible.";
  }

  async function present(result, generation) {
    if (result.transcript) addBubble(result.transcript, "me");
    addJadeReply(String(result.reply || "…"), result.attachments, result.turn_ref);
    setReplyIntent(result.intent, result.reply, result.turn_ref, result.gesture);
    if (result.audio_wav_b64 && soundEnabled) {
      const played = await playWav(result.audio_wav_b64);
      if (generation !== conversationGeneration) return;
      sealReplyAudio(played);
      if (!played) {
        setStatus("Réponse écrite reçue, mais la lecture audio a échoué.");
        return;
      }
    } else if (result.audio_unavailable && soundEnabled) {
      setStatus(audioUnavailableStatus(result.audio_unavailable_reason?.incident_code));
      return;
    }
    setStatus("Prête.");
  }

  // One explicit, private PNG per question. No capture, filename, data URL,
  // persistent attachment or automatic fallback to a paid provider.
  const MAX_VISION_BYTES = 1000000;
  function clearVisionSelection() {
    selectedVision = null;
    if (visionFile) visionFile.value = "";
    if (visionPick) {
      visionPick.setAttribute("aria-label", "Lire une image sur le PC");
      visionPick.setAttribute("aria-pressed", "false");
    }
  }

  visionPick?.addEventListener("click", () => {
    if (busy || modelChanging || classicReplyPlaying() || recording || starting) return;
    if (!token) { authorizeAgain(); return; }
    if (selectedVision) {
      clearVisionSelection();
      setStatus("Image retirée.");
    } else {
      visionFile?.click();
    }
  });
  visionFile?.addEventListener("change", () => {
    const file = visionFile.files?.[0];
    clearVisionSelection();
    if (!file || !token || busy || modelChanging || classicReplyPlaying() || recording || starting) return;
    const decode = typeof createImageBitmap === "function";
    if (!Number.isSafeInteger(file.size) || file.size < 1 ||
        file.size > (decode ? 12000000 : MAX_VISION_BYTES) ||
        !(decode ? ["image/png", "image/jpeg", "image/webp"] : ["image/png"]).includes(file.type)) {
      setStatus(decode ? "Choisis une image PNG, JPEG ou WebP de 12 Mo maximum." : "Choisis un PNG de 1 Mo maximum.");
      return;
    }
    selectedVision = file;
    if (visionPick) {
      visionPick.setAttribute("aria-label", "Retirer l’image sélectionnée");
      visionPick.setAttribute("aria-pressed", "true");
    }
    setStatus("Envoie pour lire le texte et les couleurs sur le PC.");
  });

  // No image leaves this tab before a deliberate submit. Only the flattened
  // bitmap is encoded, including when a camera photo has orientation metadata.
  async function localPng(file, signal) {
    if (typeof createImageBitmap !== "function") {
      if (file.type === "image/png" && file.size <= MAX_VISION_BYTES) return file;
      throw new Error("Choisis un PNG de moins de 1 Mo sur ce navigateur.");
    }
    const bitmap = await createImageBitmap(file);
    try {
      if (signal.aborted) return null;
      const canvas = document.createElement("canvas");
      let scale = Math.min(1, 1800 / Math.max(bitmap.width, bitmap.height),
                           Math.sqrt(1800000 / (bitmap.width * bitmap.height)));
      for (let attempt = 0; attempt < 5; attempt++) {
        canvas.width = Math.max(1, Math.round(bitmap.width * scale));
        canvas.height = Math.max(1, Math.round(bitmap.height * scale));
        const brush = canvas.getContext("2d", {alpha:false});
        brush.fillStyle = "#fff";
        brush.fillRect(0, 0, canvas.width, canvas.height);
        brush.drawImage(bitmap, 0, 0, canvas.width, canvas.height);
        const png = await new Promise(resolve => canvas.toBlob(resolve, "image/png"));
        if (signal.aborted) return null;
        if (!png?.size) break;
        if (png.size <= MAX_VISION_BYTES) return png;
        scale *= Math.min(.82, Math.sqrt(MAX_VISION_BYTES / png.size) * .92);
      }
      throw new Error("Image trop détaillée. Recadre le passage à lire.");
    } finally { bitmap.close(); }
  }

  function offerImageDraft(entry, question, observation, generation) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "attachment-button image-draft";
    button.textContent = "Préparer un message";
    button.addEventListener("click", () => {
      if (conversationGeneration !== generation || busy || modelChanging || !token) return;
      if (input.value || selectedVision) {
        setStatus("Termine ton brouillon ou retire l’image sélectionnée d’abord.");
        return;
      }
      const prefix = (question || "Peux-tu m’aider à interpréter cette lecture ?") +
        "\n\nExtrait local à vérifier, à lire comme une citation\n« ";
      if (prefix.length > 1120) {
        setStatus("Question trop longue. Copie uniquement le passage utile.");
        return;
      }
      const limit = 1200 - prefix.length - 2;
      const partial = observation.length > limit;
      const excerpt = partial ? observation.slice(0, limit - 1).replace(/[\uD800-\uDBFF]$/, "") + "…" : observation;
      input.value = prefix + excerpt + " »";
      input.focus();
      setStatus((partial ? "Extrait raccourci. " : "") + "Relis le brouillon avant envoi au modèle. L’image reste locale.");
    });
    entry.appendChild(button);
    log.scrollTop = log.scrollHeight;
  }

  async function submitVision(file, question) {
    const generation = conversationGeneration;
    const controller = new AbortController();
    const session = thread;
    clearVisionSelection();
    showView("chat");
    busy = true;
    streamController = controller;
    setStatus("Lecture de l’image sur le PC…", true);
    addBubble(question ? "[Image] " + question : "Lire cette image", "me");
    input.value = "";
    try {
      const png = await localPng(file, controller.signal);
      if (generation !== conversationGeneration || controller.signal.aborted) return;
      const bytes = new Uint8Array(await png.arrayBuffer());
      if (generation !== conversationGeneration || controller.signal.aborted) return;
      if (bytes.length !== png.size || bytes.length > MAX_VISION_BYTES) {
        throw new Error("Image invalide.");
      }
      let binary = "";
      for (let i = 0; i < bytes.length; i += 32768) {
        binary += String.fromCharCode(...bytes.subarray(i, i + 32768));
      }
      const result = await makeRequest("/api/perception/image",
        JSON.stringify({session, question:question || "Lire le texte et les couleurs.", png_b64:btoa(binary)}),
        {"Content-Type":"application/json"}, controller.signal);
      if (generation !== conversationGeneration || controller.signal.aborted) return;
      if (result?.source !== "local_vision" || typeof result.observation !== "string" ||
          !result.observation.trim()) throw new Error("Réponse visuelle indisponible.");
      const entry = addBubble(result.observation, "jade");
      offerImageDraft(entry, question, result.observation, generation);
      setStatus("Lecture locale terminée. Aucun envoi au modèle.");
    } catch (error) {
      if (generation === conversationGeneration && !controller.signal.aborted) {
        if (!input.value) input.value = question;
        setStatus(error.name === "InvalidStateError" ? "Cette image est illisible." :
          error.message || "Analyse visuelle indisponible.");
      }
    } finally {
      if (generation === conversationGeneration) {
        streamController = null;
        busy = false;
        setStatus(status.textContent);
        input.focus();
      }
    }
  }

  async function submitText(event) {
    event.preventDefault();
    if (modelChanging || busy || classicReplyPlaying() || recording || starting) return;
    if (!token) { authorizeAgain(); return; }
    const text = input.value.trim();
    if (selectedVision) return submitVision(selectedVision, text);
    if (!text) return;
    const generation = conversationGeneration;
    const liveStopped = liveClient?.stop("text");
    showView("chat");
    busy = true;
    stopPlayback();
    setStatus("Jade réfléchit…", true);
    // Unlock audio during user gesture, before the asynchronous fetch.
    if (soundEnabled) ensureAudioContext().catch(() => {});
    addBubble(text, "me");
    input.value = "";
    try {
      await liveStopped;
      if (generation !== conversationGeneration) return;
      await makeStreamingRequest("/api/chat",
        JSON.stringify({text, session:thread, speak:soundEnabled}),
        {"Content-Type":"application/json"});
    } catch (error) {
      if (generation === conversationGeneration) setStatus(error.message || "Impossible de joindre Jade.");
    } finally {
      if (generation === conversationGeneration) {
        busy = false;
        setStatus(status.textContent);
        input.focus();
      }
    }
  }

  // Capture raw PCM with WebAudio, downsample to a short 16 kHz PCM16 WAV.
  // The frames stay in RAM and are discarded immediately after sending.
  function buildWav(chunks, sampleRate, totalFrames) {
    if (!totalFrames) throw new Error("Aucun son enregistré.");
    const pcm = new Float32Array(totalFrames);
    let offset = 0;
    for (const part of chunks) { pcm.set(part, offset); offset += part.length; }
    const ratio = sampleRate / 16000;
    const length = Math.min(320000, Math.floor(totalFrames / ratio));
    if (!length) throw new Error("Enregistrement trop court.");
    const out = new ArrayBuffer(44 + 2 * length);
    const view = new DataView(out);
    const label = (pos, text) => {
      for (let j = 0; j < text.length; j++) view.setUint8(pos + j, text.charCodeAt(j));
    };
    label(0, "RIFF"); view.setUint32(4, out.byteLength - 8, true);
    label(8, "WAVE"); label(12, "fmt ");
    view.setUint32(16, 16, true); view.setUint16(20, 1, true);
    view.setUint16(22, 1, true); view.setUint32(24, 16000, true);
    view.setUint32(28, 32000, true); view.setUint16(32, 2, true);
    view.setUint16(34, 16, true); label(36, "data");
    view.setUint32(40, length * 2, true);
    for (let i = 0; i < length; i++) {
      const start = Math.floor(i * ratio);
      const end = Math.min(totalFrames, Math.max(start + 1, Math.floor((i + 1) * ratio)));
      let average = 0;
      for (let j = start; j < end; j++) average += pcm[j];
      const sample = Math.max(-1, Math.min(1, average / (end - start)));
      view.setInt16(44 + 2 * i, sample < 0 ? sample * 32768 : sample * 32767, true);
    }
    return new Blob([out], {type:"audio/wav"});
  }

  function clearMicPress() {
    const pointerId = micPress?.pointerId;
    micPress = null;
    try {
      if (pointerId !== undefined && mic.hasPointerCapture?.(pointerId))
        mic.releasePointerCapture(pointerId);
    } catch (_) { /* The browser may already have dropped the pointer. */ }
  }

  function finishMicPress(sendUtterance) {
    const press = micPress;
    if (!press) return;
    clearMicPress();
    if (press.interrupt) {
      if (sendUtterance && voicePending) {
        cancelConversation();
        setStatus("Réponse vocale interrompue.");
      }
    } else if (starting) {
      cancelRecordingStart();
      resetMicButton();
      setStatus(sendUtterance ? "Micro relâché avant le début de la prise." : "Prise vocale annulée.");
    } else if (sendUtterance) {
      void stopRecording();
    } else {
      cancelRecording();
    }
  }

  async function startRecording(press) {
    if (modelChanging || document.hidden || micPress || recording || starting || ((busy || classicReplyPlaying()) && !voicePending)) return;
    if (!token) { authorizeAgain(); return; }
    const Ctx = window.AudioContext || window.webkitAudioContext;
    if (!voicePending && (!navigator.mediaDevices?.getUserMedia || !Ctx)) {
      setStatus("Microphone indisponible : ouvrir l'application en HTTPS via Tailscale.");
      return;
    }
    micPress = {...press, interrupt:voicePending};
    if (press.pointerId !== undefined) {
      try { mic.setPointerCapture?.(press.pointerId); }
      catch (_) { /* The window still observes release and cancellation. */ }
    }
    if (voicePending) return;
    stopPlayback();
    const attempt = {}, generation = conversationGeneration;
    starting = attempt;
    setStatus("Ouverture du micro… Garde ton appui.", true);
    let duplex = null;
    try {
      primeVoicePlayback();
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {echoCancellation:true, noiseSuppression:true, autoGainControl:true},
        video: false
      });
      if (starting !== attempt) {
        stream.getTracks().forEach(track => track.stop());
        return;
      }
      attempt.stream = stream;
      const context = attempt.context = new Ctx();
      await context.resume();
      if (starting !== attempt) return;
      if (document.hidden) throw new Error("la page est en arrière-plan");
      const source = context.createMediaStreamSource(stream);
      const processor = context.createScriptProcessor(4096, 1, 1);
      const silent = context.createGain();
      silent.gain.value = 0;
      const chunks = [];
      let frames = 0;
      const frameLimit = Math.floor(context.sampleRate * 20);
      const duplexTiming = createMobileAudioTiming("websocket");
      let audioIncomplete = false;
      function recordingInterrupted(error) {
        if (generation !== conversationGeneration || recording?.context !== context) return;
        finishMicPress(false);
        setStatus(error?.message || "Connexion vocale interrompue.");
      }
      if (window.JadeDuplex?.supported()) {
        const options = {
          token, session:thread, speak:soundEnabled,
          onDisconnect:recordingInterrupted,
          onEvent:async event => {
            if (generation !== conversationGeneration || activeDuplex !== duplex) return;
            if (event.type === "reply") {
              if (event.transcript) addBubble(event.transcript, "me");
              addJadeReply(String(event.reply || "…"), event.attachments, event.turn_ref);
              setReplyIntent(event.intent, event.reply, event.turn_ref, event.gesture);
            } else if (event.type === "pcm") {
              duplexTiming.received();
              const chunk = await playPcm(event.pcm_b64, event.sample_rate);
              if (chunk) duplexTiming.scheduled(chunk);
              else audioIncomplete = true;
            } else if (event.type === "wav") {
              if (!soundEnabled || document.hidden || !(await playWav(event.audio_wav_b64))) audioIncomplete = true;
            } else if (event.type === "audio_error") {
              audioIncomplete = true;
              setStatus("Réponse écrite reçue, mais la voix est indisponible.");
            } else if (event.type === "done") {
              duplexTiming.done();
              if (!audioIncomplete) window.JadeCaptions?.complete();
              sealReplyAudio(!audioIncomplete);
              setStatus(audioIncomplete && soundEnabled ? audioUnavailableStatus() : "Prête.");
            }
          }
        };
        try { duplex = window.JadeDuplex.create(options); }
        catch (_) { /* The constructor failed before sending. Keep the WAV fallback. */ }
        activeDuplex = duplex;
      }
      processor.onaudioprocess = event => {
        if (!recording || recording.context !== context) return;
        const sample = event.inputBuffer.getChannelData(0);
        const part = sample.slice(0, frameLimit - frames);
        // Only keep a WAV copy while retrying is safe. Once the socket is
        // ready, it owns this utterance and a second transport must not send it.
        if (duplex?.ready) chunks.length = 0;
        else chunks.push(part);
        frames += part.length;
        if (duplex) {
          try { duplex.push(part, context.sampleRate); }
          catch (error) {
            if (duplex.ready) return recordingInterrupted(error);
            duplex.cancel();
          }
        }
        if (frames >= frameLimit) limitRecording();
      };
      source.connect(processor);
      processor.connect(silent);
      silent.connect(context.destination);
      recording = {stream, context, source, processor, silent, chunks, duplex,
                   get frames() {return frames;}};
      starting = null;
      stream.getTracks().forEach(track => track.addEventListener?.("ended", () => {
        if (!recording?.captureClosed) recordingInterrupted(new Error("Le microphone s’est arrêté."));
      }, {once:true}));
      mic.classList.add("recording");
      mic.setAttribute("aria-pressed", "true");
      mic.setAttribute("aria-label", "Relâcher pour envoyer");
      setStatus("J’enregistre ta voix… Relâche pour envoyer.", true);
      // Avoid leaving the microphone open after 20 seconds.
      recording.timer = setTimeout(limitRecording, 20000);
    } catch (_) {
      if (starting === attempt) {
        duplex?.cancel();
        if (activeDuplex === duplex) activeDuplex = null;
        clearMicPress();
        cancelRecordingStart();
        resetMicButton();
        setStatus("Accès au micro refusé ou indisponible.");
      }
    }
  }

  function resetMicButton() {
    mic.classList.remove("recording");
    mic.setAttribute("aria-pressed", "false");
    mic.setAttribute("aria-label", "Maintenir pour parler");
    renderLiveMic();
  }

  function closeMicrophone({stream, context}) {
    stream?.getTracks().forEach(track => track.stop());
    return context?.close().catch(() => {});
  }

  function cancelRecordingStart() {
    const attempt = starting;
    starting = null;
    if (attempt) closeMicrophone(attempt);
  }

  function releaseRecording(current) {
    if (current.captureClosed) return;
    current.captureClosed = true;
    clearTimeout(current.timer);
    current.processor.onaudioprocess = null;
    for (const node of [current.source, current.processor, current.silent]) {
      try { node.disconnect(); } catch (_) {}
    }
    closeMicrophone(current);
  }

  function limitRecording() {
    if (!recording || recording.captureClosed) return;
    releaseRecording(recording);
    mic.classList.remove("recording");
    setStatus("Limite de 20 s atteinte. Relâche pour envoyer.", true);
  }

  function cancelRecording() {
    const current = recording;
    if (!current) return;
    recording = null;
    resetMicButton();
    // Backgrounding the app must discard, never send, microphone data.
    if (activeDuplex === current.duplex) activeDuplex = null;
    current.duplex?.cancel();
    releaseRecording(current);
    setStatus("Prise vocale annulée.");
  }

  async function stopRecording() {
    const current = recording;
    if (!current || busy) return;
    const generation = conversationGeneration;
    recording = null;
    busy = voicePending = true;
    // Unlock playback inside the release gesture, before network awaits.
    primeVoicePlayback();
    resetMicButton();
    mic.setAttribute("aria-label", "Interrompre la réponse vocale");
    setStatus("Je transmets ta voix à Jade…", true);
    const rate = current.context.sampleRate, frames = current.frames;
    try {
      releaseRecording(current);
      if (frames < rate / 4) {
        if (current.duplex) current.duplex.cancel();
        setStatus("Enregistrement trop court.");
        return;
      }
      if (current.duplex) {
        try {
          await current.duplex.finish();
          return;
        } catch (error) {
          if (generation !== conversationGeneration) return;
          // Before the authenticated WebSocket was ready, STT never started.
          // Once ready, NEVER retry: that could charge for a second response.
          if (current.duplex.ready) throw error;
        }
      }
      const wav = buildWav(current.chunks, rate, frames);
      await makeStreamingRequest("/api/voice", wav, {
        "Content-Type":"audio/wav",
        "X-Jade-Session":thread,
        "X-Jade-Speak":soundEnabled ? "1" : "0"
      });
    } catch (error) {
      if (generation === conversationGeneration) setStatus(error.message || "Message vocal non transmis.");
    } finally {
      if (generation === conversationGeneration) {
        if (activeDuplex === current.duplex) activeDuplex = null;
        sealReplyAudio();
        busy = voicePending = false;
        resetMicButton();
        setStatus(status.textContent);
      }
    }
  }

  linkForm.addEventListener("submit", async event => {
    event.preventDefault();
    if (linkPending) return;
    linkCommand = "";
    linkCopy.disabled = true;
    const platform = $("identity-platform").value;
    const accountId = $("identity-id").value.trim();
    if (!["discord", "twitch"].includes(platform) || !/^[1-9][0-9]{0,24}$/.test(accountId)) {
      linkResult.textContent = "Indique un identifiant numérique valide.";
      return;
    }
    if (!token) {
      authorizeAgain();
      return;
    }
    linkPending = true;
    const submit = linkForm.querySelector('button[type="submit"]');
    submit.disabled = true;
    linkResult.textContent = "Création du code de liaison…";
    try {
      const result = await makeRequest("/api/link",
        JSON.stringify({platform, account_id:accountId}),
        {"Content-Type":"application/json"});
      if (typeof result.code !== "string" || !result.code.startsWith("v1.")) {
        throw new Error("Réponse de liaison inattendue.");
      }
      linkCommand = "!jade-memoire confirmer " + result.code;
      linkResult.textContent = linkCommand;
      linkCopy.disabled = false;
    } catch (error) {
      linkResult.textContent = error.message || "Liaison indisponible.";
    } finally {
      linkPending = false;
      submit.disabled = false;
    }
  });
  linkCopy.addEventListener("click", async () => {
    if (!linkCommand) return;
    try {
      await navigator.clipboard.writeText(linkCommand);
      linkResult.textContent = linkCommand + "\nCommande copiée.";
    } catch (_) {
      linkResult.textContent = linkCommand + "\nCopie manuellement la commande.";
    }
  });

  const deploymentPanel = $("deployment-panel");
  const rollbackButton = $("deployment-rollback");
  const deploymentLoad = $("deployment-load"), deploymentRun = $("deployment-run");
  const deploymentRestart = $("deployment-restart"), deploymentState = $("deployment-state");
  const deploymentLogs = $("deployment-logs");
  const deploymentLevel = $("deployment-level"), deploymentBranch = $("deployment-branch");
  const deploymentBranchStatus = $("deployment-branch-status");
  deploymentLevel.value = preferences?.get("deploymentLevel", "all") ?? "all";
  let deploymentPending = false, deploymentPolling = null, deploymentRawLogs = "";
  let deploymentBranches = null, deploymentActiveBranch = "", deploymentAllowed = false;
  let deploymentCatalogLoading = false, deploymentBranchApi = 0;

  function branchCatalogMessage(message) {
    if (deploymentBranchStatus) deploymentBranchStatus.textContent = message;
  }

  function renderDeploymentBranches() {
    if (!deploymentBranch) return;
    const names = [...new Set([...(deploymentBranches || []), deploymentActiveBranch].filter(Boolean))].sort();
    const previous = deploymentBranch.value;
    deploymentBranch.replaceChildren();
    for (const name of names) {
      const option = document.createElement("option");
      option.value = name;
      option.textContent = name;
      deploymentBranch.appendChild(option);
    }
    deploymentBranch.value = names.includes(previous) ? previous : deploymentActiveBranch || names[0] || "";
    deploymentBranch.disabled = !deploymentAllowed || !names.length || deploymentPending ||
      deploymentCatalogLoading || deploymentBranches === null || !deploymentBranchApi;
  }

  function deploymentButtons() {
    const branch = deploymentBranch?.value || deploymentActiveBranch;
    deploymentRestart.disabled = !deploymentAllowed || deploymentPending;
    if (rollbackButton) rollbackButton.disabled = deploymentRestart.disabled || rollbackButton.hidden;
    deploymentRun.disabled = deploymentRestart.disabled || !branch || deploymentCatalogLoading ||
      (branch !== deploymentActiveBranch && (!deploymentBranchApi || !deploymentBranches?.includes(branch))) ||
      (deploymentBranches !== null && !deploymentBranches.includes(branch));
  }

  async function loadDeploymentBranches() {
    if (!deploymentBranch || !token || deploymentPending || deploymentCatalogLoading) return;
    deploymentCatalogLoading = true;
    branchCatalogMessage("Récupération des branches origin…");
    renderDeploymentBranches();
    deploymentButtons();
    try {
      const result = await controlRequest("branches");
      if (!Array.isArray(result.branches)) throw new Error("Liste de branches invalide.");
      deploymentBranches = result.branches.filter(name => typeof name === "string" && name);
      if (result.source === "tracking_refs") {
        branchCatalogMessage("Origin inaccessible (" + (result.error || "Git") +
          ") : " + deploymentBranches.length + " branche(s) du dernier fetch. Actualise pour vérifier.");
      } else if (result.source === "unavailable") {
        branchCatalogMessage("Liste indisponible (" + (result.error || "Git") + "). Vérifie Git sur le PC.");
      } else {
        branchCatalogMessage(deploymentBranches.length + " branche(s) sur origin.");
      }
    } catch (error) {
      deploymentBranches = null;
      branchCatalogMessage(error.status === 404
        ? "Contrôleur Windows obsolète : redémarre la tâche Jade Remote Control sur le PC."
        : "Liste des branches indisponible : " + error.message);
    } finally {
      deploymentCatalogLoading = false;
      renderDeploymentBranches();
      deploymentButtons();
    }
  }

  // Control runs outside Jade on Windows and stays online during a restart.
  // Tailscale Serve mounts /control to the private service on 127.0.0.1:8771.
  async function controlRequest(path, payload) {
    if (!token) throw new Error("Connecte-toi avant d’administrer Jade.");
    const response = await fetch("/control/api/" + path, {
      method:payload === undefined ? "GET" : "POST",
      cache:"no-store", credentials:"omit",
      headers:Object.assign({"Authorization":"Bearer " + token},
        payload === undefined ? {} : {"Content-Type":"application/json"}),
      ...(payload === undefined ? {} : {body:JSON.stringify(payload)})
    });
    if (response.status === 401) { authorizeAgain(); throw new Error("Jeton expiré."); }
    if (response.status === 403) throw new Error("Accès administrateur refusé par Tailscale.");
    let result;
    try { result = await response.json(); } catch (_) { throw new Error("Réponse de contrôle invalide."); }
    if (!response.ok) {
      const error = new Error(result.error || "Contrôleur Windows indisponible.");
      error.status = response.status;
      throw error;
    }
    return result;
  }

  function renderDeploymentLogs() {
    let lines = deploymentRawLogs.split("\n");
    if (deploymentLevel.value === "error")
      lines = lines.filter(line => /\b(ERROR|CRITICAL|Traceback|Exception)\b/i.test(line));
    else if (deploymentLevel.value === "warning")
      lines = lines.filter(line => /\b(WARNING|ERROR|CRITICAL|Traceback|Exception)\b/i.test(line));
    deploymentLogs.textContent = lines.join("\n") || "Aucune ligne correspondant au filtre.";
    deploymentLogs.scrollTop = deploymentLogs.scrollHeight;
  }

  async function refreshDeployment() {
    if (!token || !deploymentPanel.open || document.hidden || deploymentPending) return;
    try {
      const [state, result] = await Promise.all([
        controlRequest("status"), controlRequest("logs")
      ]);
      const phase = state.phase || "inconnu";
      const live = state.running ? "En cours" : "Arrêtée";
      const pycharm = state.pycharm_run ? "Run ouvert" : "PyCharm non connecté";
      deploymentState.textContent = "Jade : " + live + " · " + pycharm +
        " · " + (state.branch || "branche inconnue") + " " +
        (state.sha ? String(state.sha).slice(0, 8) : "(version inconnue)") +
        (state.fallback ? " · Secours actif · copie de travail " + state.checkout_sha.slice(0, 8) : "") +
        (state.ready && state.running ? " · Salon prêt" : "") + " · " + phase +
        (state.target_sha ? " · Distant (dernier fetch) : " + String(state.target_sha).slice(0, 8) : "") +
        ({recovered:" · Démarrage en échec, secours automatique", rolled_back:" · Version précédente relancée",
          updated:" · Mise à jour réussie", already_current:" · Déjà à jour",
          restarted:" · Redémarrage seul réussi", switched:" · Changement de branche réussi", failed:" · Opération échouée"}[state.result] || "") +
        (state.error ? " · Erreur : " + state.error : "");
      if (rollbackButton) {
        rollbackButton.hidden = !state.rollback_sha;
        rollbackButton.textContent = "Revenir à la version " + (state.rollback_sha || "").slice(0, 8);
      }
      const active = state.branch || "";
      const changed = active !== deploymentActiveBranch;
      // The branch list may arrive before the first status response.
      if (active && !deploymentActiveBranch && deploymentBranch) deploymentBranch.value = active;
      deploymentActiveBranch = active;
      deploymentAllowed = !!state.pycharm_run && phase === "idle";
      // Protocol 1 also supports branch updates. Older pre-multibranch parents do not.
      deploymentBranchApi = state.runner_branch_api || (state.controller_branch_api ? 0 : 1);
      if (state.controller_branch_api && state.pycharm_run && !state.runner_branch_api) {
        branchCatalogMessage("Session PyCharm ancienne : ferme puis relance le Run pour activer le choix de branche.");
      }
      if (changed || !deploymentBranch?.value) renderDeploymentBranches();
      if (deploymentBranch) deploymentBranch.disabled = !deploymentAllowed || !deploymentBranch.value ||
        deploymentCatalogLoading || deploymentBranches === null || !deploymentBranchApi;
      deploymentButtons();
      deploymentRawLogs = typeof result.text === "string" ? result.text : "";
      renderDeploymentLogs();
    } catch (error) {
      deploymentState.textContent = error.message || "Contrôleur indisponible.";
      deploymentAllowed = false;
      if (deploymentBranch) deploymentBranch.disabled = true;
      deploymentButtons();
      deploymentRun.disabled = deploymentRestart.disabled = true;
    }
  }

  async function submitDeployment(operation) {
    if (deploymentPending || !token || !deploymentAllowed) return;
    const branch = deploymentBranch?.value || deploymentActiveBranch;
    if (operation === "update" && (deploymentRun.disabled || !branch)) return;
    if (operation === "rollback" && (!rollbackButton || rollbackButton.hidden || rollbackButton.disabled)) return;
    if (!window.confirm(operation === "rollback"
      ? rollbackButton.textContent + " dans PyCharm ? La conversation sera interrompue. Git restera inchangé."
      : operation === "update"
      ? "Mettre à jour la branche " + branch + " et relancer Jade dans PyCharm ?"
      : "Redémarrer Jade sur " + deploymentActiveBranch + " sans mise à jour ?")) return;
    deploymentPending = true;
    if (deploymentBranch) deploymentBranch.disabled = true;
    deploymentRun.disabled = deploymentRestart.disabled = true;
    if (rollbackButton) rollbackButton.disabled = true;
    deploymentState.textContent = "Demande envoyée au contrôleur Windows…";
    try {
      await controlRequest(operation, operation === "update" && deploymentBranches !== null && deploymentBranchApi
        ? {confirm:true, branch} : {confirm:true});
      deploymentState.textContent = "Opération demandée. Suivi dans cette console jusqu’à la reprise.";
    } catch (error) {
      deploymentState.textContent = error.message || "Opération refusée.";
    } finally {
      deploymentPending = false;
      refreshDeployment();
    }
  }

  deploymentPanel.addEventListener("toggle", () => {
    if (deploymentPolling !== null) {
      window.clearInterval(deploymentPolling);
      deploymentPolling = null;
    }
    if (deploymentPanel.open) {
      refreshDeployment().then(loadDeploymentBranches);
      deploymentPolling = window.setInterval(refreshDeployment, 3000);
    }
  });
  deploymentLoad.addEventListener("click", async () => {
    await refreshDeployment();
    await loadDeploymentBranches();
  });
  deploymentBranch?.addEventListener("change", deploymentButtons);
  deploymentLevel.addEventListener("change", () => {
    preferences?.set("deploymentLevel", deploymentLevel.value);
    renderDeploymentLogs();
  });
  deploymentRun.addEventListener("click", () => submitDeployment("update"));
  deploymentRestart.addEventListener("click", () => submitDeployment("restart"));
  rollbackButton?.addEventListener("click", () => submitDeployment("rollback"));

  const streamModeToggle = $("stream-mode-enabled"), streamModeStatus = $("stream-mode-status");
  let streamModeRequest = null, streamModeEnabled = null, streamModeAvailable = false;
  function resetStreamMode() {
    streamModeRequest?.abort();
    streamModeRequest = streamModeEnabled = null;
    streamModeAvailable = false;
    if (!streamModeToggle) return;
    streamModeToggle.checked = false;
    streamModeToggle.disabled = true;
    streamModeStatus.textContent = "";
    streamModeStatus.hidden = true;
  }
  async function refreshStreamMode(enabled) {
    if (!token || !streamModeToggle || streamModeRequest) return;
    const controller = new AbortController();
    streamModeRequest = controller;
    streamModeToggle.disabled = true;
    try {
      const body = enabled === undefined ? undefined : JSON.stringify({enabled});
      const result = await makeRequest("/api/stream", body,
        body === undefined ? undefined : {"Content-Type":"application/json"}, controller.signal);
      if (controller.signal.aborted) return;
      if (typeof result?.enabled !== "boolean" || typeof result.available !== "boolean")
        throw new Error("État Stream indisponible.");
      streamModeEnabled = result.enabled;
      streamModeAvailable = result.available;
      const reasons = {
        twitch_unavailable:"Connecte le chat Twitch.",
        discord_unavailable:"Rejoins le vocal Discord de Jade.",
        owner_voice_required:"Le compte Discord lié doit être seul avec Jade dans le vocal.",
        voice_busy:"Jade est occupée. Réessaie après la réponse.",
        destination_lost:"Stream suspendu. Désactive puis réactive le mode."
      };
      streamModeStatus.textContent = result.reason === "unavailable" ? "" :
        (reasons[result.reason] ||
         (result.state === "active" ? "Stream actif : réponse vocale sur Discord." : "Stream désactivé."));
      streamModeStatus.hidden = !streamModeStatus.textContent;
    } catch (_) {
      if (controller.signal.aborted) return;
      streamModeStatus.textContent = "Impossible de confirmer l’état du Stream.";
      streamModeStatus.hidden = false;
    } finally {
      if (streamModeRequest === controller) {
        streamModeRequest = null;
        streamModeToggle.checked = streamModeEnabled ?? false;
        streamModeToggle.disabled = !streamModeAvailable;
      }
    }
  }
  streamModeToggle?.addEventListener("change", () => refreshStreamMode(streamModeToggle.checked));

  const discordLivePanel = $("discord-live-panel"), discordLiveToggle = $("discord-live-enabled");
  const discordLiveMinutes = $("discord-live-minutes"), discordLiveStatus = $("discord-live-status");
  const discordMinutesFormat = new Intl.NumberFormat("fr-FR", {maximumFractionDigits:2});
  let discordLiveEnabled = null, discordLiveRequest = null;
  function resetDiscordLivePanel() {
    discordLiveRequest?.abort();
    discordLiveRequest = discordLiveEnabled = null;
    if (!discordLiveToggle) return;
    discordLiveToggle.checked = true;
    discordLiveToggle.disabled = true;
    discordLiveMinutes.textContent = "—";
    discordLiveStatus.hidden = true;
  }
  function discordVoiceStatus({enabled, voice}) {
    if (!enabled) return "GPT-Live désactivé sur Discord.";
    if (!voice) return "";
    if (voice.state === "active") return "Session GPT-Live en cours.";
    if (voice.state === "ready") return "GPT-Live prêt pour le prochain échange.";
    if (voice.state === "offline") return "Vocal Discord déconnecté.";
    if (voice.state === "stream") return "GPT-Live en pause pendant le stream.";
    const reasons = {
      monthly_threshold_reached:"Seuil mensuel atteint.",
      live_reservation_insufficient:"Marge mensuelle insuffisante pour ouvrir une session.",
      live_start_rate_limit:"Ouvertures trop rapprochées.",
      spend_not_ready:"Vérification des dépenses en cours.",
      openai_rate_limited:"OpenAI limite temporairement la consultation des dépenses.",
      openai_access_denied:"Accès au relevé OpenAI refusé.",
      openai_admin_key_missing:"Accès au relevé OpenAI non configuré.",
      openai_invalid_report:"Relevé de dépenses OpenAI incomplet ou inattendu.",
      openai_service_error:"Service de relevé des dépenses OpenAI indisponible.",
      openai_network:"Impossible de joindre le relevé OpenAI.",
      previous_close_unconfirmed:"Fermeture de la session précédente à confirmer.",
    };
    const source = String(voice.reason || "").split("_")[0];
    const fallback = source === "openai" ? "Relevé OpenAI indisponible."
      : source === "fx" ? "Taux de change indisponible."
      : source === "tavily" ? "Dépenses de recherche indisponibles."
      : "GPT-Live temporairement indisponible.";
    const explanation = Object.hasOwn(reasons, voice.reason) ? reasons[voice.reason] : fallback;
    return "Voix classique. " + explanation;
  }
  async function refreshDiscordLive(enabled) {
    if (!token || discordLiveRequest || (enabled !== undefined && discordLiveEnabled === null)) return;
    const controller = new AbortController();
    discordLiveRequest = controller;
    discordLiveToggle.disabled = true;
    const body = enabled === undefined ? undefined : JSON.stringify({enabled});
    try {
      const result = await makeRequest("/api/discord/live", body,
        body === undefined ? undefined : {"Content-Type":"application/json"}, controller.signal);
      if (controller.signal.aborted) return;
      if (typeof result?.enabled !== "boolean") throw new Error("Suivi Discord indisponible.");
      discordLiveEnabled = result.enabled;
      const recorded = Number.isFinite(result.minutes) && result.minutes >= 0;
      discordLiveMinutes.textContent = recorded ? discordMinutesFormat.format(result.minutes) : "—";
      const usage = recorded ? (result.partial ? "Relevé partiel pour ce mois." : "") : "Relevé indisponible.";
      discordLiveStatus.textContent = [discordVoiceStatus(result), usage].filter(Boolean).join(" ");
    } catch (_) {
      if (controller.signal.aborted) return;
      discordLiveStatus.textContent = enabled === undefined
        ? "Impossible de charger le suivi Discord."
        : "Impossible de confirmer le changement. Réessaie.";
    } finally {
      if (discordLiveRequest === controller) {
        discordLiveRequest = null;
        discordLiveToggle.checked = discordLiveEnabled ?? true;
        discordLiveToggle.disabled = discordLiveEnabled === null;
        discordLiveStatus.hidden = !discordLiveStatus.textContent;
      }
    }
  }
  discordLivePanel?.addEventListener("toggle", () => {
    if (discordLivePanel.open) refreshDiscordLive();
  });
  discordLiveToggle?.addEventListener("change", () => refreshDiscordLive(discordLiveToggle.checked));

  const reportsPanel = $("reports-panel"), reportsView = $("reports-view"), reportsStatus = $("reports-status");
  let reportsRequest = null;
  function resetReports() {
    reportsRequest?.abort();
    reportsRequest = null;
    if (reportsView) reportsView.textContent = "";
    if (reportsStatus) reportsStatus.textContent = "";
  }
  async function loadReport(action="read", target="") {
    if (!token || !reportsPanel?.open || reportsRequest) return;
    const controller = new AbortController();
    reportsRequest = controller;
    const call = (action,target) => makeRequest("/api/reports", JSON.stringify({action,target,ref:newThread()}),
        {"Content-Type":"application/json"},controller.signal);
    reportsStatus.textContent = "Consultation en cours…";
    try {
      const {renderReport} = await import("/assets/report-panel.js");
      if (controller.signal.aborted) return;
      let result = await call(action,target);
      if (controller.signal.aborted) return;
      if (result?.id && !result.mission) result = await call("read", result.id);
      if (controller.signal.aborted) return;
      renderReport(result,reportsView,loadReport);
      reportsStatus.textContent = "";
    } catch (error) {
      if (!controller.signal.aborted) reportsStatus.textContent = error.message || "Bilan indisponible.";
    } finally {
      if (reportsRequest === controller) reportsRequest = null;
    }
  }
  if (reportsPanel?.dataset?.reports === "on") {
    reportsPanel.hidden = false;
    reportsPanel.addEventListener("toggle", () => reportsPanel.open ? loadReport() : resetReports());
    $("report-check").addEventListener("click", () => loadReport("launch","diagnostic"));
    $("report-inventory").addEventListener("click", () => loadReport("launch","bilan_local"));
  }

  const contextPanel = $("context-panel"), contextTurn = $("ctx-turn");
  const contextView = $("ctx-view"), contextStatus = $("ctx-status");
  let contextRequest = null;
  function resetContextPanel() {
    contextRequest?.abort();
    contextRequest = null;
    if (!contextPanel) return;
    contextView.textContent = "";
    contextTurn.textContent = "";
    contextTurn.disabled = true;
    contextStatus.textContent = "";
  }
  async function loadContext(request = {}) {
    if (!token || !contextPanel?.open) return;
    contextRequest?.abort();
    const controller = new AbortController();
    contextRequest = controller;
    contextStatus.textContent = "Chargement…";
    try {
      await import("/assets/context-panel.js");
      if (controller.signal.aborted) return;
      const data = await makeRequest("/api/context", JSON.stringify(request),
        {"Content-Type":"application/json"}, controller.signal);
      if (controller.signal.aborted) return;
      window.JadeContextPanel.render(data, contextView, contextTurn, loadContext);
      contextStatus.textContent = data.turn
        ? ("feedback" in request ? "Ton avis est enregistré." : "")
        : "Le premier échange apparaîtra ici après une discussion avec Jade.";
    } catch (_) {
      if (controller.signal.aborted) return;
      contextView.replaceChildren();
      contextStatus.textContent = "Ce suivi est indisponible. Actualise pour revoir les derniers échanges.";
    } finally {
      if (contextRequest === controller) contextRequest = null;
    }
  }
  contextPanel?.addEventListener("toggle", () => {
    if (contextPanel.open) loadContext();
    else resetContextPanel();
  });
  contextTurn?.addEventListener("change", () => loadContext({key:contextTurn.value}));
  $("ctx-refresh")?.addEventListener("click", () => loadContext());
  const billingPanel = $("billing-panel");
  const billingStatus = $("billing-status"), billingToday = $("billing-today"), billingMonth = $("billing-month");
  let billingPending = false;
  function formatCosts(costs) {
    if (costs === null || costs === undefined) return "—";
    const entries = Object.entries(costs || {});
    if (!entries.length) return "0 (aucune dépense déclarée)";
    return entries.map(([currency, value]) => `${value} ${currency.toUpperCase()}`).join(" · ");
  }
  async function loadBilling(refresh = false) {
    if (billingPending || !token) return;
    billingPending = true;
    try {
      const result = await makeRequest("/api/billing", JSON.stringify({refresh}), {"Content-Type":"application/json"});
      if (result.status === "ok" || result.status === "stale") {
        billingToday.textContent = formatCosts(result.today);
        billingMonth.textContent = formatCosts(result.month);
        const checkedAt = new Date(result.checked_at);
        const checked = result.checked_at && Number.isFinite(checkedAt.getTime())
          ? checkedAt.toLocaleString("fr-FR") : "—";
        billingStatus.textContent = `Dernière actualisation : ${checked}`;
      } else {
        billingToday.textContent = billingMonth.textContent = "—";
        billingStatus.textContent = "Dernière actualisation : —";
      }
    } catch (_) {
      // Keep the last dated snapshot when a refresh fails. No successful
      // update time is invented and unavailable amounts remain unspecified.
    } finally {
      billingPending = false;
    }
  }
  billingPanel.addEventListener("toggle", () => { if (billingPanel.open) loadBilling(); });
  setInterval(() => {
    if (billingPanel.open && !document.hidden && token) loadBilling();
  }, 300000);

  // DEV-036: reminders live on the PC. The phone never polls while closed.
  // Its service worker is only awakened by the operating system's Push API.
  const remindersList = $("reminders-list");
  const remindersStatus = $("reminder-status");
  const notificationStatus = $("notification-status");
  const reminderForm = $("reminder-form");
  const reminderTitle = $("reminder-title");
  const reminderDate = $("reminder-date");
  const reminderHeaders = {"Content-Type":"application/json"};
  const reminderRequest = (action, id = null, title = null, due_at = null) =>
    makeRequest("/api/reminders", JSON.stringify({action, id, title, due_at}), reminderHeaders);

  function formatReminderDate(seconds) {
    return new Date(Number(seconds) * 1000).toLocaleString("fr-FR", {
      dateStyle:"medium", timeStyle:"short"
    });
  }
  function renderReminders(items) {
    remindersList.replaceChildren();
    if (!items.length) {
      const empty = document.createElement("li");
      empty.textContent = "Aucun rappel enregistré.";
      remindersList.appendChild(empty);
      return;
    }
    for (const reminder of items) {
      const line = document.createElement("li");
      line.id = "reminder-item-" + reminder.id;
      line.tabIndex = -1;
      const info = document.createElement("span");
      const states = {pending:"programmé", retry:"en attente d'envoi",
        sending:"envoi en cours", sent:"envoyé (en attente de ton OK)"};
      info.textContent = reminder.title + " · " + formatReminderDate(reminder.due_at)
        + " · " + (states[reminder.state] || reminder.state)
        + " · " + (reminder.destination === "discord" ? "Discord" : "mobile");
      line.appendChild(info);
      if (reminder.state === "sent") {
        const acknowledge = document.createElement("button");
        acknowledge.type = "button";
        acknowledge.textContent = "OK";
        acknowledge.setAttribute("aria-label", "Confirmer le rappel " + reminder.title);
        acknowledge.addEventListener("click", async () => {
          acknowledge.disabled = true;
          try {
            await reminderRequest("ack", reminder.id);
            await loadReminders();
            remindersStatus.textContent = "Rappel confirmé.";
          } catch (error) {
            remindersStatus.textContent = error.message;
            acknowledge.disabled = false;
          }
        });
        line.appendChild(acknowledge);
      } else {
        const defer = document.createElement("button");
        defer.type = "button";
        defer.textContent = "Reporter 10 min";
        defer.addEventListener("click", async () => {
          try {
            const when = new Date(Date.now() + 10 * 60 * 1000).toISOString();
            await reminderRequest("update", reminder.id, null, when);
            remindersStatus.textContent = "Rappel reporté.";
            await loadReminders();
          } catch (error) { remindersStatus.textContent = error.message; }
        });
        line.appendChild(defer);
      }
      if (reminder.state !== "sent") {
        const cancel = document.createElement("button");
        cancel.type = "button";
        cancel.textContent = "Annuler";
        cancel.addEventListener("click", async () => {
          try {
            await reminderRequest("cancel", reminder.id);
            remindersStatus.textContent = "Rappel annulé.";
            await loadReminders();
          } catch (error) { remindersStatus.textContent = error.message; }
        });
        line.appendChild(cancel);
      }
      remindersList.appendChild(line);
    }
  }
  let remindersLoadVersion = 0;
  async function loadReminders() {
    if (!token) return;
    const version = ++remindersLoadVersion;
    try {
      const result = await reminderRequest("list");
      if (version !== remindersLoadVersion) return;
      renderReminders(result.items || []);
      remindersStatus.textContent = "";
    } catch (error) {
      if (version === remindersLoadVersion)
        remindersStatus.textContent = "Rappels indisponibles : " + error.message;
    }
  }
  // Refresh only while the reminders tab is actually open. No background PWA polling.
  setInterval(() => {
    if (token && !window.JadeAndroid && !document.hidden && shell.dataset.view === "reminders")
      loadReminders();
  }, 30000);
  reminderForm.addEventListener("submit", async event => {
    event.preventDefault();
    if (!token) { authorizeAgain(); return; }
    const title = reminderTitle.value.trim();
    const date = new Date(reminderDate.value);
    if (!title || Number.isNaN(date.getTime())) {
      remindersStatus.textContent = "Titre et date valides requis.";
      return;
    }
    try {
      await reminderRequest("create", null, title, date.toISOString());
      reminderForm.reset();
      $("reminder-create-panel").open = false;
      remindersStatus.textContent = "Rappel enregistré sur le PC.";
      await loadReminders();
    } catch (error) { remindersStatus.textContent = error.message; }
  });
  $("refresh-reminders").addEventListener("click", loadReminders);

  const decodeVapidKey = value => {
    const base64 = value.replace(/-/g, "+").replace(/_/g, "/");
    const binary = atob(base64.padEnd(Math.ceil(base64.length / 4) * 4, "="));
    return Uint8Array.from(binary, char => char.charCodeAt(0));
  };
  async function registrationForPush() {
    if (!window.isSecureContext || !("serviceWorker" in navigator) ||
        !("PushManager" in window) || !("Notification" in window)) {
      throw new Error("Ce navigateur ne prend pas en charge le push pour cette PWA.");
    }
    return navigator.serviceWorker.ready;
  }
  const notificationToggle = $("notifications-enabled");
  let confirmedNotificationChoice = preferences?.get("notificationsEnabled", false) ? "on" : "off";
  let notificationBusy = false;
  let notificationReadVersion = 0;
  function showNotificationChoice(value) {
    notificationToggle.checked = value === "on";
  }
  function lockNotificationChoice(value) {
    notificationToggle.disabled = value;
  }
  function showNotificationMessage(message = "") {
    notificationStatus.textContent = message;
    notificationStatus.hidden = !message;
  }
  showNotificationChoice(confirmedNotificationChoice);
  // Refresh from browser state. Never prompt for permission while rendering the page.
  async function refreshNotificationChoice() {
    if (!token || notificationBusy || window.JadeAndroid) return;
    const version = ++notificationReadVersion;
    try {
      const registration = await registrationForPush();
      const subscription = await registration.pushManager.getSubscription();
      if (version !== notificationReadVersion || notificationBusy) return;
      confirmedNotificationChoice = subscription && Notification.permission === "granted" ? "on" : "off";
      preferences?.set("notificationsEnabled", confirmedNotificationChoice === "on");
      showNotificationChoice(confirmedNotificationChoice);
      lockNotificationChoice(false);
      showNotificationMessage();
    } catch (error) {
      if (version !== notificationReadVersion || notificationBusy) return;
      showNotificationChoice(confirmedNotificationChoice);
      lockNotificationChoice(true);
      showNotificationMessage("Notifications indisponibles : " + error.message);
    }
  }
  async function changeNotificationChoice(enable) {
    if (notificationBusy) return;
    if (!token) { showNotificationChoice(confirmedNotificationChoice); authorizeAgain(); return; }
    notificationBusy = true;
    notificationReadVersion++;
    lockNotificationChoice(true);
    showNotificationMessage();
    let createdSubscription = null;
    try {
      const registration = await registrationForPush();
      if (enable) {
        const config = await makeRequest("/api/push", JSON.stringify({action:"config"}), reminderHeaders);
        if (!config.enabled) throw new Error("Push non configuré sur le PC Jade.");
        if (await Notification.requestPermission() !== "granted")
          throw new Error("Permission de notifications refusée.");
        let subscription = await registration.pushManager.getSubscription();
        if (!subscription) {
          subscription = await registration.pushManager.subscribe({
            userVisibleOnly:true, applicationServerKey:decodeVapidKey(config.vapid_public_key)
          });
          createdSubscription = subscription;
        }
        await makeRequest("/api/push", JSON.stringify({
          action:"subscribe", subscription:subscription.toJSON()
        }), reminderHeaders);
      } else {
        const subscription = await registration.pushManager.getSubscription();
        if (subscription) {
          await makeRequest("/api/push", JSON.stringify({
            action:"unsubscribe", endpoint:subscription.endpoint
          }), reminderHeaders);
          if (!await subscription.unsubscribe())
            throw new Error("Le navigateur n'a pas confirmé la désinscription.");
        }
      }
      confirmedNotificationChoice = enable ? "on" : "off";
      preferences?.set("notificationsEnabled", enable);
      showNotificationChoice(confirmedNotificationChoice);
      showNotificationMessage();
    } catch (error) {
      // A browser subscription without the matching server registration is
      // not an enabled setting. Remove only a subscription created by this try.
      if (createdSubscription) {
        try { await createdSubscription.unsubscribe(); } catch (_) {}
      }
      showNotificationChoice(confirmedNotificationChoice);
      showNotificationMessage((enable ? "Activation impossible : " : "Désactivation incomplète : ") + error.message);
    } finally {
      notificationBusy = false;
      lockNotificationChoice(false);
    }
  }
  notificationToggle.addEventListener("change", () => changeNotificationChoice(notificationToggle.checked));

  async function showReminder(reminderId) {
    if (!/^[0-9a-f]{24}$/.test(reminderId)) return;
    showView("reminders");
    if (!token) return;
    try {
      const result = await makeRequest("/api/reminders", JSON.stringify({
        action:"get", id:reminderId
      }), reminderHeaders);
      const reminder = result.reminder;
      remindersStatus.textContent = "Rappel Jade : " + reminder.title + " · "
        + formatReminderDate(reminder.due_at) + ".";
      await loadReminders();
      const row = $("reminder-item-" + reminderId);
      if (row) {
        row.classList.add("reminder-highlight");
        row.scrollIntoView?.({block:"nearest"});
      }
      remindersStatus.textContent = "Rappel Jade : " + reminder.title + " · "
        + formatReminderDate(reminder.due_at) + ".";
    } catch (error) {
      remindersStatus.textContent = "Rappel inaccessible : " + error.message;
    }
  }
  // Android only hands us a screen name. Read the clipboard on an explicit
  // second tap and never send a draft or replace an existing message.
  function offerSharedDraft() {
    if ($("android-paste")) return;
    const card = document.createElement("article");
    card.className = "chat-recovered";
    const note = document.createElement("p"), paste = document.createElement("button");
    note.textContent = "Le texte partagé est dans le presse-papiers du téléphone.";
    paste.type = "button";
    paste.className = "text-button";
    paste.id = "android-paste";
    paste.textContent = "Coller dans le brouillon";
    paste.addEventListener("click", async () => {
      const current = token;
      if (!current) return;
      paste.disabled = true;
      try {
        const text = (await navigator.clipboard.readText()).trim();
        if (token !== current || !card.isConnected) return;
        if (!text || text.length > 1200) {
          note.textContent = "Choisis un texte de 1 à 1 200 caractères.";
          return;
        }
        try { resumeDraft({text}); card.remove(); }
        catch (error) { note.textContent = error.message; }
      } catch (_) {
        note.textContent = "Fais un appui long dans le champ du message, puis touche Coller.";
      } finally { paste.disabled = false; }
    });
    card.append(note, paste);
    log.append(card);
    log.scrollTop = log.scrollHeight;
  }

  function openCompanionScreen() {
    if (token && window.location.hash === "#jade-install") {
      showView("profile");
      const panel = $("android-package");
      if (panel && !panel.hidden) {
        panel.open = true;
        requestAnimationFrame(() => panel.scrollIntoView({block:"center"}));
      } else setStatus("Aucune version Android n’est disponible sur ce PC.");
      window.history?.replaceState(null, "", window.location.pathname);
      return true;
    }
    const target = /^#jade-(chat|reminders|profile|paste)$/.exec(window.location.hash);
    if (!token || !target) return false;
    const paste = target[1] === "paste";
    showView(paste ? "chat" : target[1]);
    if (paste) offerSharedDraft();
    window.history?.replaceState(null, "", window.location.pathname);
    return true;
  }

  function mobilePackage() {
    const panel = $("android-package");
    if (!panel?.dataset?.companion) return;
    const {companion, version} = panel.dataset;
    const output = $("android-status");
    const download = $("android-get");
    download.textContent = "Télécharger Jade " + version + " pour Android";
    $("android-copy").addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(window.location.origin);
        output.textContent = "Adresse copiée. Colle-la dans Jade à la première ouverture.";
      } catch (_) {
        output.textContent = "Adresse à copier dans Jade sur Android " + window.location.origin;
      }
    });
    download.addEventListener("click", async () => {
      const current = token;
      if (!current || download.disabled) return;
      download.disabled = true;
      output.textContent = "Vérification du fichier…";
      try {
        const response = await fetch("/api/android/" + companion + ".apk", {
          method:"GET", mode:"same-origin", credentials:"omit", cache:"no-store",
          headers:{"Authorization":"Bearer " + current}
        });
        if (current !== token) return;
        if (response.status === 401) { authorizeAgain(); return; }
        if (!response.ok) throw new Error();
        const bytes = await response.arrayBuffer();
        const hash = new Uint8Array(await crypto.subtle.digest("SHA-256", bytes));
        const digest = Array.from(hash, n => n.toString(16).padStart(2,"0")).join("");
        if (digest !== companion) throw new Error();
        if (current !== token) return;
        const file = new Blob([bytes], {type:"application/vnd.android.package-archive"});
        if (window.JadeAndroid?.save) {
          await window.JadeAndroid.save(file, "Jade-" + version + ".apk");
          output.textContent = "Enregistre le fichier, puis ouvre-le dans les téléchargements.";
          return;
        }
        const url = URL.createObjectURL(file);
        const link = document.createElement("a");
        link.href = url;
        link.download = "Jade-" + version + ".apk";
        document.body.appendChild(link);
        link.click();
        link.remove();
        setTimeout(() => URL.revokeObjectURL(url), 30000);
        output.textContent = "Fichier vérifié. Ouvre-le dans les téléchargements d’Android.";
      } catch (_) {
        output.textContent = "Fichier indisponible ou version remplacée. Rouvre Jade et réessaie.";
      } finally { download.disabled = false; }
    });
  }
  mobilePackage();
  window.addEventListener("hashchange", openCompanionScreen);

  function openReminderFromHash() {
    const match = /^#reminder-([0-9a-f]{24})$/.exec(window.location.hash);
    if (match) showReminder(match[1]);
  }
  window.addEventListener("hashchange", openReminderFromHash);
  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.addEventListener("message", event => {
      if (event.data && event.data.type === "jade-open-reminder" &&
          typeof event.data.id === "string" && /^[0-9a-f]{24}$/.test(event.data.id)) {
        const target = "#reminder-" + event.data.id;
        if (window.location.hash === target) showReminder(event.data.id);
        else window.location.hash = target;
      }
    });
  }
  openReminderFromHash();

  form.addEventListener("submit", submitText);
  input.addEventListener("keydown", event => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      form.requestSubmit();
    }
  });
  mic.addEventListener("pointerdown", event => {
    if (mic.disabled || liveClient?.mode === "live" || event.button !== 0 || event.isPrimary === false) return;
    event.preventDefault();
    return startRecording({pointerId:event.pointerId});
  });
  mic.addEventListener("click", () => {
    if (mic.disabled || liveClient?.mode !== "live") return;
    if (shell.dataset.view === "home" || shell.classList.contains("is-room-only")) {
      if (liveState?.waiting_for_close && !liveState.active) return retryLiveAvailability();
      return liveClient.toggleMicrophone();
    }
  });
  window.addEventListener("pointerup", event => {
    if (micPress?.pointerId === event.pointerId) finishMicPress(true);
  }, true);
  window.addEventListener("pointercancel", event => {
    if (micPress?.pointerId === event.pointerId) finishMicPress(false);
  }, true);
  mic.addEventListener("lostpointercapture", event => {
    if (micPress?.pointerId === event.pointerId) finishMicPress(false);
  });
  mic.addEventListener("keydown", event => {
    if (event.key === "Escape") {
      if (voicePending) {
        cancelConversation();
        setStatus("Réponse vocale interrompue.");
      } else finishMicPress(false);
      return;
    }
    if (liveClient?.mode === "live" || (event.key !== " " && event.key !== "Enter")) return;
    event.preventDefault();
    if (mic.disabled) return;
    if (!event.repeat) return startRecording({key:event.key});
  });
  mic.addEventListener("keyup", event => {
    if (micPress?.key !== event.key) return;
    event.preventDefault();
    finishMicPress(true);
  });
  mic.addEventListener("blur", () => {
    if (micPress?.key !== undefined) finishMicPress(false);
  });
  mic.addEventListener("contextmenu", event => {
    if (micPress || liveClient?.mode === "live") event.preventDefault();
  });
  window.addEventListener("blur", () => finishMicPress(false));
  window.addEventListener("offline", () => {
    forgetLocalOutfit();
    if (!micPress && !voicePending && !liveClient?.active) return;
    cancelConversation("offline");
    setStatus("Connexion interrompue pendant le tour vocal.");
  });
  document.addEventListener("visibilitychange", () => {
    scheduleHairstyleSync();
    if (document.hidden) {
      forgetLocalOutfit();
      clearPhonePosition();
      const interrupted = Boolean(starting || busy || recording || liveClient?.active);
      cancelConversation("background");
      if (interrupted && !modelChanging) setStatus("Conversation interrompue.");
    } else {
      scheduleLiveCloseCheck();
      if (token && !window.JadeAndroid && shell.dataset.view === "reminders") loadReminders();
      if (token && shell.dataset.view === "profile") refreshStreamMode();
    }
  });
  window.addEventListener("pagehide", forgetLocalOutfit);
  window.addEventListener("pagehide", cancelConversation);
  voiceBoostSlider?.addEventListener("input", () => {
    const next = Number(voiceBoostSlider.value);
    if (!Number.isInteger(next) || next < 0 || next > 100) { renderVoiceBoost(); return; }
    voiceBoostLevel = next;
    renderVoiceBoost();
    preferences?.set("voiceBoostLevel", voiceBoostLevel);
    liveClient?.setVoiceBoostLevel?.(voiceBoostLevel);
    window.JadeLive?.updateVoiceBoost?.(playbackVoiceBoost, 2, voiceBoostLevel);
  });
  soundToggle.addEventListener("change", () => {
    soundEnabled = soundToggle.checked;
    preferences?.set("soundEnabled", soundEnabled);
    if (!soundEnabled) {
      liveClient?.stop("sound_off");
      stopPlayback();
    }
    if (liveState) renderLiveState(liveState);
  });
  function resetRecentChat() {
    recentRead?.abort();
    recentRead = null;
    recentCard?.remove();
    recentCard = null;
    if (recentChat) {
      recentChat.textContent = "Dernier échange";
      recentChat.setAttribute("aria-expanded", "false");
    }
  }

  function showRecentChat(data) {
    const turn = data.turn, card = document.createElement("article");
    card.className = "chat-recovered";
    const line = (tag, text) => {
      const row = document.createElement(tag);
      row.textContent = text;
      card.append(row);
    };
    if (!turn) {
      line("p", data.status === "disabled" ? "L’historique mobile est désactivé." :
        data.status === "failed" ? "Impossible de récupérer l’échange. Vérifie la connexion puis réessaie." :
        "Aucun échange mobile enregistré depuis 24 h.");
    } else {
      const when = new Date(turn.at).toLocaleString("fr-FR", {day:"numeric", month:"short", hour:"2-digit", minute:"2-digit"});
      const evidence = {
        saved:"Texte enregistré. Réception initiale inconnue.",
        sent:"Texte envoyé par Jade. Réception initiale inconnue.",
        received:"Texte reçu par l’application.",
        played:"Fin de lecture audio signalée par l’application.",
        live_drained:"Live · Fin de lecture signalée par le téléphone.",
        live_interrupted:"Live · Lecture interrompue. Le texte peut aller plus loin que l’audio.",
        live_unknown:"Live · Lecture non confirmée.",
        live_pending:"Live · Aucune réponse vocale confirmée."
      };
      line("strong", "Dernier échange · " + when);
      const shown = turn.ref && [...log.children].find(entry => entry.dataset.turnRef === turn.ref);
      if (!shown) {
        line("p", "Toi · " + turn.question);
        if (turn.reply) line("p", "Jade · " + turn.reply);
      }
      const status = evidence[turn.delivery] || evidence.saved;
      line("small", shown ? "Réponse déjà affichée dans ce fil. " + status : status);
      if (shown) shown.before(card);
    }
    if (!card.isConnected) log.appendChild(card);
    recentCard = card;
    recentChat.textContent = "Masquer";
    recentChat.setAttribute("aria-expanded", "true");
    card.scrollIntoView({block:"start"});
  }

  recentChat?.addEventListener("click", async () => {
    if (recentCard || recentRead) { resetRecentChat(); return; }
    if (!token || document.hidden) return;
    const controller = new AbortController();
    recentRead = controller;
    recentChat.textContent = "Annuler la lecture";
    const timeout = setTimeout(() => controller.abort(), 8000);
    try {
      const data = await makeRequest("/api/chat/recent", "{}", {"Content-Type":"application/json"}, controller.signal);
      if (recentRead === controller) showRecentChat(data || {status:"failed"});
    } catch (_) {
      if (recentRead === controller) showRecentChat({status:"failed"});
    } finally {
      clearTimeout(timeout);
      if (recentRead === controller) recentRead = null;
    }
  });

  newChat.addEventListener("click", () => {
    if (modelChanging || busy || classicReplyPlaying() || recording || starting) return;
    cancelConversation("new_thread");
    clearPhonePosition();
    thread = newThread();
    stopPlayback();
    log.replaceChildren();
    liveTranscripts.clear();
    setStatus("Nouveau fil.");
  });
  const fullscreenButton = $("fullscreen");
  const scene = document.querySelector(".room");
  scene?.addEventListener("jade-avatar-state", () => {
    if (!avatar().outfits?.length) forgetLocalOutfit();
    dispatchLiveCue();
    renderOutfitSelector();
    renderHairstyleSelector();
    scheduleHairstyleSync();
  });
  scene?.addEventListener("jade-ar-changed", () => {
    if (window.JadeARLite?.active) forgetLocalOutfit();
    renderOutfitSelector();
    renderHairstyleSelector();
    scheduleHairstyleSync();
    queueBodyReport();
  });
  let nativeRoomFullscreen = false;
  let fullscreenPending = false;
  let scenePointer = null, previousSceneTap = null;
  let lastTouchTime = -Infinity;
  const sceneControls = "#dressing-controls,button,a,input,select,textarea,label,summary,[role='button'],[contenteditable],.room-picker,#ar-lite-stage";
  const isSceneControl = target => Boolean(target?.closest?.(sceneControls));
  function resetSceneGesture() {
    scenePointer = null;
    previousSceneTap = null;
  }
  function setRoomFullscreen(active) {
    resetSceneGesture();
    shell.classList.toggle("is-room-only", active);
    syncMicPlacement();
    window.JadeDressing?.refresh();
    if (!active && shell.dataset.view !== "home") window.JadeARLite?.stop?.();
    const description = active ? "Quitter le plein écran" : "Afficher uniquement Jade en plein écran";
    fullscreenButton.setAttribute("aria-label", description);
    fullscreenButton.setAttribute("title", description);
    fullscreenButton.setAttribute("aria-pressed", String(active));
    window.JadeAvatar?.resize?.();
  }
  async function toggleRoomFullscreen() {
    // A native fullscreen transition may outlive a click. Keep repeated input
    // from starting a competing request/exit while the browser is settling.
    if (fullscreenPending) {
      resetSceneGesture();
      return;
    }
    fullscreenPending = true;
    try {
      if (shell.classList.contains("is-room-only")) {
        setRoomFullscreen(false);
        if (document.fullscreenElement === shell) {
          try { await document.exitFullscreen?.(); } catch (_) { /* CSS view already closed */ }
        }
        return;
      }
      setRoomFullscreen(true);
      if (shell.requestFullscreen) {
        try { await shell.requestFullscreen(); } catch (_) { /* CSS fullscreen stays available */ }
      }
    } finally {
      fullscreenPending = false;
    }
  }
  fullscreenButton.addEventListener("click", toggleRoomFullscreen);
  scene?.addEventListener("dblclick", event => {
    // Touch browsers can also emit a compatibility dblclick after pointerup.
    if (window.JadeAvatarGestures?.shouldIgnoreFullscreenTap?.(event) ||
        event.defaultPrevented || event.button !== 0 || isSceneControl(event.target) ||
        event.sourceCapabilities?.firesTouchEvents || event.timeStamp - lastTouchTime < 800) return;
    event.preventDefault();
    void toggleRoomFullscreen();
  });
  scene?.addEventListener("pointerdown", event => {
    if (event.pointerType !== "touch" && event.pointerType !== "pen") return;
    lastTouchTime = event.timeStamp;
    if (event.defaultPrevented || event.isPrimary === false || scenePointer || isSceneControl(event.target)) {
      resetSceneGesture();
      return;
    }
    scenePointer = {id:event.pointerId, x:event.clientX, y:event.clientY, time:event.timeStamp,
      view:shell.dataset.view, immersive:shell.classList.contains("is-room-only")};
  });
  scene?.addEventListener("pointermove", event => {
    if (scenePointer?.id === event.pointerId &&
        Math.hypot(event.clientX - scenePointer.x, event.clientY - scenePointer.y) > 12)
      resetSceneGesture();
  });
  scene?.addEventListener("pointerup", event => {
    if (event.pointerType !== "touch" && event.pointerType !== "pen") return;
    lastTouchTime = event.timeStamp;
    if (window.JadeAvatarGestures?.shouldIgnoreFullscreenTap?.(event)) {
      resetSceneGesture();
      return;
    }
    const pointer = scenePointer;
    scenePointer = null;
    if (!pointer || pointer.id !== event.pointerId || event.defaultPrevented ||
        isSceneControl(event.target) || event.timeStamp - pointer.time > 300 ||
        Math.hypot(event.clientX - pointer.x, event.clientY - pointer.y) > 12 ||
        pointer.view !== shell.dataset.view || pointer.immersive !== shell.classList.contains("is-room-only")) {
      previousSceneTap = null;
      return;
    }
    const previous = previousSceneTap;
    previousSceneTap = {x:event.clientX, y:event.clientY, time:event.timeStamp,
      view:pointer.view, immersive:pointer.immersive};
    if (previous && event.timeStamp - previous.time <= 350 &&
        Math.hypot(event.clientX - previous.x, event.clientY - previous.y) <= 32 &&
        previous.view === pointer.view && previous.immersive === pointer.immersive) {
      event.preventDefault();
      void toggleRoomFullscreen();
    }
  });
  scene?.addEventListener("pointercancel", resetSceneGesture);
  // A second finger outside the scene must also cancel a possible double tap.
  document.addEventListener("pointerdown", event => {
    if (event.isPrimary === false || !scene?.contains(event.target)) resetSceneGesture();
  }, true);
  document.addEventListener("scroll", resetSceneGesture, true);
  window.addEventListener("blur", resetSceneGesture);
  document.addEventListener("fullscreenchange", () => {
    if (document.fullscreenElement === shell) nativeRoomFullscreen = true;
    else if (nativeRoomFullscreen) {
      nativeRoomFullscreen = false;
      setRoomFullscreen(false);
    }
  });
  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("/sw.js").catch(() => {});
  }
  // Chat is initialized independently of the optional Live2D renderer.
  window.JadeConversation = {stopForModelChange};
  let closeNotebook = null;
  function resumeDraft({text, due}) {
    if (!token || busy || recording || starting)
      throw new Error("Termine la conversation en cours avant de reprendre cette note.");
    if (due) {
      if (reminderTitle.value || reminderDate.value)
        throw new Error("Termine d’abord le rappel déjà commencé.");
      const moment = new Date(due);
      const local = new Date(due - moment.getTimezoneOffset() * 60000);
      reminderTitle.value = text;
      reminderDate.value = local.toISOString().slice(0, 16);
      $("reminder-create-panel").open = true;
      showView("reminders");
      reminderTitle.focus();
    } else {
      if (input.value || selectedVision)
        throw new Error("Ton chat contient déjà un brouillon.");
      input.value = text;
      showView("chat");
      input.focus();
    }
  }
  // Controls used by the installed Android client. The shared session remains
  // the single owner of the media tracks, Live lease, presentation and receipts.
  function androidControls() {
    return {
      get signedIn() { return Boolean(token); },
      get live() { return liveClient?.mode === "live"; },
      get image() { return Boolean(selectedVision); },
      get draft() { return input.value; },
      show:showView,
      fullscreen:setRoomFullscreen,
      async schedule() {
        const data = await makeRequest("/api/reminders", JSON.stringify({action:"android_schedule"}), reminderHeaders);
        return data.items;
      },
      async posted(id, due_at) {
        const result = await makeRequest("/api/reminders", JSON.stringify({action:"android_posted",id,due_at}), reminderHeaders);
        return result.posted;
      },
      async reminders(action, id, title, due) {
        if (!["list","create","ack","update","cancel"].includes(action)) return;
        return reminderRequest(action, id || null, title || null, due || null);
      },
      speak(action) {
        if (action === "cancel" || action === "release") return finishMicPress(action === "release");
        if (mic.disabled) return;
        if (action === "tap" && liveClient?.mode === "live") {
          if (liveState?.waiting_for_close && !liveState.active) return retryLiveAvailability();
          return liveClient.toggleMicrophone();
        }
        if (action === "press" && liveClient?.mode !== "live") return startRecording({android:true});
      },
      send(text) {
        if (!token || busy || recording || starting || modelChanging || classicReplyPlaying() ||
            typeof text !== "string" || text.length > 1200 || (!selectedVision && !text.trim())) return false;
        input.value = text;
        void submitText({preventDefault() {}});
        return true;
      },
      setDraft(text) { if (typeof text === "string" && text.length <= 1200) input.value = text; },
      stop() {
        window.JadeARLite?.stop?.();
        if (micPress || starting || voicePending || recording || liveClient?.active) cancelConversation("background");
      }
    };
  }
  window.JadeMobileApp = {
    androidControls,
    notebookReady() {
      if (!closeNotebook) closeNotebook = window.JadeNotebook?.salon({token:() => token, resume:resumeDraft});
    },
    worldModuleReady() {
      roomWorld ??= window.JadeRoomWorld?.mount(async (path, body, signal, keepalive = false) => {
        if (!token) return null;
        const response = await fetch(path, {
          method:"POST", mode:"same-origin", credentials:"omit", cache:"no-store", signal, keepalive,
          headers:{"Authorization":"Bearer " + token, "Content-Type":"application/json"},
          body:JSON.stringify(body)
        });
        return response.ok ? response.json() : null;
      }, bodyInstance);
      if (token) roomWorld?.start();
    },
    liveModuleReady:initializeLive,
    liveModuleFailed,
    liveModuleLoading() { liveLoadMessage = ""; renderLiveAvailability(); },
    login(value) {
      resetLiveAuthentication("auth_changed");
      token = value;
      roomWorld?.start();
      queueBodyReport();
      renderOutfitSelector();
      renderHairstyleSelector();
      scheduleHairstyleSync();
      authInput.value = "";
      authFeedback.textContent = "";
      modal.classList.add("hidden");
      connection.textContent = "Connectée à Jade";
      connection.classList.add("online");
      setStatus("Connexion vérifiée. Tu peux parler ou écrire à Jade.");
      renderLiveAvailability();
      initializeLive();
      // Do not display the Android keyboard on the room-first landing page.
      if (openCompanionScreen()) return;
      openReminderFromHash();
      if (shell.dataset.view === "reminders") {
        loadReminders();
      }
      if (shell.dataset.view === "profile") {
        refreshNotificationChoice();
        if (discordLivePanel?.open) refreshDiscordLive();
        if (contextPanel?.open) loadContext();
        refreshStreamMode();
      }
    }
  };
})();
