/* Load the salon only after owner authentication. Access tickets live in memory. */
"use strict";
(() => {
  const form = document.getElementById("auth-form");
  const input = document.getElementById("auth-token");
  const feedback = document.getElementById("auth-feedback");
  const submit = form?.querySelector('button[type="submit"]');
  const modal = document.getElementById("auth-modal");
  if (!form || !input || !feedback || !submit || !modal) return;
  let pending = false;
  let coreReady = false;
  let coreLoad = null;
  let optionalStarted = false;
  let liveLoad = null;

  function loadStyle(url) {
    return new Promise((resolve, reject) => {
      const link = document.createElement("link");
      link.rel = "stylesheet";
      link.href = url;
      link.onload = resolve;
      link.onerror = () => reject(new Error("Feuille de style indisponible."));
      document.head.appendChild(link);
    });
  }

  function loadScript(url, timeoutMs = 0, independent = false) {
    return new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = url;
      script.async = independent;
      let timer = null, settled = false;
      function finish(error) {
        if (settled) return;
        settled = true;
        if (timer !== null) window.clearTimeout(timer);
        script.onload = script.onerror = null;
        if (error) { script.remove?.(); reject(error); }
        else resolve();
      }
      script.onload = () => finish();
      script.onerror = () => finish(new Error("Module du salon indisponible."));
      if (timeoutMs) timer = window.setTimeout(() => finish(new Error("Chargement du module trop lent.")), timeoutMs);
      document.head.appendChild(script);
    });
  }

  function loadLive() {
    if (!coreReady) return Promise.resolve(false);
    if (liveLoad) return liveLoad;
    if (window.JadeLive?.create) {
      window.JadeMobileApp?.liveModuleReady?.();
      return Promise.resolve(true);
    }
    window.JadeMobileApp?.liveModuleLoading?.();
    liveLoad = (async () => {
      try {
        await loadScript("/assets/live-client.js", 10000);
        if (!window.JadeLive?.create) throw new Error("Module Live incomplet.");
        return true;
      } catch (_) {
        window.JadeMobileApp?.liveModuleFailed?.();
        return false;
      } finally { liveLoad = null; }
    })();
    return liveLoad;
  }

  async function loadCore(value) {
    if (coreReady) return;
    if (!coreLoad) {
      coreLoad = (async () => {
        if (!document.querySelector(".shell")) {
          // The salon document is neither requested nor parsed pre-login.
          const response = await fetch("/assets/salon.html", {
            method:"GET",mode:"same-origin",credentials:"omit",cache:"no-store",
            headers:{"Authorization":"Bearer " + value}
          });
          if (response.status === 401) throw new Error("Jeton refusé par le salon.");
          if (!response.ok) throw new Error("Salon indisponible (HTTP " + response.status + ").");
          const fragment = document.createElement("template");
          fragment.innerHTML = await response.text();
          if (!fragment.content.querySelector(".shell")) throw new Error("Structure du salon invalide.");
          document.body.insertBefore(fragment.content, modal);
        }
        await Promise.all([loadStyle("/assets/styles.css"), loadStyle("/assets/jade-theme.css")]);
        await loadScript("/assets/preferences.js");
        await loadScript("/assets/app.js");
        if (!window.JadeMobileApp?.login) throw new Error("Le salon n'a pas pu démarrer.");
        coreReady = true;
      })().catch(error => { coreLoad = null; throw error; });
    }
    await coreLoad;
  }

  function loadOptionalAfterLogin() {
    // The default voice choice must be ready on Home, independently of the
    // classic duplex and visual modules. This only loads code and preference.
    void loadLive();
    if (optionalStarted) return;
    optionalStarted = true;
    void loadScript("/assets/captions.js", 6000, true).catch(() => {});
    if (document.getElementById("notes-panel")?.dataset?.origin) {
      void Promise.all([loadStyle("/assets/carnet.css"), loadScript("/assets/carnet.js", 6000, true)])
        .then(() => window.JadeMobileApp?.notebookReady?.()).catch(() => {});
    }
    // Independent of the renderer, the weather provider and the Live client.
    void loadScript("/assets/bedroom-light.js", 8000, true)
      .catch(() => {}) // A window can still be painted over the original room.
      .then(() => loadScript("/assets/bedroom-exterior.js", 8000, true))
      .catch(() => {}); // The original bedroom stays usable.
    void loadScript("/assets/room-world.js", 8000)
      .then(() => window.JadeMobileApp?.worldModuleReady?.())
      .catch(() => {}); // The scene retains its original appearance.
    // AR is an independent optional extension, loaded only after verified login.
    void loadScript("/assets/ar-lite-core.js", 8000)
      .then(() => loadScript("/assets/ar-lite.js", 8000))
      .catch(() => { const button=document.getElementById("ar-lite-toggle"); if(button)button.title="Module AR indisponible"; });
    // Optional assets must never postpone the chat or the private login.
    void (async () => {
      for (const url of [
        "/assets/duplex-client.js",
        "/assets/room-motion.js",
        "/assets/avatar-models.js",
        "/assets/seated-scene.js",
        "/assets/portrait-bedroom-motion.js",
        "/assets/head-isolation.js",
        "/vendor/pixi.min.js",
        "/vendor/pixi-unsafe-eval.min.js",
        "/vendor/live2dcubismcore.min.js",
        "/vendor/cubism4.min.js",
        "/assets/avatar-model-loader.js",
        "/assets/r21-face-details.js",
        "/assets/dressing.js",
        "/assets/articulation.js",
        "/assets/strands.js",
        "/assets/avatar.js",
        "/assets/avatar-gestures.js",
        "/assets/avatar-shake.js",
      ]) {
        try { await loadScript(url); }
        catch (error) {
          /* Chat remains usable without the visual/voice enhancement. */
          if(url==="/assets/portrait-bedroom-motion.js"){
            const status=document.getElementById("portrait-motion-status");
            if(status){status.textContent="Module des animations indisponible.";status.hidden=false;}
            console.warn("Portrait bedroom animation module unavailable:",error);
          }
          if (url === "/assets/avatar-shake.js") {
            const status = document.getElementById("avatar-shake-status");
            if (status) {
              status.textContent = "Le réglage des secousses n’a pas chargé. Rouvre l’application.";
              status.hidden = false;
            }
          }
        }
      }
    })();
  }

  const device = form.dataset?.authDevice === "on";
  const methods = document.getElementById("auth-methods");
  const remember = document.getElementById("auth-remember");
  const label = document.getElementById("auth-label");
  let method = "token";
  let activeAccess = "";
  let canResume = false;

  function select(kind) {
    if (!device || pending) return;
    method = kind;
    const otp = method === "otp", rescue = method === "recovery";
    label.textContent = otp ? "Code Authenticator" : rescue ? "Code de secours à usage unique" : "Jeton d’accès";
    input.value = "";
    // Remove the previous upper bound before switching from six digits to a longer value.
    input.removeAttribute("maxlength");
    input.minLength = otp ? 6 : 32;
    input.maxLength = otp ? 6 : rescue ? 48 : 256;
    input.autocomplete = otp ? "one-time-code" : "off";
    input.inputMode = otp ? "numeric" : "text";
    input.type = otp ? "text" : "password";
    input.placeholder = otp ? "6 chiffres" : "";
    remember.parentElement.hidden = !otp;
    for (const button of methods.querySelectorAll("button")) button.hidden = button.dataset.kind === method;
    document.getElementById("auth-recovery-warning").hidden = !rescue;
    feedback.textContent = "";
  }

  async function exchange(data, signal, auth = "") {
    const headers = {"Content-Type":"application/json"};
    if (auth) headers.Authorization = "Bearer " + auth;
    const response = await fetch("/api/auth/device", {
      method:"POST",mode:"same-origin",credentials:"same-origin",cache:"no-store",
      headers,body:JSON.stringify(data),signal
    });
    if (response.status === 401 && data.action === "resume") return null;
    if (response.status === 401) throw new Error("Code expiré, déjà utilisé ou incorrect. Vérifie l’heure et réessaie.");
    if (response.status === 429) throw new Error("Trop d’essais. Attends cinq minutes ou utilise le jeton du PC.");
    if (response.status === 403) throw new Error("Vérifie Tailscale et le compte autorisé.");
    if (!response.ok) throw new Error("Accès temporairement indisponible.");
    const result = await response.json();
    if (result.status !== "ok" || (data.action !== "forget" && !/^jdt1\.[\w-]{43}$/.test(result.access)))
      throw new Error("Réponse de connexion inattendue.");
    return result;
  }

  async function forget() {
    const button = document.getElementById("device-forget");
    const status = document.getElementById("device-status");
    button.disabled = true;
    const controller = new AbortController();
    const timeout = window.setTimeout(() => controller.abort(), 8000);
    try {
      await exchange({action:"forget"}, controller.signal, activeAccess);
      activeAccess = "";
      canResume = false;
      window.location.reload();
    } catch (_) {
      status.textContent = "Déconnexion non confirmée. Réessaie ou révoque les accès depuis le PC.";
      button.disabled = false;
    } finally { window.clearTimeout(timeout); }
  }

  function showSession(info) {
    activeAccess = info?.access || "";
    canResume = Boolean(info?.remembered);
    const panel = document.getElementById("device-panel");
    if (!panel) return;
    panel.hidden = !info;
    if (!info) return;
    document.getElementById("device-status").textContent = info.recovery
      ? "Secours pour 30 min. Les anciens accès ont été révoqués. Associe à nouveau Authenticator sur le PC."
      : canResume ? "Ce navigateur pourra se reconnecter automatiquement."
      : "Connexion temporaire. Un code sera demandé à la prochaine ouverture.";
    document.getElementById("device-forget").onclick = forget;
  }

  async function enter(resume = false) {
    if (pending) return;
    const value = input.value;
    if (!resume && method === "token" && (value.length < 32 || value.length > 256)) {
      feedback.textContent = "Le jeton doit contenir entre 32 et 256 caractères.";
      input.focus();
      return;
    }
    if (!resume && method === "otp" && !/^[0-9]{6}$/.test(value)) {
      feedback.textContent = "Saisis les six chiffres de l’application Authenticator.";
      input.focus();
      return;
    }
    if (!resume && method === "recovery" && !/^[A-F0-9]{32}$/i.test(value.replace(/[- ]/g, ""))) {
      feedback.textContent = "Saisis le code de secours reçu lors de l’association.";
      input.focus();
      return;
    }
    pending = true;
    submit.disabled = true;
    feedback.textContent = resume ? "Reconnexion…" : "Vérification auprès de Jade…";
    const controller = new AbortController();
    const timeout = window.setTimeout(() => controller.abort(), 8000);
    try {
      let info = null;
      if (resume || method !== "token") {
        if (!resume) input.value = "";
        info = await exchange(resume ? {action:"resume"} :
          {action:"unlock",code:value,remember:method === "otp" && remember.checked}, controller.signal);
        if (!info) { feedback.textContent = ""; return; }
      } else {
        const response = await fetch("/api/auth", {
          method:"POST",mode:"same-origin",credentials:"omit",cache:"no-store",
          headers:{"Authorization":"Bearer " + value, "Content-Type":"application/json"},
          body:"{}",signal:controller.signal
        });
        if (response.status === 401) throw new Error("Jeton refusé. Vérifie celui configuré sur le PC.");
        if (response.status === 403) throw new Error("Accès privé refusé. Vérifie Tailscale et le compte autorisé.");
        if (!response.ok) throw new Error("Connexion refusée par Jade (HTTP " + response.status + ").");
        if ((await response.json()).status !== "ok") throw new Error("Réponse de connexion inattendue.");
      }
      const credential = info?.access || value;
      feedback.textContent = "Connexion vérifiée. Ouverture du salon…";
      await loadCore(credential);
      showSession(info);
      window.JadeMobileApp.login(credential);
      loadOptionalAfterLogin();
    } catch (error) {
      feedback.textContent = error.name === "AbortError"
        ? "Délai dépassé. Vérifie Jade sur le PC et Tailscale."
        : error instanceof TypeError
          ? "Serveur Jade inaccessible. Vérifie la connexion et Tailscale."
          : (error.message || "Connexion impossible.");
    } finally {
      window.clearTimeout(timeout);
      pending = false;
      submit.disabled = false;
    }
  }

  window.JadeLogin = {retryLive:loadLive, show() {
    modal.classList.remove("hidden");
    feedback.textContent = "";
    const resume = canResume;
    activeAccess = "";
    canResume = false;
    if (device) select("otp");
    if (resume) void enter(true);
    else input.focus();
  }};

  form.addEventListener("submit", event => { event.preventDefault(); return enter(); });
  if (device) {
    methods.hidden = false;
    for (const button of methods.querySelectorAll("button")) {
      button.addEventListener("click", () => { select(button.dataset.kind); input.focus(); });
    }
    select("otp");
    void enter(true);
  }
})();
