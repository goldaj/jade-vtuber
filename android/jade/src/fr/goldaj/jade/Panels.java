package fr.goldaj.jade;

import static fr.goldaj.jade.Ui.*;

import android.app.AlertDialog;
import android.content.*;
import android.text.InputType;
import android.widget.*;

import org.json.*;

import java.util.*;
import java.util.function.Consumer;

/** A detail owns its own requests. A late reply cannot replace another page. */
final class Panels {
    final JadeActivity a;
    final JadeSession host;
    final Ui ui;
    final ScrollView view;
    final LinearLayout body;
    private final TextView message;
    private String name = "";
    private int request;
    private final Insights insights;
    private final PcPanel pc;
    private final Notebook notes;

    Panels(JadeActivity a) {
        this.a = a;
        ui = a.ui;
        host = a.session;
        LinearLayout content = ui.col();
        ui.pad(content, 15, 12);
        message = ui.label("", 15, MUTED);
        ui.add(content, message, 0);
        body = ui.col();
        ui.add(content, body, 0);
        view = ui.scroll(content);
        insights = new Insights(this);
        pc = new PcPanel(this);
        notes = new Notebook(this);
    }

    void cancel() {
        request++;
        name = "";
        pc.stop();
        notes.stop();
        host.weather.change = () -> {};
        body.removeAllViews();
    }

    void show(String key) {
        cancel();
        name = key;
        reset();
        switch (key) {
            case "weather":
                weather();
                break;
            case "discord":
                discord(null);
                break;
            case "billing":
                billing(false);
                break;
            case "link":
                link();
                break;
            case "context":
                insights.context(data());
                break;
            case "reports":
                insights.report("read", "");
                break;
            case "branches":
                pc.open();
                break;
            case "android-package":
                version();
                break;
            case "notes":
                notes.open();
                break;
            default:
                error("Ce réglage est indisponible.");
        }
    }

    void reset() {
        body.removeAllViews();
        status("");
        view.scrollTo(0, 0);
    }

    void status(String value) {
        message.setTextColor(MUTED);
        hint(message, value);
    }

    boolean current(int n) {
        return n == request && !host.closed && !name.isEmpty();
    }

    int begin() {
        status("Chargement…");
        return ++request;
    }

    void error(String msg) {
        reset();
        message.setTextColor(RED);
        hint(message, msg);
        button("Réessayer", true, () -> show(name));
    }

    void request(String path, JSONObject value, Consumer<JSONObject> ok) {
        int n = begin();
        host.api.async(
                () -> host.api.json(path, value),
                r -> {
                    if (current(n)) {
                        reset();
                        ok.accept(r);
                    }
                },
                m -> {
                    if (current(n)) error(m);
                });
    }

    TextView button(String title, boolean strong, Runnable click) {
        TextView b = ui.action(title, strong, v -> click.run());
        ui.add(body, b, 9);
        return b;
    }

    void textLine(String value) {
        if (!value.isEmpty()) {
            TextView t = ui.label(value, 15, FG);
            t.setTextIsSelectable(true);
            ui.add(body, t, 8);
        }
    }

    void metric(String title, String value) {
        LinearLayout box = ui.card(body);
        ui.pad(box, 14, 12);
        box.addView(ui.label(title, 14, MUTED));
        ui.add(box, ui.title(value, 22), 3);
    }

    Switch toggle(String text, boolean on, Consumer<Boolean> action) {
        Switch sw = new Switch(a);
        sw.setText(text);
        sw.setTextSize(15);
        sw.setTextColor(FG);
        sw.setChecked(on);
        sw.setMinHeight(ui.dp(54));
        sw.setBackground(ui.ink(WHITE, 16));
        ui.pad(sw, 12, 8);
        sw.setOnClickListener(v -> action.accept(sw.isChecked()));
        ui.add(body, sw, 8);
        return sw;
    }

    void confirm(String what, String detail, Runnable yes) {
        new AlertDialog.Builder(a)
                .setTitle(what)
                .setMessage(detail)
                .setNegativeButton("Annuler", null)
                .setPositiveButton("Confirmer", (d, i) -> yes.run())
                .show();
    }

