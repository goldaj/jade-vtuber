package fr.goldaj.jade;

import static fr.goldaj.jade.Ui.*;

import android.app.AlertDialog;
import android.widget.*;

import org.json.*;

import java.text.NumberFormat;
import java.time.*;
import java.time.format.DateTimeFormatter;
import java.util.*;

/** Explanations, source selection, feedback and read-only PC reports. */
final class Insights {
    private final Panels p;
    private final Ui ui;
    private final NumberFormat fmt = NumberFormat.getIntegerInstance(Locale.FRANCE);
    private static final DateTimeFormatter DATE =
            DateTimeFormatter.ofPattern("d MMM · HH:mm", Locale.FRANCE);
    private static final JSONObject LABELS =
            data(
                    "identity",
                    "Identité",
                    "contract",
                    "Consignes fixes",
                    "supervised",
                    "Apprentissage supervisé",
                    "recent",
                    "N1 · Échanges",
                    "memory",
                    "N2 · Souvenirs",
                    "core",
                    "N3 · Souvenirs centraux",
                    "traits",
                    "Traits",
                    "user",
                    "Demande actuelle",
                    "working",
                    "Synthèse de travail",
                    "tools",
                    "Outils et guides",
                    "results",
                    "Résultats d’outils",
                    "harness",
                    "Décisions du programme",
                    "reasoning",
                    "Raisonnement",
                    "reply",
                    "Réponse",
                    "margin",
                    "Marge");

    Insights(Panels panels) {
        p = panels;
        ui = p.ui;
    }

    static String date(JSONObject item, String key) {
        Object raw = item.opt(key);
        if (item.isNull(key)) return "—";
        try {
            Instant d =
                    raw instanceof Number
                            ? Instant.ofEpochMilli(
                                    (long)
                                            (item.optDouble(key)
                                                    * (item.optDouble(key) < 1e11 ? 1000 : 1)))
                            : OffsetDateTime.parse(raw.toString()).toInstant();
            return DATE.format(d.atZone(ZoneId.systemDefault()));
        } catch (DateTimeException e) {
            return raw.toString();
        }
    }

    private static String label(JSONObject t) {
        String source = t.optString("source").replace("discord_voice", "Discord vocal");
        return date(t, "at") + " · " + source + " · " + t.optString("mode");
    }

    private static JSONObject obj(JSONObject parent, String key) {
        JSONObject data = parent.optJSONObject(key);
        return data == null ? new JSONObject() : data;
    }

    private String value(JSONObject t, String key) {
        return t.isNull(key) ? "—" : fmt.format(t.optLong(key));
    }

    private void bar(String title, long total, long max) {
        p.textLine(title);
        ProgressBar bar = new ProgressBar(p.a, null, android.R.attr.progressBarStyleHorizontal);
        bar.setMax(1000);
        bar.setProgress((int) Math.min(1000, 1000 * total / Math.max(1, max)));
        ui.add(p.body, bar, 4);
    }

    private void gauge(String title, JSONObject row, String used, String limit) {
        bar(
                title + " · " + value(row, used) + " / " + value(row, limit),
                row.optLong(used),
                row.optLong(limit));
    }

