// Manual refresh only. Render the committed receipts without loading dialogue content.
const states = {queued:"En attente",running:"En cours",paused:"En pause",
  succeeded:"Terminé",cancelled:"Annulé",failed:"Échec",unknown:"État incertain"};
const format = date => Number.isFinite(date) ? new Date(date*1000).toLocaleString("fr-FR",
  {day:"numeric",month:"short",hour:"2-digit",minute:"2-digit"}) : "";
const name = plan => plan === "report.diagnostic" ? "Diagnostic" : "Mémoire et code";
const node = (tag,text,parent) => {
  const part = document.createElement(tag);
  part.textContent = text;
  parent.appendChild(part);
  return part;
};

function evidence(checkpoint, view) {
  const {step_name:step, result:data} = checkpoint;
  const section = node("div","",view);
  section.className = "report-proof";
  const label = {memory_inventory:"Mémoire", code_inventory:"Code installé",
    orchestration:"Conversations", capabilities:"Composants", local_state:"Avatar"};
  node("strong",label[step] || "Observation",section);
  if (!data || data.status === "indisponible") {
    node("p","Mesure indisponible.",section);
  } else if (step === "memory_inventory") {
    node("p",data.n1.retained + " échanges récents · " + data.n2.retained + " souvenirs ordinaires",section);
    node("p",data.n3.person_bound + " souvenirs relationnels · " + data.n3.autobiography + " souvenirs propres à Jade",section);
  } else if (step === "code_inventory") {
    node("p","Révision " + data.revision.slice(0,9) + " · " + data.allowlisted_paths + " fichiers consultables",section);
    node("p", data.python_files + " fichiers Python · " + data.documentation_files + " documents" +
      (data.possibly_truncated ? " · liste partielle" : ""),section);
  } else if (step === "orchestration") {
    node("p",data.active + " en cours · " + data.queued + " en attente",section);
  } else if (step === "capabilities") {
    const group = node("details","",section);
    node("summary",data.components.length + " composants observés",group);
    for(const entry of data.components) node("p",entry.id + " · " + entry.status,group);
  } else if (step === "local_state") {
    node("p",data.body?.status === "rapporté" ?
      (data.body.visible ? "Visible" : "Masqué") + " selon l’application · " + data.body.age_seconds + " s avant le bilan" :
      data.body?.status === "ambigu" ? "Plusieurs applications actives." : "Aucun état récent communiqué.",section);
  }
}

export function renderReport(data, view, request) {
  view.replaceChildren();
  function button(label, action, target = "") {
    const control = node("button",label,view);
    control.type = "button";
    control.addEventListener("click",()=>request(action,target));
  }
  if (Array.isArray(data.reports)) {
    if (!data.reports.length) node("p","Aucun bilan pour le moment.",view);
    for (const row of data.reports) {
      button(name(row.plan) + " · " + format(row.updated) + " · " + (states[row.state] || "À vérifier"),"read",row.id);
    }
    return;
  }
  const row = data.mission;
  if (row) {
    node("strong",name(row.plan) + " · " + (states[row.state] || "À vérifier"),view);
    node("p",format(row.updated) + " · " + row.next_step + (row.next_step > 1 ? " étapes confirmées" : " étape confirmée"),view);
    if (row.reason === "restart_requires_resume") node("p","Interruption au redémarrage. Reprise manuelle.",view);
    if (row.reason === "timeout") node("p","La dernière étape a pris trop de temps. Tu peux relancer le bilan.",view);
    if (row.reason === "deadline") node("p","Délai expiré. Tu peux lancer un nouveau bilan.",view);
    for (const point of data.checkpoints || []) evidence(point,view);
    if (["queued","running","paused"].includes(row.state)) {
      button("Actualiser","read",row.id);
      if (row.state === "paused") button("Reprendre","resume",row.id);
      else button("Mettre en pause","pause",row.id);
      button("Annuler","cancel",row.id);
    }
  } else {
    node("p",data.status === "capacity" ? "Les bilans en attente occupent toutes les places." :
      "Ce bilan est indisponible. Vérifie que le compte est associé.",view);
  }
  button("Tous les bilans","read");
}
