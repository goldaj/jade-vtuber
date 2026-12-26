package fr.goldaj.jade;

import static fr.goldaj.jade.Ui.data;

import android.content.SharedPreferences;
import android.net.Uri;
import android.os.*;

import okhttp3.Response;

import org.json.*;

import java.util.*;

/** The Android session owns typed network requests and all transient UI state. */
final class JadeSession {
    static final String PRESENT = "/api/avatar/presentation",
            HAIR = "/api/avatar/hairstyle",
            REM = "/api/reminders";
    private static final String LOCAL_ENABLED = "local-outfit-enabled";
    static final String[] FLAGS = {
        "sound-toggle", "captions-enabled", LOCAL_ENABLED, "portrait-motion-enabled", "avatar-shake-enabled"
    };
    final JadeActivity a;
    final SharedPreferences prefs;
    final JadeApi api;
    final NativeScene scene;
    final Weather weather;
    final ClassicVoice classic;
    final NativeLive live;
    final Handler ui = new Handler(Looper.getMainLooper());
    private final Queue<Runnable> requests = new ArrayDeque<>();
    private Runnable result;
    boolean closed, online;
    // The retired model preference must not strand an upgraded app on r20.
    final String model = "next";
    String room, hair, sky = "", drawnSky = "", drawnRoom = "bedroom";
    Garments garments;
    private Garments temporary;
    private LocalOutfit local;
    private boolean loadingLocal, wearingLocal;
    private int outfitRequest, outfitEpoch;
    private String lastFitting = "";
    private final Runnable expireLocal = () -> updateLocal(null, 0);
    private JSONObject info = new JSONObject();
    private JSONArray lines = new JSONArray();
    private String image, notice = "", offerId = "", offerText = "", offerUrl = "", hint = "";
    private boolean voiceMode,
            changing,
            stream,
            changingStream,
            refreshing,
            polling,
            sending,
            postRoom,
            postHair;
    private boolean manualRoom, manualHair, drawing;
    private int revision = -1, page, roomVersion, hairVersion, listVersion;
    private volatile int boost;
    private String roomRevision = "", hairRevision = "", expectedRoom = "";
    private long offeredUntil;
    private final Runnable tick = this::poll;
    private final Runnable clear = this::expireCaption;
    private final LiveCaption liveCaption = new LiveCaption();

    JadeSession(JadeActivity activity) {
        a = activity;
        prefs = DeviceAccess.prefs(a);
        api = new JadeApi(a);
        hair = prefs.getString("hair", "classic");
        boolean previousTest = prefs.getBoolean("dynamicOutfit", false);
        String outfit = LocalOutfit.restored(prefs.getString("outfit", null), previousTest);
        if (prefs.contains("dynamicOutfit"))
            prefs.edit().remove("dynamicOutfit").putString("outfit", outfit).apply();
        garments = Garments.restored(outfit, prefs.getString("garments", ""));
        room = prefs.getString("room", "bedroom");
        boost = prefs.getInt("boost", 0);
        scene = new NativeScene(a, this);
        weather = new Weather(this);
        classic = new ClassicVoice(this);
        live = new NativeLive(this);
    }

    void request(String[] permissions, Runnable after) {
        if (closed) return;
        if (result != null) {
            requests.add(() -> request(permissions, after));
            return;
        }
        for (String p : permissions)
            if (!a.has(p)) {
                result = after;
                a.requestPermissions(permissions, 51);
                return;
            }
        after.run();
    }

    void permissionResult() {
        Runnable next = result;
        result = null;
        if (next != null && !closed) next.run();
        while (result == null && !requests.isEmpty()) requests.remove().run();
    }

    void open() {
        if (prefs.getBoolean("signedOut", false)) {
            a.failed("Tu es déconnecté de Jade.");
            return;
        }
        showRoom();
        api.get(
                "/api/android/info",
                r -> {
                    info = r;
                    online = true;
                    render();
                    a.updates.announced(a, r);
                    refresh();
                    resume();
                },
                a::failed);
    }

