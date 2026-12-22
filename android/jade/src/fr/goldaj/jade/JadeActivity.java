package fr.goldaj.jade;

import static fr.goldaj.jade.Ui.*;

import android.Manifest;
import android.app.*;
import android.content.*;
import android.content.pm.PackageManager;
import android.content.res.Configuration;
import android.graphics.*;
import android.media.AudioManager;
import android.net.Uri;
import android.os.*;
import android.view.*;
import android.view.inputmethod.InputMethodManager;
import android.widget.*;

import fr.goldaj.jade.recette.R;

import org.json.*;

import java.util.*;

/** Installed Android home. One native view hierarchy and a single long-lived scene. */
public final class JadeActivity extends Activity {
    static final String WIDGET = "fr.goldaj.jade.recette.OPEN";
    private static final String[] TABS = {"home", "chat", "reminders", "profile"};
    private static final String[] NAMES = {"Accueil", "Chat", "Rappels", "Config"};
    private static final int[] ICONS = {
        R.drawable.i_home, R.drawable.i_chat, R.drawable.i_reminders, R.drawable.i_profile
    };
    private final Handler main = new Handler(Looper.getMainLooper());
    final Ui ui = new Ui(this);
    JadeSession session;
    AppUpdates updates;
    private LinearLayout updateBar;
    private TextView updateText;
    private JSONObject state = new JSONObject();
    private final TextView[] tabs = new TextView[4];
    FrameLayout stage;
    JSONObject wardrobe(Avatar avatar) {
        return dressing == null ? null : dressing.observation(avatar.presented, session.localAvailable());
    }

    private Dressing dressing;
    private FrameLayout base;
    private Panels panels;
    private TextView live, caption, loading;
    private ImageButton closeCamera;
    private LinearLayout content, toolbar, navbar, offer;
    private TextView room, ar, heading, offerLabel;
    private ImageButton center, full, back, mic, exit;
    private AccessPage access;
    ChatPage chat;
    private SettingsPage settings;
    ReminderPage reminders;
    Documents files;
    private String screen = "home", destination, detail, shared, reminder = "";
    boolean connected, foreground, fullscreen;
    private boolean askingMic;
    private long nextSync;
    private boolean keyboard;
    private final Runnable tick =
            new Runnable() {
                public void run() {
                    if (!connected || !foreground) return;
                    if (screen.equals("reminders")) reminders.load();
                    sync(false);
                    updates.check(false);
                    main.postDelayed(this, 30000);
                }
            };

    @Override
    public void onCreate(Bundle saved) {
        super.onCreate(saved);
        setVolumeControlStream(AudioManager.STREAM_MUSIC);
        DeviceAccess.migrate(this);
        updates = AppUpdates.get(this);
        base = new FrameLayout(this);
        base.setBackgroundColor(PAPER);
        if (Build.VERSION.SDK_INT >= 30) {
            getWindow().setDecorFitsSystemWindows(false);
            base.setOnApplyWindowInsetsListener(
                    (v, insets) -> {
                        Insets edges =
                                insets.getInsets(
                                        WindowInsets.Type.systemBars()
                                                | WindowInsets.Type.displayCutout()
                                                | WindowInsets.Type.ime());
                        if (fullscreen) {
                            v.setPadding(0, 0, 0, 0);
                            if (exit != null) {
                                Insets safe = insets.getInsets(WindowInsets.Type.displayCutout());
                                dressing.setPadding(safe.left, safe.top, safe.right, safe.bottom);
                                dressing.arrange();
                                exit.setTranslationY(safe.top);
                                exit.setTranslationX(-safe.right);
                                live.setTranslationY(safe.top);
                                live.setTranslationX(-safe.right);
                                mic.setTranslationY(-safe.bottom);
                                mic.setTranslationX(-safe.right);
                                closeCamera.setTranslationX(safe.left);
                                closeCamera.setTranslationY(safe.top);
                            }
                        } else v.setPadding(edges.left, edges.top, edges.right, edges.bottom);
                        boolean ime = insets.isVisible(WindowInsets.Type.ime());
                        if (ime != keyboard) {
                            keyboard = ime;
                            if (connected && session != null) layout();
                        }
                        return insets;
                    });
        }
        setContentView(base);
        receive(getIntent());
        launch();
        if (Build.VERSION.SDK_INT >= 33)
            getOnBackInvokedDispatcher()
                    .registerOnBackInvokedCallback(
                            android.window.OnBackInvokedDispatcher.PRIORITY_DEFAULT, this::back);
    }

