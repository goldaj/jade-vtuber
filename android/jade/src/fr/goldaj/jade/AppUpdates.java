package fr.goldaj.jade;

import android.content.*;
import android.content.pm.PackageInstaller;
import android.net.ConnectivityManager;
import android.net.Uri;
import android.os.*;
import android.provider.Settings;

import org.json.JSONObject;

/**
 * One update at a time for the installed application. UI and installer callbacks run on the main
 * looper. Downloads, signature checks and staging use the IO pool. Never launch a dialog or replace
 * Jade during AR, an edit or a voice session.
 */
final class AppUpdates {
    static final int SETTINGS = 94;
    private static final String AUTO = "autoUpdate", SESSION = "installSession";
    private static final String PENDING = "installDigest", MANUAL = "confirmDigest";
    private static AppUpdates instance;

    static AppUpdates get(Context c) {
        if (instance == null) instance = new AppUpdates(c.getApplicationContext());
        return instance;
    }

    private final Context app;
    private final SharedPreferences prefs;
    private final Handler main = new Handler(Looper.getMainLooper());
    private final Runnable idle = this::consider;
    private JadeActivity screen;
    private UpdatePackage offer, afterSettings;
    private String origin = "", attempted = "", later = "";
    private String status = "";
    private long checked, nextAutomatic;
    private int percent = -1;
    private boolean checking, installing, returning;
    private int prepared = -1;
    private boolean background;
    private volatile boolean cancelled;

    private AppUpdates(Context app) {
        this.app = app;
        prefs = DeviceAccess.prefs(app);
        ApkInstaller.recover(app);
    }

    UpdatePackage offer() {
        return offer;
    }

    boolean available() {
        return offer != null && offer.newer(Installation.VERSION);
    }

    boolean automatic() {
        return prefs.getBoolean(AUTO, true);
    }

    boolean busy() {
        return installing || percent >= 0;
    }

    boolean trusted() {
        try {
            return app.getPackageManager().canRequestPackageInstalls();
        } catch (RuntimeException unavailable) {
            return false;
        }
    }

    private boolean manualOnly() {
        return offer != null && offer.digest.equals(prefs.getString(MANUAL, ""));
    }

    String message() {
        if (prepared >= 0)
            return "Jade "
                    + offer.version
                    + " est prête. L’installation se fera en quittant l’accueil.";
        if (!busy() && status.isEmpty() && manualOnly())
            return "Android demande ta confirmation pour cette mise à jour.";
        return percent < 0
                ? status
                : percent < 100
                        ? "Téléchargement de Jade · " + percent + " %"
                        : "Vérification et préparation de Jade…";
    }

    void automatic(boolean enabled) {
        prefs.edit().putBoolean(AUTO, enabled).apply();
        if (!enabled) discardPrepared();
        else {
            later = attempted = "";
            if (!trusted()) {
                permission(null);
                return;
            }
        }
        changed();
        schedule();
    }

    void resume(JadeActivity a) {
        screen = a;
        background = false;
        if (!origin.equals(DeviceAccess.base(app))) reset();
        changed();
        if (a.connected) check(false);
        focused(a);
        schedule();
    }

    void pause(JadeActivity a) {
        if (screen == a) screen = null;
        main.removeCallbacks(idle);
    }

    // A full APK replacement ends the UI process. Automatic installs commit
    // only when the user has naturally left a quiet home screen. Never open
    // the Android confirmation activity from a background receiver.
    void stopped(JadeActivity a) {
        background = screen == null && !a.isChangingConfigurations() && a.quietHome();
        if (background && prepared >= 0 && automatic() && trusted()) commit(prepared);
    }

    static void replaced(Context c) {
        DeviceAccess.prefs(c).edit().remove(SESSION).remove(PENDING).remove(MANUAL).apply();
        ApkInstaller.clean(c, "");
    }

    private void discardPrepared() {
        ApkInstaller.discard(app, prepared);
        prepared = -1;
    }

    void reset() {
        main.removeCallbacks(idle);
        checking = returning = background = false;
        cancelled = true;
        discardPrepared();
        afterSettings = offer = null;
        checked = 0;
        status = later = attempted = origin = "";
    }

    void announced(JadeActivity a, JSONObject info) {
        if (a.session == null || !a.session.api.origin.equals(DeviceAccess.base(app))) return;
        checked = SystemClock.elapsedRealtime();
        origin = a.session.api.origin;
        checking = false;
        if (busy()) return;
        UpdatePackage next =
                UpdatePackage.from(info.optString("version"), info.optString("digest"));
        if (next == null
                || offer == null
                || !next.digest.equals(offer.digest)
                || !next.version.equals(offer.version)) {
            discardPrepared();
            status = attempted = later = "";
            nextAutomatic = checked + 12000;
        }
        offer = next;
        changed();
        schedule();
    }

