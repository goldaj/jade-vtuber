package fr.goldaj.jade;

import static fr.goldaj.jade.Ui.*;

import android.app.AlertDialog;
import android.graphics.Typeface;
import android.widget.*;

import org.json.*;

import java.util.*;

/**
 * Remote controls belong to the supervisor; the Python process may be restarting while this panel
 * is visible. Never repeat a POST on a timer.
 */
final class PcPanel {
    private static final String BASE = "/control/api/";
    private final Panels p;
    private final Ui ui;
    private String selected = "", active = "", undo = "", raw = "";
    private int generation, level;
    private boolean operating, refreshing;
    private TextView branch, update, restart, rollback, logs, state, catalog, filter;
    private final ArrayList<String> names = new ArrayList<>();
    private final Runnable tick = () -> refresh(false);

    PcPanel(Panels panels) {
        p = panels;
        ui = p.ui;
    }

    static String shortSha(String value) {
        return value.substring(0, Math.min(8, value.length()));
    }

    void stop() {
        generation++;
        p.host.ui.removeCallbacks(tick);
        refreshing = operating = false;
        names.clear();
        raw = selected = active = undo = "";
    }

    void open() {
        state = ui.label("État du PC…", 16, FG);
        ui.add(p.body, state, 5);
        branch =
                p.button(
                        "Branche…",
                        false,
                        () -> {
                            String[] options = names.toArray(new String[0]);
                            new AlertDialog.Builder(p.a)
                                    .setTitle("Branche à déployer")
                                    .setSingleChoiceItems(
                                            options,
                                            names.indexOf(selected),
                                            (dlg, i) -> {
                                                dlg.dismiss();
                                                selected = options[i];
                                                branch.setText(selected + "   ▾");
                                                refresh(true);
                                            })
                                    .setNegativeButton("Annuler", null)
                                    .show();
                        });
        catalog = ui.label("", 14, MUTED);
        ui.add(p.body, catalog, 6);
        update =
                p.button(
                        "Mettre à jour et relancer",
                        true,
                        () -> run("update", "Mettre à jour vers " + selected + " ?"));
        restart = p.button("Redémarrer Jade", false, () -> run("restart", "Redémarrer Jade ?"));
        rollback =
                p.button(
                        "Revenir à la version précédente",
                        false,
                        () -> run("rollback", "Revenir à " + undo + " ?"));
        visible(rollback, false);
        disable();
        p.button(
                "Actualiser les branches et l’état",
                false,
                () -> {
                    loadCatalog();
                    refresh(true);
                });
        ui.section(p.body, "Journal technique");
        filter =
                p.button(
                        "Tous les messages   ▾",
                        false,
                        () -> {
                            String[] modes = {
                                "Tous les messages", "Avertissements et erreurs", "Erreurs"
                            };
                            new AlertDialog.Builder(p.a)
                                    .setTitle("Afficher")
                                    .setSingleChoiceItems(
                                            modes,
                                            level,
                                            (d, i) -> {
                                                d.dismiss();
                                                level = i;
                                                filter.setText(modes[i] + "   ▾");
                                                filterLogs();
                                            })
                                    .show();
                        });
        logs = ui.label("", 12, FG);
        logs.setTypeface(Typeface.MONOSPACE);
        logs.setTextIsSelectable(true);
        ui.pad(logs, 10, 10);
        logs.setBackground(ui.shape(WHITE, 13));
        ui.add(p.body, logs, 9);
        loadCatalog();
        refresh(true);
    }

    private void disable() {
        for (TextView v : new TextView[] {branch, update, restart, rollback}) enable(v, false);
    }

    private boolean valid(int n) {
        return n == generation && !p.host.closed;
    }

    private void loadCatalog() {
        int n = generation;
        catalog.setText("Récupération des branches…");
        enable(branch, false);
        p.host.api.get(
                BASE + "branches",
                r -> {
                    if (!valid(n)) return;
                    names.clear();
                    JSONArray rows = r.optJSONArray("branches");
                    for (int i = 0; rows != null && i < rows.length(); i++)
                        names.add(rows.optString(i));
                    Collections.sort(names);
                    catalog.setText(
                            names.isEmpty()
                                    ? "Catalogue indisponible. Actualise les branches."
                                    : "tracking_refs".equals(r.optString("source"))
                                            ? "Dernier catalogue récupéré sur le PC."
                                            : names.size() + " branches sur le dépôt.");
                    refresh(true);
                },
                msg -> {
                    if (valid(n)) catalog.setText(msg);
                });
    }

