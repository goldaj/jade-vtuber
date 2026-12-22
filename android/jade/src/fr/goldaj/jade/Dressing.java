package fr.goldaj.jade;

import static fr.goldaj.jade.Ui.*;

import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.view.*;
import android.widget.*;
import fr.goldaj.jade.recette.R;
import org.json.*;
import java.util.Arrays;
import java.util.List;

/** Native controls over the one live stage. Only its cards receive touches. */
final class Dressing extends FrameLayout {
    private static final String[] KEYS = {"avatar-outfit-selector", "shoes", "avatar-hairstyle-selector",
            "jewels", "top", "bottom", "layers", "decoration"};
    private static final String[] SLOTS = {"outfit", "shoes", "hair", "jewels", "top", "bottom", "layers", "decoration"};
    private static final int[] GARMENTS = {0, 4, 5, 6};
    private static final String[] PARTS = {"Ensembles", "Hauts", "Bas", "Détails"};
    private static final String[] TABS = {"Tenue", "Chaussures", "Coupe", "Barrettes", "Bijoux"};
    private static final int[] TAB_SLOTS = {0, 1, 2, 7, 3};
    private static final String[] CLIPS = {"auto", "Avec la tenue", "none", "Sans barrette",
            "daisy", "Marguerite sauge", "rose", "Marguerite rose"};
    private static final int[] ICONS = {R.drawable.fit_tab_outfit, R.drawable.fit_tab_shoes,
            R.drawable.fit_tab_hair, R.drawable.fit_tab_decoration, R.drawable.fit_tab_jewels};
    private static final String[] SHOES = {"auto", "Avec la tenue", "green", "Salomés menthe",
            "gothic", "Bottines noires", "winter", "Chaussons", "rose", "Ballerines roses", "base", "Pieds nus"};
    private static final String[] JEWELS = {"drops", "Boucles rubis", "brooch", "Broche rubis"};
    private static final String[] LAYERS = {"cardigan", "Gilet sauge", "belt", "Ceinture rubis", "tights", "Collants noirs",
            "wrap", "Cache-cœur rose", "ribbon", "Nœud de taille", "socks", "Socquettes ivoire"};
    private static final String[] TOPS = {"rose", "Caraco ivoire", "winter", "Pull crème", "gothic", "Haut rétro",
            "green", "Haut fleuri", "base", "Brassière sauge"};
    private static final String[] BOTTOMS = {"rose", "Jupe brodée", "winter", "Pantalon flanelle", "gothic", "Jupe rétro",
            "green", "Jupe fleurie", "base", "Culotte sauge"};
    private static final int CREAM = 0xfafff9ee, GOLD = 0xffd9b685, LEAF = 0xff315b48;

    static String shoes(String id) {
        for (int i = 0; i < SHOES.length; i += 2) if (SHOES[i].equals(id)) return id;
        return "auto";
    }

    private static String[] parts(String[] items, boolean local, String title) {
        if (!local) return items;
        String[] result = Arrays.copyOf(items, items.length + 2);
        result[items.length] = "local";
        result[items.length + 1] = title;
        return result;
    }

    private static boolean multiple(int index) { return index == 3 || index == 6; }
    private boolean clothing() { return slot == 0 || (slot >= 4 && slot <= 6); }

    private final JadeActivity a;
    private final Ui ui;
    private final ImageButton hanger;
    private final LinearLayout rail, tray, strip, sections;
    private final TextView label, suggestion;
    private final LinearLayout offer;
    private final HorizontalScrollView scroll;
    private final TextView[] tabs = new TextView[TABS.length];
    private int mode, slot, part, stripWidth, renderedSlot = -1;
    private boolean open, proposing;
    private int proposed = -1;
    private String proposedId = "", proposedTitle = "";
    private boolean wasWorn;

    /** The last frame actually swapped by EGL. The UI can be ahead of it. */
    static final class Look {
        final Garments fit;
        final String shoes, hair, decoration;
        final List<String> jewels;

        Look(Garments fit, String shoes, String hair, List<String> jewels, String decoration) {
            this.decoration = decoration;
            this.fit = fit;
            this.shoes = shoes;
            this.hair = hair;
            this.jewels = jewels;
        }

        boolean wears(int part, String id) {
            switch (part) {
                case 0: return fit.matched().equals(id);
                case 1: return shoes.equals(id);
                case 2: return hair.equals(id);
                case 3: return fit.worn(jewels).contains(id);
                case 4: return fit.top.equals(id);
                case 5: return fit.bottom.equals(id);
                case 6: return fit.layers.contains(id);
                case 7: return decoration.equals(id);
                default: return false;
            }
        }