    boolean flag(String key) {
        return prefs.getBoolean(key, !key.equals("captions-enabled"));
    }

    void refresh() {
        if (!online || refreshing || closed) return;
        refreshing = true;
        api.get(
                "/api/voice/preferences",
                r -> {
                    refreshing = false;
                    preference(r);
                },
                e -> {
                    refreshing = false;
                    notice = e;
                    render();
                });
        if (!changingStream)
            api.get(
                    "/api/stream",
                    r -> {
                        if (!changingStream) stream = r.optBoolean("enabled");
                        render();
                    },
                    e -> {});
    }

    void preference(JSONObject r) {
        if (r.optInt("revision", -1) < revision) return;
        revision = r.optInt("revision", 0);
        voiceMode = r.optString("mode").equals("live");
        if (!voiceMode) {
            live.stop("mode_off");
            live.failed = false;
        }
        notice = "";
        render();
    }

    void resume() {
        if (!online || !a.foreground || closed) return;
        scene.play(a.stage.getVisibility() == android.view.View.VISIBLE);
        ui.removeCallbacks(tick);
        ui.post(tick);
        scene.observe();
        weather.refresh(false);
    }

    void pause() {
        ui.removeCallbacks(tick);
        outfitEpoch++;
        updateLocal(null, 0);
        live.stop("background");
        classic.pause();
        scene.play(false);
        scene.observe();
        weather.pause();
        offerText = "";
        offerId = "";
    }

    void close() {
        if (closed) return;
        pause();
        closed = true;
        classic.cancel();
        scene.close();
        live.close();
        api.close();
        ui.removeCallbacksAndMessages(null);
        requests.clear();
    }

    void showRoom() {
        final String wanted = room, world = RoomView.exterior(wanted, sky);
        int n = ++page;
        drawing = true;
        scene.backdrop.select(
                wanted,
                world,
                () -> {
                    if (n != page || closed) return;
                    drawing = false;
                    drawnRoom = wanted;
                    drawnSky = world;
                    prefs.edit().putString("room", wanted).apply();
                    weather.report();
                    sendRoom();
                    render();
                },
                () -> {
                    if (n != page || closed) return;
                    drawing = false;
                    if (!world.isEmpty()) {
                        sky = "";
                        showRoom();
                        return;
                    }
                    room = drawnRoom;
                    manualRoom = false;
                    expectedRoom = "";
                    a.notice("Décor indisponible. La pièce précédente reste affichée.");
                    render();
                });
    }

    private void sendRoom() {
        if (!online || postRoom || drawing || (!manualRoom && expectedRoom.isEmpty())) return;
        int seq = roomVersion;
        JSONObject body =
                manualRoom
                        ? data("room", room)
                        : data(
                                "room",
                                room,
                                "revision",
                                expectedRoom.equals("initial") ? JSONObject.NULL : expectedRoom);
        postRoom = true;
        api.post(
                PRESENT,
                body,
                r -> {
                    postRoom = false;
                    if (seq != roomVersion) {
                        sendRoom();
                        return;
                    }
                    if (r.optString("status").equals("accepted")) {
                        roomVersion++; // Ignore a presentation read begun before this
                        // acknowledgement.
                        roomRevision = r.optString("revision");
                    }
                    manualRoom = false;
                    expectedRoom = "";
                },
                error -> {
                    postRoom = false;
                    if (seq != roomVersion) sendRoom();
                });
    }

    private void sendHair() {
        if (!online || postHair || !manualHair) return;
        final int seq = hairVersion;
        postHair = true;
        api.post(
                HAIR,
                data("style", hair),
                response -> {
                    postHair = false;
                    if (seq != hairVersion) {
                        sendHair();
                        return;
                    }
                    hairVersion++;
                    manualHair = false;
                    acceptHair(response);
                },
                e -> {
                    postHair = false;
                    if (seq != hairVersion) sendHair();
                });
    }