    void context(JSONObject request) {
        p.request(
                "/api/context",
                request,
                r -> {
                    if (request.has("feedback")) p.a.notice("Avis enregistré.");
                    p.button("Dernier échange", false, () -> context(data()));
                    JSONObject turn = r.optJSONObject("turn");
                    if (turn == null) {
                        p.textLine("Le premier échange apparaîtra après une discussion avec Jade.");
                        return;
                    }
                    JSONArray turns = r.optJSONArray("turns");
                    if (turns != null && turns.length() > 0) {
                        String[] choices = new String[turns.length()];
                        int index = 0;
                        for (int i = 0; i < choices.length; i++) {
                            choices[i] = label(turns.optJSONObject(i));
                            if (turns.optJSONObject(i)
                                    .optString("key")
                                    .equals(turn.optString("key"))) index = i;
                        }
                        int selected = index;
                        p.button(
                                label(turn) + "  ▾",
                                true,
                                () ->
                                        new AlertDialog.Builder(p.a)
                                                .setTitle("Choisir un échange")
                                                .setSingleChoiceItems(
                                                        choices,
                                                        selected,
                                                        (d, i) -> {
                                                            d.dismiss();
                                                            context(
                                                                    data(
                                                                            "key",
                                                                            turns.optJSONObject(i)
                                                                                    .optString(
                                                                                            "key")));
                                                        })
                                                .setNegativeButton("Annuler", null)
                                                .show());
                    }
                    if (!"ok".equals(turn.optString("status")))
                        p.textLine("Tour interrompu · " + turn.optString("status"));
                    if (turn.optString("mode").equals("live")) {
                        JSONObject live = obj(turn, "native");
                        gauge(
                                "Consignes en octets",
                                live,
                                "instructions_bytes",
                                "instructions_limit");
                        gauge("Historique en octets", live, "input_bytes", "input_limit");
                        p.textLine("Durée observée · " + value(live, "seconds") + " s");
                    } else {
                        gauge("Entrée estimée en jetons", turn, "estimate", "available");
                        p.textLine("Réserve de réponse · " + value(turn, "output_cap") + " jetons");
                        p.textLine("Marge · " + value(turn, "margin") + " jetons");
                    }
                    p.textLine("Jetons évités (estimation) · " + value(turn, "saved"));
                    p.textLine("Préparation · " + value(turn, "timings_ms") + " ms");
                    if (!turn.isNull("cost_usd"))
                        p.textLine("Voix Live estimée · " + turn.optString("cost_usd") + " USD");
                    JSONArray calls = turn.optJSONArray("requests");
                    for (int i = 0; calls != null && i < calls.length(); i++) {
                        JSONObject c = calls.optJSONObject(i);
                        p.textLine(
                                c.optString("model", "Appel")
                                        + " · "
                                        + value(c, "input")
                                        + " en entrée · "
                                        + value(c, "output")
                                        + " en sortie");
                    }
                    ui.section(p.body, "Sélection du contexte");
                    JSONObject parts = obj(turn, "parts");
                    ArrayList<String> keys = new ArrayList<>();
                    parts.keys().forEachRemaining(keys::add);
                    keys.sort(
                            (a, b) ->
                                    Integer.compare(
                                            obj(parts, b).optInt("kept"),
                                            obj(parts, a).optInt("kept")));
                    long max = keys.isEmpty() ? 1 : obj(parts, keys.get(0)).optLong("kept");
                    for (String key : keys) {
                        JSONObject part = obj(parts, key);
                        if (part.optInt("before") + part.optInt("kept") == 0) continue;
                        bar(
                                LABELS.optString(key, key)
                                        + " · "
                                        + value(part, "before")
                                        + " → "
                                        + value(part, "kept"),
                                part.optLong("kept"),
                                max);
                    }
                    JSONArray tools = turn.optJSONArray("tools");
                    if (tools != null && tools.length() > 0) {
                        ui.section(p.body, "Outils utilisés");
                        for (int i = 0; i < tools.length(); i++)
                            p.textLine(tools.optString(i).replace("jade_", "").replace('_', ' '));
                    }
                    JSONArray items = turn.optJSONArray("choices");
                    if (items != null && items.length() > 0)
                        ui.section(p.body, "Pourquoi ces choix ?");
                    for (int i = 0; items != null && i < items.length(); i++) {
                        JSONObject item = items.optJSONObject(i);
                        String group = item.optString("group");
                        LinearLayout row = ui.card(p.body);
                        ui.pad(row, 12, 10);
                        row.addView(
                                ui.title(
                                        item.optString("label", LABELS.optString(group, group))
                                                + (item.optBoolean("selected")
                                                        ? " · retenu"
                                                        : " · écarté"),
                                        16));
                        ui.add(
                                row,
                                ui.label(
                                        item.optString("reason")
                                                + (item.isNull("score")
                                                        ? ""
                                                        : " · " + item.optString("score")),
                                        14,
                                        MUTED),
                                4);
                        if (!item.isNull("excerpt"))
                            ui.add(row, ui.label(item.optString("excerpt"), 15, FG), 8);
                        JSONObject signals = obj(item, "signals");
                        for (String day : new String[] {"1", "7", "30"}) {
                            JSONObject stats = signals.optJSONObject(day);
                            if (stats != null)
                                ui.add(
                                        row,
                                        ui.label(
                                                day
                                                        + " j · "
                                                        + value(stats, "consulted")
                                                        + " consultations · "
                                                        + value(stats, "used")
                                                        + " reprises · "
                                                        + value(stats, "confirmed")
                                                        + " utiles · "
                                                        + value(stats, "rejected")
                                                        + " rejetées",
                                                13,
                                                MUTED),
                                        4);
                        }
                        if (item.isNull("feedback")) continue;
                        LinearLayout actions = ui.row();
                        for (int vote : new int[] {1, -1}) {
                            boolean match = vote == item.optInt("feedback");
                            if (vote < 0) ui.gap(actions, 6);
                            ui.weighted(
                                    actions,
                                    ui.action(
                                            vote == 1 ? "Utile" : "Peu utile",
                                            match,
                                            v -> {
                                                actions.removeAllViews();
                                                context(
                                                        data(
                                                                "key",
                                                                turn.optString("key"),
                                                                "ref",
                                                                item.optString("ref"),
                                                                "feedback",
                                                                match ? 0 : vote));
                                            }));
                        }
                        ui.add(row, actions, 10);
                    }
                });
    }

