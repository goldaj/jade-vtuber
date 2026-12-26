package fr.goldaj.jade;

import static fr.goldaj.jade.Ui.data;

import android.os.SystemClock;

import okhttp3.Response;
import okhttp3.WebSocket;
import okhttp3.WebSocketListener;

import org.json.*;

/**
 * The PC owns the lease, the provider connection, tools and conversation. A local arm alone does
 * not open a billable remote session.
 */
final class NativeLive {
    final JadeSession host;
    NativeMedia media;
    boolean failed;
    private final String client = JadeApi.id();
    private WebSocket socket;
    private String thread = "", lease = "", session = "";
    private final MotionTurns turns = new MotionTurns();
    private boolean armed, ready, draining, opening, playing, tail, ending;
    private String phase = "absent", displayed = "idle";
    private int generation, transfers;
    private long ack,
            sequence,
            deadline,
            heartbeat = 1000,
            expiry = 5000,
            opened,
            tailAt,
            beginAt,
            lastPulse;

    private static long now() {
        return SystemClock.elapsedRealtime();
    }

    NativeLive(JadeSession host) {
        this.host = host;
    }

    boolean pressed() {
        return armed;
    }

    boolean active() {
        return armed || opening || draining || playing || tail || ending || transfers > 0;
    }

    String tone() {
        displayed = indicator();
        return displayed;
    }

    private String indicator() {
        return LiveIndicator.tone(
                armed, phase, opening, media != null && media.input.speaking, playing);
    }

    private void refreshIndicator() {
        if (!indicator().equals(displayed)) host.render();
    }

    void volume() {
        if (!host.flag("sound-toggle")) stop("sound_off");
        else if (media != null) media.volume(host.boost());
    }

    void toggle() {
        if (armed) {
            if (!opening && media != null && media.input.sent && !session.isEmpty() && !tail)
                drain();
            else stop("mute");
            return;
        }
        if (draining || ending) stop("mute_again");
        if (!host.flag("sound-toggle")) {
            host.a.notice("Active la voix de Jade dans Config pour parler en Live.");
            return;
        }
        if (!host.a.foreground || host.busy()) return;
        int n = ++generation;
        failed = false;
        armed = true;
        thread = host.api.thread;
        String keep = thread;
        sequence = lastPulse = 0;
        beginAt = now();
        host.render();
        host.ui.postDelayed(tick, 250);
        begin(n, keep);
    }

    // A rapid mute/unmute must not reuse a lease whose close is in flight.
    // Wait on the main queue without blocking gestures or the audio thread.
    private void begin(int n, String keep) {
        if (!armed || n != generation || host.closed) return;
        if (transfers != 0) {
            host.ui.postDelayed(() -> begin(n, keep), 100);
            return;
        }
        transfers++;
        // Release a late grant even if Android has already destroyed the Activity.
        JadeApi.IO.execute(
                () -> {
                    try {
                        JSONObject grant =
                                host.api.json(
                                        "/api/live/arm",
                                        data("client_id", client, "thread_id", keep));
                        String id = grant.getString("lease_id");
                        String token = host.api.token();
                        host.ui.post(
                                () -> {
                                    transfers--;
                                    if (n != generation || host.closed) {
                                        release(id, "cancelled");
                                        return;
                                    }
                                    lease = id;
                                    expiry =
                                            Math.max(
                                                    1500,
                                                    (long)
                                                            (grant.optDouble("lease_seconds", 5)
                                                                    * 1000));
                                    heartbeat =
                                            Math.max(
                                                    500,
                                                    Math.min(
                                                            expiry / 2,
                                                            (long)
                                                                    (grant.optDouble(
                                                                                    "heartbeat_seconds",
                                                                                    1)
                                                                            * 1000)));
                                    try {
                                        socket = host.api.control(new Control(n, id, keep, token));
                                    } catch (Exception unavailable) {
                                        fail("Impossible de joindre le contrôle Live.");
                                    }
                                });
                    } catch (Exception e) {
                        host.ui.post(
                                () -> {
                                    transfers--;
                                    if (n == generation) fail(JadeApi.message(e));
                                });
                    }
                });
    }

