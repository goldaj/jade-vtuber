"use strict";
(() => {
  const conditions = {clear:"Dégagé", cloud:"Nuageux", rain:"Pluie", snow:"Neige",
                      fog:"Brouillard", storm:"Orage"};
  const seasons = ["winter", "spring", "summer", "autumn"];
  const retryMs = 120000, reportIntervalMs = 120000;
  const route = "/api/world/weather";

  function calendar(now, place) {
    let hour = now.getHours(), month = now.getMonth() + 1;
    if (place.time_zone) {
      try {
        const parts = new Intl.DateTimeFormat("fr-FR", {
          timeZone:place.time_zone, hour:"numeric", hourCycle:"h23", month:"numeric"
        }).formatToParts(now);
        hour = Number(parts.find(part => part.type === "hour").value);
        month = Number(parts.find(part => part.type === "month").value);
      } catch (_) {
        // Keep the device clock if this browser doesn't recognize the zone.
      }
    }
    const phase = hour < 6 || hour >= 21 ? "night"
                : hour < 9 ? "dawn" : hour < 18 ? "day" : "dusk";
    return {phase, season:seasons[(Math.floor((month % 12) / 3) + (place.latitude < 0 ? 2 : 0)) % 4]};
  }

  function location(value) {
    if (!value || typeof value.label !== "string" || !value.label || value.label.length > 200 ||
        !Number.isFinite(value.latitude) || Math.abs(value.latitude) > 90 ||
        !Number.isFinite(value.longitude) || Math.abs(value.longitude) > 180) return null;
    return {label:value.label, latitude:value.latitude, longitude:value.longitude,
            time_zone:typeof value.time_zone === "string" ? value.time_zone : null};
  }

  function observation(result, now) {
    if (result?.status !== "ready" || !Object.hasOwn(conditions, result.condition) ||
        !Number.isFinite(result.observed_at) || !Number.isFinite(result.expires_at) ||
        result.observed_at * 1000 > now + 15 * 60 * 1000 ||
        result.expires_at * 1000 <= now || result.expires_at <= result.observed_at) return null;
    return {condition:result.condition, observedAt:result.observed_at, expires:result.expires_at * 1000};
  }

  function mount(request, instance) {
    const room = document.querySelector(".room");
    const find = id => document.getElementById("room-world-" + id);
    const panel = find("panel"), source = find("status"), form = find("search"), city = find("city");
    const results = find("places"), searchStatus = find("search-status"), phone = find("use-phone");
    const toggle = find("enabled"), controls = find("controls");
    if (!room || !panel || !source || !form || !city || !results ||
        !searchStatus || !phone || !toggle || !controls) return null;
    let enabled = window.JadePreferences?.get("worldEnabled", true) ?? true;
    let manual = location(window.JadePreferences?.get("worldPlace", null));
    let place = manual, choices = [], weather = null;
    let active = false, lookupStarted = false, lookupGeneration = 0, locationPending = false;
    let weatherRequest = null, searchRequest = null, nextRequest = 0, timer = null;
    let holdUntil = 0;
    let reportSequence = 0, reportedAt = 0, lastReport = null;
    const exterior = document.getElementById("bedroom-exterior");
    const side = document.getElementById("side-exterior");
    function displayedScene() {
      if (room.dataset.room === "bedroom") return exterior?.dataset.scene;
      return side?.dataset.room === room.dataset.room ? side.dataset.scene : null;
    }

    function reportDisplay(visible) {
      visible = visible && room.dataset.arActive !== "true";
      // The weather can arrive before the first illustration, or fail to
      // decode. Only claim an ambience that has actually reached the window.
      const {worldSeason, worldWeather, worldPhase} = room.dataset;
      const shown = visible && weather &&
        displayedScene() === [worldSeason, worldWeather, worldPhase].join("/");
      const snapshot = {
        action:"report", instance, visible, room:room.dataset.room,
        phase:shown ? room.dataset.worldPhase : null,
        season:shown ? room.dataset.worldSeason : null,
        condition:shown ? room.dataset.worldWeather : null,
        observed_at:shown ? weather.observedAt : null,
        expires_at:shown ? weather.expires / 1000 : null,
        latitude:place?.latitude ?? null, longitude:place?.longitude ?? null,
        label:manual?.label ?? null
      };
      const signature = JSON.stringify(snapshot);
      const now = Date.now(), age = now - reportedAt;
      if (signature === lastReport && (!visible || (age >= 0 && age < reportIntervalMs))) return;
      lastReport = signature;
      reportedAt = now;
      const sequence = ++reportSequence;
      const retryOnNextTick = () => {
        if (sequence === reportSequence) lastReport = null;
      };
      void request(route, {...snapshot, sequence}, undefined, !visible).then(
        result => { if (!result) retryOnNextTick(); }, retryOnNextTick
      );
    }

    function clearWorld() {
      holdUntil = 0;
      delete room.dataset.worldPhase;
      delete room.dataset.worldSeason;
      delete room.dataset.worldWeather;
      window.JadeBedroomExterior?.sync();
    }

    function tick() {
      window.clearTimeout(timer);
      timer = null;
      if (!active || document.hidden) return;
      const now = Date.now();
      if (weather && weather.expires <= now) {
        // Avoid flashing the sunny AVIF on every routine refresh. During
        // this short visual hold the expired observation is no longer reported.
        holdUntil = weather.expires + 2000;
        weather = null;
      }
      if (room.dataset.room === "dressing") {
        // Keep the outside observation available to Jade without painting it indoors.
        clearWorld();
        const message = weather && place ? place.label + " · " + conditions[weather.condition] +
          " · Le dressing est sans fenêtre." : "Le dressing est sans fenêtre.";
        if (source.textContent !== message) source.textContent = message;
      } else if (weather && place) {
        const state = calendar(new Date(now), place);
        room.dataset.worldPhase = state.phase;
        room.dataset.worldSeason = state.season;
        room.dataset.worldWeather = weather.condition;
        window.JadeBedroomExterior?.sync();
        const message = place.label + " · " + conditions[weather.condition];
        if (source.textContent !== message) source.textContent = message;
      } else if (now < holdUntil && displayedScene() && room.dataset.arActive !== "true") {
        source.textContent = "Actualisation de la météo…";
      } else {
        clearWorld();
        const message = !enabled ? "Le décor d’origine est affiché."
                     : place ? (place.label + " · Décor d’origine en attendant la météo.")
                     : locationPending ? "En attente de la position du téléphone."
                     : "Position indisponible. Le décor d’origine est affiché.";
        if (source.textContent !== message) source.textContent = message;
      }
      reportDisplay(true);
      if (enabled && place && !weatherRequest && nextRequest <= now) void refreshWeather();
      const minute = weather ? 60000 - now % 60000 : Infinity;
      const refresh = !enabled || !place || weatherRequest ? Infinity : nextRequest - now;
      const heartbeat = room.dataset.arActive === "true" ? reportIntervalMs :
        Math.max(50, reportIntervalMs - (now - reportedAt));
      const expiry = weather?.expires || holdUntil || Infinity;
      timer = window.setTimeout(tick, Math.min(minute, expiry - now, refresh, heartbeat));
    }

    function cancelWeather() {
      const current = weatherRequest;
      weatherRequest = null;
      current?.abort();
    }

    async function refreshWeather() {
      const controller = new AbortController();
      weatherRequest = controller;
      let result = null;
      try {
        result = await request(route, {action:"weather", latitude:place.latitude, longitude:place.longitude}, controller.signal);
      } catch (_) {
        // A provider or network failure uses the original artwork.
      }
      if (weatherRequest !== controller) return;
      weatherRequest = null;
      const now = Date.now();
      weather = observation(result, now);
      holdUntil = 0;
      nextRequest = weather?.expires || now + retryMs;
      tick();
    }

    function changePlace(value) {
      cancelWeather();
      place = value;
      weather = null;
      nextRequest = 0;
      clearWorld();
      tick();
    }

    function usePhone() {
      const generation = ++lookupGeneration;
      lookupStarted = true;
      locationPending = false;
      changePlace(null);
      if (!navigator.geolocation?.getCurrentPosition) return;
      function settle(value) {
        if (!active || generation !== lookupGeneration) return;
        locationPending = false;
        changePlace(value);
      }
      locationPending = true;
      tick();
      try {
        navigator.geolocation.getCurrentPosition(
          position => {
            const round = value => Math.round(value * 100) / 100;
            settle(location({label:"Position du téléphone", latitude:round(position.coords.latitude),
                             longitude:round(position.coords.longitude), time_zone:null}));
          },
          () => settle(null),
          {enableHighAccuracy:false, timeout:8000, maximumAge:15 * 60 * 1000}
        );
      } catch (_) {
        settle(null);
      }
    }

    function onVisibility() {
      if (!active) return;
      if (document.hidden) {
        window.clearTimeout(timer);
        timer = null;
        cancelWeather();
        reportDisplay(false);
        return;
      }
      if (enabled && !manual && !lookupStarted) usePhone();
      else tick();
    }

    form.addEventListener("submit", async event => {
      event.preventDefault();
      if (!active || !enabled) return;
      const query = city.value.trim();
      if (query.length < 2 || query.length > 80) return;
      searchRequest?.abort();
      const controller = new AbortController();
      searchRequest = controller;
      results.hidden = true;
      choices = [];
      searchStatus.textContent = "Recherche…";
      let result = null;
      try { result = await request(route, {action:"search", query}, controller.signal); }
      catch (_) {}
      if (searchRequest !== controller) return;
      searchRequest = null;
      if (result?.status !== "ready" || !Array.isArray(result.places)) {
        searchStatus.textContent = "Recherche indisponible. Réessaie dans quelques instants.";
        return;
      }
      choices = result.places.slice(0, 5).map(location).filter(Boolean);
      results.replaceChildren(new Option("Sélectionner une ville", ""),
        ...choices.map((choice, index) => new Option(choice.label, String(index))));
      results.hidden = !choices.length;
      searchStatus.textContent = choices.length ? "" : "Aucune ville trouvée.";
    });

    results.addEventListener("change", () => {
      if (!active || !enabled || results.value === "") return;
      const selected = choices[Number(results.value)];
      if (!selected) return;
      lookupGeneration++;
      locationPending = false;
      manual = selected;
      window.JadePreferences?.set("worldPlace", selected);
      results.hidden = true;
      city.value = "";
      changePlace(selected);
    });

    phone.addEventListener("click", () => {
      if (!active || !enabled) return;
      manual = null;
      window.JadePreferences?.set("worldPlace", null);
      usePhone();
    });

    function resetWorld() {
      lookupGeneration++;
      lookupStarted = locationPending = false;
      cancelWeather();
      searchRequest?.abort();
      searchRequest = null;
      choices = [];
      results.hidden = true;
      searchStatus.textContent = "";
      window.clearTimeout(timer);
      timer = null;
      weather = null;
      nextRequest = 0;
      clearWorld();
    }

    toggle.checked = enabled;
    controls.hidden = !enabled;
    toggle.addEventListener("change", () => {
      if (!active || enabled === toggle.checked) return;
      enabled = toggle.checked;
      window.JadePreferences?.set("worldEnabled", enabled);
      controls.hidden = !enabled;
      if (!enabled) resetWorld();
      onVisibility();
    });
    document.addEventListener("visibilitychange", onVisibility);
    room.addEventListener("jade-room-changed", tick);
    room.addEventListener("jade-ar-changed", tick);
    room.addEventListener("jade-exterior-changed", () => {
      if (active && !document.hidden) reportDisplay(true);
    });
    panel.hidden = false;
    return {
      start() {
        active = true;
        toggle.disabled = false;
        onVisibility();
      },
      stop() {
        if (active) reportDisplay(false);
        active = false;
        toggle.disabled = true;
        resetWorld();
        place = manual;
      }
    };
  }

  window.JadeRoomWorld = Object.freeze({mount});
})();
