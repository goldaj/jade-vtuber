package fr.goldaj.jade;

import static fr.goldaj.jade.Ui.*;

import android.app.*;
import android.content.*;
import android.security.keystore.*;
import android.text.InputType;
import android.util.Base64;
import android.widget.*;

import okhttp3.*;

import org.json.*;

import java.nio.charset.StandardCharsets;
import java.security.*;
import java.time.*;
import java.util.*;

import javax.crypto.*;
import javax.crypto.spec.*;

/**
 * Local drafts survive a PC outage. The optional existing relay is a separate vault: its original
 * credential never goes to the PC, the relay or the APK.
 */
final class Notebook {
    private static final String RELAY = "https://[a-z0-9-]+(?:\\.[a-z0-9-]+)+\\.ts\\.net:9443";
    private static final String KEY = "jade.notes.android.2";
    private static final Object LOCK = new Object();
    private final Panels p;
    private final SharedPreferences store;
    private final String origin;
    private String relay = "";
    private EditText draft;
    private boolean remote;
    private long due;
    private JSONObject retry;
    private TextView when;

    private static byte[] bytes(String s) {
        return s.getBytes(StandardCharsets.UTF_8);
    }

    private static String hex(byte[] data) {
        StringBuilder text = new StringBuilder();
        for (byte b : data) text.append(String.format(Locale.ROOT, "%02x", b & 255));
        return text.toString();
    }

    private static byte[] derive(String pass, String label, String origin) throws Exception {
        Mac mac = Mac.getInstance("HmacSHA256");
        mac.init(new SecretKeySpec(bytes(pass), "HmacSHA256"));
        return mac.doFinal(bytes("jade-notes-v1/" + label + "/" + origin));
    }

    private static SecretKey deviceKey() throws Exception {
        KeyStore keys = KeyStore.getInstance("AndroidKeyStore");
        keys.load(null);
        if (keys.containsAlias(KEY)) return (SecretKey) keys.getKey(KEY, null);
        KeyGenerator g =
                KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore");
        g.init(
                new KeyGenParameterSpec.Builder(
                                KEY, KeyProperties.PURPOSE_ENCRYPT | KeyProperties.PURPOSE_DECRYPT)
                        .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                        .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                        .build());
        return g.generateKey();
    }

    private static String seal(SecretKey key, String id, JSONObject content) throws Exception {
        Cipher c = Cipher.getInstance("AES/GCM/NoPadding");
        c.init(Cipher.ENCRYPT_MODE, key);
        c.updateAAD(bytes(id));
        byte[] cipher = c.doFinal(bytes(content.toString())), iv = c.getIV();
        if (iv.length != 12) throw new GeneralSecurityException();
        byte[] output = Arrays.copyOf(iv, iv.length + cipher.length);
        System.arraycopy(cipher, 0, output, iv.length, cipher.length);
        return Base64.encodeToString(output, Base64.NO_WRAP);
    }

    private static JSONObject open(SecretKey key, String id, String box) throws Exception {
        byte[] raw = Base64.decode(box, Base64.DEFAULT);
        Cipher c = Cipher.getInstance("AES/GCM/NoPadding");
        c.init(Cipher.DECRYPT_MODE, key, new GCMParameterSpec(128, raw, 0, 12));
        c.updateAAD(bytes(id));
        return new JSONObject(
                new String(c.doFinal(raw, 12, raw.length - 12), StandardCharsets.UTF_8));
    }

    Notebook(Panels panels) {
        p = panels;
        store = DeviceAccess.prefs(p.a);
        origin = p.host.api.origin;
    }

    void stop() {
        draft = null;
        due = 0;
        retry = null;
        remote = false;
    }

    void open() {
        relay = p.host.notesOrigin();
        if (!p.a.connected) relay = store.getString("notes.site." + origin, "");
        if (relay.matches(RELAY)) store.edit().putString("notes.site." + origin, relay).apply();
        else relay = "";
        form();
    }

