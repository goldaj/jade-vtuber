package fr.goldaj.jade;

import static fr.goldaj.jade.Ui.*;

import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.view.*;
import android.widget.*;
import fr.goldaj.jade.recette.R;
import org.json.*;

/** Native controls over the one live stage. Only its cards receive touches. */
final class Dressing extends FrameLayout {
    private static final String[] KEYS = {"avatar-outfit-selector", "shoes", "avatar-hairstyle-selector", "jewels"};
    private static final String[] SLOTS = {"outfit", "shoes", "hair", "jewels"};
    private static final String[] TABS = {"Tenue", "Chaussures", "Coupe", "Bijoux"};
    private static final int[] ICONS = {R.drawable.fit_tab_outfit, R.drawable.fit_tab_shoes,
            R.drawable.fit_tab_hair, R.drawable.fit_tab_jewels};
    private static final String[] SHOES = {"auto", "Avec la tenue", "green", "Salomés menthe",
            "gothic", "Bottines noires", "winter", "Chaussons", "base", "Pieds nus"};
    private static final String[] JEWELS = {"auto", "Avec la tenue", "none", "Sans bijoux",
            "drops", "Boucles rubis", "brooch", "Broche rubis", "set", "Parure rubis"};
    private static final int CREAM = 0xfafff9ee, GOLD = 0xffd9b685, LEAF = 0xff315b48;

    static String restored(String slot, String id) {
        String[] items = "shoes".equals(slot) ? SHOES : JEWELS;
        for (int i = 0; i < items.length; i += 2) if (items[i].equals(id)) return id;
        return "auto";
    }

    private final JadeActivity a;
    private final Ui ui;
    private final ImageButton hanger;
    private final LinearLayout rail, tray, strip;
    private final TextView label, suggestion;
    private final LinearLayout offer;
    private final HorizontalScrollView scroll;
    private final TextView[] tabs = new TextView[4];
    private int mode, slot, stripWidth, renderedSlot = -1;
    private boolean open, proposing;
    private int proposed = -1;
    private String proposedId = "", proposedTitle = "", previous = "";

    /** The last frame actually swapped by EGL. The UI can be ahead of it. */
    static final class Look {
        final String outfit, shoes, hair, jewels;

        Look(String outfit, String shoes, String hair, String jewels) {
            this.outfit = outfit;
            this.shoes = shoes;
            this.hair = hair;
            this.jewels = jewels;
        }

        String value(int part) {
            return part == 0 ? outfit : part == 1 ? shoes : part == 2 ? hair : jewels;
        }

        boolean matches(String garment, String pair, String style, String jewelry) {
            return outfit.equals(garment) && shoes.equals(pair) && hair.equals(style) && jewels.equals(jewelry);
        }
    }

    private void clearProposal() {
        proposing = false;
        proposed = -1;
        proposedId = proposedTitle = previous = "";
    }

    JSONObject observation(Look look, boolean local) {
        if (look == null || (!local && look.outfit.equals("local"))) return null;
        if (proposed >= 0 && ((!local && proposedId.equals("local"))
                || (!previous.equals(proposedId) && look.value(proposed).equals(proposedId)))) {
            clearProposal();
            refresh();
        }
        Object proposal = proposed < 0 ? JSONObject.NULL : new JSONArray().put(SLOTS[proposed]).put(proposedId);
        return data("outfit", look.outfit, "shoes", look.shoes, "hair", look.hair, "jewels", look.jewels,
                "local", local, "section", open ? SLOTS[slot] : "", "proposal", proposal);
    }

    private void select(String field, String id, String title) {
        if (proposing) {
            proposing = false;
            proposed = slot;
            proposedId = id;
            proposedTitle = title;
            Look look = a.session.scene.avatar.presented;
            previous = look == null ? "" : look.value(slot);
            refresh();
        } else {
            clearProposal();
            a.session.choose(field, id);
        }
        a.session.scene.lookChanged();
    }