    private void acceptHair(JSONObject command) {
        if (command == null || manualHair || !model.equals("next")) return;
        String next = command.optString("style"), ref = command.optString("revision");
        if (!next.matches("classic|floral-long-bob")
                || !ref.matches("[a-f0-9]{32}")
                || ref.equals(hairRevision)) return;
        setHair(next);
        int seq = hairVersion;
        api.post(
                HAIR,
                data("style", next, "revision", ref),
                r -> {
                    if (seq == hairVersion && r.optString("status").equals("accepted"))
                        hairRevision = ref;
                },
                e -> {});
    }

    private void setHair(String next) {
        hair = next;
        prefs.edit().putString("hair", next).apply();
        scene.avatar.hair(next.equals("floral-long-bob"));
        render();
    }

    private void poll() {
        if (closed || !online || !a.foreground) return;
        ui.removeCallbacks(tick);
        ui.postDelayed(tick, 2200);
        if (offerText.length() > 0 && SystemClock.elapsedRealtime() > offeredUntil) {
            offerText = "";
            render();
        }
        if (polling) return;
        weather.refresh(false);
        sendHair();
        sendRoom();
        polling = true;
        final int selected = roomVersion, cut = hairVersion;
        final String thread = api.thread;
        final int epoch = outfitEpoch;
        final long started = SystemClock.elapsedRealtime();
        api.get(
                PRESENT,
                out -> {
                    polling = false;
                    if (!a.foreground || closed || !thread.equals(api.thread)) return;
                    if (epoch == outfitEpoch) updateLocal(out.optJSONObject("localOutfit"), started);
                    JSONObject choice = out.optJSONObject("room");
                    if (choice != null
                            && selected == roomVersion
                            && !manualRoom
                            && !postRoom
                            && !drawing) {
                        String rev =
                                choice.isNull("revision")
                                        ? "initial"
                                        : choice.optString("revision");
                        String next = choice.optString("room");
                        if (!rev.equals(roomRevision)
                                && (rev.equals("initial")
                                        || RoomView.supports(next))) {
                            expectedRoom = rev;
                            if (!rev.equals("initial")) room = next;
                            if (!drawnRoom.equals(room)) showRoom();
                            else sendRoom();
                        }
                    }
                    if (cut == hairVersion) acceptHair(out.optJSONObject("hairstyle"));
                    if (epoch == outfitEpoch) acceptFitting(out.optJSONObject("fitting"));
                    weather.position(out.optJSONObject("position"));
                    offer(out.optJSONObject("device"));
                    JSONArray moves = out.optJSONArray("motions");
                    for (int i = 0; moves != null && i < moves.length(); i++)
                        if (moves.optJSONObject(i) != null) scene.cue(moves.optJSONObject(i));
                    scene.observe();
                },
                e -> {
                    polling = false;
                    if (epoch == outfitEpoch) updateLocal(null, 0);
                });
    }

    boolean supportsOutfits() {
        return model.equals("next") && !scene.ar() && scene.avatar.hasOutfits();
    }

    private void acceptFitting(JSONObject command) {
        if (command == null || !supportsOutfits() || !scene.avatar.hasDressing || loadingLocal) return;
        String id = command.optString("id");
        if (id.isEmpty() || id.equals(lastFitting)) return;
        lastFitting = id;
        String before = command.optString("before");
        Garments.Fitting next = Garments.Fitting.read(command.optString("after"), localAvailable());
        if (next == null || !selectionKey().equals(before)) return;
        if (next.fit.local() && !wearingLocal) {
            chooseLocal(next.fit, next, before);
        } else {
            accessories(next);
            apply(next.fit);
        }
    }

    private String selectionKey() {
        return current().fitKey(scene.avatar.shoes, scene.avatar.jewels) + "/" + scene.avatar.decoration;
    }

