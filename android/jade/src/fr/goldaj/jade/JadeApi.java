package fr.goldaj.jade;

import static fr.goldaj.jade.Ui.data;

import android.content.Context;
import android.os.*;

import okhttp3.*;

import org.json.*;

import java.io.*;
import java.util.UUID;
import java.util.concurrent.*;
import java.util.function.Consumer;

/** The native client knows one HTTPS origin. No cookies, embedded key or HTML login. */
final class JadeApi {
    static final ExecutorService IO = Executors.newFixedThreadPool(5);
    static final OkHttpClient HTTP =
            new OkHttpClient.Builder()
                    .connectTimeout(6, TimeUnit.SECONDS)
                    .readTimeout(70, TimeUnit.SECONDS)
                    .writeTimeout(15, TimeUnit.SECONDS)
                    .retryOnConnectionFailure(false)
                    .followRedirects(false)
                    .followSslRedirects(false)
                    .build();
    private static final MediaType JSON = MediaType.parse("application/json");
    private static final MediaType WAV = MediaType.parse("audio/wav");
    final String origin;
    final String bodyId = "body_" + id();
    volatile String thread = id();
    private final Handler ui = new Handler(Looper.getMainLooper());
    private volatile boolean closed;
    private String bearer = "";
    private long refresh;

    JadeApi(Context c) {
        origin = DeviceAccess.base(c);
    }

    static String id() {
        return UUID.randomUUID().toString().replace("-", "");
    }

    static String message(Exception e) {
        if (e instanceof Problem) return e.getMessage();
        if (e instanceof java.net.SocketTimeoutException)
            return "Le PC tarde à répondre. Réessaie.";
        if (e instanceof JSONException) return "Réponse incomplète du PC. Actualise ce panneau.";
        return "Connexion à Jade interrompue. Vérifie Tailscale et le PC.";
    }

    static String problem(String reason, String fallback) {
        switch (reason) {
            case "mobile_live_disabled":
                return "Le Live mobile est désactivé dans la configuration de Jade.";
            case "api_key_missing":
                return "La connexion OpenAI n’est pas configurée sur Jade.";
            case "live_unavailable":
                return "Le service Live de Jade n’est pas disponible. Vérifie que Jade est à jour"
                        + " et relancée.";
            case "live_state_unavailable":
                return "Jade ne peut pas vérifier l’état de la conversation Live. Réessaie dans"
                        + " quelques instants.";
            case "server_stopping":
                return "Jade est en cours d’arrêt. Réessaie après son redémarrage.";
            case "microphone_owned_by_other_client":
                return "Le micro Live est déjà ouvert sur un autre appareil.";
            case "previous_session_not_closed":
                return "La conversation Live précédente se ferme encore. Réessaie dans quelques"
                        + " instants.";
            case "close_unconfirmed":
                return "La fermeture de l’ancienne conversation n’a pas été confirmée. Appuie sur"
                        + " Réessayer pour reprendre.";
            case "creation_unconfirmed":
                return "Jade attend de confirmer l’ouverture précédente. Le micro est coupé.";
            case "live_mode_off":
                return "Le mode Live a été désactivé. Vérifie le choix dans Config.";
            case "preference_conflict":
                return "Le choix vocal a changé sur un autre appareil. Vérifie Config.";
            case "invalid_or_expired_live_lease":
                return "L’autorisation du micro a expiré. Touche le micro pour reprendre.";
            case "live_auth_failed":
                return "OpenAI refuse l’authentification de Jade. Vérifie sa connexion OpenAI côté"
                        + " serveur.";
            case "live_access_denied":
                return "Le compte OpenAI de Jade n’a pas accès au Live.";
            case "live_model_unavailable":
                return "Le modèle Live configuré n’est pas disponible pour le compte OpenAI de"
                        + " Jade.";
            case "live_quota_exceeded":
                return "Le quota du compte OpenAI est épuisé. Vérifie le compte utilisé par Jade.";
            case "live_rate_limited":
                return "OpenAI reçoit trop de demandes Live. Réessaie dans quelques instants.";
            case "live_connection_failed":
                return "Jade ne parvient pas à joindre OpenAI. Réessaie dans quelques instants.";
            case "live_open_failed":
                return "OpenAI n’a pas pu ouvrir la conversation Live. Réessaie dans quelques"
                        + " instants.";
            case "live_start_rate_limit":
                return "Plusieurs connexions Live en une minute. Patiente un instant puis touche le"
                        + " micro.";
            default:
                return fallback;
        }
    }

    static final class Problem extends IOException {
        final int code;

        Problem(int status, String text) {
            super(text);
            code = status;
        }
    }

    interface Job<T> {
        T run() throws Exception;
    }

    <T> void async(Job<T> work, Consumer<T> done, Consumer<String> error) {
        IO.execute(
                () -> {
                    if (closed) return;
                    try {
                        T value = work.run();
                        ui.post(
                                () -> {
                                    if (!closed) done.accept(value);
                                });
                    } catch (Exception e) {
                        ui.post(
                                () -> {
                                    if (!closed) error.accept(message(e));
                                });
                    }
                });
    }

    void get(String path, Consumer<JSONObject> ok, Consumer<String> failure) {
        async(() -> json(path, null), ok, failure);
    }