    void launch() {
        dispose();
        updates.reset();
        state = new JSONObject();
        connected = false;
        detail = null;
        screen = "home";
        fullMode(false);
        content = ui.col();
        visible(content, false);
        base.addView(content, MATCH, MATCH);
        toolbar = ui.row();
        ui.pad(toolbar, 10, 5);
        content.addView(toolbar, MATCH, ui.dp(58));
        back = ui.icon(R.drawable.i_back, "Retour", v -> back());
        toolbar.addView(back, ui.dp(46), ui.dp(46));
        heading = ui.title("Jade", 26);
        heading.setMaxLines(1);
        heading.setEllipsize(android.text.TextUtils.TruncateAt.END);
        ui.pad(heading, 5, 0);
        ui.weighted(toolbar, heading);
        room = ui.action("Chambre ▾", false, v -> chooser("room-selector", "Décor"));
        room.setMaxLines(1);
        room.setTextSize(14);
        room.setMaxWidth(ui.dp(107));
        toolbar.addView(room, WRAP, ui.dp(43));
        center = ui.icon(R.drawable.i_center, "Recentrer Jade", v -> click("avatar-recenter"));
        toolbar.addView(center, ui.dp(43), ui.dp(44));
        ar = ui.action("AR", false, v -> camera());
        ar.setContentDescription("Réalité augmentée");
        toolbar.addView(ar, ui.dp(45), ui.dp(43));
        full = ui.icon(R.drawable.i_fullscreen, "Plein écran", v -> fullscreen(true));
        toolbar.addView(full, ui.dp(46), ui.dp(46));
        offer = ui.row();
        ui.pad(offer, 10, 3);
        ui.add(content, offer, 0);
        offerLabel = ui.action("", false, v -> click("device-link"));
        offerLabel.setMaxLines(2);
        ui.weighted(offer, offerLabel);
        offer.addView(
                ui.icon(R.drawable.i_close, "Fermer la proposition", v -> click("device-dismiss")),
                ui.dp(45),
                ui.dp(45));
        visible(offer, false);
        updateBar = ui.row();
        ui.pad(updateBar, 10, 3);
        ui.add(content, updateBar, 0);
        updateText =
                ui.action(
                        "",
                        false,
                        v -> {
                            navigate("profile");
                            detail("android-package", "Jade pour Android");
                        });
        updateText.setMaxLines(2);
        ui.weighted(updateBar, updateText);
        updateBar.addView(
                ui.icon(R.drawable.i_close, "Plus tard", v -> updates.later()),
                ui.dp(45),
                ui.dp(45));
        visible(updateBar, false);
        stage = new FrameLayout(this);
        content.addView(stage, new LinearLayout.LayoutParams(MATCH, 0, 1));
        session = new JadeSession(this);
        stage.addView(session.scene, MATCH, MATCH);
        dressing = new Dressing(this);
        live = ui.label("", 12, WHITE);
        live.setGravity(Gravity.CENTER);
        live.setTypeface(Typeface.DEFAULT_BOLD);
        live.setElevation(ui.dp(4));
        stage.addView(live);
        caption = ui.label("", 16, WHITE);
        // Follow the last wrapped line as the transcript grows, including after a rotation.
        caption.setGravity(Gravity.BOTTOM | Gravity.CENTER_HORIZONTAL);
        caption.setMaxLines(5);
        caption.setBackground(ui.shape(0xbf102719, 16));
        ui.pad(caption, 14, 9);
        FrameLayout.LayoutParams cp =
                new FrameLayout.LayoutParams(
                        WRAP, WRAP, Gravity.BOTTOM | Gravity.CENTER_HORIZONTAL);
        cp.setMargins(ui.dp(12), 0, ui.dp(12), ui.dp(98));
        stage.addView(caption, cp);
        // Fitting controls cover the caption without moving it with the avatar.
        stage.addView(dressing, MATCH, MATCH);
        visible(caption, false);
        loading = ui.label("", 14, FG);
        loading.setGravity(Gravity.CENTER);
        loading.setBackground(ui.shape(0xeefafaf5, 18));
        ui.pad(loading, 14, 8);
        loading.setClickable(false);
        stage.addView(loading, new FrameLayout.LayoutParams(WRAP, WRAP, Gravity.CENTER));
        visible(loading, false);
        closeCamera = ui.icon(R.drawable.i_close, "Revenir dans la chambre", v -> camera());
        FrameLayout.LayoutParams ac =
                new FrameLayout.LayoutParams(ui.dp(44), ui.dp(44), Gravity.START | Gravity.TOP);
        ac.leftMargin = ac.topMargin = ui.dp(12);
        stage.addView(closeCamera, ac);
        mic = microphone(true);
        FrameLayout.LayoutParams mp =
                new FrameLayout.LayoutParams(
                        ui.dp(66), ui.dp(66), Gravity.BOTTOM | Gravity.CENTER_HORIZONTAL);
        mp.bottomMargin = ui.dp(18);
        stage.addView(mic, mp);
        exit = ui.icon(R.drawable.i_normal, "Quitter le plein écran", v -> fullscreen(false));
        FrameLayout.LayoutParams ep =
                new FrameLayout.LayoutParams(ui.dp(46), ui.dp(46), Gravity.TOP | Gravity.END);
        ep.topMargin = ep.rightMargin = ui.dp(12);
        stage.addView(exit, ep);
        chat = new ChatPage(this);
        settings = new SettingsPage(this);
        reminders = new ReminderPage(this);
        ui.weighted(content, chat.root);
        ui.weighted(content, reminders.root);
        ui.weighted(content, settings.view());
        panels = new Panels(this);
        ui.weighted(content, panels.view);
        navbar = ui.row();
        ui.pad(navbar, 8, 4);
        for (int i = 0; i < tabs.length; i++) {
            int index = i;
            TextView t = ui.action(NAMES[i], false, v -> navigate(TABS[index]));
            t.setTextSize(12);
            t.setSingleLine(true);
            ui.pad(t, 0, 4);
            t.setCompoundDrawablePadding(ui.dp(2));
            t.setCompoundDrawablesRelativeWithIntrinsicBounds(0, ICONS[i], 0, 0);
            t.setContentDescription(NAMES[i]);
            tabs[i] = t;
            navbar.addView(t, new LinearLayout.LayoutParams(0, MATCH, 1));
        }
        content.addView(navbar, MATCH, ui.dp(66));
        files = new Documents(this);
        access = new AccessPage(this);
        base.addView(access.root, MATCH, MATCH);
        connected = false;
        layout();
        String origin = DeviceAccess.base(this);
        if (origin.isEmpty()) {
            failed("Indique l’adresse HTTPS du PC pour commencer.");
            address();
            return;
        }
        loading();
        session.open();
    }