    private void accessories(Garments.Fitting next) {
        if (next.decoration != null) {
            scene.avatar.decoration = next.decoration;
            prefs.edit().putString("decoration", next.decoration).apply();
        }
        scene.avatar.shoes = next.shoes;
        scene.avatar.jewels = next.jewels;
        prefs.edit().putString("shoes", next.shoes).putString("jewels", String.join(",", next.jewels)).apply();
    }

    private void updateLocal(JSONObject offer, long requested) {
        long now = SystemClock.elapsedRealtime();
        LocalOutfit next = offer != null && flag(LOCAL_ENABLED) && supportsOutfits() && a.foreground
                ? LocalOutfit.renew(local, offer.optString("sha256"), offer.optInt("bytes"),
                        offer.optString("moc"), scene.avatar.outfitMoc(), requested, now)
                : null;
        ui.removeCallbacks(expireLocal);
        if (next != null) ui.postDelayed(expireLocal, next.until - now);
        if (local == next) return;
        if (local != null) local.until = 0;
        local = next;
        restoreOutfit();
        render();
    }

    private void restoreOutfit() {
        outfitRequest++;
        loadingLocal = wearingLocal = false;
        temporary = null;
        scene.avatar.outfit(garments);
    }

    private void localFailed(int request) {
        if (request != outfitRequest || closed) return;
        updateLocal(null, 0);
        if (a.foreground) a.notice("Tenue locale indisponible. Ta tenue précédente est conservée.");
    }

    Garments current() {
        return wearingLocal && temporary != null && localAvailable() ? temporary : garments;
    }

    private void apply(Garments next) {
        if (next.local()) {
            if (!wearingLocal) {
                chooseLocal(next, null, null);
                return;
            }
            temporary = next;
            scene.avatar.updateLocal(next);
        } else {
            garments = next;
            prefs.edit().putString("outfit", next.outfit).putString("garments", next.saved()).apply();
            restoreOutfit();
        }
        render();
    }

    private void chooseLocal(Garments next, Garments.Fitting fitting, String before) {
        LocalOutfit offer = local;
        if (offer == null || !offer.valid(SystemClock.elapsedRealtime()) || wearingLocal)
            return;
        final int request = ++outfitRequest;
        loadingLocal = true;
        render();
        api.async(
                () -> {
                    try (Response response = api.call(LocalOutfit.PATH, null, null, false, false, api.thread)) {
                        if (!"image/png".equals(response.header("Content-Type")) || response.body() == null)
                            throw new java.io.IOException("texture");
                        return offer.read(response.body().byteStream());
                    }
                },
                bytes -> {
                    if (request != outfitRequest || closed || local != offer) return;
                    if (!supportsOutfits() || !a.foreground || !offer.valid(SystemClock.elapsedRealtime())
                            || !offer.moc.equals(scene.avatar.outfitMoc())) {
                        updateLocal(null, 0);
                        return;
                    }
                    loadingLocal = false;
                    if (fitting != null) {
                        if (!selectionKey().equals(before)) {
                            render();
                            return;
                        }
                        accessories(fitting);
                    }
                    wearingLocal = true;
                    temporary = next;
                    scene.avatar.localOutfit(offer, bytes, next, () -> localFailed(request));
                    render();
                },
                error -> localFailed(request));
    }

    private void offer(JSONObject pick) {
        if (pick == null || offerId.equals(pick.optString("id"))) return;
        String value = pick.optString("value");
        boolean route = pick.optString("kind").equals("route");
        if (!route && !value.matches("[a-zA-Z0-9_-]{10,90}")) return;
        offerId = pick.optString("id");
        offeredUntil = SystemClock.elapsedRealtime() + pick.optLong("expires_in") * 1000;
        offerText = route ? "Voir l’itinéraire vers " + value : "Ouvrir la playlist YouTube";
        offerUrl =
                route
                        ? "https://www.google.com/maps/dir/?api=1&destination=" + Uri.encode(value)
                        : "https://www.youtube.com/playlist?list=" + value;
        offerStatus("displayed");
        render();
    }

    private void offerStatus(String state) {
        api.report(PRESENT, data("device", data("id", offerId, "status", state)));
    }

