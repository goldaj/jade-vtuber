/* One optional, owner-only notebook. Both the usual salon and its small
 * fallback use the same device-side codec. No model or chat submission here. */
"use strict";
(() => {
  const enc = new TextEncoder();
  const hex = bytes => Array.from(new Uint8Array(bytes), x => x.toString(16).padStart(2, "0")).join("");
  const endpoint = /^https:\/\/[a-z0-9-]+(?:\.[a-z0-9-]+)+\.ts\.net:9443$/;
  const assets = ["/assets/carnet.html", "/assets/carnet.css", "/assets/carnet.js"];
  const cacheName = "jade-notes-shell-v1";
  async function connect(origin, credential) {
    if (!endpoint.test(origin) || credential.length < 32) throw new Error("Accès au carnet incomplet.");
    const root = await crypto.subtle.importKey("raw", enc.encode(credential),
      {name:"HMAC", hash:"SHA-256"}, false, ["sign"]);
    const derive = label => crypto.subtle.sign("HMAC", root, enc.encode("jade-notes-v1/" + label + "/" + origin));
    const proof = hex(await derive("access"));
    const aes = await crypto.subtle.importKey("raw", await derive("content"), "AES-GCM", false, ["encrypt","decrypt"]);
    async function call(data) {
      const controller = new AbortController();
      const timer = setTimeout(() => controller.abort(), 9000);
      try {
        const response = await fetch(origin + "/v1/notes", {
          method:"POST", credentials:"omit", cache:"no-store", redirect:"error", signal:controller.signal,
          headers:{"Content-Type":"application/json", "Authorization":"Bearer " + proof},
          body:JSON.stringify(data)
        });
        if (response.status === 401) throw new Error("Jeton refusé par le carnet.");
        if (response.status === 403) throw new Error("Vérifie le compte Tailscale de ce téléphone.");
        if (response.status === 503) throw new Error("Le serveur laisse la priorité aux autres services. Réessaie plus tard.");
        if (response.status === 409) throw new Error("Carnet plein ou note déjà retirée. Actualise la liste.");
        if (!response.ok) throw new Error("Carnet momentanément indisponible.");
        return await response.json();
      } catch (e) {
        if (e instanceof TypeError || e.name === "AbortError")
          throw new Error("Carnet inaccessible. Vérifie Tailscale et réessaie.");
        throw e;
      } finally { clearTimeout(timer); }
    }
    const params = (id, iv) => ({name:"AES-GCM", iv, additionalData:enc.encode(id)});
    async function seal(note) {
      const id = hex(crypto.getRandomValues(new Uint8Array(16)));
      const iv = crypto.getRandomValues(new Uint8Array(12));
      const cipher = await crypto.subtle.encrypt(params(id, iv), aes, enc.encode(JSON.stringify(note)));
      return {id, box:btoa(String.fromCharCode(...iv, ...new Uint8Array(cipher)))};
    }
    async function open({id, box}) {
      if (!/^[a-f0-9]{32}$/.test(id) || typeof box !== "string" || box.length > 7204)
        throw new Error("Note invalide.");
      const bytes = Uint8Array.from(atob(box), x => x.charCodeAt(0));
      const plain = await crypto.subtle.decrypt(params(id, bytes.slice(0,12)), aes, bytes.slice(12));
      const note = JSON.parse(new TextDecoder().decode(plain));
      if (!note || typeof note.text !== "string" || !note.text.trim() ||
          note.text.length > (note.due ? 180 : 1200) || !Number.isFinite(note.created) ||
          (note.due !== null && !Number.isFinite(note.due))) throw new Error("Note illisible.");
      return note;
    }
    return {call, seal, open};
  }

  async function offline(enabled) {
    if (!enabled) return caches.delete(cacheName);
    if (!("serviceWorker" in navigator) || !("caches" in window))
      throw new Error("Le mode de secours nécessite l’application web installée.");
    const registration = await navigator.serviceWorker.getRegistration();
    if (!registration?.active) throw new Error("Rouvre Jade avant d’activer le secours.");
    const store = await caches.open(cacheName);
    // Atomic update. No authentication header, message, token or response from
    // the relay is ever passed to the application cache.
    await store.addAll(assets.map(url => new Request(url, {
      credentials:"omit", mode:"same-origin", redirect:"error", cache:"no-store"
    })));
  }

  function build(container, session, resume, current) {
    const node = (name, text) => {
      const el = document.createElement(name);
      if (text) el.textContent = text;
      return el;
    };
    const btn = (label, action) => {
      const b = node("button", label);
      b.type = "button";
      b.addEventListener("click", () => void run(action));
      return b;
    };
    const status = node("p");
    status.setAttribute("role", "status");
    const list = node("div"), form = node("form");
    const area = node("textarea"), date = node("input");
    area.rows = 3; area.maxLength = 1200; area.required = true;
    area.placeholder = "Une idée pour Jade…";
    area.setAttribute("aria-label", "Brouillon");
    date.type = "datetime-local";
    const text = node("label", "Date si c’est un rappel");
    text.append(date);
    const save = node("button", "Garder pour plus tard");
    save.type = "submit";
    form.append(area, text, save);
    const toolbar = node("div"), refresh = btn("Actualiser", () => load());
    toolbar.append(refresh);
    if (resume && "caches" in window && "serviceWorker" in navigator) {
      const toggle = btn("Activer le secours sur ce téléphone", async () => {
        const active = await caches.has(cacheName);
        await offline(!active);
        toggle.textContent = active ? enable : disable;
        status.textContent = active ? "Secours désactivé sur ce téléphone." :
          "Prêt. Si le PC est inaccessible, rouvre Jade pour retrouver le carnet.";
      });
      const enable = toggle.textContent, disable = "Retirer le secours de ce téléphone";
      caches.has(cacheName).then(on => { if (on) toggle.textContent = disable; }).catch(() => {});
      toolbar.append(toggle);
    }
    container.replaceChildren(form, status, toolbar, list);
    let busy = false, retry = null;
    async function run(action) {
      if (busy || !current()) return;
      busy = true;
      container.querySelectorAll("button,input,textarea").forEach(el => {el.disabled = true;});
      status.textContent = "Connexion au carnet…";
      try { await action(); }
      catch (error) { if (current()) status.textContent = error.message || "Carnet indisponible."; }
      finally {
        busy = false;
        if (current()) container.querySelectorAll("button,input,textarea").forEach(el => {el.disabled = false;});
      }
    }
    async function load(data) {
      const {notes} = data || await session.call({action:"list"});
      const entries = [];
      for (const row of notes) {
        const item = node("article");
        let value;
        try { value = await session.open(row); } catch (_) {
          item.append(node("p", "Note illisible. Le brouillon a été conservé."));
          entries.push(item);
          continue;
        }
        const stamp = new Date(value.due || value.created).toLocaleString("fr-FR");
        item.append(node("small", (value.due ? "Rappel à programmer · " : "Message · ") + stamp),
          node("p", value.text));
        if (resume) item.append(btn(value.due ? "Préparer le rappel" : "Reprendre dans le chat", () => {
          resume(value);
          status.textContent = "Copié. Tu peux retirer la note après envoi.";
        }));
        const remove = btn("Retirer", async () => {
          if (!window.confirm("Retirer ce brouillon du carnet ?")) {status.textContent = ""; return;}
          await session.call({action:"remove", id:row.id});
          await load();
        });
        item.append(remove);
        entries.push(item);
      }
      if (!current()) return;
      list.replaceChildren(...entries);
      status.textContent = notes.length ? notes.length + " / 24 brouillons" : "Aucun brouillon.";
    }
    form.addEventListener("submit", event => {
      event.preventDefault();
      void run(async () => {
        const text = area.value.trim();
        if (!text) throw new Error("Écris quelques mots avant d’enregistrer.");
        if (date.value && text.length > 180) throw new Error("Un rappel contient au plus 180 caractères.");
        const due = date.value ? new Date(date.value).getTime() : null;
        if (date.value && !Number.isFinite(due)) throw new Error("Vérifie la date.");
        if (!retry || retry.text !== text || retry.due !== due) {
          retry = {text, due, row:await session.seal({text, due, created:Date.now()})};
        }
        if (!current()) return;
        const result = await session.call({action:"save", ...retry.row});
        if (!result.saved || !current()) return;
        retry = null;
        area.value = ""; date.value = "";
        await load();
      });
    });
    return data => run(() => load(data));
  }

  function salon({token, resume}) {
    const panel = document.getElementById("notes-panel"), host = document.getElementById("notes-list");
    if (!panel || !host || !endpoint.test(panel.dataset.origin)) return;
    let epoch = 0;
    async function refresh() {
      const version = ++epoch;
      host.replaceChildren();
      if (!panel.open || !token()) return;
      const current = () => version === epoch && Boolean(token());
      try {
        const credential = token();
        if (credential.startsWith("jdt1.")) {
          // The offline vault predates device login. Its encryption key
          // remains independent of short-lived salon tickets.
          const form = document.createElement("form");
          const input = document.createElement("input"), submit = document.createElement("button");
          const label = document.createElement("label");
          label.textContent = "Le carnet chiffré utilise encore le jeton du PC.";
          input.type = "password"; input.autocomplete = "off"; input.required = true;
          input.minLength = 32; input.maxLength = 256;
          label.append(input);
          submit.type = "submit"; submit.textContent = "Ouvrir le carnet";
          form.append(label, submit);
          host.append(form);
          form.addEventListener("submit", async event => {
            event.preventDefault();
            if (!current() || submit.disabled) return;
            submit.disabled = true;
            const key = input.value;
            input.value = "";
            try {
              const link = await connect(panel.dataset.origin, key);
              const data = await link.call({action:"list"});
              if (current()) await build(host, link, resume, current)(data);
            } catch (_) {
              if (current()) {
                submit.textContent = "Vérifie le jeton et réessaie";
                submit.disabled = false;
              }
            }
          });
          return;
        }
        const link = await connect(panel.dataset.origin, credential);
        if (current()) await build(host, link, resume, current)();
      } catch (_) { if (current()) host.textContent = "Carnet indisponible sur cet appareil."; }
    }
    panel.hidden = false;
    panel.addEventListener("toggle", refresh);
    return () => { panel.open = false; ++epoch; host.replaceChildren(); };
  }

  function fallback(page) {
    const form = document.getElementById("notes-auth"), error = document.getElementById("notes-error");
    const input = document.getElementById("notes-credential"), host = document.getElementById("notes-list");
    let pending = false;
    form.addEventListener("submit", async event => {
      event.preventDefault();
      if (pending) return;
      pending = true;
      error.textContent = "Ouverture…";
      try {
        const link = await connect(page.dataset.origin, input.value.trim());
        const data = await link.call({action:"list"});
        form.hidden = true;
        await build(host, link, null, () => true)(data);
      } catch (e) { error.textContent = e.message; }
      finally { input.value = ""; pending = false; }
    });
  }
  window.JadeNotebook = {salon, connect};
  const page = document.getElementById("notes-fallback");
  if (page) fallback(page);
})();