    private void dispose() {
        main.removeCallbacksAndMessages(null);
        askingMic = false;
        if (panels != null) panels.cancel();
        if (session != null) {
            session.close();
            session = null;
        }
        base.removeAllViews();
    }

    void address() {
        EditText url = ui.field("https://… .ts.net", 270);
        url.setText(DeviceAccess.base(this));
        url.setInputType(
                android.text.InputType.TYPE_CLASS_TEXT
                        | android.text.InputType.TYPE_TEXT_VARIATION_URI);
        LinearLayout form = ui.col();
        ui.pad(form, 20, 10);
        ui.add(form, url, 3);
        AlertDialog d =
                new AlertDialog.Builder(this)
                        .setTitle("Adresse du salon")
                        .setView(form)
                        .setPositiveButton("Enregistrer", null)
                        .setNegativeButton("Annuler", null)
                        .create();
        d.show();
        d.getButton(AlertDialog.BUTTON_POSITIVE)
                .setOnClickListener(
                        v -> {
                            String next = Destination.origin(url.getText().toString());
                            if (next.isEmpty()) {
                                url.setError("Adresse privée HTTPS de Jade attendue.");
                                return;
                            }
                            d.dismiss();
                            if (!next.equals(DeviceAccess.base(this))) {
                                Alerts.opt(this, false);
                                DeviceAccess.prefs(this).edit().putString("origin", next).apply();
                            }
                            launch();
                        });
    }