    private void weather() {
        Weather w = host.weather;
        Switch enabled = toggle("Météo du décor", w.enabled(), w::enable);
        TextView state = ui.label(w.status, 16, GREEN);
        ui.add(body, state, 12);
        w.change =
                () -> {
                    enabled.setChecked(w.enabled());
                    state.setText(w.status);
                };
        button("Utiliser ma position", true, () -> w.select(null));
        button(
                "Actualiser la météo",
                false,
                () -> {
                    if (!w.enabled()) w.enable(true);
                    else w.refresh(true);
                });
        ui.section(body, "Choisir une ville");
        EditText query = ui.field("Ville ou commune", 100);
        query.setSingleLine(true);
        ui.add(body, query, 6);
        LinearLayout choices = ui.col();
        TextView search =
                button(
                        "Rechercher",
                        false,
                        () -> {
                            String city = query.getText().toString().trim();
                            if (city.length() < 2) {
                                query.setError("Précise le nom de la ville.");
                                return;
                            }
                            a.keyboardOff();
                            choices.removeAllViews();
                            int n = begin();
                            host.api.post(
                                    Weather.PATH,
                                    data("action", "search", "query", city),
                                    r -> {
                                        if (!current(n)) return;
                                        JSONArray places = r.optJSONArray("places");
                                        status("");
                                        if (places == null || places.length() == 0) {
                                            choices.addView(
                                                    ui.label(
                                                            "Aucun résultat. Essaie une ville"
                                                                    + " proche.",
                                                            15,
                                                            MUTED));
                                            return;
                                        }
                                        for (int i = 0; i < places.length(); i++) {
                                            JSONObject entry = places.optJSONObject(i);
                                            if (entry == null
                                                    || entry.isNull("latitude")
                                                    || entry.isNull("longitude")) continue;
                                            ui.add(
                                                    choices,
                                                    ui.action(
                                                            entry.optString("label", "Cette ville"),
                                                            false,
                                                            v -> {
                                                                choices.removeAllViews();
                                                                query.setText("");
                                                                w.select(entry);
                                                            }),
                                                    6);
                                        }
                                    },
                                    m -> {
                                        if (current(n)) status(m);
                                    });
                        });
        query.setImeOptions(android.view.inputmethod.EditorInfo.IME_ACTION_SEARCH);
        query.setOnEditorActionListener(
                (v, act, e) -> {
                    if (e == null
                            || e.getAction() == android.view.KeyEvent.ACTION_DOWN
                                    && e.getRepeatCount() == 0) search.performClick();
                    return true;
                });
        ui.add(body, choices, 8);
    }

    private void discord(Boolean on) {
        if (on != null) reset();
        request(
                "/api/discord/live",
                on == null ? null : data("enabled", on),
                r -> {
                    if (!r.has("enabled")) {
                        error("Suivi Discord indisponible.");
                        return;
                    }
                    boolean enabled = r.optBoolean("enabled");
                    metric(
                            "GPT-Live ce mois-ci",
                            r.isNull("minutes")
                                    ? "Indisponible"
                                    : String.format(
                                            Locale.FRANCE, "%,.1f min", r.optDouble("minutes")));
                    if (r.optBoolean("partial")) textLine("Relevé partiel pour ce mois.");
                    toggle("Activer GPT-Live sur Discord", enabled, this::discord);
                    JSONObject voice = r.optJSONObject("voice");
                    if (!enabled) textLine("GPT-Live désactivé sur Discord.");
                    else if (voice != null) {
                        String state = voice.optString("state");
                        textLine(
                                state.equals("active")
                                        ? "Session GPT-Live en cours."
                                        : state.equals("ready")
                                                ? "Prêt pour le prochain échange."
                                                : state.equals("offline")
                                                        ? "Vocal Discord déconnecté."
                                                        : state.equals("stream")
                                                                ? "En pause pendant le stream."
                                                                : "Voix classique. "
                                                                        + voice.optString(
                                                                                        "reason",
                                                                                        "")
                                                                                .replace('_', ' '));
                    }
                    button("Actualiser", false, () -> discord(null));
                });
    }

    private String costs(JSONObject entry) {
        if (entry == null) return "Indisponible";
        ArrayList<String> values = new ArrayList<>();
        for (Iterator<String> it = entry.keys(); it.hasNext(); ) {
            String key = it.next();
            values.add(entry.optString(key) + " " + key.toUpperCase(Locale.ROOT));
        }
        return values.isEmpty() ? "0" : String.join(" · ", values);
    }

    private void billing(boolean refresh) {
        request(
                "/api/billing",
                data("refresh", refresh),
                r -> {
                    metric("Aujourd’hui", costs(r.optJSONObject("today")));
                    metric("Ce mois-ci", costs(r.optJSONObject("month")));
                    if (!r.isNull("checked_at"))
                        textLine("Relevé du " + Insights.date(r, "checked_at"));
                    if (!"ok".equals(r.optString("status")))
                        textLine(
                                "stale".equals(r.optString("status"))
                                        ? "Dernier relevé connu. L’actualisation a échoué."
                                        : "Le PC ne peut pas obtenir les dépenses pour le moment.");
                    button("Actualiser les dépenses", true, () -> billing(true));
                });
    }