        boolean matches(Garments garment, String pair, String style, List<String> jewelry, String clip) {
            return fit == garment && shoes.equals(pair) && hair.equals(style) && jewels == jewelry && decoration.equals(clip);
        }
    }

    private void clearProposal() {
        proposing = false;
        proposed = -1;
        proposedId = proposedTitle = "";
        wasWorn = false;
    }

    JSONObject observation(Look look, boolean local) {
        if (look == null || (!local && look.fit.local())) return null;
        // An offer may immediately follow a tap. Do not compare it with the
        // old EGL frame while the selected pieces are still being drawn.
        if (proposed >= 0 && !look.matches(a.session.current(), a.session.scene.avatar.shoes,
                a.session.hair, a.session.scene.avatar.jewels, a.session.scene.avatar.decoration)) return null;
        if (proposed >= 0 && ((!local && proposedId.equals("local"))
                || wasWorn != look.wears(proposed, proposedId))) {
            clearProposal();
            refresh();
        }
        Object proposal = proposed < 0 ? JSONObject.NULL : new JSONArray().put(SLOTS[proposed]).put(proposedId);
        return data("outfit", look.fit.outfit, "top", look.fit.top, "bottom", look.fit.bottom,
                "layers", new JSONArray(look.fit.layers), "shoes", look.shoes, "hair", look.hair,
                "decoration", look.decoration,
                "jewels", look.jewels.contains("auto") ? "auto" : new JSONArray(look.jewels),
                "local", local, "section", open ? SLOTS[slot] : "", "proposal", proposal);
    }