    void loading() {
        connected = false;
        access.waiting("Connexion à Jade…", false);
    }

    void failed(String reason) {
        connected = false;
        access.waiting(reason, true);
    }

    void click(String id) {
        if (session != null) session.click(id);
    }

    void stageStatus(String info) {
        hint(loading, info);
    }

    void subtitle(String s) {
        text(caption, s);
        visible(caption, !s.isEmpty() && (fullscreen || screen.equals("home")));
    }

    void changed(JSONObject s) {
        render(s);
    }

    boolean speak(String action) {
        return session != null && session.speak(action);
    }

    void settingsReady() {
        settings.notificationStatus();
    }

    void notice(String text) {
        if (!isFinishing() && !isDestroyed() && !text.isEmpty())
            Toast.makeText(this, text, Toast.LENGTH_LONG).show();
    }

    boolean has(String name) {
        return checkSelfPermission(name) == PackageManager.PERMISSION_GRANTED;
    }

    void keyboardOff() {
        getSystemService(InputMethodManager.class)
                .hideSoftInputFromWindow(base.getWindowToken(), 0);
    }

    void external(String value) {
        Uri uri = Uri.parse(value);
        if (!"https".equals(uri.getScheme()) || uri.getUserInfo() != null) return;
        try {
            startActivity(new Intent(Intent.ACTION_VIEW, uri));
        } catch (ActivityNotFoundException e) {
            notice("Aucune application pour ce lien.");
        }
    }

    void chooser(String key, String title) {
        JSONObject fields = state.optJSONObject("controls");
        JSONObject cfg = fields == null ? null : fields.optJSONObject(key);
        JSONArray options = cfg == null ? null : cfg.optJSONArray("options");
        if (options == null || options.length() == 0) return;
        String[] names = new String[options.length()];
        int selected = -1;
        for (int i = 0; i < options.length(); i++) {
            JSONArray row = options.optJSONArray(i);
            names[i] = row.optString(1);
            if (cfg.optString("value").equals(row.optString(0))) selected = i;
        }
        new AlertDialog.Builder(this)
                .setTitle(title)
                .setSingleChoiceItems(
                        names,
                        selected,
                        (d, i) -> {
                            d.dismiss();
                            session.choose(key, options.optJSONArray(i).optString(0));
                        })
                .setNegativeButton("Annuler", null)
                .show();
    }

    void navigate(String name) {
        if (!connected) return;
        keyboardOff();
        if (fullscreen) fullMode(false);
        if (detail != null) panels.cancel();
        if (!name.equals("home") && session.scene.ar()) click("ar-lite-toggle");
        detail = null;
        screen = name;
        layout();
        if (name.equals("profile")) session.refresh();
        if (name.equals("reminders")) {
            reminders.open(reminder);
            reminder = "";
        }
    }

    void detail(String name, String title) {
        detail = title;
        keyboardOff();
        layout();
        panels.show(name);
    }

    void toggleSceneFullscreen() {
        if (connected && foreground) fullscreen(!fullscreen);
    }