    void choose(String field, String value) {
        switch (field) {
            case "room-selector":
                if (!RoomView.supports(value)) return;
                room = value;
                roomVersion++;
                manualRoom = true;
                showRoom();
                break;
            case "avatar-hairstyle-selector":
                hairVersion++;
                manualHair = true;
                setHair(value);
                sendHair();
                break;
            case "decoration":
                if (!supportsOutfits() || !scene.avatar.hasDressing || !Garments.decoration(value)) return;
                scene.avatar.decoration = value;
                prefs.edit().putString(field, value).apply();
                break;
            case "shoes":
                if (!supportsOutfits() || !scene.avatar.hasDressing || !value.equals(Dressing.shoes(value))) return;
                scene.avatar.shoes = value;
                prefs.edit().putString(field, value).apply();
                break;
            case "jewels":
                if (!supportsOutfits() || !scene.avatar.hasDressing) return;
                scene.avatar.jewels = current().toggleJewel(scene.avatar.jewels, value);
                prefs.edit().putString(field, String.join(",", scene.avatar.jewels)).apply();
                break;
            case "top":
            case "bottom":
            case "layers":
                if (!supportsOutfits() || !scene.avatar.hasDressing) return;
                apply(current().choose(field, value));
                return;
            case "avatar-outfit-selector":
                if (!supportsOutfits() || (!"local".equals(value) && R21Outfits.index(value) < 0)) return;
                apply(Garments.preset(value));
                return;
        }
        render();
    }

    void boost(int n) {
        boost = n;
        prefs.edit().putInt("boost", n).apply();
        live.volume();
    }

    int boost() {
        return boost;
    }

    void click(String key) {
        if (!online) return;
        switch (key) {
            case "new-chat":
                if (busy()) return;
                live.stop("new_thread");
                offerText = "";
                offerId = "";
                a.subtitle("");
                lines = new JSONArray();
                api.thread = JadeApi.id();
                hint = "";
                a.chat.renderMessages(lines);
                break;
            case "recent-chat":
                String requestedThread = api.thread;
                api.post(
                        "/api/chat/recent",
                        data(),
                        r -> {
                            if (!requestedThread.equals(api.thread)) return;
                            JSONObject turn = r.optJSONObject("turn");
                            if (turn == null) {
                                a.notice("Aucun échange récent disponible.");
                                return;
                            }
                            line(
                                    "history",
                                    turn.optString("question") + "\n\n" + turn.optString("reply"),
                                    null);
                        },
                        a::notice);
                return;
            case "avatar-recenter":
                scene.reset();
                break;
            case "ar-lite-toggle":
                outfitEpoch++;
                updateLocal(null, 0);
                scene.toggleAr();
                weather.report();
                break;
            case "device-link":
            case "device-dismiss":
                if (SystemClock.elapsedRealtime() < offeredUntil && !offerText.isEmpty()) {
                    boolean open = key.equals("device-link");
                    if (open) a.external(offerUrl);
                    offerStatus(open ? "selected" : "dismissed");
                }
                offerText = "";
                break;
            case "live-mode-retry":
                if (live.failed && voiceMode) live.retry();
                else refresh();
                return;
            case "live-mode-toggle":
                if (changing) return;
                changing = true;
                if (voiceMode) live.stop("mode_off");
                api.post(
                        "/api/voice/preferences",
                        data("mode", voiceMode ? "classic" : "live", "revision", revision),
                        r -> {
                            changing = false;
                            preference(r);
                        },
                        err -> {
                            changing = false;
                            a.notice(err);
                            refresh();
                            render();
                        });
                break;
            case "stream-mode-enabled":
                if (changingStream) return;
                changingStream = true;
                api.post(
                        "/api/stream",
                        data("enabled", !stream),
                        r -> {
                            changingStream = false;
                            stream = r.optBoolean("enabled");
                            notice = stream ? "Diffusion active." : r.optString("reason", "");
                            render();
                        },
                        err -> {
                            changingStream = false;
                            notice = err;
                            render();
                        });
                break;
            default:
                if (!Arrays.asList(FLAGS).contains(key)) return;
                boolean next = !flag(key);
                prefs.edit().putBoolean(key, next).apply();
                if (key.equals(LOCAL_ENABLED)) {
                    outfitEpoch++;
                    if (next) poll();
                    else if (local != null) {
                        updateLocal(null, 0);
                        scene.lookChanged();
                        return; // updateLocal already refreshed Config and the dressing.
                    }
                }
                if (key.equals("portrait-motion-enabled")) scene.backdrop.motion(next);
                if (key.equals("avatar-shake-enabled")) scene.shake(next);
                if (key.equals("captions-enabled") && !next) a.subtitle("");
                if (key.equals("sound-toggle")) {
                    live.volume();
                    if (!next) classic.silence();
                }
        }
        render();
    }