    private void schedule() {
        p.host.ui.removeCallbacks(tick);
        p.host.ui.postDelayed(tick, 4000);
    }

    private void refresh(boolean forced) {
        if (!p.a.foreground) {
            schedule();
            return;
        }
        if (refreshing || operating) return;
        refreshing = true;
        int n = generation;
        p.host.api.get(
                BASE + "status",
                s -> {
                    if (!valid(n)) return;
                    refreshing = false;
                    active = s.optString("branch", "");
                    String phase = s.optString("phase", ""), result = s.optString("result", "");
                    boolean ready =
                            s.optBoolean("pycharm_run") && phase.equals("idle") && !operating;
                    if (!names.contains(selected)) selected = active;
                    String value =
                            (s.optBoolean("running") ? "En marche" : "Arrêtée")
                                    + (s.optBoolean("pycharm_run")
                                            ? " · PyCharm"
                                            : " · PyCharm non connecté")
                                    + "\n"
                                    + active
                                    + " · "
                                    + shortSha(s.optString("sha", ""))
                                    + (s.optBoolean("fallback") ? " · secours actif" : "")
                                    + (phase.equals("idle") ? "" : "\n" + phase);
                    if (!result.isEmpty())
                        value +=
                                "\n"
                                        + data(
                                                        "recovered",
                                                        "Démarrage de secours",
                                                        "rolled_back",
                                                        "Retour effectué",
                                                        "updated",
                                                        "Mise à jour réussie",
                                                        "already_current",
                                                        "Déjà à jour",
                                                        "restarted",
                                                        "Redémarrage effectué",
                                                        "switched",
                                                        "Branche changée",
                                                        "failed",
                                                        "Opération en échec")
                                                .optString(result, result);
                    if (!s.isNull("error") && !s.optString("error").isEmpty())
                        value += "\n" + s.optString("error");
                    text(state, value);
                    text(branch, selected.isEmpty() ? "Branche indisponible" : selected + "   ▾");
                    undo = shortSha(s.optString("rollback_sha", ""));
                    visible(rollback, !undo.isEmpty());
                    text(rollback, "Revenir à " + undo);
                    enable(restart, ready);
                    enable(rollback, ready && !undo.isEmpty());
                    boolean canSwitch =
                            s.optInt("controller_branch_api") == 0
                                    || s.optInt("runner_branch_api") > 0;
                    enable(branch, ready && canSwitch && !names.isEmpty());
                    enable(
                            update,
                            ready
                                    && names.contains(selected)
                                    && (canSwitch || selected.equals(active)));
                    schedule();
                },
                msg -> {
                    if (valid(n)) {
                        disable();
                        refreshing = false;
                        state.setText(msg);
                        schedule();
                    }
                });
        p.host.api.get(
                BASE + "logs",
                r -> {
                    if (!valid(n)) return;
                    String next = r.optString("text", "");
                    if (!next.equals(raw) || forced) {
                        raw = next;
                        filterLogs();
                    }
                },
                msg -> {
                    if (valid(n) && raw.isEmpty()) logs.setText(msg);
                });
    }

    private void filterLogs() {
        StringBuilder lines = new StringBuilder();
        String[] source = raw.split("\n");
        for (int i = source.length - 1; i >= 0; i--) {
            String line = source[i], key = line.toUpperCase(Locale.ROOT);
            if (level == 0
                    || key.contains("ERROR")
                    || key.contains("CRITICAL")
                    || key.contains("EXCEPTION")
                    || key.contains("TRACEBACK")
                    || (level == 1 && key.contains("WARNING"))) lines.append(line).append('\n');
        }
        text(logs, lines.length() == 0 ? "Aucune ligne pour ce filtre." : lines.toString().trim());
    }

    private void run(String op, String question) {
        final String chosen = selected;
        int n = generation;
        p.confirm(
                question,
                "Les échanges audio en cours seront interrompus.",
                () -> {
                    if (!valid(n) || operating) return;
                    operating = true;
                    disable();
                    p.host.live.stop("restart");
                    p.status("Commande en cours…");
                    p.host.api.post(
                            BASE + op,
                            op.equals("update")
                                    ? data("confirm", true, "branch", chosen)
                                    : data("confirm", true),
                            ok -> {
                                if (!valid(n)) return;
                                operating = false;
                                p.status("Commande reçue. Le PC confirme son état ci-dessous.");
                                refresh(true);
                            },
                            msg -> {
                                if (valid(n)) {
                                    operating = false;
                                    p.status(msg);
                                    refresh(true);
                                }
                            });
                });
    }
}