    private void fullscreen(boolean value) {
        keyboardOff();
        fullMode(value);
        layout();
    }

    private void fullMode(boolean value) {
        fullscreen = value;
        Window w = getWindow();
        if (Build.VERSION.SDK_INT >= 28) {
            WindowManager.LayoutParams p = w.getAttributes();
            p.layoutInDisplayCutoutMode = value ? (Build.VERSION.SDK_INT >= 30 ? 3 : 1) : 0;
            w.setAttributes(p);
        }
        if (!value && exit != null) {
            dressing.setPadding(0, 0, 0, 0);
            exit.setTranslationX(0);
            exit.setTranslationY(0);
            live.setTranslationX(0);
            live.setTranslationY(0);
            mic.setTranslationY(0);
            mic.setTranslationX(0);
            closeCamera.setTranslationX(0);
            closeCamera.setTranslationY(0);
        }
        if (Build.VERSION.SDK_INT >= 30) {
            WindowInsetsController c = w.getInsetsController();
            if (c != null) {
                c.setSystemBarsBehavior(
                        WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);
                if (value) c.hide(WindowInsets.Type.systemBars());
                else c.show(WindowInsets.Type.systemBars());
            }
        } else {
            w.getDecorView()
                    .setSystemUiVisibility(
                            value
                                    ? View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
                                            | View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                                            | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION
                                            | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                                            | View.SYSTEM_UI_FLAG_FULLSCREEN
                                            | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                                    : 0);
        }
        if (value) base.setPadding(0, 0, 0, 0);
        base.requestApplyInsets();
    }

    @Override
    public void onWindowFocusChanged(boolean focus) {
        super.onWindowFocusChanged(focus);
        if (focus && fullscreen) fullMode(true);
        if (focus && updates != null) updates.focused(this);
    }

    void updateChanged() {
        if (!connected) return;
        drawUpdate();
        settings.updateVersion();
        panels.updateVersion();
    }

    private void drawUpdate() {
        boolean shown =
                connected
                        && updates.banner()
                        && screen.equals("home")
                        && detail == null
                        && !fullscreen
                        && !state.optBoolean("ar")
                        && !state.optBoolean("pressed")
                        && state.optString("offer").isEmpty();
        visible(updateBar, shown);
        if (shown) text(updateText, updates.bannerLabel());
    }

    boolean canUpdate(boolean automatic) {
        return hasWindowFocus() && (quietHome() || !automatic && panels.updating() && idle());
    }

    boolean quietHome() {
        return screen.equals("home")
                && detail == null
                && !fullscreen
                && idle()
                && state.optString("offer").isEmpty();
    }

    private boolean idle() {
        return connected
                && foreground
                && session != null
                && !session.closed
                && !session.scene.ar()
                && !session.busy()
                && !session.live.active()
                && !state.optBoolean("pressed")
                && !chat.drafting();
    }

    @Override
    public void onUserInteraction() {
        super.onUserInteraction();
        if (updates != null) updates.interaction();
    }

