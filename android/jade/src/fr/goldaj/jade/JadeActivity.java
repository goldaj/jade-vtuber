package fr.goldaj.jade;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.ClipData;
import android.content.ClipDescription;
import android.content.ClipboardManager;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.PersistableBundle;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.view.WindowInsets;
import android.widget.Button;
import android.widget.EditText;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import fr.goldaj.jade.recette.R;

/** Native launcher, widget destination and explicit Android share receiver. */
public final class JadeActivity extends Activity {
    static final String WIDGET = "fr.goldaj.jade.recette.OPEN";
    private static final int PAPER = 0xfffaf9f1, GREEN = 0xff285740, SOFT = 0xffe6efdf;
    private SharedPreferences preferences;
    private LinearLayout page;
    private TextView feedback;
    private EditText address, draft;
    private String base;
    private String target;

    @Override public void onCreate(Bundle saved) {
        super.onCreate(saved);
        preferences = getSharedPreferences("salon", MODE_PRIVATE);
        render(getIntent(), saved == null);
    }

    @Override protected void onNewIntent(Intent incoming) {
        super.onNewIntent(incoming);
        setIntent(incoming);
        render(incoming, true);
    }

    private int dp(int value) {
        return Math.round(value * getResources().getDisplayMetrics().density);
    }

    private GradientDrawable shape(int color, int radius) {
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(color);
        bg.setCornerRadius(dp(radius));
        return bg;
    }

    private void add(View v, int margin) {
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(-1, -2);
        params.topMargin = dp(margin);
        page.addView(v, params);
    }

    private TextView label(String value, int size, int margin) {
        TextView t = new TextView(this);
        t.setText(value);
        t.setTextSize(size);
        t.setLineSpacing(0, 1.12f);
        t.setTextColor(GREEN);
        add(t, margin);
        return t;
    }

    private Button action(String title, boolean primary, View.OnClickListener click) {
        Button b = new Button(this);
        b.setAllCaps(false);
        b.setText(title);
        b.setTextSize(16);
        b.setTextColor(primary ? Color.WHITE : GREEN);
        b.setBackground(new android.graphics.drawable.RippleDrawable(
                android.content.res.ColorStateList.valueOf(0x30245741),
                shape(primary ? GREEN : SOFT, 16), null));
        b.setMinHeight(dp(54));
        b.setPadding(dp(16), dp(12), dp(16), dp(12));
        b.setOnClickListener(click);
        add(b, 12);
        return b;
    }