    private void select(String field, String id, String title, boolean selected) {
        if (proposing) {
            proposing = false;
            proposed = slot;
            proposedId = id;
            proposedTitle = title;
            wasWorn = selected;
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
            final int part = TAB_SLOTS[i];
            TextView t = tabs[i] = ui.label(TABS[i], 11, LEAF);
            t.setGravity(Gravity.CENTER);
            t.setTypeface(Typeface.DEFAULT_BOLD);
            t.setSingleLine();
            t.setAutoSizeTextTypeUniformWithConfiguration(9, 11, 1, android.util.TypedValue.COMPLEX_UNIT_SP);
            t.setCompoundDrawablePadding(ui.dp(1));
            t.setFocusable(true);
            t.setOnClickListener(v -> {
                int index = part == 0 ? this.part : part;
                if (index != slot) {
                    slot = index;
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
        sections = ui.row();
        sections.setBackground(ui.shape(0xfff3e8d6, 20));
        ui.pad(sections, 2, 2);
        for (int i = 0; i < PARTS.length; i++) {
            int target = GARMENTS[i];
            TextView choice = ui.label(PARTS[i], 12, LEAF);
            choice.setGravity(Gravity.CENTER);
            choice.setSingleLine();
            choice.setTypeface(Typeface.DEFAULT_BOLD);
            choice.setAutoSizeTextTypeUniformWithConfiguration(9, 12, 1, android.util.TypedValue.COMPLEX_UNIT_SP);
            choice.setFocusable(true);
            choice.setOnClickListener(v -> {
                slot = part = target;
                refresh();
                a.session.scene.lookChanged();
            });
            sections.addView(choice, new LinearLayout.LayoutParams(0, MATCH, i == 0 ? 1.4f : 1));
        }
        tray.addView(sections, MATCH, ui.dp(36));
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
            if (mode == 0) slot = part = 0;
            visible(this, mode != 0);
        }
        if (open) refresh();
        return changed;
    }

    private void refresh() {
        if (!open) return;
        Avatar avatar = a.session.scene.avatar;
        Garments fit = a.session.current();
        boolean local = a.session.localAvailable();
        List<String> gems = fit.worn(avatar.jewels);
        JSONObject choices;
        if (slot == 1) choices = JadeSession.choices(avatar.shoes, SHOES);
        else if (slot == 3) choices = JadeSession.choices("", JEWELS);
        else if (slot == 4) choices = JadeSession.choices(fit.top, parts(TOPS, local, "Haut Local"));
        else if (slot == 5) choices = JadeSession.choices(fit.bottom, parts(BOTTOMS, local, "Bas Local"));
        else if (slot == 7) choices = JadeSession.choices(avatar.decoration, CLIPS);
        else if (slot == 6) choices = JadeSession.choices("", LAYERS);
        else {
            JSONObject controls = state.optJSONObject("controls");
            if (controls == null) return;
            choices = controls.optJSONObject(KEYS[slot]);
        }
        if (choices == null) return;
        JSONArray items = choices.optJSONArray("options");
        if (items == null || items.length() == 0 || stripWidth == 0) return;
        boolean loading = clothing() && state.optBoolean("loadingLocal");
        String active = loading ? "local" : choices.optString("value");
        String title = SettingsPage.selected(choices);
        if (slot == 3) title = gems.size() == 2 ? "Boucles et broche" : gems.contains("drops")
                ? "Boucles rubis" : gems.contains("brooch") ? "Broche rubis" : "Sans bijoux";
        else if (slot == 6) {
            StringBuilder description = new StringBuilder();
            for (int j = 0; j < LAYERS.length; j += 2) {
                if (!fit.layers.contains(LAYERS[j])) continue;
                if (description.length() > 0) description.append(" · ");
                description.append(LAYERS[j + 1].split(" ")[0]);
            }
            title = description.length() == 0 ? "Sans accessoires" : description.toString();
        } else if (slot == 0 && title.isEmpty()) title = "Tenue personnalisée";
        text(label, proposing ? "Choisis une pièce" : loading ? "Chargement…" : title);
        text(suggestion, proposing ? "Annuler la proposition ×" : proposed >= 0
                ? (multiple(proposed) && wasWorn ? "Retirer · " : "Proposé · ") + proposedTitle + " ×" : "♡ Proposer à Jade");
        suggestion.setTextColor(proposing || proposed >= 0 ? 0xff982f4a : 0xff945238);
        offer.setContentDescription(proposed >= 0 ? "Retirer la proposition « " + proposedTitle + " »"
                : proposing ? "Annuler la proposition" : label.getText() + ", proposer à Jade");
        if (renderedSlot != slot || strip.getChildCount() != items.length()) {
            renderedSlot = slot;
            for (int i = 0; i < tabs.length; i++) {
                boolean here = i == 0 ? clothing() : TAB_SLOTS[i] == slot;
                tabs[i].setSelected(here);
                tabs[i].setBackground(ui.ink(here ? 0xffdbe9d3 : 0, 16));
            }
            for (int i = 0; i < PARTS.length; i++) {
                TextView choice = (TextView) sections.getChildAt(i);
                boolean here = GARMENTS[i] == slot;
                choice.setSelected(here);
                choice.setBackground(ui.ink(here ? LEAF : 0, 16));
                choice.setTextColor(here ? WHITE : LEAF);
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
                final String itemTitle = option.optString(1);
                tile.setContentDescription(itemTitle);
                tile.setFocusable(true);
                final String field = KEYS[slot];
                tile.setOnClickListener(v -> select(field, id, itemTitle, v.isSelected()));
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
            boolean selected = slot == 3 ? gems.contains(tile.getTag()) : slot == 6
                    ? fit.layers.contains(tile.getTag()) : active.equals(tile.getTag());
            boolean shown = proposed == slot && proposedId.equals(tile.getTag());
            String verb = multiple(slot) ? (selected ? "Retirer " : "Ajouter ") : "";
            tile.setContentDescription((proposing ? "Proposer · " : "") + verb + items.optJSONArray(i).optString(1)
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
        if (slot == 3) return "drops".equals(id) ? R.drawable.fit_jewels_drops : R.drawable.fit_jewels_brooch;
        if (slot == 7) {
            switch (id) {
                case "daisy": return R.drawable.fit_decoration_daisy;
                case "rose": return R.drawable.fit_decoration_rose;
                case "none": return R.drawable.fit_decoration_none;
                default: return R.drawable.fit_hanger;
            }
        }
        if (slot == 6 && id.equals("wrap")) return R.drawable.fit_layers_wrap;
        if (slot == 6 && id.equals("ribbon")) return R.drawable.fit_layers_ribbon;
        if (slot == 6 && id.equals("socks")) return R.drawable.fit_layers_socks;
        if (slot == 6) return "cardigan".equals(id) ? R.drawable.fit_layers_cardigan
                : "tights".equals(id) ? R.drawable.fit_layers_tights : R.drawable.fit_layers_belt;
        if (slot == 4 || slot == 5) {
            switch (id) {
                case "rose": return slot == 4 ? R.drawable.fit_top_rose : R.drawable.fit_bottom_rose;
                case "winter": return slot == 4 ? R.drawable.fit_top_winter : R.drawable.fit_bottom_winter;
                case "gothic": return slot == 4 ? R.drawable.fit_top_gothic : R.drawable.fit_bottom_gothic;
                case "green": return slot == 4 ? R.drawable.fit_top_green : R.drawable.fit_bottom_green;
                case "base": return slot == 4 ? R.drawable.fit_top_base : R.drawable.fit_bottom_base;
                default: return R.drawable.fit_outfit_local;
            }
        }
        switch (id) {
            case "rose": return slot == 0 ? R.drawable.fit_outfit_rose : R.drawable.fit_shoes_rose;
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
        boolean compact = wide && h < ui.dp(clothing() ? 245 : 208);
        // The toolbar and navigation can leave less than 200dp on Home.
        boolean beside = w >= ui.dp(480) && h < ui.dp(209);
        boolean tiny = wide && h < ui.dp(209) && clothing();
        if (beside) card = Math.min(ui.dp(285), Math.max(ui.dp(221), Math.round(w * .34f)));
        int trayLeft = ui.dp(beside ? 121 : 12);
        boolean row = wide && !beside;
        int itemHeight = ui.dp(wide ? (compact ? 46 : 60) : h < ui.dp(520) ? 51 : 65);
        if (beside) itemHeight = Math.max(ui.dp(22), Math.min(ui.dp(43), (h - ui.dp(16)) / tabs.length));
        int railHeight = ui.dp(10) + (row ? itemHeight : tabs.length * itemHeight + (beside ? 0 : ui.dp(3 * (tabs.length - 1))));
        int railWidth = beside ? ui.dp(103) : wide ? card : ui.dp(82);
        int railLeft = wide ? ui.dp(12) : w - ui.dp(12) - railWidth;
        int rowHeight = tiny ? 36 : compact ? 44 : 54;
        tray.getChildAt(0).setLayoutParams(ui.lp(MATCH, ui.dp(rowHeight)));
        visible(sections, clothing());
        int optionHeight = tiny ? 25 : compact ? 30 : 36;
        int choiceHeight = tiny ? 40 : compact ? 44 : 52;
        LinearLayout.LayoutParams group = ui.lp(MATCH, ui.dp(optionHeight));
        group.bottomMargin = ui.dp(tiny ? 2 : 6);
        sections.setLayoutParams(group);
        scroll.setLayoutParams(ui.lp(MATCH, ui.dp(choiceHeight)));
        int trayHeight = ui.dp(rowHeight + choiceHeight + 9) +
                (clothing() ? group.height + group.bottomMargin : 0);
        int y = beside ? Math.max(0, (h - railHeight) / 2)
                : wide ? Math.max(0, (h - railHeight - trayHeight - ui.dp(7)) / 2)
                : Math.max(ui.dp(mode == 2 ? 61 : 44), (h - railHeight) / 2 - ui.dp(24));
        rail.setOrientation(row ? LinearLayout.HORIZONTAL : LinearLayout.VERTICAL);
        for (int i = 0; i < tabs.length; i++) {
            TextView t = tabs[i];
            LinearLayout.LayoutParams tab = row ? new LinearLayout.LayoutParams(0, itemHeight, 1)
                    : new LinearLayout.LayoutParams(MATCH, itemHeight);
            if (!wide && i != 0) tab.topMargin = ui.dp(3);
            t.setLayoutParams(tab);
            android.graphics.drawable.Drawable art = a.getDrawable(ICONS[i]);
            int edge = beside ? ui.dp(21) : Math.min(ui.dp(34), itemHeight - ui.dp(18));
            art.setBounds(0, 0, edge, edge);
            t.setCompoundDrawables(beside ? art : null, beside ? null : art, null, null);
        }
        if (stripWidth != card - ui.dp(18)) {
            stripWidth = card - ui.dp(18);
            renderedSlot = -1;
        }
        refresh();
        place(rail, railLeft, y, railWidth, railHeight);
        int trayTop = beside ? Math.max(0, (h - trayHeight) / 2)
                : wide ? y + railHeight + ui.dp(7) : h - trayHeight - ui.dp(12);
        place(tray, trayLeft, trayTop, card, trayHeight);
        a.session.scene.fitting(new Frame(clothing() ? 0 : slot,
                getPaddingLeft() + (wide ? trayLeft + card + ui.dp(5) : ui.dp(4)),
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
            boolean head = slot == 2 || slot == 3 || slot == 7;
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