    boolean busy() {
        return sending || classic.active();
    }

    boolean speak(String action) {
        if (!online || closed || changing) return false;
        if ("tap".equals(action) && voiceMode) {
            live.toggle();
            return true;
        }
        if ("release".equals(action) || "cancel".equals(action)) {
            classic.finish(action.equals("release"));
            return true;
        }
        if (busy() || voiceMode || live.pressed()) return false;
        return classic.start();
    }

    void photo(String content) {
        image = content;
        hint = content == null ? "" : "Image prête à lire sur le PC.";
        render();
    }

    void submit(String value) {
        if (busy()) return;
        if (image == null) {
            if (value.trim().isEmpty()) return;
            sending = true;
            render();
            live.beforeText(() -> sendChat(value, null));
            return;
        }
        sending = true;
        render();
        String query = value.trim().isEmpty() ? "Lire le texte et les couleurs." : value.trim();
        api.post(
                "/api/perception/image",
                data("session", api.thread, "question", query, "png_b64", image),
                r -> {
                    String note = r.optString("observation", "");
                    line("me", query, null);
                    line(
                            "jade",
                            note,
                            new JSONArray()
                                    .put(data("draft", note, "label", "Reprendre dans le chat")));
                    a.chat.sent(value);
                    sending = false;
                    photo(null);
                },
                e -> {
                    sending = false;
                    hint = e;
                    render();
                });
        return;
    }

    void sendChat(String value, byte[] voice) {
        if (voice == null) {
            line("me", value, null);
            a.chat.sent(value);
        }
        hint = "";
        sending = true;
        render();
        classic.turn(value, voice, flag("sound-toggle") && a.foreground);
    }

    void finishChat(String issue, String restore) {
        if (closed) return;
        sending = false;
        hint = issue;
        render();
        if (!issue.isEmpty()) {
            a.notice(issue);
            if (!restore.isEmpty()) a.chat.draft(restore);
        }
    }

