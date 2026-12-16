/* Validated model catalogue and persistent configuration control. Fetching the catalogue
 * never loads a model; JadeAvatar owns every real selection and its result. */
"use strict";
(() => {
  const selector = document.getElementById("avatar-model-selector");
  const status = document.getElementById("avatar-model-status");
  const room = document.querySelector(".room");
  const fallback = Object.freeze([
    Object.freeze({id:"classic", label:"Jade classique (r20)", available:true,
      manifestUrl:"/model/Jade.model3.json", presentation:"seated", classicIntents:true, idleMotion:"Idle"}),
    Object.freeze({id:"next", label:"Jade actuelle (r21)", available:false,
      manifestUrl:null, presentation:"full", classicIntents:false, idleMotion:null})
  ]);
  let profiles = fallback;
  let defaultId = "classic";
  let loaded = false;
  let catalogueIssue = "";
  let selecting = false;
  const get = id => profiles.find(profile => profile.id === id) || null;

  function validate(data) {
    if (data?.version !== 1 ||
        !Array.isArray(data.models) || data.models.length !== fallback.length) return null;
    const result = [];
    for (const expected of fallback) {
      const entries = data.models.filter(profile => profile?.id === expected.id);
      if (entries.length !== 1) return null;
      const profile = entries[0];
      const manifestUrl = expected.id === "classic"
        ? "/model/Jade.model3.json" : "/models/next/Jade.model3.json";
      if (typeof profile.label !== "string" || !profile.label.trim() || profile.label.length > 80 ||
          typeof profile.available !== "boolean" ||
          profile.manifestUrl !== (profile.available ? manifestUrl : null) ||
          profile.presentation !== expected.presentation ||
          profile.classicIntents !== expected.classicIntents ||
          (expected.id === "classic" || !profile.available
            ? profile.idleMotion !== expected.idleMotion
            : ![null, "Idle"].includes(profile.idleMotion))) return null;
      // Keep only the supported fields. No arbitrary remote URL or model
      // capability can cross from a malformed catalogue into the renderer.
      result.push(Object.freeze({id:expected.id, label:profile.label.trim(), available:profile.available,
        manifestUrl:profile.manifestUrl, presentation:expected.presentation,
        classicIntents:expected.classicIntents, idleMotion:profile.idleMotion}));
    }
    if (data.defaultId !== (result.find(profile => profile.id === "next").available ? "next" : "classic"))
      return null;
    return Object.freeze(result);
  }

  function renderOptions() {
    if (!selector) return;
    selector.replaceChildren(...profiles.map(profile => {
      const option = document.createElement("option");
      option.value = profile.id;
      option.textContent = profile.label + (profile.available ? "" : " — indisponible");
      option.disabled = !profile.available;
      return option;
    }));
  }

  function syncState(failure = "") {
    if (!selector || !status) return;
    const avatar = window.JadeAvatar;
    const state = avatar?.state;
    const waiting = !loaded || !state || state.status === "idle" || state.status === "loading";
    selector.disabled = selecting || waiting || typeof avatar?.selectModel !== "function";
    // The selected option describes the model actually on screen, including
    // rollback after a failed switch, never the last requested filename.
    selector.value = get(state?.modelId)?.id || "";
    const recovered = state?.status === "ready" && state.modelId !== state.requestedId && state.message;
    status.textContent = failure || (state?.status === "error"
      ? state.message || "Le modèle n’a pas pu être chargé. Tu peux réessayer."
      : recovered || (state?.status === "ready" ? catalogueIssue : ""));
    status.hidden = !status.textContent;
  }

  selector?.addEventListener("change", async () => {
    const avatar = window.JadeAvatar;
    const requested = selector.value;
    const profile = get(requested);
    if (selecting || !loaded || !avatar?.state ||
        ["idle", "loading"].includes(avatar.state.status) || typeof avatar.selectModel !== "function") {
      syncState();
      return;
    }
    if (!profile?.available) {
      syncState("Ce modèle n’est pas encore disponible.");
      return;
    }
    if (avatar.state.modelId === requested) {
      if (avatar.state.status === "ready") window.JadePreferences?.set("avatarModel", requested);
      syncState();
      return;
    }
    selecting = true;
    const previousMessage = avatar.state.message;
    syncState();
    let failure = "";
    let resumeControls;
    try {
      resumeControls = window.JadeConversation?.stopForModelChange();
      const selected = await avatar.selectModel(requested);
      if (!selected || avatar.state.modelId !== requested || avatar.state.status !== "ready")
        failure = "Ce modèle n’a pas pu être chargé.";
      else window.JadePreferences?.set("avatarModel", requested);
    } catch (_) {
      failure = "Ce modèle n’a pas pu être chargé.";
    } finally {
      resumeControls?.();
      selecting = false;
      if (failure && avatar.state.message &&
          ((avatar.state.status === "error" && avatar.state.message !== previousMessage) ||
           (avatar.state.status === "ready" && avatar.state.modelId !== avatar.state.requestedId))) failure = "";
      syncState(failure);
    }
  });
  room?.addEventListener("jade-avatar-state", () => syncState());
  renderOptions();
  syncState();

  async function fetchCatalogue() {
    for (let attempt = 0; attempt < 2; attempt++) {
      // A brief mobile connection failure should not select the fallback for the whole page.
      if (attempt > 0) await new Promise(resolve => window.setTimeout(resolve, 250));
      const controller = new AbortController();
      const timeout = window.setTimeout(() => controller.abort(), 15000);
      try {
        const response = await fetch("/assets/avatar-models.json", {
          mode:"same-origin", credentials:"omit", cache:"no-store", signal:controller.signal
        });
        if (response.ok) return await response.json();
        if (![502, 503, 504].includes(response.status)) return null;
      } catch (error) {
        if (!controller.signal.aborted && !["AbortError", "TypeError"].includes(error?.name))
          return null;
      } finally {
        window.clearTimeout(timeout);
      }
    }
    return null;
  }

  const ready = (async () => {
    const data = await fetchCatalogue();
    const validProfiles = validate(data);
    if (validProfiles) {
      profiles = validProfiles;
      defaultId = data.defaultId;
      // Only migrate once, after a usable catalogue. The hairstyle also has a
      // "classic" value, but it is independent of the selected model.
      const preferences = window.JadePreferences;
      if (defaultId === "next" && preferences && !preferences.get("avatarR21Migrated", false)) {
        if (preferences.get("avatarModel") === "classic") preferences.set("avatarModel", "next");
        preferences.set("avatarR21Migrated", true);
      }
      if (!get("next")?.available)
        catalogueIssue = "Jade r21 indisponible sur le serveur. Vérifie le paquet du modèle et Git LFS sur le PC, puis recharge le salon.";
    } else {
      catalogueIssue = "Le catalogue des modèles n’a pas pu être chargé. Recharge le salon pour réessayer.";
    }
    loaded = true;
    renderOptions();
    syncState();
    return profiles;
  })();
  window.JadeModelCatalog = Object.freeze({ready, get defaultId(){
    const preferred = window.JadePreferences?.get("avatarModel", defaultId);
    return get(preferred)?.available ? preferred : defaultId;
  },
    list:() => profiles, get});
})();