    void post(String path, JSONObject value, Consumer<JSONObject> ok, Consumer<String> failure) {
        async(() -> json(path, value), ok, failure);
    }

    void report(String path, JSONObject value) {
        post(path, value, r -> {}, err -> {});
    }

    boolean closed() {
        return closed;
    }

    void close() {
        closed = true;
    }

    private Request.Builder base(String path) throws IOException {
        if (origin.isEmpty() || !path.startsWith("/") || path.startsWith("//"))
            throw new Problem(0, "Adresse de Jade inconnue.");
        return new Request.Builder()
                .url(origin + path)
                .header("Origin", origin)
                .header("X-Jade-Android", "2")
                .header("User-Agent", "JadeAndroid/" + Installation.VERSION);
    }

    synchronized String token() throws IOException, JSONException {
        if (!bearer.isEmpty() && SystemClock.elapsedRealtime() < refresh) return bearer;
        Request req = base("/api/android/session").post(RequestBody.create("{}", JSON)).build();
        try (Response r = HTTP.newCall(req).execute()) {
            if (!r.isSuccessful())
                throw new Problem(
                        r.code(),
                        r.code() == 403
                                ? "Ce téléphone n’est pas reconnu. Vérifie le compte Tailscale et"
                                        + " le jumelage sur le PC."
                                : "Jade sur le PC n’est pas prête pour l’application Android.");
            String key = new JSONObject(r.body().string()).getString("ticket");
            if (!key.startsWith("jda2.") || key.length() > 256) throw new IOException();
            bearer = key;
            refresh = SystemClock.elapsedRealtime() + TimeUnit.HOURS.toMillis(10);
            return key;
        }
    }

    private synchronized void reset(String key) {
        if (bearer.equals(key)) bearer = "";
    }

    Response call(
            String path, JSONObject json, byte[] wav, boolean stream, boolean speak, String session)
            throws IOException, JSONException {
        return call(path, json, wav, stream, speak, session, null, 0);
    }

    Response apk(UpdatePackage update, long offset) throws IOException, JSONException {
        return call(
                "/api/android/" + update.digest + ".apk",
                null,
                null,
                false,
                false,
                thread,
                update.digest,
                offset);
    }

    private Response call(
            String path,
            JSONObject json,
            byte[] wav,
            boolean stream,
            boolean speak,
            String session,
            String digest,
            long offset)
            throws IOException, JSONException {
        for (int i = 0; i < 2; i++) {
            if (digest != null && closed) throw new IOException("Session fermée");
            String key = token();
            Request.Builder req =
                    base(path)
                            .header("Authorization", "Bearer " + key)
                            .header("X-Jade-Session", session)
                            .header("X-Jade-Body", bodyId);
            if (digest != null) {
                req.header("Accept-Encoding", "identity");
                if (offset > 0)
                    req.header("Range", "bytes=" + offset + "-")
                            .header("If-Range", "\"" + digest + "\"");
            }
            if (wav != null)
                req.post(RequestBody.create(wav, WAV)).header("X-Jade-Speak", speak ? "1" : "0");
            else if (json != null) req.post(RequestBody.create(json.toString(), JSON));
            if (stream) req.header("X-Jade-Stream", "1");
            Call request = HTTP.newCall(req.build());
            // A stalled presentation poll must not suppress the next PC check for 70 seconds.
            if (json == null && JadeSession.PRESENT.equals(path))
                request.timeout().timeout(4, TimeUnit.SECONDS);
            else if (LocalOutfit.PATH.equals(path))
                request.timeout().timeout(15, TimeUnit.SECONDS);
            Response response = request.execute();
            if (response.isSuccessful()) return response;
            try (Response error = response) {
                if (error.code() == 401 && i == 0) {
                    reset(key);
                    continue;
                }
                String reason = "";
                try {
                    reason = new JSONObject(error.body().string()).optString("error");
                } catch (JSONException ignored) {
                }
                String detail =
                        error.code() == 403
                                ? "Accès refusé par le PC."
                                : error.code() == 409
                                        ? "Jade est déjà occupée. Vérifie le micro et réessaie."
                                        : error.code() == 503
                                                ? "Cette fonction est indisponible sur le PC."
                                                : "La demande a échoué (" + error.code() + ").";
                throw new Problem(error.code(), problem(reason, detail));
            }
        }
        throw new IOException();
    }

    JSONObject json(String path, JSONObject value) throws IOException, JSONException {
        try (Response r = call(path, value, null, false, false, thread)) {
            return new JSONObject(r.body().string());
        }
    }

    WebSocket control(WebSocketListener events) throws IOException {
        return HTTP.newBuilder()
                .readTimeout(0, TimeUnit.MILLISECONDS)
                .build()
                .newWebSocket(
                        base("/api/live/control")
                                .header("Sec-WebSocket-Protocol", "jade-live-v1")
                                .build(),
                        events);
    }

    void receipt(String ref, String event, String conversation) {
        if (!ref.matches("[a-f0-9]{24}")) return;
        IO.execute(
                () -> {
                    try (Response ignored =
                            call(
                                    "/api/chat/receipt",
                                    data("ref", ref, "event", event),
                                    null,
                                    false,
                                    false,
                                    conversation)) {
                    } catch (Exception unavailable) {
                    }
                });
    }
}