    private String title(JSONObject row) {
        String state = row.optString("state");
        return (row.optString("plan").equals("report.diagnostic")
                        ? "Diagnostic"
                        : "Mémoire et code")
                + " · "
                + date(row, "updated")
                + " · "
                + data(
                                "queued",
                                "En attente",
                                "running",
                                "En cours",
                                "paused",
                                "En pause",
                                "failed",
                                "Échec",
                                "completed",
                                "Terminé",
                                "succeeded",
                                "Terminé",
                                "cancelled",
                                "Annulé")
                        .optString(state, state);
    }

    void report(String action, String target) {
        p.reset();
        p.request(
                "/api/reports",
                data("action", action, "target", target, "ref", JadeApi.id()),
                r -> {
                    if (!action.equals("read") && !r.isNull("id") && r.isNull("mission")) {
                        report("read", r.optString("id"));
                        return;
                    }
                    JSONArray reports = r.optJSONArray("reports");
                    if (reports != null) {
                        p.button(
                                "Lancer un diagnostic", true, () -> report("launch", "diagnostic"));
                        p.button(
                                "Bilan mémoire et code",
                                false,
                                () -> report("launch", "bilan_local"));
                        ui.section(p.body, "Bilans précédents");
                        if (reports.length() == 0) p.textLine("Aucun bilan pour le moment.");
                        for (int i = 0; i < reports.length(); i++) {
                            JSONObject row = reports.optJSONObject(i);
                            p.button(title(row), false, () -> report("read", row.optString("id")));
                        }
                        return;
                    }
                    JSONObject row = r.optJSONObject("mission");
                    if (row == null) {
                        p.textLine(
                                r.optString("status").equals("capacity")
                                        ? "Tous les créneaux sont occupés."
                                        : "Ce bilan est indisponible.");
                    } else {
                        String id = row.optString("id"), state = row.optString("state");
                        p.textLine(title(row));
                        p.textLine("Étapes confirmées · " + value(row, "next_step"));
                        if (!row.isNull("reason"))
                            p.textLine(row.optString("reason").replace('_', ' '));
                        JSONArray points = r.optJSONArray("checkpoints");
                        for (int i = 0; points != null && i < points.length(); i++)
                            proof(points.optJSONObject(i));
                        if (state.matches("queued|running|paused")) {
                            p.button("Actualiser", false, () -> report("read", id));
                            boolean paused = state.equals("paused");
                            p.button(
                                    paused ? "Reprendre" : "Mettre en pause",
                                    true,
                                    () -> report(paused ? "resume" : "pause", id));
                            p.button(
                                    "Annuler le bilan",
                                    false,
                                    () ->
                                            p.confirm(
                                                    "Annuler ce bilan ?",
                                                    title(row),
                                                    () -> report("cancel", id)));
                        }
                    }
                    p.button("Tous les bilans", false, () -> report("read", ""));
                });
    }

    private void proof(JSONObject point) {
        JSONObject row = obj(point, "result");
        String step = point.optString("step_name");
        ui.section(
                p.body,
                data(
                                "memory_inventory",
                                "Mémoire",
                                "code_inventory",
                                "Code installé",
                                "orchestration",
                                "Conversations",
                                "capabilities",
                                "Composants",
                                "local_state",
                                "Avatar")
                        .optString(step, "Observation"));
        if (row.length() == 0 || row.optString("status").equals("indisponible")) {
            p.textLine("Mesure indisponible.");
            return;
        }
        switch (step) {
            case "memory_inventory":
                p.textLine(
                        value(obj(row, "n1"), "retained")
                                + " échanges · "
                                + value(obj(row, "n2"), "retained")
                                + " souvenirs");
                p.textLine(
                        value(obj(row, "n3"), "person_bound")
                                + " souvenirs relationnels · "
                                + value(obj(row, "n3"), "autobiography")
                                + " personnels");
                break;
            case "code_inventory":
                p.textLine(
                        "Révision "
                                + PcPanel.shortSha(row.optString("revision"))
                                + " · "
                                + value(row, "allowlisted_paths")
                                + " fichiers");
                p.textLine(
                        value(row, "python_files")
                                + " fichiers Python · "
                                + value(row, "documentation_files")
                                + " documents"
                                + (row.optBoolean("possibly_truncated")
                                        ? " · liste partielle"
                                        : ""));
                break;
            case "orchestration":
                p.textLine(
                        value(row, "active")
                                + " en cours · "
                                + value(row, "queued")
                                + " en attente");
                break;
            case "capabilities":
                JSONArray list = row.optJSONArray("components");
                for (int j = 0; list != null && j < list.length(); j++)
                    p.textLine(
                            list.optJSONObject(j).optString("id")
                                    + " · "
                                    + list.optJSONObject(j).optString("status"));
                break;
            case "local_state":
                JSONObject body = obj(row, "body");
                p.textLine(
                        body.optString("status").equals("rapporté")
                                ? (body.optBoolean("visible") ? "Visible" : "Masqué")
                                        + " il y a "
                                        + value(body, "age_seconds")
                                        + " s"
                                : "Aucun état récent unique.");
                break;
        }
    }
}
