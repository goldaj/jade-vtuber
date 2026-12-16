/* Loaded only when the authenticated owner opens Config → Suivi du contexte. */
(() => {
  "use strict";
  const labels = {
    identity:"Identité", contract:"Consignes fixes", supervised:"Apprentissage supervisé",
    recent:"N1 · Échanges", memory:"N2 · Souvenirs", core:"N3 · Core de soi et de relation",
    traits:"Traits", user:"Demande actuelle", working:"Synthèse de travail",
    tools:"Outils et guides", results:"Résultats d’outils", harness:"Décisions du programme",
    reasoning:"Raisonnement", reply:"Réponse", margin:"Marge"
  };
  const platforms = {mobile:"Mobile", discord_voice:"Discord vocal", discord:"Discord",
    microphone:"Micro", twitch:"Twitch", local_http:"API locale", console:"Console"};
  const modes = {live:"Live", text:"Texte", voice:"Voix", delegated:"Délégation Live"};
  const integer = new Intl.NumberFormat("fr-FR");
  const number = value => Number.isFinite(value) ? integer.format(value) : "—";
  const title = turn => [
    new Date(turn.at).toLocaleTimeString("fr-FR"), platforms[turn.source] || turn.source,
    modes[turn.mode] || turn.mode
  ].join(" · ");
  function el(tag, text, cls) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (cls) node.className = cls;
    return node;
  }
  function line(parent, label, value, cls) {
    const row = el("div", undefined, "ctx-line" + (cls ? " " + cls : ""));
    row.append(el("span", label), el("strong", value));
    parent.append(row);
  }
  function section(parent, label, opened = false) {
    const details = el("details");
    details.open = opened;
    details.append(el("summary", label));
    parent.append(details);
    return details;
  }
  function gauge(parent, label, value, total, unit) {
    const box = el("div", undefined, "ctx-gauge");
    line(box, label, number(value) + " / " + number(total) + " " + unit);
    const meter = el("progress");
    meter.max = Math.max(1, total);
    meter.value = value || 0;
    meter.setAttribute("aria-label", label);
    if (value >= .9 * total) meter.className = "ctx-close";
    box.append(meter);
    parent.append(box);
  }
  function measuredUse(usage, turn) {
    const {events:e, native:n, requests:calls} = turn;
    if (turn.mode === "live") {
      if (Number.isFinite(n.active) && Number.isFinite(n.paused)) {
        line(usage, "Temps actif", number(n.active) + " s");
        line(usage, "Temps de veille", number(n.paused) + " s");
      } else {
        usage.append(el("p", "Répartition entre activité et veille inconnue. Le coût vocal reste à confirmer."));
      }
      for (const [field, label] of [
        ["delegation_dialogue","Délégations confiées au dialogue"],
        ["delegation_local","Réponses locales sans appel au dialogue"],
        ["duplicate_delegation","Doublons de délégation écartés"],
        ["missing_context","Demandes sans contexte suffisant"],
        ["delegation_declined","Délégations indisponibles"]
      ]) if (e[field]) line(usage, label, number(e[field]));
      if (e.delegation_dialogue) usage.append(el("p", "Consulte chaque délégation Live dans la liste des tours pour ses jetons et ses outils."));
    } else {
      const known = calls.filter(c => Number.isFinite(c.input) && Number.isFinite(c.output));
      if (calls.length > known.length) {
        line(usage, "Appels sans relevé complet", number(calls.length - known.length));
        if (known.length) line(usage, "Jetons des appels complets", number(known.reduce((sum,c)=>sum+c.input+c.output,0)));
      }
    }
    if (e.tool_requests) line(usage, "Demandes d’outils", number(e.tool_requests));
    if (e.web_requests) {
      line(usage, "Recherches envoyées", number(e.web_requests));
      if (e.web_priced) line(usage, "Crédits web déclarés", e.web_credits.toLocaleString("fr-FR", {maximumFractionDigits:6}));
      if (e.web_requests > (e.web_priced || 0))
        line(usage, "Recherches sans coût connu", number(e.web_requests - (e.web_priced || 0)));
      usage.append(el("p", "Les crédits web viennent du fournisseur de recherche. Ils sont distincts des jetons OpenAI."));
    }
    if (e.web_reused) line(usage, "Recherches réutilisées sur ce tour", number(e.web_reused));
  }
  function totals(view, turn, counter) {
    const live = turn.mode === "live", native = turn.native, calls = turn.requests;
    const box = el("div", undefined, "ctx-overview");
    if (turn.status !== "ok") box.append(el("strong", "Tour interrompu · " + turn.status));
    if (live) {
      gauge(box, "Consignes", native.instructions_bytes, native.instructions_limit, "o");
      gauge(box, "Historique", native.input_bytes, native.input_limit, "o");
      line(box, "Consignes ajoutées", number(native.append_bytes) + " o");
      line(box, "Durée observée", number(native.seconds) + " s");
      box.append(el("p", "Plafonds locaux en octets à l’ouverture. Le renouvellement et l’audio internes restent gérés par GPT-Live."));
    } else {
      gauge(box, "Dernière entrée estimée", turn.estimate, turn.available, "jetons");
      line(box, "Réponse et raisonnement", number(turn.output_cap) + " réservés");
      if (turn.events.output_lent) line(box, "Réserve réaffectée à l’entrée", number(turn.events.output_lent) + " jetons");
      line(box, "Marge de calcul", number(turn.margin) + " jetons");
    }
    const stats = el("div", undefined, "ctx-stats");
    for (const [label, value] of [["Jetons évités (est.)", number(turn.saved)],
      ["Préparation", number(turn.timings_ms) + " ms"]]) {
      const cell = el("div");
      cell.append(el("strong", value), el("span", label));
      stats.append(cell);
    }
    box.append(stats);
    view.append(box);
    const usage = section(view, "Mesures et coût");
    line(usage, "Modèle", turn.model || "Local");
    line(usage, "Compteur estimatif", counter === "utf8" ? "Estimation UTF-8" : counter);
    line(usage, "Rappel sémantique", turn.semantic === "local" ? "Local" : "Lexical");
    if (Number.isFinite(turn.events.recall_ms)) line(usage, "Recherche mémoire", turn.events.recall_ms + " ms");
    if (!live) {
      line(usage, "Appels du tour", number(calls.length));
      calls.forEach((c, i) => {
        usage.append(el("h4", "Appel " + (i + 1)));
        line(usage, "Entrée estimée / observée", number(c.estimate) + " / " + number(c.input));
        line(usage, "Dont jetons en cache", number(c.cached));
        line(usage, "Sortie observée", number(c.output));
        line(usage, "Dont raisonnement", number(c.reasoning));
      });
      if (calls.length > 1 && calls.every(c => Number.isFinite(c.input) && Number.isFinite(c.output))) {
        line(usage, "Total entrée + sortie", number(calls.reduce((n, c) => n + c.input + c.output, 0)));
      }
    }
    measuredUse(usage, turn);
    if (Number.isFinite(turn.cost_usd)) {
      line(usage, "Voix Live estimée", turn.cost_usd.toLocaleString("fr-FR", {maximumFractionDigits:6}) + " $US");
      usage.append(el("p", "Durées active et en veille, barème du " + native.rate_date + ". Hors délégations."));
    } else {
      line(usage, "Coût de ce tour", "Non disponible");
    }
    usage.append(el("p", "Les jetons évités comparent les extraits proposés avec les éléments retenus. La facturation globale figure dans Suivi OpenAI."));
  }
  function breakdown(view, turn) {
    const part = section(view, "Répartition du contexte", true);
    part.append(el("p", "Jetons estimés par catégorie · avant et après sélection.", "ctx-caption"));
    const rows = Object.entries(turn.parts).filter(([, p]) => p.before || p.kept);
    const max = Math.max(1, ...rows.map(([, p]) => p.kept || 0));
    for (const [key, p] of rows.sort((a,b) => (b[1].kept || 0) - (a[1].kept || 0))) {
      const kept = p.kept || 0, before = p.before || 0;
      line(part, labels[key] || key, (before !== kept ? number(before) + " → " : "") + number(kept));
      const bar = el("progress", undefined, "ctx-part");
      bar.setAttribute("aria-label", labels[key] || key);
      bar.max = max;
      bar.value = kept;
      part.append(bar);
    }
    if (turn.events.excluded_messages) part.append(el("p", number(turn.events.excluded_messages) + " messages écartés au contrôle final."));
  }
  function decisions(view, turn, request) {
    const choices = section(view, "Pourquoi ces choix ?");
    const names = {jade_search_memory:"Recherche mémoire", jade_save_memory:"Écriture mémoire",
      jade_web_search:"Recherche web", jade_create_document:"Document", jade_manage_reminders:"Rappels",
      jade_runtime_action:"Capacités de Jade", jade_read_result:"Lecture paginée"};
    choices.append(el("p", "Outils utilisés · " + (turn.tools.map(name => names[name] || name).join(", ") || "Aucun appel observé")));
    if (turn.operations?.length) choices.append(el("p", "Opérations · " + turn.operations.join(", ")));
    for (const item of turn.choices) {
      const card = el("article", undefined, item.selected ? "ctx-pick" : "ctx-skip");
      line(card, item.label || labels[item.group], item.selected ? "Retenu" : "Écarté");
      card.append(el("p", item.reason + (Number.isFinite(item.score) ? " · score " + item.score.toLocaleString("fr-FR") : "")));
      if (item.excerpt) card.append(el("p", item.excerpt, "ctx-excerpt"));
      if (item.signals && Object.keys(item.signals).length) {
        const history = section(card, "Activité avant ce tour");
        for (const days of [1,7,30]) {
          const s = item.signals[days];
          if (s) history.append(el("p", (days === 1 ? "24 h" : days + " j") + " · " +
            [s.loaded + " chargements", s.consulted + " consultations", s.used + " réutilisations probables",
             s.confirmed + " avis utiles", s.rejected + " avis négatifs"].join(" · ")));
        }
      }
      if (Number.isInteger(item.feedback)) {
        const controls = el("div", undefined, "ctx-feedback");
        for (const [title, value] of [["Utile",1],["Peu utile",-1]]) {
          const button = el("button", title);
          button.type = "button";
          button.setAttribute("aria-pressed", String(item.feedback === value));
          button.addEventListener("click", () => request({key:turn.key, ref:item.ref,
            feedback:item.feedback === value ? 0 : value}));
          controls.append(button);
        }
        card.append(controls);
      }
      choices.append(card);
    }
  }
  function render(data, view, select, request) {
    const same = data.turn && view.dataset.key === data.turn.key;
    const opened = same ? [...view.children].map(node => node.open) : [];
    select.replaceChildren();
    view.replaceChildren();
    select.disabled = !data.turn;
    if (!data.turn) return;
    for (const t of data.turns) {
      const option = el("option", title(t));
      option.value = t.key;
      select.append(option);
    }
    select.value = view.dataset.key = data.turn.key;
    totals(view, data.turn, data.counter);
    breakdown(view, data.turn);
    decisions(view, data.turn, request);
    [...view.children].forEach((node, i) => {
      if (typeof opened[i] === "boolean") node.open = opened[i];
    });
  }
  window.JadeContextPanel = {render};
})();
