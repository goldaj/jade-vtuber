package fr.goldaj.jade;

import static fr.goldaj.jade.Ui.*;

import android.text.InputType;
import android.view.*;
import android.view.inputmethod.EditorInfo;
import android.widget.*;

import fr.goldaj.jade.recette.R;

import org.json.*;

final class ChatPage {
    private final JadeActivity a;
    private final Ui ui;
    final LinearLayout root, tools;
    final ListView list;
    final EditText message;
    final TextView recent, fresh, status;
    final ImageButton photo, mic, send;
    final Messages rows = new Messages();
    private boolean image, busy;
    private String pendingDraft = "";

    ChatPage(JadeActivity activity) {
        a = activity;
        ui = a.ui;
        root = ui.col();
        ui.pad(root, 12, 4);
        tools = ui.row();
        recent = ui.action("Dernier échange", false, v -> a.click("recent-chat"));
        fresh = ui.action("Nouveau fil", false, v -> a.click("new-chat"));
        ui.weighted(tools, recent);
        ui.gap(tools, 6);
        ui.weighted(tools, fresh);
        ui.add(root, tools, 0);
        list = new ListView(a);
        list.setDivider(null);
        list.setSelector(android.R.color.transparent);
        list.setTranscriptMode(ListView.TRANSCRIPT_MODE_NORMAL);
        list.setAdapter(rows);
        list.setOverScrollMode(View.OVER_SCROLL_IF_CONTENT_SCROLLS);
        list.setVerticalScrollBarEnabled(false);
        list.setDescendantFocusability(ViewGroup.FOCUS_AFTER_DESCENDANTS);
        ui.weighted(root, list);
        status = ui.label("", 13, MUTED);
        status.setMaxLines(3);
        ui.pad(status, 6, 5);
        ui.add(root, status, 0);
        LinearLayout composer = ui.row();
        photo =
                ui.icon(
                        R.drawable.i_photo,
                        "Lire une image",
                        v -> {
                            if (image) a.session.photo(null);
                            else a.pickImage();
                        });
        composer.addView(photo, ui.dp(43), ui.dp(46));
        mic = a.microphone(false);
        composer.addView(mic, ui.dp(44), ui.dp(44));
        ui.gap(composer, 5);
        message = ui.field("Écris à Jade…", 1200);
        message.setInputType(message.getInputType() | InputType.TYPE_TEXT_FLAG_MULTI_LINE);
        message.setMaxLines(4);
        message.setImeOptions(EditorInfo.IME_FLAG_NO_EXTRACT_UI | EditorInfo.IME_ACTION_SEND);
        message.setOnEditorActionListener(
                (v, id, key) -> {
                    if (id == EditorInfo.IME_ACTION_SEND) {
                        sendText();
                        return true;
                    }
                    return false;
                });
        message.setOnKeyListener(
                (v, key, e) -> {
                    if (key != KeyEvent.KEYCODE_ENTER
                            || e.isShiftPressed()
                            || e.getDeviceId() == -1) return false;
                    if (e.getAction() == KeyEvent.ACTION_UP) sendText();
                    return true;
                });
        ui.weighted(composer, message);
        send = ui.icon(R.drawable.i_send, "Envoyer", v -> sendText());
        send.setColorFilter(WHITE);
        send.setBackground(ui.ink(GREEN, 16));
        ui.gap(composer, 5);
        composer.addView(send, ui.dp(46), ui.dp(46));
        ui.add(root, composer, 3);
    }

    private void sendText() {
        String s = message.getText().toString();
        if (busy || (!image && s.trim().isEmpty())) return;
        a.session.submit(s);
    }

    void sent(String s) {
        if (s.contentEquals(message.getText())) message.setText("");
        if (!pendingDraft.isEmpty() && message.length() == 0) {
            String next = pendingDraft;
            pendingDraft = "";
            draft(next);
        }
    }

    boolean drafting() {
        return message.length() > 0 || !pendingDraft.isEmpty() || image;
    }

    void draft(String value) {
        if (value.isEmpty() || value.contentEquals(message.getText())) return;
        if (message.length() != 0 || image) {
            pendingDraft = value;
            a.notice("Brouillon conservé. Le prochain texte sera proposé après l’envoi.");
            return;
        }
        message.setText(value);
        message.setSelection(message.length());
        if (value.length() > 1200)
            a.notice("Texte limité aux 1 200 premiers caractères. Relis avant d’envoyer.");
    }

    void render(JSONObject state) {
        busy = state.optBoolean("busy");
        image = state.optBoolean("image");
        String hint = state.optString("status");
        if (hint.startsWith("Connexion vérifiée")
                || hint.startsWith("Micro ")
                || hint.startsWith("Ouverture du micro")) hint = "";
        Ui.hint(status, hint);
        visible(photo, state.optBoolean("vision"));
        photo.setContentDescription(image ? "Retirer l’image" : "Lire une image");
        photo.setImageResource(image ? R.drawable.i_close : R.drawable.i_photo);
        photo.setBackground(ui.ink(image ? PALE : PAPER, 18));
        enable(photo, !busy);
        enable(send, !busy);
        enable(fresh, !busy);
        text(recent, state.optString("recent", "Dernier échange"));
        a.micState(mic, state);
    }

    void renderMessages(JSONArray lines) {
        if (lines == null) return;
        boolean bottom = list.getLastVisiblePosition() >= rows.getCount() - 2;
        rows.data = lines;
        rows.notifyDataSetChanged();
        if (bottom && lines.length() > 0) list.post(() -> list.setSelection(rows.getCount() - 1));
    }

    final class Messages extends BaseAdapter {
        JSONArray data = new JSONArray();

        public int getCount() {
            return data.length();
        }

        public JSONObject getItem(int i) {
            return data.optJSONObject(i);
        }

        public long getItemId(int i) {
            return i;
        }

        @Override
        public boolean areAllItemsEnabled() {
            return false;
        }

        @Override
        public boolean isEnabled(int index) {
            JSONArray actions = getItem(index).optJSONArray("actions");
            return actions != null && actions.length() > 0;
        }

        public View getView(int i, View unused, ViewGroup parent) {
            JSONObject m = getItem(i);
            boolean me = "me".equals(m.optString("who"));
            boolean history = "history".equals(m.optString("who"));
            LinearLayout frame = ui.col();
            frame.setPadding(me ? ui.dp(34) : 0, ui.dp(6), me ? 0 : ui.dp(26), 0);
            frame.setGravity(me ? Gravity.END : Gravity.START);
            LinearLayout bubble = ui.col();
            ui.pad(bubble, 14, 9);
            bubble.setBackground(ui.shape(me ? GREEN : history ? PALE : WHITE, 17));
            TextView content = ui.label(m.optString("body"), 16, me ? WHITE : FG);
            content.setTextIsSelectable(true);
            content.setLineSpacing(0, 1.14f);
            bubble.addView(content);
            String meta = m.optString("meta");
            if (!meta.isEmpty()) ui.add(bubble, ui.label(meta, 11, me ? 0xffd9ecdf : MUTED), 4);
            JSONArray actions = m.optJSONArray("actions");
            for (int j = 0; actions != null && j < actions.length(); j++) {
                JSONObject act = actions.optJSONObject(j);
                String label = act.optString("label");
                ui.add(
                        bubble,
                        ui.action(
                                label,
                                false,
                                v -> {
                                    a.session.attachment(act);
                                }),
                        6);
            }
            frame.addView(bubble, WRAP, WRAP);
            return frame;
        }
    }
}