    private void form() {
        p.reset();
        p.textLine(
                remote
                        ? "Carnet chiffré du serveur de secours."
                        : "Brouillons privés sur ce téléphone. Ils sont disponibles même sans"
                              + " connexion.");
        if (!relay.isEmpty()) {
            p.button(
                    remote ? "Voir les brouillons du téléphone" : "Carnet partagé avec le PC",
                    false,
                    () -> {
                        if (draft != null && draft.length() > 0) {
                            p.a.notice("Enregistre d’abord ton brouillon.");
                            return;
                        }
                        p.begin();
                        remote = !remote;
                        due = 0;
                        retry = null;
                        form();
                    });
        }
        if (remote && !store.contains("notebook." + relay)) {
            unlock();
            return;
        }
        draft = p.ui.field("Une idée pour Jade…", 1200);
        draft.setMinLines(2);
        draft.setMaxLines(5);
        draft.setInputType(
                InputType.TYPE_CLASS_TEXT
                        | InputType.TYPE_TEXT_FLAG_MULTI_LINE
                        | InputType.TYPE_TEXT_FLAG_CAP_SENTENCES);
        p.ui.add(p.body, draft, 12);
        when = p.button("Ajouter une date de rappel", false, this::date);
        p.button(
                "Garder pour plus tard",
                true,
                () -> {
                    String value = draft.getText().toString().trim();
                    if (value.isEmpty()) {
                        draft.setError("Écris quelques mots.");
                        return;
                    }
                    if (due > 0 && value.length() > 180) {
                        draft.setError("Un rappel contient au plus 180 caractères.");
                        return;
                    }
                    if (retry == null
                            || !retry.optString("text").equals(value)
                            || retry.optLong("due", 0) != due) {
                        retry =
                                data(
                                        "text",
                                        value,
                                        "due",
                                        due == 0 ? JSONObject.NULL : due,
                                        "created",
                                        System.currentTimeMillis(),
                                        "id",
                                        JadeApi.id());
                    }
                    p.a.keyboardOff();
                    update("save", retry);
                });
        if (remote)
            p.button(
                    "Verrouiller ce carnet",
                    false,
                    () -> {
                        if (draft.length() > 0) {
                            draft.setError("Enregistre d’abord le brouillon.");
                            return;
                        }
                        p.begin();
                        store.edit().remove("notebook." + relay).apply();
                        form();
                    });
        p.button("Actualiser", false, () -> update("list", null));
        LinearLayout rows = p.ui.col();
        p.ui.add(p.body, rows, 4);
        list = rows;
        update("list", null);
    }

    private LinearLayout list;

