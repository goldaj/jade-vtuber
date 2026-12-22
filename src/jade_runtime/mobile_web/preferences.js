/* Device-local presentation settings only. Authentication, conversations,
 * account identities and media/session state never belong in this store. */
"use strict";
(() => {
  const STORAGE_KEY = "jade.mobile.preferences.v1";
  const publicPiece = value => ["green", "base", "gothic", "winter", "rose"].includes(value);
  const subset = (value, ids) => Array.isArray(value) && value.length <= ids.length &&
    value.every(id => ids.includes(id)) && new Set(value).size === value.length;
  const validators = Object.freeze({
    soundEnabled: value => typeof value === "boolean",
    captionsEnabled: value => typeof value === "boolean",
    voiceBoostLevel: value => Number.isInteger(value) && value >= 0 && value <= 100,
    notificationsEnabled: value => typeof value === "boolean",
    portraitMotionEnabled: value => typeof value === "boolean",
    worldEnabled: value => typeof value === "boolean",
    avatarShakeEnabled: value => typeof value === "boolean",
    roomPending: value => typeof value === "boolean",
    room: value => ["bedroom", "kitchen", "living", "dressing"].includes(value),
    worldPlace: value => value === null || (value && typeof value.label === "string" &&
      value.label.length > 0 && value.label.length <= 200 &&
      Number.isFinite(value.latitude) && Math.abs(value.latitude) <= 90 &&
      Number.isFinite(value.longitude) && Math.abs(value.longitude) <= 180 &&
      (value.time_zone === null || (typeof value.time_zone === "string" && value.time_zone.length <= 100))),
    avatarR21Migrated: value => typeof value === "boolean",
    avatarModel: value => ["classic", "next"].includes(value),
    avatarDecoration: value => ["none", "daisy", "rose", "auto"].includes(value),
    avatarHairstyle: value => ["classic", "floral-long-bob"].includes(value),
    localOutfitEnabled: value => typeof value === "boolean",
    avatarOutfit: publicPiece,
    avatarGarments: v => v === null || (v && Object.keys(v).length === 4 &&
      publicPiece(v.outfit) && publicPiece(v.top) && publicPiece(v.bottom) &&
      subset(v.layers, ["cardigan", "belt", "tights", "wrap", "ribbon", "socks"]) &&
      !(v.layers.includes("wrap") && v.layers.includes("cardigan")) &&
      !(v.layers.includes("ribbon") && v.layers.includes("belt"))),
    avatarShoes: value => value === "auto" || publicPiece(value),
    avatarJewelry: value => ["auto", "none", "drops", "brooch", "set"].includes(value) ||
      subset(value, ["drops", "brooch"]),
    avatarHairstyleRevision: value => typeof value === "string" && /^[a-f0-9]{32}$/.test(value),
    deploymentLevel: value => ["all", "warning", "error"].includes(value)
  });
  const valid = (key, value) => Object.prototype.hasOwnProperty.call(validators, key) && validators[key](value);

  function read() {
    try {
      const raw = window.localStorage?.getItem(STORAGE_KEY);
      if (!raw || raw.length > 4096) return {};
      const record = JSON.parse(raw);
      if (record?.version !== 1 || !record.values || typeof record.values !== "object" || Array.isArray(record.values))
        return {};
      return Object.fromEntries(Object.entries(record.values).filter(([key, value]) => valid(key, value)));
    } catch (_) {
      // Disabled/private browser storage or a damaged record must not block Jade.
      return {};
    }
  }

  let values = read();
  // Migrate the old built-in bow once. A cut change must never reset a chosen clip.
  const legacyBob = values.avatarHairstyle === "floral-long-bob" && !values.avatarDecoration;
  window.JadePreferences = Object.freeze({
    get(key, fallback) {
      return valid(key, values[key]) ? values[key] : fallback;
    },
    set(key, value) {
      if (!valid(key, value)) return false;
      // Merge with the last stored settings so another tab's unrelated choice
      // survives. Keep this session usable even when writing is unavailable.
      values = {...values, ...read(), [key]:value};
      if (key === "avatarHairstyle" && !values.avatarDecoration) values.avatarDecoration = "auto";
      try {
        if (!window.localStorage) return false;
        window.localStorage.setItem(STORAGE_KEY, JSON.stringify({version:1, values}));
        return true;
      } catch (_) {
        return false;
      }
    }
  });
  if (legacyBob) window.JadePreferences.set("avatarDecoration", "daisy");
})();