    void layout() {
        boolean home = "home".equals(screen), large = home || fullscreen;
        boolean top = home && !fullscreen;
        boolean composing = !large && keyboard;
        visible(toolbar, !fullscreen);
        visible(navbar, !fullscreen && !composing);
        visible(chat.tools, !composing);
        visible(room, top);
        visible(ar, top);
        visible(center, top);
        visible(full, !fullscreen);
        visible(exit, fullscreen);
        visible(back, detail != null);
        visible(mic, large);
        visible(closeCamera, fullscreen && state.optBoolean("ar"));
        visible(caption, large && caption.length() > 0);
        visible(chat.root, !large && screen.equals("chat"));
        visible(settings.view(), !large && screen.equals("profile") && detail == null);
        visible(panels.view, !large && detail != null);
        visible(reminders.root, !large && screen.equals("reminders"));
        boolean label = home && !fullscreen;
        FrameLayout.LayoutParams indicator =
                new FrameLayout.LayoutParams(
                        ui.dp(label ? 65 : 14), ui.dp(label ? 28 : 14), Gravity.TOP | Gravity.END);
        indicator.rightMargin = ui.dp(fullscreen ? 70 : 14);
        indicator.topMargin = ui.dp(fullscreen ? 27 : 13);
        live.setLayoutParams(indicator);
        session.scene.small(!large);
        dressing.update(large, state);
        dressing.arrange();
        badge();
        boolean landscape =
                getResources().getConfiguration().orientation
                        == Configuration.ORIENTATION_LANDSCAPE;
        // In landscape the vocal control would otherwise cover her
        // face or hands. Keep the centre available for the avatar.
        FrameLayout.LayoutParams mp = (FrameLayout.LayoutParams) mic.getLayoutParams();
        boolean sideMic = landscape || dressing.expanded();
        mp.gravity = Gravity.BOTTOM | (sideMic ? Gravity.END : Gravity.CENTER_HORIZONTAL);
        mp.rightMargin = sideMic ? ui.dp(16) : 0;
        mic.setLayoutParams(mp);
        FrameLayout.LayoutParams cp = (FrameLayout.LayoutParams) caption.getLayoutParams();
        cp.bottomMargin = ui.dp(landscape ? 14 : 98);
        cp.leftMargin = cp.rightMargin = ui.dp(landscape ? 94 : 12);
        caption.setLayoutParams(cp);
        boolean hidePreview = !large && landscape;
        visible(stage, !hidePreview);
        session.scene.play(connected && foreground && !hidePreview);
        if (hidePreview) visible(toolbar, !composing);
        LinearLayout.LayoutParams lp = (LinearLayout.LayoutParams) stage.getLayoutParams();
        lp.weight = large ? 1 : 0;
        lp.height = large ? 0 : ui.dp(composing ? 94 : 155);
        lp.leftMargin = lp.rightMargin = fullscreen ? 0 : ui.dp(12);
        stage.setLayoutParams(lp);
        visible(offer, !state.optString("offer").isEmpty() && !fullscreen && detail == null);
        drawUpdate();
        text(heading, detail == null ? "Jade" : detail);
        heading.setTextSize(detail == null ? 26 : 19);
        for (int i = 0; i < tabs.length; i++) {
            boolean active = TABS[i].equals(screen);
            tabs[i].setSelected(active);
            tabs[i].setBackground(ui.ink(active ? PALE : PAPER, 18));
            tabs[i].setTypeface(active ? Typeface.DEFAULT_BOLD : Typeface.DEFAULT);
            if (active && !home && detail == null) text(heading, NAMES[i]);
        }
    }

    @Override
    public void onConfigurationChanged(Configuration config) {
        super.onConfigurationChanged(config);
        if (session != null) layout();
    }

    private void back() {
        if (dressing != null && dressing.expanded()) {
            dressing.toggle();
            return;
        }
        if (fullscreen) {
            fullscreen(false);
            return;
        }
        if (detail != null) {
            navigate("profile");
            return;
        }
        if (session != null && state.optBoolean("ar")) {
            camera();
            return;
        }
        if (connected && !screen.equals("home")) {
            navigate("home");
            return;
        }
        moveTaskToBack(true);
    }

    @Override
    public void onBackPressed() {
        back();
    }