    private void unlock() {
        p.textLine(
                "Le carnet partagé utilise son ancien chiffrement. Son activation facultative est"
                    + " indépendante de la connexion à Jade.");
        EditText key = p.ui.field("Clé d’origine du carnet", 4096);
        key.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_PASSWORD);
        key.setImportantForAutofill(android.view.View.IMPORTANT_FOR_AUTOFILL_NO);
        p.ui.add(p.body, key, 12);
        p.button(
                "Ouvrir le carnet partagé",
                true,
                () -> {
                    String value = key.getText().toString().trim();
                    key.setText("");
                    if (value.length() < 32) {
                        key.setError("Clé du carnet incomplète.");
                        return;
                    }
                    String site = relay;
                    int n = p.begin();
                    p.host.api.async(
                            () -> {
                                JSONObject grant =
                                        data(
                                                "access",
                                                hex(derive(value, "access", site)),
                                                "content",
                                                Base64.encodeToString(
                                                        derive(value, "content", site),
                                                        Base64.NO_WRAP));
                                call(site, grant, data("action", "list"));
                                synchronized (LOCK) {
                                    return seal(deviceKey(), site, grant);
                                }
                            },
                            cipher -> {
                                if (p.current(n)) {
                                    store.edit().putString("notebook." + site, cipher).apply();
                                    form();
                                }
                            },
                            msg -> {
                                if (p.current(n)) p.status(msg);
                            });
                });
    }

    private void date() {
        if (due > 0) {
            due = 0;
            when.setText("Ajouter une date de rappel");
            return;
        }
        LocalDateTime start = LocalDateTime.now().plusMinutes(15);
        new DatePickerDialog(
                        p.a,
                        (dp, y, m, d) ->
                                new TimePickerDialog(
                                                p.a,
                                                (tp, h, min) -> {
                                                    due =
                                                            LocalDateTime.of(y, m + 1, d, h, min)
                                                                    .atZone(ZoneId.systemDefault())
                                                                    .toInstant()
                                                                    .toEpochMilli();
                                                    when.setText(
                                                            Insights.date(data("t", due), "t")
                                                                    + " · Retirer la date");
                                                },
                                                start.getHour(),
                                                start.getMinute(),
                                                true)
                                        .show(),
                        start.getYear(),
                        start.getMonthValue() - 1,
                        start.getDayOfMonth())
                .show();
    }

    private JSONObject call(String site, JSONObject grant, JSONObject payload) throws Exception {
        if (!site.matches(RELAY)) throw new SecurityException();
        Request request =
                new Request.Builder()
                        .url(site + "/v1/notes")
                        .header("Origin", origin)
                        .header("Authorization", "Bearer " + grant.getString("access"))
                        .post(
                                RequestBody.create(
                                        payload.toString(), MediaType.parse("application/json")))
                        .build();
        Call call = JadeApi.HTTP.newCall(request);
        call.timeout().timeout(10, java.util.concurrent.TimeUnit.SECONDS);
        try (Response r = call.execute()) {
            if (!r.isSuccessful())
                throw new JadeApi.Problem(
                        r.code(),
                        r.code() == 401
                                ? "Clé du carnet refusée."
                                : r.code() == 409
                                        ? "Carnet plein ou note déjà retirée. Actualise la liste."
                                        : "Carnet de secours indisponible.");
            return new JSONObject(r.body().string());
        }
    }

    private void update(String action, JSONObject payload) {
        int n = p.begin();
        String site = remote ? relay : "";
        boolean saved = action.equals("save");
        if (saved) enable(draft, false);
        p.host.api.async(
                () -> {
                    synchronized (LOCK) {
                        SecretKey local = deviceKey();
                        JSONObject grant =
                                site.isEmpty()
                                        ? null
                                        : open(
                                                local,
                                                site,
                                                store.getString("notebook." + site, ""));
                        SecretKey key =
                                grant == null
                                        ? local
                                        : new SecretKeySpec(
                                                Base64.decode(
                                                        grant.getString("content"), Base64.DEFAULT),
                                                "AES");
                        JSONObject cmd = data("action", action);
                        if (payload != null) {
                            String id = payload.getString("id");
                            cmd.put("id", id);
                            if (saved) {
                                JSONObject note =
                                        data(
                                                "text",
                                                payload.getString("text"),
                                                "due",
                                                payload.get("due"),
                                                "created",
                                                payload.getLong("created"));
                                if (!payload.has("box")) payload.put("box", seal(key, id, note));
                                cmd.put("box", payload.getString("box"));
                            }
                        }
                        JSONArray rows;
                        if (grant != null) {
                            if (payload != null) {
                                JSONObject result = call(site, grant, cmd);
                                if (saved && !result.optBoolean("saved"))
                                    throw new JadeApi.Problem(0, "Enregistrement non confirmé.");
                            }
                            rows = call(site, grant, data("action", "list")).getJSONArray("notes");
                        } else {
                            JSONObject notes =
                                    new JSONObject(store.getString("local.notes." + origin, "{}"));
                            if (saved) {
                                if (notes.length() >= 24 && !notes.has(cmd.getString("id")))
                                    throw new JadeApi.Problem(
                                            0, "Carnet plein. Retire un brouillon.");
                                notes.put(cmd.getString("id"), cmd.getString("box"));
                            } else if (payload != null) notes.remove(cmd.getString("id"));
                            if (payload != null
                                    && !store.edit()
                                            .putString("local.notes." + origin, notes.toString())
                                            .commit()) throw new java.io.IOException();
                            rows = new JSONArray();
                            for (Iterator<String> it = notes.keys(); it.hasNext(); ) {
                                String id = it.next();
                                rows.put(data("id", id, "box", notes.getString(id)));
                            }
                        }
                        ArrayList<JSONObject> result = new ArrayList<>();
                        for (int i = 0; i < rows.length(); i++) {
                            JSONObject row = rows.getJSONObject(i);
                            try {
                                String id = row.getString("id");
                                JSONObject item = open(key, id, row.getString("box"));
                                item.put("id", id);
                                result.add(item);
                            } catch (Exception e) {
                                throw new JadeApi.Problem(
                                        0, "Un brouillon est illisible. Le carnet a été conservé.");
                            }
                        }
                        result.sort(
                                (x, y) -> Long.compare(y.optLong("created"), x.optLong("created")));
                        return result;
                    }
                },
                items -> {
                    if (!p.current(n)) return;
                    enable(draft, true);
                    if (saved) {
                        draft.setText("");
                        retry = null;
                        due = 0;
                        when.setText("Ajouter une date de rappel");
                    }
                    p.status(
                            items.isEmpty()
                                    ? "Aucun brouillon."
                                    : items.size() + " / 24 brouillons");
                    list.removeAllViews();
                    for (JSONObject item : items) row(item);
                },
                msg -> {
                    if (p.current(n)) {
                        enable(draft, true);
                        p.status(msg);
                    }
                });
    }

    private void row(JSONObject item) {
        LinearLayout box = p.ui.card(list);
        p.ui.pad(box, 12, 10);
        boolean reminder = !item.isNull("due");
        box.addView(
                p.ui.label(
                        (reminder ? "Rappel · " : "Message · ")
                                + Insights.date(item, reminder ? "due" : "created"),
                        13,
                        MUTED));
        String text = item.optString("text");
        TextView content = p.ui.label(text, 16, FG);
        content.setTextIsSelectable(true);
        p.ui.add(box, content, 6);
        if (p.a.connected)
            p.ui.add(
                    box,
                    p.ui.action(
                            reminder ? "Préparer le rappel" : "Reprendre dans le chat",
                            true,
                            v -> {
                                p.a.navigate(reminder ? "reminders" : "chat");
                                if (reminder)
                                    p.a.reminders.add(
                                            text,
                                            Instant.ofEpochMilli(item.optLong("due"))
                                                    .atZone(ZoneId.systemDefault())
                                                    .toLocalDateTime()
                                                    .toString());
                                else p.a.chat.draft(text);
                            }),
                    8);
        p.ui.add(
                box,
                p.ui.action(
                        "Retirer",
                        false,
                        v ->
                                p.confirm(
                                        "Retirer ce brouillon ?",
                                        "Il sera supprimé de ce carnet.",
                                        () -> update("remove", item))),
                5);
    }
}
