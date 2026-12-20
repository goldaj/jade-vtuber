package fr.goldaj.jade;

import static fr.goldaj.jade.Ui.*;

import android.view.Gravity;
import android.widget.*;

import fr.goldaj.jade.recette.R;

/** Phone identity is verified by Jade's private service. No credential form. */
final class AccessPage {
    final ScrollView root;
    final TextView message, retry, address, notes;
    final ProgressBar busy;

    AccessPage(JadeActivity a) {
        Ui ui = a.ui;
        LinearLayout shell = ui.col();
        shell.setGravity(Gravity.CENTER);
        ui.pad(shell, 28, 30);
        root = ui.scroll(shell);
        root.setBackgroundColor(PAPER);
        ImageView mark = new ImageView(a);
        mark.setImageResource(R.drawable.jade);
        shell.addView(mark, ui.dp(78), ui.dp(78));
        ui.gap(shell, 15);
        shell.addView(ui.title("Jade", 34));
        message = ui.label("Connexion à Jade…", 16, MUTED);
        message.setGravity(Gravity.CENTER);
        ui.add(shell, message, 14);
        busy = new ProgressBar(a);
        ui.gap(shell, 20);
        shell.addView(busy, ui.dp(36), ui.dp(36));
        retry = ui.action("Se connecter", true, v -> a.reconnect());
        ui.add(shell, retry, 10);
        address = ui.action("Adresse du salon", false, v -> a.address());
        ui.add(shell, address, 12);
        notes =
                ui.action(
                        "Carnet de secours",
                        false,
                        v -> {
                            Panels offline = new Panels(a);
                            android.app.Dialog dialog =
                                    new android.app.Dialog(
                                            a, android.R.style.Theme_Material_Light_NoActionBar);
                            LinearLayout content = ui.col();
                            ui.pad(content, 12, 16);
                            ui.add(
                                    content,
                                    ui.action(
                                            "Revenir à la connexion", false, b -> dialog.dismiss()),
                                    0);
                            ui.weighted(content, offline.view);
                            dialog.setContentView(content);
                            dialog.setOnDismissListener(d -> offline.cancel());
                            dialog.show();
                            offline.show("notes");
                        });
        ui.add(shell, notes, 10);
        waiting("Connexion à Jade…", false);
    }

    void waiting(String label, boolean error) {
        message.setText(label);
        visible(root, true);
        visible(busy, !error);
        visible(retry, error);
        visible(address, error);
        visible(notes, error);
    }

    void connected() {
        visible(root, false);
    }
}
