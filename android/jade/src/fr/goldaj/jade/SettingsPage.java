package fr.goldaj.jade;

import static fr.goldaj.jade.Ui.*;

import android.app.AlertDialog;
import android.view.*;
import android.widget.*;

import fr.goldaj.jade.recette.R;

import org.json.*;

import java.util.*;

final class SettingsPage {
    private final JadeActivity a;
    private final Ui ui;
    private final Map<String, Switch> toggles = new LinkedHashMap<>();
    private final Map<String, TextView> choices = new LinkedHashMap<>();
    private final ScrollView root;
    private final LinearLayout details;
    private final TextView volume, notice, retry, version, sync;
    private final Switch notifications;
    private final SeekBar level;
    private String previous = "";
    private boolean adjusting;

    View view() {
        return root;
    }

    SettingsPage(JadeActivity host) {
        a = host;
        ui = a.ui;
        LinearLayout content = ui.col();
        ui.pad(content, 14, 2);
        root = ui.scroll(content);
        ui.section(content, "Conversation");
        LinearLayout voice = ui.card(content);
        toggle(voice, "live-mode-toggle", "Mode Live");
        toggle(voice, "sound-toggle", "Voix de Jade");
        toggle(voice, "captions-enabled", "Sous-titres");
        volume = ui.label("Amplification", 14, MUTED);
        ui.pad(volume, 10, 4);
        ui.add(voice, volume, 8);
        level = new SeekBar(a);
        level.setMax(100);
        level.setContentDescription("Amplification de la voix");
        level.setOnSeekBarChangeListener(
                new SeekBar.OnSeekBarChangeListener() {
                    public void onStartTrackingTouch(SeekBar s) {
                        adjusting = true;
                    }

                    public void onStopTrackingTouch(SeekBar s) {
                        adjusting = false;
                    }

                    public void onProgressChanged(SeekBar s, int i, boolean user) {
                        volume.setText("Amplification   ·   " + i + " %");
                        if (user) a.session.boost(i);
                    }
                });
        voice.addView(level, MATCH, ui.dp(44));
        notice = ui.label("", 14, MUTED);
        ui.pad(notice, 12, 8);
        ui.add(voice, notice, 0);
        retry = ui.action("Réessayer le Live", false, v -> a.click("live-mode-retry"));
        ui.add(voice, retry, 2);
        ui.section(content, "Apparence");
        LinearLayout display = ui.card(content);
        choose(display, "avatar-model-selector", "Modèle");
        choose(display, "avatar-hairstyle-selector", "Coiffure");
        choose(display, "avatar-outfit-selector", "Tenue");
        toggle(display, "portrait-motion-enabled", "Animations du décor");
        toggle(display, "avatar-shake-enabled", "Réaction aux secousses");
        ui.section(content, "Notifications et diffusion");
        LinearLayout alerts = ui.card(content);
        notifications = toggle(alerts, null, "Rappels sur ce téléphone");
        notifications.setOnClickListener(v -> a.notifications(notifications.isChecked()));
        sync = ui.label("", 13, MUTED);
        ui.pad(sync, 10, 6);
        ui.add(alerts, sync, 0);
        toggle(alerts, "stream-mode-enabled", "Mode Stream");
        ui.section(content, "Suivi et réglages avancés");
        details = ui.card(content);
        ui.section(content, "Application");
        LinearLayout app = ui.card(content);
        version =
                link(
                        app,
                        "Jade pour Android",
                        v -> a.detail("android-package", "Jade pour Android"));
        link(app, "Adresse du salon", v -> a.address());
        link(
                app,
                "Se déconnecter",
                v ->
                        new AlertDialog.Builder(a)
                                .setTitle("Se déconnecter de Jade ?")
                                .setMessage(
                                        "Les alertes seront désactivées. Tu pourras te reconnecter"
                                            + " d’un geste sur ce téléphone.")
                                .setNegativeButton("Garder", null)
                                .setPositiveButton("Déconnecter", (d, i) -> a.forget())
                                .show());
        TextView foot = ui.label("Jade pour Android   ·   " + Installation.VERSION, 13, MUTED);
        foot.setGravity(Gravity.CENTER);
        ui.add(content, foot, 18);
        ui.gap(content, 18);
    }