    void check(boolean explicit) {
        if (screen == null || !screen.connected || checking || busy()) return;
        if (!explicit && checked != 0 && SystemClock.elapsedRealtime() - checked < 30 * 60 * 1000L)
            return;
        JadeActivity a = screen;
        JadeSession session = a.session;
        checking = true;
        if (explicit) {
            status = "Vérification sur le PC…";
            changed();
        }
        session.api.get(
                "/api/android/info",
                info -> {
                    if (session != a.session) return;
                    if (explicit && !busy()) status = "";
                    announced(a, info);
                },
                error -> {
                    if (session != a.session) return;
                    checking = false;
                    checked = SystemClock.elapsedRealtime();
                    if (explicit) {
                        status = error;
                        changed();
                    }
                });
    }

    boolean banner() {
        return available() && !later.equals(offer.digest);
    }

    String bannerLabel() {
        if (prepared >= 0) return "Jade " + offer.version + " prête · Installer";
        if (busy()) return message();
        if (manualOnly()) return "Jade " + offer.version + " · Confirmer";
        if (!status.isEmpty()) return "Jade " + offer.version + " · Voir le détail";
        return "Jade " + offer.version + " disponible";
    }

    void later() {
        if (offer == null || installing) return;
        status = "";
        later = offer.digest;
        cancelled = true;
        discardPrepared();
        main.removeCallbacks(idle);
        changed();
    }

    private boolean unmetered() {
        try {
            ConnectivityManager network = app.getSystemService(ConnectivityManager.class);
            return network != null
                    && network.getActiveNetwork() != null
                    && !network.isActiveNetworkMetered();
        } catch (SecurityException unavailable) {
            return false;
        }
    }

    private void changed() {
        if (screen != null && screen.connected) screen.updateChanged();
    }

    private void schedule() {
        main.removeCallbacks(idle);
        if (screen != null
                && !busy()
                && banner()
                && automatic()
                && !manualOnly()
                && Build.VERSION.SDK_INT >= 31
                && !attempted.equals(offer.digest)) {
            main.postDelayed(idle, Math.max(1000, nextAutomatic - SystemClock.elapsedRealtime()));
        }
    }

    void interaction() {
        nextAutomatic = SystemClock.elapsedRealtime() + 12000;
        schedule();
    }

    private void consider() {
        if (screen == null || busy()) return;
        if (!banner()
                || manualOnly()
                || !automatic()
                || Build.VERSION.SDK_INT < 31
                || attempted.equals(offer.digest)
                || !trusted()) return;
        if (screen.canUpdate(true) && unmetered()) begin(true);
        else main.postDelayed(idle, 15000);
    }

    void install() {
        if (screen == null || busy()) return;
        if (!screen.canUpdate(false)) {
            screen.notice("Termine la conversation ou le brouillon avant de mettre Jade à jour.");
            return;
        }
        if (!available()) return;
        later = "";
        if (!trusted()) permission(offer);
        else if (prepared >= 0) commit(prepared);
        else begin(false);
    }

    void allow() {
        permission(null);
    }

    private void permission(UpdatePackage requested) {
        if (screen == null) return;
        afterSettings = requested;
        if (requested != null) attempted = requested.digest;
        status = "Autorise Jade comme source d’installation, puis reviens ici.";
        changed();
        try {
            screen.startActivityForResult(
                    new Intent(
                            Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,
                            Uri.parse("package:" + app.getPackageName())),
                    SETTINGS);
        } catch (ActivityNotFoundException | SecurityException unavailable) {
            afterSettings = null;
            status =
                    "Dans les réglages Android, autorise l’installation d’applications depuis"
                        + " Jade.";
            changed();
        }
    }

    void returned(JadeActivity a) {
        returning = true;
        focused(a);
    }

    void focused(JadeActivity a) {
        if (!returning || screen != a || !a.hasWindowFocus()) return;
        returning = false;
        UpdatePackage pending = afterSettings;
        afterSettings = null;
        // Xiaomi and AOSP can disagree on resultCode. Read the actual granted access.
        boolean granted = trusted();
        status = granted ? "" : "Autorisation refusée. Tu peux réessayer ici.";
        changed();
        if (granted && pending != null && available() && pending.digest.equals(offer.digest))
            install();
        else schedule();
    }