    private void link() {
        request(
                "/api/android/info",
                null,
                r -> {
                    JSONObject accounts = r.optJSONObject("linked_accounts");
                    if (accounts == null) {
                        textLine("État des comptes indisponible sur le PC.");
                    } else {
                        int discord = accounts.optInt("discord");
                        int twitch = accounts.optInt("twitch");
                        metric("Discord", accountLabel(discord));
                        metric("Twitch", accountLabel(twitch));
                        if (discord > 0)
                            textLine(
                                    "Jade te reconnaît aussi sur Discord, à l’écrit et en vocal. La"
                                            + " liaison est conservée sur le PC.");
                        if (discord + twitch == 0) {
                            linkForm();
                            return;
                        }
                    }
                    button(
                            "Associer un autre compte",
                            false,
                            () -> {
                                reset();
                                linkForm();
                            });
                });
    }

    private static String accountLabel(int count) {
        return count == 0 ? "Non associé" : count == 1 ? "Associé" : count + " comptes associés";
    }

    private void linkForm() {
        textLine("Partage ta mémoire avec Jade sur Discord ou Twitch.");
        EditText field = ui.field("Identifiant numérique du compte", 25);
        field.setInputType(InputType.TYPE_CLASS_NUMBER);
        TextView platform = button("Discord  ▾", false, () -> {});
        String[] platforms = {"Discord", "Twitch"};
        int[] selected = {0};
        platform.setOnClickListener(
                v ->
                        new AlertDialog.Builder(a)
                                .setTitle("Plateforme")
                                .setSingleChoiceItems(
                                        platforms,
                                        selected[0],
                                        (d, i) -> {
                                            selected[0] = i;
                                            platform.setText(platforms[i] + "  ▾");
                                            d.dismiss();
                                        })
                                .show());
        ui.add(body, field, 9);
        TextView submit = button("Préparer la liaison", true, () -> {});
        submit.setOnClickListener(
                v -> {
                    String number = field.getText().toString().trim();
                    if (!number.matches("[1-9][0-9]{0,24}")) {
                        field.setError("Identifiant numérique attendu.");
                        return;
                    }
                    enable(submit, false);
                    a.keyboardOff();
                    String where = platforms[selected[0]];
                    request(
                            "/api/link",
                            data("platform", where.toLowerCase(Locale.ROOT), "account_id", number),
                            r -> {
                                String code = r.optString("code");
                                if (!code.startsWith("v1.")) {
                                    error("Le PC n’a pas préparé de liaison.");
                                    return;
                                }
                                String command = "!jade-memoire confirmer " + code;
                                textLine(
                                        "Envoie la commande à Jade depuis le compte "
                                                + where
                                                + " à associer.");
                                textLine(command);
                                button(
                                        "Copier la commande",
                                        true,
                                        () -> {
                                            a.getSystemService(ClipboardManager.class)
                                                    .setPrimaryClip(
                                                            ClipData.newPlainText("Jade", command));
                                            a.notice("Commande copiée.");
                                        });
                                button("Vérifier la liaison", false, () -> show("link"));
                            });
                });
    }

    private void version() {
        updateVersion();
        a.updates.check(true);
    }

    boolean updating() {
        return name.equals("android-package");
    }

    void updateVersion() {
        if (!updating()) return;
        AppUpdates updates = a.updates;
        UpdatePackage next = updates.offer();
        // Keep the layout and scroll position stable while the progress label changes.
        if (updates.busy() && body.getChildCount() != 0 && Boolean.TRUE.equals(body.getTag())) {
            status(updates.message());
            return;
        }
        reset();
        body.setTag(updates.busy());
        metric("Version installée", "Jade " + Installation.VERSION);
        status(updates.message());
        if (updates.busy()) {
            textLine("Jade vérifie le fichier avant de demander l’installation à Android.");
            return;
        }
        if (updates.available()) {
            button("Installer Jade " + next.version, true, updates::install);
            textLine("En installant maintenant, tu devras peut-être confirmer et rouvrir Jade.");
        } else if (next != null) {
            textLine("Jade est à jour.");
        } else if (updates.message().isEmpty()) {
            textLine("Le PC ne propose pas encore de paquet Android.");
        }
        if (android.os.Build.VERSION.SDK_INT >= 31) {
            toggle("Mises à jour automatiques", updates.automatic(), updates::automatic);
            textLine(
                    "Sur un réseau non limité, Jade prépare la mise à jour au repos sur l’accueil."
                        + " Elle l’installe quand tu passes à une autre application.");
        }
        if (!updates.trusted()) {
            textLine(
                    "Pour installer depuis Jade, autorise cette source dans les réglages Android.");
            if (!updates.available()) button("Autoriser Jade", false, updates::allow);
        }
        button("Rechercher une mise à jour", false, () -> updates.check(true));
        if (next != null && (updates.available() || Installation.VERSION.equals(next.version))) {
            button(
                    "Enregistrer une copie de Jade " + next.version,
                    false,
                    () -> {
                        int n = begin();
                        status("Enregistrement de Jade…");
                        a.files.packageFile(
                                host.api,
                                next.digest,
                                next.version,
                                err -> {
                                    if (current(n)) status(err);
                                });
                    });
        }
    }
}
