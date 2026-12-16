/* Only the token form starts before authentication; no tokens are persisted. */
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

  window.JadeLogin = {retryLive:loadLive, show() {
    modal.classList.remove("hidden");
    feedback.textContent = "";
    input.focus();
  }};

  form.addEventListener("submit", async event => {
    event.preventDefault();
    if (pending) return;
    const value = input.value;
    if (value.length < 32 || value.length > 256) {
      feedback.textContent = "Le jeton doit contenir entre 32 et 256 caractères.";
      input.focus();
      return;
    }
    pending = true;
    submit.disabled = true;
    feedback.textContent = "Vérification du jeton auprès de Jade…";
    const controller = new AbortController();
    const timeout = window.setTimeout(() => controller.abort(), 8000);
    try {
      const response = await fetch("/api/auth", {
        method:"POST",mode:"same-origin",credentials:"omit",cache:"no-store",
        headers:{"Authorization":"Bearer " + value, "Content-Type":"application/json"},
        body:"{}",signal:controller.signal
      });
      if (response.status === 401) throw new Error("Jeton refusé. Vérifie celui configuré sur le PC.");
      if (response.status === 403) throw new Error("Accès privé refusé. Vérifie Tailscale et le compte autorisé.");
      if (!response.ok) throw new Error("Connexion refusée par Jade (HTTP " + response.status + ").");
      if ((await response.json()).status !== "ok") throw new Error("Réponse de connexion inattendue.");
      feedback.textContent = "Connexion vérifiée. Ouverture du salon…";
      await loadCore(value);
      window.JadeMobileApp.login(value);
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
  });
})();