    Dressing(JadeActivity activity) {
        super(activity);
        a = activity;
        ui = a.ui;
        setClipToPadding(false);
        hanger = ui.icon(R.drawable.fit_hanger, "Ouvrir le dressing", v -> toggle());
        ui.pad(hanger, 7, 7);
        paper(hanger, 25);
        rail = ui.col();
        ui.pad(rail, 5, 5);
        for (int i = 0; i < tabs.length; i++) {
            final int part = i;
            TextView t = tabs[i] = ui.label(TABS[i], 11, LEAF);
            t.setGravity(Gravity.CENTER);
            t.setTypeface(Typeface.DEFAULT_BOLD);
            t.setSingleLine();
            t.setAutoSizeTextTypeUniformWithConfiguration(9, 11, 1, android.util.TypedValue.COMPLEX_UNIT_SP);
            t.setCompoundDrawablePadding(ui.dp(1));
            t.setFocusable(true);
            t.setOnClickListener(v -> {
                if (part != slot) {
                    slot = part;
                    a.session.scene.lookChanged();
                    refresh();
                    arrange();
                }
            });
            rail.addView(t);
        }
        paper(rail, 24);
        tray = ui.col();
        tray.setPadding(ui.dp(9), 0, ui.dp(9), ui.dp(9));
        LinearLayout row = ui.row();
        label = ui.title("", 18);
        label.setSingleLine();
        label.setAutoSizeTextTypeUniformWithConfiguration(11, 18, 1, android.util.TypedValue.COMPLEX_UNIT_SP);
        offer = ui.col();
        offer.setFocusable(true);
        offer.setPadding(ui.dp(7), ui.dp(3), 0, ui.dp(3));
        offer.setOnClickListener(v -> {
            boolean start = !proposing && proposed < 0;
            clearProposal();
            proposing = start;
            refresh();
            a.session.scene.lookChanged();
        });
        label.setGravity(Gravity.CENTER_VERTICAL);
        label.setAccessibilityLiveRegion(ACCESSIBILITY_LIVE_REGION_POLITE);
        offer.addView(label, new LinearLayout.LayoutParams(MATCH, 0, 1));
        suggestion = ui.label("", 12, 0xff945238);
        suggestion.setSingleLine();
        suggestion.setTypeface(Typeface.DEFAULT_BOLD);
        suggestion.setAutoSizeTextTypeUniformWithConfiguration(9, 12, 1, android.util.TypedValue.COMPLEX_UNIT_SP);
        suggestion.setAccessibilityLiveRegion(ACCESSIBILITY_LIVE_REGION_POLITE);
        offer.addView(suggestion, MATCH, ui.dp(18));
        row.addView(offer, new LinearLayout.LayoutParams(0, MATCH, 1));
        ImageButton fold = ui.icon(R.drawable.fit_fold, "Ranger le dressing", v -> toggle());
        fold.setBackground(ui.ink(0, 20));
        row.addView(fold, ui.dp(44), MATCH);
        tray.addView(row, MATCH, ui.dp(54));
        scroll = new HorizontalScrollView(a);
        scroll.setHorizontalScrollBarEnabled(false);
        scroll.setFillViewport(true);
        strip = ui.row();
        strip.setGravity(Gravity.CENTER);
        scroll.addView(strip, WRAP, MATCH);
        tray.addView(scroll, MATCH, ui.dp(52));
        paper(tray, 23);
        setVisibility(GONE);
    }

    private GradientDrawable rim(int bg, int stroke, int border, int radius) {
        GradientDrawable g = ui.shape(bg, radius);
        g.setStroke(Math.max(1, ui.dp(border)), stroke);
        return g;
    }

    private void paper(View view, int radius) {
        view.setBackground(rim(CREAM, GOLD, 1, radius));
        view.setElevation(ui.dp(5));
        view.setClickable(true);
        addView(view, new LayoutParams(WRAP, WRAP));
    }