    void transcript(String id, JSONObject event) {
        if (closed) return;
        if (!liveCaption.accept(id, event.optLong("revision", -1))) return;
        JSONArray pieces = event.optJSONArray("segments");
        if (pieces == null) pieces = new JSONArray().put(event);
        if (event.optBoolean("replace"))
            for (int i = lines.length() - 1; i >= 0; i--) {
                if (id.equals(lines.optJSONObject(i).optString("session"))) lines.remove(i);
            }
        JSONObject last = null;
        String lastBody = "";
        for (int p = 0; p < pieces.length(); p++) {
            JSONObject row = pieces.optJSONObject(p);
            if (row == null) continue;
            String role = row.optString("role"), key = row.optString("segment_id");
            String body =
                    row.optString("text", "").replaceAll("(?i)\\[INTENT\\s*:[^\\]]*\\]", "").trim();
            if (body.isEmpty() || key.isEmpty() || !role.matches("assistant|user")) continue;
            String tag = row.optString("status", "");
            String label =
                    tag.equals("interrupted")
                            ? "Réponse interrompue"
                            : tag.equals("cancelled") ? "Tour annulé" : "Live";
            JSONObject item =
                    data(
                            "who",
                            role.equals("user") ? "me" : "jade",
                            "body",
                            body,
                            "session",
                            id,
                            "segment",
                            key,
                            "meta",
                            label,
                            "actions",
                            actions(row.optJSONArray("attachments")));
            int pos = -1;
            for (int i = lines.length() - 1; i >= 0; i--) {
                JSONObject old = lines.optJSONObject(i);
                if (id.equals(old.optString("session")) && key.equals(old.optString("segment"))) {
                    pos = i;
                    break;
                }
            }
            if (pos >= 0) {
                try {
                    lines.put(pos, item);
                } catch (JSONException ignored) {
                }
            } else lines.put(item);
            last = row;
            lastBody = body;
        }
        JSONArray extra = actions(event.optJSONArray("attachments"));
        if (extra.length() > 0) {
            for (int i = lines.length() - 1; i >= 0; i--)
                if (id.equals(lines.optJSONObject(i).optString("files"))) lines.remove(i);
            lines.put(data("who", "jade", "files", id, "body", "Documents", "actions", extra));
        }
        while (lines.length() > 160) lines.remove(0);
        if (last != null) {
            String next =
                    liveCaption.change(
                            last.optString("segment_id"),
                            last.optString("role"),
                            last.optString("status"),
                            lastBody);
            if (next != null && flag("captions-enabled")) {
                ui.removeCallbacks(clear);
                a.subtitle(next);
                if (!next.isEmpty()) {
                    keepCaption();
                    ui.postDelayed(clear, LiveCaption.HOLD_MS);
                }
            }
        }
        a.chat.renderMessages(lines);
    }

    private JSONArray actions(JSONArray files) {
        JSONArray actions = new JSONArray();
        for (int i = 0; files != null && i < files.length(); i++) {
            JSONObject row = files.optJSONObject(i);
            if (row == null) continue;
            String name = row.optString("name", "document"), url = row.optString("url", "");
            if (row.has("draft")) actions.put(row);
            else if (url.matches("/api/documents/[a-f0-9]{32}"))
                actions.put(data("label", "Télécharger " + name, "name", name, "url", url));
        }
        return actions;
    }

    void line(String who, String text, JSONArray files) {
        if (closed || text == null || text.isEmpty() && files == null) return;
        JSONArray actions = actions(files);
        if (lines.length() >= 160) lines.remove(0);
        lines.put(data("who", who, "body", text, "actions", actions));
        a.chat.renderMessages(lines);
        if (who.equals("jade") && !text.isEmpty()) caption(text);
    }

    // A reply may be received in one piece well before playback finishes. Only
    // extend an existing timer on expiry, never enqueue a timer per PCM frame.
    void keepCaption() {
        liveCaption.keep(SystemClock.uptimeMillis());
    }

    private void expireCaption() {
        long left = liveCaption.remaining(SystemClock.uptimeMillis());
        if (left > 0) ui.postDelayed(clear, left);
        else a.subtitle("");
    }

    private void caption(String text) {
        if (flag("captions-enabled")) {
            a.subtitle(text);
            ui.removeCallbacks(clear);
            ui.postDelayed(clear, Math.min(21000, 3600 + text.length() * 41L));
        }
    }

    void attachment(JSONObject item) {
        if (item.has("draft")) {
            a.chat.draft(item.optString("draft"));
            return;
        }
        String path = item.optString("url");
        if (!path.matches("/api/documents/[a-f0-9]{32}")) return;
        api.async(
                () -> {
                    try (Response r = api.call(path, null, null, false, false, api.thread)) {
                        if (r.body().contentLength() > 16000000) throw new java.io.IOException();
                        return r.body().bytes();
                    }
                },
                bytes ->
                        a.files.save(
                                item.optString("name", "document"),
                                "application/octet-stream",
                                bytes),
                a::notice);
    }