    ImageButton microphone(boolean big) {
        ImageButton button =
                ui.icon(
                        R.drawable.i_mic,
                        "Micro",
                        v -> {
                            if (!permissionToSpeak()) return;
                            if (state.optBoolean("live")) speak("tap");
                            else speak(state.optBoolean("pressed") ? "release" : "press");
                        });
        ui.pad(button, big ? 15 : 9, big ? 15 : 9);
        if (big) button.setElevation(ui.dp(5));
        button.setOnTouchListener(
                new View.OnTouchListener() {
                    private boolean held;

                    public boolean onTouch(View v, MotionEvent e) {
                        if (!held && state.optBoolean("live")) return false;
                        switch (e.getActionMasked()) {
                            case MotionEvent.ACTION_DOWN:
                                if (!v.isEnabled() || !permissionToSpeak()) return true;
                                held = speak("press");
                                v.setPressed(held);
                                return true;
                            case MotionEvent.ACTION_CANCEL:
                            case MotionEvent.ACTION_UP:
                                if (held)
                                    speak(
                                            e.getActionMasked() == MotionEvent.ACTION_UP
                                                    ? "release"
                                                    : "cancel");
                                held = false;
                                v.setPressed(false);
                                return true;
                            default:
                                return true;
                        }
                    }
                });
        return button;
    }

    private boolean permissionToSpeak() {
        if (has(Manifest.permission.RECORD_AUDIO)) return true;
        if (!askingMic && session != null) {
            askingMic = true;
            boolean live = state.optBoolean("live");
            session.request(
                    new String[] {Manifest.permission.RECORD_AUDIO},
                    () -> {
                        askingMic = false;
                        if (!has(Manifest.permission.RECORD_AUDIO))
                            notice("Autorise le microphone dans les réglages Android.");
                        else if (live && state.optBoolean("live") && !state.optBoolean("pressed"))
                            speak("tap");
                        else if (!live) notice("Maintiens le micro pour parler.");
                    });
        }
        return false;
    }

    void micState(ImageButton button, JSONObject s) {
        String color = s.optString("color");
        boolean active = s.optBoolean("pressed");
        int bg =
                color.equals("standby")
                        ? 0xff165a98
                        : color.equals("idle")
                                ? 0xffb7e3ff
                                : (active || color.equals("red")) ? RED : WHITE;
        button.setColorFilter(bg == WHITE || bg == 0xffb7e3ff ? FG : WHITE);
        button.setBackground(ui.ink(bg, 45));
        button.setContentDescription(
                s.optBoolean("live")
                        ? (active ? "Couper le micro" : "Activer le micro")
                        : "Maintenir pour parler");
        enable(button, !s.optBoolean("disabled") || (active && !s.optBoolean("live")));
    }

    private void camera() {
        if (state.optBoolean("ar")) {
            click("ar-lite-toggle");
            return;
        }
        session.request(
                new String[] {Manifest.permission.CAMERA},
                () -> {
                    if (has(Manifest.permission.CAMERA)) click("ar-lite-toggle");
                    else notice("Autorise la caméra pour la réalité augmentée.");
                });
    }

    @Override
    public void onRequestPermissionsResult(int code, String[] permissions, int[] results) {
        super.onRequestPermissionsResult(code, permissions, results);
        if (code == 51 && session != null) session.permissionResult();
    }

    void notifications(boolean on) {
        if (!on) {
            Alerts.opt(this, false);
            settings.notificationStatus();
            return;
        }
        Runnable activate =
                () -> {
                    if (!Alerts.allowed(this))
                        notice("Autorise les notifications de Jade dans Android.");
                    Alerts.opt(this, Alerts.allowed(this));
                    settings.notificationStatus();
                    sync(true);
                };
        if (Build.VERSION.SDK_INT >= 33)
            session.request(new String[] {Manifest.permission.POST_NOTIFICATIONS}, activate);
        else activate.run();
    }

    private void sync(boolean force) {
        if (!connected || !foreground || !Alerts.enabled(this)) return;
        long now = SystemClock.elapsedRealtime();
        if (!force && now < nextSync) return;
        session.sync();
        nextSync = now + 60000;
    }

    void forget() {
        Alerts.opt(this, false);
        DeviceAccess.prefs(this).edit().putBoolean("signedOut", true).apply();
        launch();
    }

    void reconnect() {
        DeviceAccess.prefs(this).edit().remove("signedOut").apply();
        launch();
    }

    void pickImage() {
        files.choose();
    }