    boolean expanded() { return open; }

    void toggle() {
        open = !open;
        proposing = false;
        a.session.scene.lookChanged();
        a.layout();
    }

    private JSONObject state;

    boolean update(boolean large, JSONObject current) {
        state = current;
        JadeSession s = a.session;
        int next = large && a.connected && "dressing".equals(s.drawnRoom)
                && s.supportsOutfits() && s.scene.avatar.hasDressing ? (a.fullscreen ? 2 : 1) : 0;
        boolean changed = next != mode;
        if (!"dressing".equals(s.drawnRoom) || !s.supportsOutfits() || !a.connected
                || (proposedId.equals("local") && !s.localAvailable())) clearProposal();
        if (changed) {
            proposing = false;
            s.scene.lookChanged();
            mode = next;
            open = mode == 2;
            if (mode == 0) slot = 0;
            visible(this, mode != 0);
        }
        if (open) refresh();
        return changed;
    }

    private void refresh() {
        if (!open) return;
        Avatar avatar = a.session.scene.avatar;
        JSONObject choices;
        if (slot == 1) choices = JadeSession.choices(avatar.shoes, SHOES);
        else if (slot == 3) choices = JadeSession.choices(avatar.jewels, JEWELS);
        else {
            JSONObject controls = state.optJSONObject("controls");
            if (controls == null) return;
            choices = controls.optJSONObject(KEYS[slot]);
        }
        if (choices == null) return;
        JSONArray items = choices.optJSONArray("options");
        if (items == null || items.length() == 0 || stripWidth == 0) return;
        boolean loading = slot == 0 && state.optBoolean("loadingLocal");
        String active = loading ? "local" : choices.optString("value");
        text(label, proposing ? "Choisis une pièce" : loading ? "Chargement…" : SettingsPage.selected(choices));
        text(suggestion, proposing ? "Annuler la proposition ×" : proposed >= 0
                ? "Proposé · " + proposedTitle + " ×" : "♡ Proposer à Jade");
        suggestion.setTextColor(proposing || proposed >= 0 ? 0xff982f4a : 0xff945238);
        offer.setContentDescription(proposed >= 0 ? "Retirer la proposition « " + proposedTitle + " »"
                : proposing ? "Annuler la proposition" : label.getText() + ", proposer à Jade");
        if (renderedSlot != slot || strip.getChildCount() != items.length()) {
            renderedSlot = slot;
            for (int i = 0; i < tabs.length; i++) {
                tabs[i].setSelected(i == slot);
                tabs[i].setBackground(ui.ink(i == slot ? 0xffdbe9d3 : 0, 16));
            }
            strip.removeAllViews();
            int gap = ui.dp(5);
            int width = Math.min(ui.dp(57), Math.max(ui.dp(44),
                    (stripWidth - (items.length() - 1) * gap) / items.length()));
            for (int i = 0; i < items.length(); i++) {
                JSONArray option = items.optJSONArray(i);
                String id = option.optString(0);
                FrameLayout tile = new FrameLayout(a);
                tile.setTag(id);
                final String title = option.optString(1);
                tile.setContentDescription(title);
                tile.setFocusable(true);
                final String field = KEYS[slot];
                tile.setOnClickListener(v -> select(field, id, title));
                ImageView image = new ImageView(a);
                image.setImageResource(icon(slot, id));
                tile.addView(image, new LayoutParams(ui.dp(39), ui.dp(39), Gravity.CENTER));
                TextView check = ui.label("✓", 12, WHITE);
                check.setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);
                check.setBackground(ui.shape(LEAF, 12));
                check.setGravity(Gravity.CENTER);
                check.setIncludeFontPadding(false);
                tile.addView(check, new LayoutParams(ui.dp(17), ui.dp(17), Gravity.BOTTOM | Gravity.END));
                TextView heart = ui.label("♥", 14, 0xffa43654);
                heart.setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);
                heart.setGravity(Gravity.CENTER);
                tile.addView(heart, new LayoutParams(ui.dp(18), ui.dp(18), Gravity.TOP | Gravity.START));
                LinearLayout.LayoutParams p = ui.lp(width, MATCH);
                if (i != 0) p.leftMargin = gap;
                strip.addView(tile, p);
            }
        }
        for (int i = 0; i < strip.getChildCount(); i++) {
            FrameLayout tile = (FrameLayout) strip.getChildAt(i);
            boolean selected = active.equals(tile.getTag());
            boolean shown = proposed == slot && proposedId.equals(tile.getTag());
            tile.setContentDescription((proposing ? "Proposer " : "") + items.optJSONArray(i).optString(1)
                    + (shown ? ", proposé à Jade" : ""));
            if (tile.getBackground() != null && selected == tile.isSelected() && shown == tile.isActivated()) continue;
            tile.setSelected(selected);
            tile.setActivated(shown);
            tile.setBackground(shown ? rim(0xffffe5dd, 0xffb4566a, 2, 15)
                    : selected ? rim(0xffe4eedc, LEAF, 2, 15) : rim(0xfff6ead7, 0xffe8d6bc, 1, 15));
            visible(tile.getChildAt(1), selected);
            visible(tile.getChildAt(2), shown);
            if (selected) scroll.post(() -> {
                if (tile.getParent() == strip && tile.isSelected())
                    scroll.scrollTo(tile.getLeft() + (tile.getWidth() - scroll.getWidth()) / 2, 0);
            });
        }
    }

    private static int icon(int slot, String id) {
        if (slot == 2) return "classic".equals(id) ? R.drawable.fit_hair_classic : R.drawable.fit_hair_floral_long_bob;
        if (slot == 3) {
            switch (id) {
                case "none": return R.drawable.fit_jewels_none;
                case "drops": return R.drawable.fit_jewels_drops;
                case "brooch": return R.drawable.fit_jewels_brooch;
                case "set": return R.drawable.fit_jewels_set;
                default: return R.drawable.fit_hanger;
            }
        }
        switch (id) {
            case "base": return slot == 0 ? R.drawable.fit_outfit_base : R.drawable.fit_shoes_base;
            case "winter": return slot == 0 ? R.drawable.fit_outfit_winter : R.drawable.fit_shoes_winter;
            case "gothic": return slot == 0 ? R.drawable.fit_outfit_gothic : R.drawable.fit_shoes_gothic;
            case "green": return slot == 0 ? R.drawable.fit_outfit_green : R.drawable.fit_shoes_green;
            case "local": return R.drawable.fit_outfit_local;
            default: return R.drawable.fit_hanger;
        }
    }

    @Override protected void onSizeChanged(int w, int h, int oldW, int oldH) {
        super.onSizeChanged(w, h, oldW, oldH);
        arrange();
    }

    private void place(View v, int x, int y, int width, int height) {
        LayoutParams p = new LayoutParams(width, height, Gravity.TOP | Gravity.START);
        p.leftMargin = x;
        p.topMargin = y;
        v.setLayoutParams(p);
        // onSizeChanged can run between measure and layout on rotation.
        v.measure(MeasureSpec.makeMeasureSpec(width, MeasureSpec.EXACTLY),
                MeasureSpec.makeMeasureSpec(height, MeasureSpec.EXACTLY));
    }

    void arrange() {
        visible(hanger, !open);
        visible(rail, open);
        visible(tray, open);
        int w = getWidth() - getPaddingLeft() - getPaddingRight();
        int h = getHeight() - getPaddingTop() - getPaddingBottom();
        boolean wide = w >= h;
        if (!open || w <= 0 || h <= 0) {
            a.session.scene.fitting(null);
            if (mode != 0 && w > 0) place(hanger, w - ui.dp(62), wide ? (h - ui.dp(50)) / 2 : ui.dp(64),
                    ui.dp(50), ui.dp(50));
            return;
        }
        int card = wide ? Math.min(ui.dp(310), Math.max(ui.dp(240), Math.round(w * .36f)))
                : Math.min(ui.dp(324), w - ui.dp(105));
        card = Math.max(ui.dp(135), Math.min(w - ui.dp(22), card));
        boolean compact = wide && h < ui.dp(208);
        int itemHeight = ui.dp(wide ? (compact ? 46 : 60) : h < ui.dp(520) ? 51 : 65);
        int railHeight = ui.dp(10) + (wide ? itemHeight : 4 * itemHeight + ui.dp(9));
        int railWidth = wide ? card : ui.dp(82);
        int railLeft = wide ? ui.dp(12) : w - ui.dp(12) - railWidth;
        int rowHeight = compact ? 44 : 54;
        tray.getChildAt(0).setLayoutParams(ui.lp(MATCH, ui.dp(rowHeight)));
        int trayHeight = ui.dp(rowHeight + 61);
        int y = wide ? Math.max(0, (h - railHeight - trayHeight - ui.dp(7)) / 2)
                : Math.max(ui.dp(mode == 2 ? 61 : 44), (h - railHeight) / 2 - ui.dp(24));
        rail.setOrientation(wide ? LinearLayout.HORIZONTAL : LinearLayout.VERTICAL);
        for (int i = 0; i < tabs.length; i++) {
            TextView t = tabs[i];
            LinearLayout.LayoutParams tab = wide ? new LinearLayout.LayoutParams(0, itemHeight, 1)
                    : new LinearLayout.LayoutParams(MATCH, itemHeight);
            if (!wide && i != 0) tab.topMargin = ui.dp(3);
            t.setLayoutParams(tab);
            android.graphics.drawable.Drawable art = a.getDrawable(ICONS[i]);
            int edge = Math.min(ui.dp(34), itemHeight - ui.dp(18));
            art.setBounds(0, 0, edge, edge);
            t.setCompoundDrawables(null, art, null, null);
        }
        if (stripWidth != card - ui.dp(18)) {
            stripWidth = card - ui.dp(18);
            renderedSlot = -1;
        }
        refresh();
        place(rail, railLeft, y, railWidth, railHeight);
        int trayTop = wide ? y + railHeight + ui.dp(7) : h - trayHeight - ui.dp(12);
        place(tray, ui.dp(12), trayTop, card, trayHeight);
        a.session.scene.fitting(new Frame(slot,
                getPaddingLeft() + (wide ? card + ui.dp(17) : ui.dp(4)),
                getPaddingTop() + ui.dp(wide ? 8 : 54),
                getPaddingLeft() + (wide ? w - ui.dp(80) : railLeft - ui.dp(4)),
                getPaddingTop() + (wide ? h - ui.dp(6) : trayTop - ui.dp(4))));
    }

    // Coordinates in the r21 canvas (3840 × 5000). Portrait fits the whole
    // figure on the rug. Other slots frame the corresponding body region.
    static final class Frame {
        final int slot;
        final float x, y, size;

        Frame(int slot, int left, int top, int right, int bottom) {
            this.slot = slot;
            boolean head = slot == 2 || slot == 3;
            float w = Math.max(50, right - left), h = Math.max(60, bottom - top);
            float scale = slot == 1 ? Math.min(w / 1250, h / 1840)
                    : Math.min(w / (head ? 1410 : 1910), h / (head ? 2140 : 4910));
            size = scale * 3840;
            x = (left + right) * .5f + 20 * scale;
            y = slot == 1 ? bottom - 2410 * scale
                    : head ? top + 2550 * scale + Math.max(0, h - scale * 2140) * .24f
                    : bottom - 2370 * scale;
        }
    }
}