    void reminders(String action, String id, String title, String due) {
        int seq = ++listVersion;
        Object none = JSONObject.NULL;
        JSONObject req =
                data(
                        "action",
                        action,
                        "id",
                        id == null ? none : id,
                        "title",
                        title == null ? none : title,
                        "due_at",
                        due == null ? none : due);
        api.post(
                REM,
                req,
                r -> {
                    if (seq != listVersion) return;
                    if (action.equals("list")) a.reminders.show(r.optJSONArray("items"));
                    else {
                        a.alertSync();
                        reminders("list", null, null, null);
                    }
                },
                e -> {
                    if (seq == listVersion) a.reminders.failed(e);
                });
    }

    void sync() {
        api.post(
                REM,
                data("action", "android_schedule"),
                r -> {
                    if (!Alerts.enabled(a)) return;
                    Alerts.accept(a, r.optJSONArray("items"));
                    JadeApi.IO.execute(() -> ReminderSync.report(a.getApplicationContext(), 16));
                },
                err -> {});
    }

    static JSONObject choices(String current, String... items) {
        JSONArray values = new JSONArray();
        for (int i = 0; i < items.length; i += 2)
            values.put(new JSONArray().put(items[i]).put(items[i + 1]));
        return data("value", current, "options", values);
    }

    boolean localAvailable() {
        return local != null && local.valid(SystemClock.elapsedRealtime()) && supportsOutfits();
    }

    void render() {
        if (!online || closed) return;
        boolean available = localAvailable();
        JSONObject clothing = choices(current().matched(), LocalOutfit.menu(available));
        JSONObject fields =
                data(
                        "room-selector",
                                choices(
                                        room, "bedroom", "Chambre", "living", "Salon", "kitchen",
                                        "Cuisine", "dressing", "Dressing"),
                        "avatar-hairstyle-selector",
                                choices(
                                        hair,
                                        "classic",
                                        "Longs ébouriffés",
                                        "floral-long-bob",
                                        "Carré long"),
                        "avatar-outfit-selector",
                                clothing,
                        "live-mode-toggle",
                                data(
                                        "checked",
                                        voiceMode,
                                        "disabled",
                                        changing || revision < 0 || classic.active()),
                        "stream-mode-enabled", data("checked", stream, "disabled", changingStream));
        try {
            for (String k : FLAGS) fields.put(k, data("checked", flag(k)));
        } catch (JSONException ignored) {
        }
        JSONArray menus = new JSONArray();
        panel(menus, "weather", "Ambiance du décor");
        panel(menus, "discord", "Suivi Discord");
        if (info.optBoolean("reports")) panel(menus, "reports", "Bilans du PC");
        panel(menus, "context", "Suivi du contexte");
        panel(menus, "billing", "Suivi OpenAI");
        panel(menus, "branches", "Gestion Git des branches");
        panel(menus, "link", "Comptes associés");
        panel(menus, "notes", "Carnet de secours");
        boolean hot = voiceMode ? live.pressed() : classic.recording();
        a.changed(
                data(
                        "controls",
                        fields,
                        "panels",
                        menus,
                        "status",
                        hint,
                        "notices",
                        notice,
                        "retry",
                        revision < 0 || live.failed,
                        "ar",
                        scene.ar(),
                        "arReady",
                        true,
                        "live",
                        voiceMode,
                        "pressed",
                        hot,
                        "color",
                        voiceMode ? live.tone() : "classic",
                        "busy",
                        busy(),
                        "disabled",
                        !hot && (busy() || changing || revision < 0),
                        "image",
                        image != null,
                        "vision",
                        info.optBoolean("vision"),
                        "hair",
                        model.equals("next") && !scene.ar(),
                        "outfit",
                        supportsOutfits(),
                        "loadingLocal",
                        loadingLocal && available,
                        "offer",
                        offerText,
                        "boost",
                        boost));
    }

    private void panel(JSONArray arr, String key, String name) {
        arr.put(new JSONArray().put(key).put(name));
    }

    String notesOrigin() {
        return info.optString("notes", "");
    }
}