    private final class Control extends WebSocketListener {
        final String key, id, conversation;
        final int version;

        Control(int n, String id, String conversation, String key) {
            version = n;
            this.id = id;
            this.conversation = conversation;
            this.key = key;
        }

        public void onOpen(WebSocket ws, Response response) {
            host.ui.post(
                    () -> {
                        if (version != generation || ws != socket) {
                            ws.close(1000, "");
                            return;
                        }
                        ws.send(
                                data(
                                                "type",
                                                "auth",
                                                "token",
                                                key,
                                                "client_id",
                                                client,
                                                "thread_id",
                                                conversation,
                                                "lease_id",
                                                id)
                                        .toString());
                    });
        }

        public void onMessage(WebSocket ws, String text) {
            try {
                JSONObject event = new JSONObject(text);
                host.ui.post(
                        () -> {
                            if (version == generation && ws == socket) receive(event);
                        });
            } catch (JSONException bad) {
                lost(ws);
            }
        }

        private void lost(WebSocket ws) {
            host.ui.post(
                    () -> {
                        if (version != generation || ws != socket || ending) return;
                        fail("Le PC ne supervise plus le Live. Touche le micro pour reprendre.");
                    });
        }

        public void onClosed(WebSocket ws, int status, String reason) {
            lost(ws);
        }

        public void onFailure(WebSocket ws, Throwable error, Response response) {
            lost(ws);
        }
    }

    private void receive(JSONObject event) {
        String type = event.optString("type");
        JSONObject state = event.optJSONObject("state");
        if (state == null) state = event;
        switch (type) {
            case "ready":
                if (ready) return;
                ready = true;
                ack = now();
                snapshot(state);
                if (armed) {
                    standby();
                    pulse();
                }
                return;
            case "state":
                if (event.has("seq")) ack = now();
                snapshot(state);
                return;
            case "preference":
                host.preference(event);
                return;
            case "incident":
                if (!ending && event.optBoolean("fatal", true))
                    fail(
                            JadeApi.problem(
                                    event.optString("code"),
                                    "Live interrompu. Touche le micro pour reprendre."));
                return;
        }
        if (session.isEmpty() || !session.equals(event.optString("session_id"))) return;
        if (type.equals("transcript")
                || type.equals("live_transcript")
                || type.equals("attachments")) host.transcript(session, event);
        if (type.equals("intent")
                || type.equals("intent_pending")
                || type.equals("intent_unavailable")) {
            if (turns.accept(event.optString("turn_id"), type.equals("intent"))) {
                host.scene.express(event.optString("intent"));
                host.scene.perform(event.optJSONObject("gesture"), true);
            }
        }
    }

    private void standby() {
        if (!armed || media != null || ending) return;
        beginAt = now();
        host.a.setVolumeControlStream(android.media.AudioManager.STREAM_VOICE_CALL);
        media = new NativeMedia(this);
        media.arm();
        host.render();
    }

    private void snapshot(JSONObject state) {
        String status = state.optString("lease_state");
        String phase = state.optString("session_state", this.phase);
        String reason = state.optString("reason");
        if ("opening_unknown".equals(phase) || "close_unconfirmed".equals(phase)) {
            fail("Le PC vérifie encore la fermeture du Live. Réessaie dans un instant.");
            return;
        }
        if (status.equals("expired")) {
            fail("L’accès au micro Live a expiré.");
            return;
        }
        if (status.equals("closed")) {
            armed = false;
            ending = true;
            if (media != null) media.mute();
            host.render();
            if (session.isEmpty()) {
                finish();
                return;
            }
            if (!draining && !reason.matches("idle|provider_closed|mute|muted_draining|ready|")) {
                fail(
                        JadeApi.problem(
                                reason,
                                "La session Live s’est arrêtée. Touche le micro pour reprendre."));
                return;
            }
            endOfSpeech();
            return;
        }
        if (status.equals("draining") && !draining) {
            if (media != null) media.mute();
            armed = false;
            draining = true;
            deadline = now() + 15000;
            host.render();
        }
        if (!state.isNull("session_id") && session.isEmpty() && opening)
            session = state.optString("session_id", "");
        this.phase = phase;
        if ((phase.equals("absent") || phase.equals("closed")) && !session.isEmpty()) endOfSpeech();
        refreshIndicator();
    }