    private void begin(boolean auto) {
        if (screen == null || !available() || busy()) return;
        JadeApi api = screen.session.api;
        UpdatePackage selected = offer;
        attempted = selected.digest;
        main.removeCallbacks(idle);
        status = "";
        cancelled = false;
        percent = 0;
        changed();
        JadeApi.IO.execute(
                () -> {
                    try {
                        int id =
                                ApkInstaller.stage(
                                        app,
                                        api,
                                        selected,
                                        auto,
                                        () -> cancelled || api.closed() || (auto && !unmetered()),
                                        value ->
                                                main.post(
                                                        () -> {
                                                            if (percent >= 0 && value > percent) {
                                                                percent = value;
                                                                changed();
                                                            }
                                                        }));
                        main.post(() -> submit(id, selected, api, auto));
                    } catch (Exception e) {
                        main.post(
                                () -> {
                                    percent = -1;
                                    status =
                                            cancelled
                                                    ? ""
                                                    : e instanceof ApkInstaller.Refused
                                                            ? e.getMessage()
                                                            : "Mise à jour interrompue. Vérifie la"
                                                                  + " connexion et réessaie.";
                                    changed();
                                });
                    }
                });
    }

    private void submit(int id, UpdatePackage selected, JadeApi api, boolean auto) {
        percent = -1;
        if (cancelled
                || api.closed()
                || offer != selected
                || !trusted()
                || later.equals(selected.digest)
                || auto && !automatic()) {
            ApkInstaller.discard(app, id);
            changed();
            return;
        }
        if (auto && !background) {
            prepared = id;
            changed();
            return;
        }
        if (!auto && (screen == null || !screen.canUpdate(false))) {
            ApkInstaller.discard(app, id);
            status = "Le téléchargement est terminé. Touche Installer pour continuer.";
            changed();
            return;
        }
        commit(id);
    }

    private void commit(int id) {
        prepared = -1;
        installing = true;
        status = "Installation de Jade " + offer.version + "…";
        prefs.edit().putInt(SESSION, id).putString(PENDING, offer.digest).apply();
        changed();
        try {
            ApkInstaller.submit(app, id);
        } catch (Exception e) {
            ApkInstaller.discard(app, id);
            finish("Android n’a pas pu lancer l’installation. Réessaie.");
        }
    }

    @SuppressWarnings("deprecation")
    void result(int id, Intent intent) {
        if (id != prefs.getInt(SESSION, -1)) return;
        int code =
                intent.getIntExtra(PackageInstaller.EXTRA_STATUS, PackageInstaller.STATUS_FAILURE);
        if (code == PackageInstaller.STATUS_PENDING_USER_ACTION) {
            Intent confirmation = intent.getParcelableExtra(Intent.EXTRA_INTENT);
            if (confirmation != null && screen != null && screen.canUpdate(false)) {
                try {
                    screen.startActivity(confirmation);
                    status = "En attente de la confirmation Android…";
                    changed();
                    return;
                } catch (ActivityNotFoundException | SecurityException ignored) {
                    // Keep the verified file for an explicit retry or export.
                }
            }
            prefs.edit().putString(MANUAL, prefs.getString(PENDING, "")).apply();
            ApkInstaller.discard(app, id);
            finish("Android demande une confirmation. Touche Installer pour continuer.");
            return;
        }
        if (code == PackageInstaller.STATUS_SUCCESS) ApkInstaller.clean(app, "");
        finish(resultText(code));
    }

    private void finish(String message) {
        prefs.edit().remove(SESSION).remove(PENDING).apply();
        installing = false;
        status = message;
        changed();
    }

    private static String resultText(int code) {
        switch (code) {
            case PackageInstaller.STATUS_SUCCESS:
                return "Jade a été mise à jour.";
            case PackageInstaller.STATUS_FAILURE_ABORTED:
                return "Installation annulée. La version actuelle est conservée.";
            case PackageInstaller.STATUS_FAILURE_STORAGE:
                return "Espace insuffisant sur le téléphone.";
            case PackageInstaller.STATUS_FAILURE_BLOCKED:
                return "Installation bloquée. Vérifie les autorisations Android de Jade.";
            case PackageInstaller.STATUS_FAILURE_INCOMPATIBLE:
                return "Cette version est incompatible avec le téléphone.";
            case PackageInstaller.STATUS_FAILURE_INVALID:
            case PackageInstaller.STATUS_FAILURE_CONFLICT:
                return "Android a refusé cette version de Jade.";
            default:
                return "Android n’a pas terminé l’installation. Réessaie.";
        }
    }
}