    @Override
    protected void onActivityResult(int request, int result, Intent intent) {
        super.onActivityResult(request, result, intent);
        if (request == AppUpdates.SETTINGS) updates.returned(this);
        else if (files != null) files.result(request, result, intent);
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        receive(intent);
    }

    private void receive(Intent intent) {
        String action = intent.getAction();
        if (WIDGET.equals(action)) {
            String name = intent.getStringExtra("screen");
            if (Arrays.asList(TABS).contains(name)) destination = name;
        } else if (Alerts.OPEN.equals(action)) {
            String id = intent.getStringExtra("reminder");
            if (Alerts.id(id)) {
                reminder = id;
                destination = "reminders";
            }
        } else if (Intent.ACTION_SEND.equals(action) && "text/plain".equals(intent.getType())) {
            CharSequence value = intent.getCharSequenceExtra(Intent.EXTRA_TEXT);
            if (value != null) {
                shared = value.toString();
                destination = "chat";
            }
        }
        if (connected) deliver();
    }

    private void deliver() {
        if (destination == null) return;
        String next = destination;
        destination = null;
        navigate(next);
        if (shared != null) {
            chat.draft(shared);
            shared = null;
        }
        setIntent(new Intent(this, JadeActivity.class));
    }

    private void render(JSONObject s) {
        boolean first = !connected;
        boolean redraw =
                first
                        || !s.optString("offer").equals(state.optString("offer"))
                        || s.optBoolean("ar") != state.optBoolean("ar");
        state = s;
        connected = true;
        if (first) {
            visible(content, true);
            access.connected();
            main.removeCallbacks(tick);
            if (foreground) main.postDelayed(tick, 30000);
            sync(true);
        }
        JSONObject controls = s.optJSONObject("controls");
        if (controls != null) {
            JSONObject selection = controls.optJSONObject("room-selector");
            String label = SettingsPage.selected(selection);
            text(room, (label.isEmpty() ? "Décor" : label) + " ▾");
            enable(room, selection != null && !selection.optBoolean("disabled"));
        }
        enable(ar, s.optBoolean("arReady"));
        ar.setSelected(s.optBoolean("ar"));
        ar.setTextColor(ar.isSelected() ? WHITE : GREEN);
        ar.setBackground(ui.ink(ar.isSelected() ? GREEN : PALE, 16));
        text(offerLabel, s.optString("offer"));
        micState(mic, s);
        chat.render(s);
        settings.render(s);
        badge();
        if (redraw || dressing.update(fullscreen || "home".equals(screen), s)) layout();
        else drawUpdate();
        deliver();
    }

    private void badge() {
        String color = state.optString("color", "classic");
        boolean label = screen.equals("home") && !fullscreen;
        int tone = color.equals("red") ? RED : color.equals("standby") ? 0xff14578d : 0xff60b6f4;
        text(live, label ? "● Live" : "");
        live.setTextColor(tone);
        live.setBackground(ui.shape(label ? 0xf9ffffff : tone, 18));
        live.setContentDescription(
                "Live "
                        + (color.equals("red")
                                ? "actif"
                                : color.equals("standby") ? "en veille" : "micro coupé"));
        visible(live, state.optBoolean("live"));
    }

    void alertSync() {
        sync(true);
    }

    @Override
    protected void onResume() {
        super.onResume();
        foreground = true;
        updates.resume(this);
        if (session != null) session.resume();
        if (connected) {
            settings.notificationStatus();
            sync(true);
            main.removeCallbacks(tick);
            main.postDelayed(tick, 30000);
            if (screen.equals("reminders")) reminders.load();
        }
    }

    @Override
    protected void onPause() {
        updates.pause(this);
        super.onPause();
    }

    @Override
    protected void onStop() {
        updates.stopped(this);
        foreground = false;
        main.removeCallbacks(tick);
        if (session != null) session.pause();
        super.onStop();
    }

    @Override
    protected void onDestroy() {
        dispose();
        super.onDestroy();
    }
}