    private void endOfSpeech() {
        if (tail) return;
        tail = true;
        tailAt = now();
    }

    private final Runnable tick =
            new Runnable() {
                public void run() {
                    long t = now();
                    if (!armed && !draining && !ending) return;
                    if (draining && t >= deadline) {
                        stop("drain_timeout");
                        return;
                    }
                    if (!ready && t - beginAt > 8500) {
                        fail("Jade tarde à ouvrir le microphone Live.");
                        return;
                    }
                    if (ready && !ending && t - ack >= expiry) {
                        fail("Connexion Live perdue. Touche le micro pour reprendre.");
                        return;
                    }
                    if (tail
                            && (media == null
                                    || t - tailAt > 4500
                                    || (t - tailAt > 500 && t - media.lastSound > 400))) {
                        closeMedia();
                        if (ending || draining) {
                            finish();
                            return;
                        }
                        standby();
                    }
                    if (opening && t - opened > 10000) {
                        fail("Le réseau est trop lent pour établir le Live.");
                        return;
                    }
                    if (armed
                            && media != null
                            && !tail
                            && t - Math.max(beginAt, media.lastInput) > 4500) {
                        fail("Le micro ne fournit plus de son. Vérifie son accès dans Android.");
                        return;
                    }
                    if (playing && media != null && t - media.lastSound > 250) playback(media, 0);
                    if (ready && t - lastPulse >= heartbeat) pulse();
                    host.ui.postDelayed(this, 200);
                }
            };

    void pulse() {
        // Local capture/playback transitions also matter between PC heartbeats.
        refreshIndicator();
        if (!ready || socket == null || ending || now() - lastPulse < 90) return;
        lastPulse = now();
        socket.send(
                data(
                                "type",
                                "heartbeat",
                                "seq",
                                ++sequence,
                                "visible",
                                true,
                                "capture",
                                armed ? "armed" : "closed",
                                "playback_active",
                                playing && !tail,
                                "speech_active",
                                armed && media != null && media.input.speaking)
                        .toString());
    }

    void wake(NativeMedia current) {
        if (!armed || current != media || opening || !session.isEmpty() || tail) return;
        opening = true;
        opened = now();
        host.render();
        current.offer();
    }

    void offer(NativeMedia current, String sdp) {
        if (!armed || media != current || !opening) return;
        host.api.post(
                "/api/live/sessions",
                data(
                        "client_id",
                        client,
                        "thread_id",
                        thread,
                        "lease_id",
                        lease,
                        "request_id",
                        JadeApi.id(),
                        "sdp",
                        sdp),
                r -> {
                    if (media != current || !armed || tail) return;
                    if (r.isNull("session_id") || r.isNull("sdp")) {
                        fail("Réponse Live incomplète.");
                        return;
                    }
                    session = r.optString("session_id");
                    current.answer(r.optString("sdp"));
                },
                message -> {
                    if (media == current) fail(message);
                });
    }

    void connected(NativeMedia current) {
        if (media != current || tail) return;
        opening = false;
        host.render();
        pulse();
    }

    void lost(NativeMedia current) {
        // A terminal server snapshot can cross a transport callback.
        host.ui.postDelayed(
                () -> {
                    if (media == current && !tail && !ending)
                        fail("Liaison audio Live interrompue.");
                },
                1050);
    }

