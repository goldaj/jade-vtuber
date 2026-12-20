package fr.goldaj.jade;

import static fr.goldaj.jade.Ui.*;

import android.app.*;
import android.view.*;
import android.widget.*;

import org.json.*;

import java.time.*;
import java.time.format.DateTimeFormatter;
import java.util.*;

final class ReminderPage {
    private final JadeActivity a;
    private final Ui ui;
    final ScrollView root;
    final LinearLayout rows;
    final TextView status, create, refresh;
    private String highlight = "";
    private boolean pending;
    private final DateTimeFormatter format =
            DateTimeFormatter.ofPattern("EEE d MMM · HH:mm", Locale.FRANCE);

    ReminderPage(JadeActivity activity) {
        a = activity;
        ui = a.ui;
        LinearLayout body = ui.col();
        ui.pad(body, 14, 6);
        root = ui.scroll(body);
        LinearLayout tools = ui.row();
        create = ui.action("Créer un rappel", true, v -> add("", null));
        refresh = ui.action("Actualiser", false, v -> load());
        ui.weighted(tools, create);
        ui.gap(tools, 6);
        ui.weighted(tools, refresh);
        ui.add(body, tools, 4);
        status = ui.label("", 14, MUTED);
        ui.add(body, status, 8);
        rows = ui.col();
        ui.add(body, rows, 0);
    }

    void load() {
        if (!pending) a.session.reminders("list", null, null, null);
    }

    void open(String id) {
        highlight = id;
        load();
    }

    void change(String action, String id, String title, Instant due) {
        if (pending) return;
        pending = true;
        hint(status, "Enregistrement…");
        a.session.reminders(action, id, title, due == null ? null : due.toString());
    }

    void failed(String reason) {
        pending = false;
        hint(status, reason);
    }

    void add(String draft, String when) {
        LinearLayout fields = ui.col();
        ui.pad(fields, 20, 8);
        EditText title = ui.field("Que dois-je te rappeler ?", 180);
        title.setText(draft);
        ui.add(fields, title, 4);
        LocalDateTime[] stamp = {LocalDateTime.now().plusMinutes(15).withSecond(0).withNano(0)};
        try {
            if (when != null) stamp[0] = LocalDateTime.parse(when);
        } catch (DateTimeException ignored) {
        }
        TextView date = ui.action("", false, null), hour = ui.action("", false, null);
        Runnable showDate =
                () -> {
                    date.setText(
                            stamp[0].format(
                                    DateTimeFormatter.ofPattern(
                                            "EEEE d MMMM yyyy", Locale.FRANCE)));
                    hour.setText(stamp[0].format(DateTimeFormatter.ofPattern("HH:mm")));
                };
        date.setOnClickListener(
                v -> {
                    LocalDateTime t = stamp[0];
                    new DatePickerDialog(
                                    a,
                                    (p, y, m, d) -> {
                                        stamp[0] =
                                                LocalDateTime.of(
                                                        LocalDate.of(y, m + 1, d),
                                                        stamp[0].toLocalTime());
                                        showDate.run();
                                    },
                                    t.getYear(),
                                    t.getMonthValue() - 1,
                                    t.getDayOfMonth())
                            .show();
                });
        hour.setOnClickListener(
                v ->
                        new TimePickerDialog(
                                        a,
                                        (p, h, m) -> {
                                            stamp[0] = stamp[0].withHour(h).withMinute(m);
                                            showDate.run();
                                        },
                                        stamp[0].getHour(),
                                        stamp[0].getMinute(),
                                        true)
                                .show());
        showDate.run();
        ui.add(fields, date, 12);
        ui.add(fields, hour, 6);
        AlertDialog dialog =
                new AlertDialog.Builder(a)
                        .setTitle("Nouveau rappel")
                        .setView(fields)
                        .setNegativeButton("Annuler", null)
                        .setPositiveButton("Enregistrer", null)
                        .create();
        dialog.show();
        dialog.getButton(AlertDialog.BUTTON_POSITIVE)
                .setOnClickListener(
                        v -> {
                            String value = title.getText().toString().trim();
                            Instant time = stamp[0].atZone(ZoneId.systemDefault()).toInstant();
                            if (value.isEmpty()) {
                                title.setError("Ajoute un titre.");
                                return;
                            }
                            if (!time.isAfter(Instant.now())) {
                                a.notice("Choisis un moment à venir.");
                                return;
                            }
                            change("create", null, value, time);
                            dialog.dismiss();
                        });
    }

    void show(JSONArray items) {
        if (items == null) {
            failed("Liste des rappels indisponible.");
            return;
        }
        pending = false;
        rows.removeAllViews();
        hint(status, items.length() == 0 ? "Aucun rappel à venir." : "");
        for (int i = 0; i < items.length(); i++) {
            JSONObject row = items.optJSONObject(i);
            String id = row.optString("id"), title = row.optString("title");
            boolean sent = row.optString("state").equals("sent");
            boolean discord = row.optString("destination").equals("discord");
            LinearLayout card = ui.card(rows);
            ui.pad(card, 14, 12);
            card.addView(ui.title(title, 19));
            String when =
                    format.format(
                            Instant.ofEpochSecond(row.optLong("due_at"))
                                    .atZone(ZoneId.systemDefault()));
            ui.add(
                    card,
                    ui.label(
                            when
                                    + (discord ? " · Discord" : " · Mobile")
                                    + (sent ? " · À confirmer" : ""),
                            13,
                            MUTED),
                    3);
            LinearLayout buttons = ui.row();
            if (sent)
                ui.weighted(buttons, ui.action("OK", true, v -> change("ack", id, null, null)));
            else {
                ui.weighted(
                        buttons,
                        ui.action(
                                "+ 10 min",
                                false,
                                v -> change("update", id, null, Instant.now().plusSeconds(600))));
                ui.gap(buttons, 6);
                ui.weighted(
                        buttons,
                        ui.action(
                                "Annuler",
                                false,
                                v ->
                                        new AlertDialog.Builder(a)
                                                .setTitle("Annuler le rappel ?")
                                                .setMessage(title)
                                                .setNegativeButton("Garder", null)
                                                .setPositiveButton(
                                                        "Annuler le rappel",
                                                        (d, j) -> change("cancel", id, null, null))
                                                .show()));
            }
            if (buttons.getChildCount() > 0) ui.add(card, buttons, 10);
            if (id.equals(highlight)) {
                card.setBackground(ui.edge(PALE, 18));
                root.post(() -> root.smoothScrollTo(0, rows.getTop() + card.getTop()));
            }
        }
    }
}