    private void render(Intent intent, boolean launchWidget) {
        draft = null;
        address = null;
        base = Destination.origin(preferences.getString("origin", ""));
        target = WIDGET.equals(intent.getAction()) ? intent.getStringExtra("screen") : null;
        String shared = null;
        if (Intent.ACTION_SEND.equals(intent.getAction()) && "text/plain".equals(intent.getType())) {
            CharSequence extra = intent.getCharSequenceExtra(Intent.EXTRA_TEXT);
            shared = extra == null ? "" : extra.toString();
        }

        ScrollView scroll = new ScrollView(this);
        scroll.setBackgroundColor(PAPER);
        scroll.setFillViewport(true);
        if (Build.VERSION.SDK_INT >= 35) {
            scroll.setOnApplyWindowInsetsListener((view, insets) -> {
                android.graphics.Insets edges = insets.getInsets(WindowInsets.Type.systemBars()
                        | WindowInsets.Type.displayCutout() | WindowInsets.Type.ime());
                view.setPadding(edges.left, edges.top, edges.right, edges.bottom);
                return insets;
            });
        }
        page = new LinearLayout(this);
        page.setOrientation(LinearLayout.VERTICAL);
        page.setPadding(dp(24), dp(36), dp(24), dp(24));
        page.setGravity(Gravity.CENTER_HORIZONTAL);
        scroll.addView(page, new ScrollView.LayoutParams(-1, -2));
        setContentView(scroll);

        ImageView icon = new ImageView(this);
        icon.setImageResource(R.drawable.jade);
        icon.setContentDescription(null);
        page.addView(icon, dp(68), dp(68));
        TextView heading = label(shared == null ? "Jade" : "Écrire à Jade", 34, 8);
        heading.setTypeface(Typeface.SERIF, Typeface.BOLD);
        heading.setGravity(Gravity.CENTER);
        label("Espace privé   ·   Recette", 14, 2).setGravity(Gravity.CENTER);

        if (base.isEmpty()) {
            label("Adresse du salon", 18, 30).setTypeface(null, Typeface.BOLD);
            label("Laisse Tailscale actif. Colle ici l’adresse copiée dans Config sur Jade.", 15, 6);
            address = new EditText(this);
            address.setId(100);
            address.setHint("https://… .ts.net");
            address.setSingleLine(true);
            address.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_URI);
            address.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO);
            address.setTextSize(16);
            address.setMinHeight(dp(54));
            add(address, 8);
        }
        if (shared != null) {
            label("Brouillon", 18, 22).setTypeface(null, Typeface.BOLD);
            draft = new EditText(this);
            draft.setId(101);
            draft.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO);
            draft.setMinLines(3);
            draft.setMaxLines(6);
            draft.setText(shared);
            draft.setTextSize(16);
            draft.setGravity(Gravity.TOP | Gravity.START);
            add(draft, 8);
            label("Le texte passe par le presse-papiers. Colle-le dans Chat, puis choisis quand l’envoyer.", 15, 8);
            action("Copier et ouvrir Chat", true, v -> sendDraft());
        } else if (base.isEmpty()) {
            action("Enregistrer et ouvrir", true, v -> open(target));
        } else {
            label("Garde Tailscale connecté pour retrouver ton salon.", 16, 24);
            action("Retrouver Jade", true, v -> open("home"));
            action("Écrire un message", false, v -> open("chat"));
            action("Mes rappels", false, v -> open("reminders"));
            action("Configuration", false, v -> open("profile"));
        }
        feedback = label("", 15, 12);
        feedback.setTextColor(0xff943731);
        feedback.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
        if (!base.isEmpty()) {
            Button change = action("Changer l’adresse", false, v -> {
                if (draft != null) intent.putExtra(Intent.EXTRA_TEXT, draft.getText().toString());
                preferences.edit().remove("origin").apply();
                render(intent, false);
            });
            change.setBackgroundColor(Color.TRANSPARENT);
        }
        if (launchWidget && target != null && !base.isEmpty() && open(target)) finish();
    }
    private boolean saveOrigin() {
        if (address != null) {
            String clean = Destination.origin(address.getText().toString());
            if (clean.isEmpty()) {
                feedback.setText("Colle l’adresse HTTPS du salon en .ts.net, sans page ni jeton.");
                address.requestFocus();
                return false;
            }
            base = clean;
            preferences.edit().putString("origin", base).apply();
        }
        return !base.isEmpty();
    }

    private void sendDraft() {
        String text = draft.getText().toString().trim();
        if (text.isEmpty() || text.length() > 1200) {
            feedback.setText("Choisis un texte de 1 à 1 200 caractères pour ton message.");
            return;
        }
        if (!saveOrigin()) return;
        ClipData clip = ClipData.newPlainText("Brouillon Jade", text);
        PersistableBundle description = new PersistableBundle();
        description.putBoolean(Build.VERSION.SDK_INT >= 33 ? ClipDescription.EXTRA_IS_SENSITIVE
                : "android.content.extra.IS_SENSITIVE", true);
        clip.getDescription().setExtras(description);
        getSystemService(ClipboardManager.class).setPrimaryClip(clip);
        if (open("paste")) finish();
    }

    private boolean open(String screen) {
        if (!saveOrigin()) return false;
        // The browser owns its private cookies, WebRTC and push registrations.
        // Browsers without Custom Tabs still understand the ordinary HTTPS intent.
        Intent tab = new Intent(Intent.ACTION_VIEW, Uri.parse(Destination.url(base, screen)));
        tab.addCategory(Intent.CATEGORY_BROWSABLE);
        Bundle extras = new Bundle();
        extras.putBinder("android.support.customtabs.extra.SESSION", null);
        extras.putInt("android.support.customtabs.extra.TOOLBAR_COLOR", GREEN);
        tab.putExtras(extras);
        try {
            startActivity(tab);
            if (address != null && draft == null) render(new Intent(Intent.ACTION_MAIN), false);
            return true;
        } catch (ActivityNotFoundException ex) {
            feedback.setText("Installe ou active un navigateur compatible HTTPS.");
            return false;
        }
    }
}