    void playback(NativeMedia current, float volume) {
        if (media != current) return;
        boolean audible = now() - current.lastSound < 210;
        if (audible) host.keepCaption();
        if (playing != audible) {
            playing = audible;
            host.scene.avatar.voice(audible);
            if (audible && !session.isEmpty() && !tail && !ending && socket != null)
                socket.send(
                        data("type", "playback", "session_id", session, "state", "playing")
                                .toString());
            pulse();
        }
        host.scene.mouth(volume);
    }

    void fail(String message) {
        if (host.closed) return;
        failed = true;
        stop("client_error");
        host.a.notice(message);
    }

    private void drain() {
        armed = false;
        draining = true;
        deadline = now() + 15000;
        media.mute();
        host.render();
        pulse();
        int n = generation;
        host.api.post(
                "/api/live/sessions/close",
                data(
                        "client_id",
                        client,
                        "lease_id",
                        lease,
                        "reason",
                        "mute",
                        "drain",
                        true,
                        "release_arm",
                        true),
                r -> {
                    if (n != generation) return;
                    JSONObject state = r.optJSONObject("state");
                    snapshot(state == null ? r : state);
                },
                msg -> {
                    if (n == generation) stop("drain_failed");
                });
    }

    void retry() {
        if (armed || draining || ending || transfers != 0) return;
        failed = false;
        host.render();
        host.refresh();
        int n = generation;
        host.api.get(
                "/api/live/capabilities",
                r -> {
                    if (n != generation || host.closed) return;
                    JSONObject state = r.optJSONObject("state");
                    if (state != null
                            && "close_unconfirmed".equals(state.optString("session_state"))
                            && state.optBoolean("recovery_allowed")) {
                        host.api.post(
                                "/api/live/recover",
                                data(),
                                success -> {
                                    if (n == generation) host.refresh();
                                },
                                message -> {
                                    if (n == generation) fail(message);
                                });
                    } else if (!r.optBoolean("available")) {
                        fail(
                                JadeApi.problem(
                                        r.optString("reason"),
                                        "Le Live est encore indisponible sur le PC. Réessaie dans"
                                                + " un instant."));
                    }
                },
                error -> {
                    if (n == generation) fail(error);
                });
    }

    private void release(String id, String reason) {
        transfers++;
        JadeApi.IO.execute(
                () -> {
                    try {
                        host.api.json(
                                "/api/live/sessions/close",
                                data(
                                        "client_id",
                                        client,
                                        "lease_id",
                                        id,
                                        "reason",
                                        reason,
                                        "drain",
                                        false,
                                        "release_arm",
                                        true));
                    } catch (Exception ignored) {
                    } // the control socket and finite PC lease also close the session
                    finally {
                        host.ui.post(() -> transfers--);
                    }
                });
    }

    void beforeText(Runnable send) {
        stop("text");
        // A pending arm or close can outlive the button tap. The server also
        // retires a previous voice turn before processing /api/chat.
        waitForClose(send, now() + 4000);
    }

    private void waitForClose(Runnable send, long deadline) {
        if (host.closed) return;
        if (transfers == 0 || now() >= deadline) send.run();
        else host.ui.postDelayed(() -> waitForClose(send, deadline), 80);
    }

    void stop(String reason) {
        if (!armed && !ready && lease.isEmpty() && !draining) return;
        String held = lease;
        boolean retired = ending;
        finish();
        if (!held.isEmpty() && !retired) release(held, reason);
    }

    private void closeMedia() {
        if (media != null || !session.isEmpty()) host.scene.cancelPerformance();
        if (media != null) {
            media.close();
            media = null;
            host.scene.mouth(0);
            host.a.setVolumeControlStream(android.media.AudioManager.STREAM_MUSIC);
        }
        opening = playing = tail = false;
        phase = "absent";
        turns.clear();
        session = "";
    }

    private void finish() {
        generation++;
        host.ui.removeCallbacks(tick);
        armed = ready = draining = ending = false;
        lease = "";
        closeMedia();
        if (socket != null) {
            socket.close(1000, "");
            socket = null;
        }
        host.render();
    }

    void close() {
        stop("closed");
    }
}