    private Switch toggle(LinearLayout parent, String name, String text) {
        Switch control = new Switch(a);
        control.setText(text);
        control.setTextSize(15);
        control.setTextColor(FG);
        control.setSwitchPadding(ui.dp(8));
        control.setMinHeight(ui.dp(50));
        ui.pad(control, 10, 5);
        control.setBackground(ui.ink(WHITE, 12));
        control.setSaveEnabled(false);
        if (name != null) {
            toggles.put(name, control);
            control.setOnClickListener(v -> a.click(name));
        }
        ui.add(parent, control, 0);
        return control;
    }

    private TextView link(LinearLayout group, String name, View.OnClickListener action) {
        TextView button = ui.label(name, 15, FG);
        button.setCompoundDrawablesRelativeWithIntrinsicBounds(0, 0, R.drawable.i_arrow, 0);
        button.setGravity(Gravity.CENTER_VERTICAL);
        button.setMinHeight(ui.dp(51));
        ui.pad(button, 10, 8);
        button.setCompoundDrawablePadding(ui.dp(6));
        button.setBackground(ui.ink(WHITE, 12));
        button.setOnClickListener(action);
        button.setFocusable(true);
        ui.add(group, button, 0);
        return button;
    }

    private void choose(LinearLayout parent, String name, String label) {
        TextView button = link(parent, label, v -> a.chooser(name, label));
        button.setTag(label);
        choices.put(name, button);
    }

    void notificationStatus() {
        boolean on = Alerts.enabled(a);
        notifications.setChecked(on);
        String msg = "";
        if (on)
            msg = "Rappels enregistrés sur le téléphone. Synchronisation périodique avec le PC.";
        hint(sync, msg);
    }

    static String selected(JSONObject control) {
        if (control == null) return "";
        String choice = control.optString("value");
        JSONArray values = control.optJSONArray("options");
        for (int i = 0; values != null && i < values.length(); i++) {
            JSONArray item = values.optJSONArray(i);
            if (item != null && choice.equals(item.optString(0))) return item.optString(1);
        }
        return "";
    }

    void render(JSONObject state) {
        JSONObject controls = state.optJSONObject("controls");
        if (controls == null) return;
        for (String name : toggles.keySet()) {
            JSONObject data = controls.optJSONObject(name);
            Switch button = toggles.get(name);
            if (data != null) {
                button.setChecked(data.optBoolean("checked"));
                enable(button, !data.optBoolean("disabled"));
            }
        }
        for (String name : choices.keySet()) {
            TextView button = choices.get(name);
            JSONObject data = controls.optJSONObject(name);
            text(button, button.getTag() + "   ·   " + selected(data));
            enable(button, data != null && !data.optBoolean("disabled"));
            visible(
                    button,
                    (!name.contains("hairstyle") || state.optBoolean("hair"))
                            && (!name.contains("outfit") || state.optBoolean("outfit")));
        }
        visible(retry, state.optBoolean("retry"));
        hint(notice, state.optString("notices"));
        if (!adjusting) level.setProgress(state.optInt("boost"));
        notificationStatus();
        JSONArray panels = state.optJSONArray("panels");
        String remote = state.optString("version");
        visible(version, true);
        text(
                version,
                remote.isEmpty()
                        ? "Version " + Installation.VERSION
                        : Installation.VERSION.equals(remote)
                                ? "Jade " + remote + "   ·   Installée"
                                : "Télécharger Jade " + remote);
        if (panels == null || panels.toString().equals(previous)) return;
        previous = panels.toString();
        details.removeAllViews();
        for (int i = 0; i < panels.length(); i++) {
            JSONArray action = panels.optJSONArray(i);
            String key = action.optString(0), text = action.optString(1);
            if (key.equals("android-package")) continue;
            link(details, text, v -> a.detail(key, text));
        }
    }
}
