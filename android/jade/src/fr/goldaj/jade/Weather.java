package fr.goldaj.jade;

import static fr.goldaj.jade.Ui.data;

import android.Manifest;
import android.content.Context;
import android.content.SharedPreferences;
import android.location.*;
import android.os.*;

import org.json.*;

import java.util.*;
import java.util.function.Consumer;

/** The weather API receives rounded coordinates. A direct, requested phone fix stays separate. */
final class Weather {
    static final String PATH = "/api/world/weather";
    private static final String[] SEASONS = {"winter", "spring", "summer", "autumn"};
    private final JadeSession host;
    private final JadeActivity a;
    private final SharedPreferences prefs;
    private final Handler ui = new Handler(Looper.getMainLooper());
    private final LocationManager locations;
    private final ArrayList<Fix> active = new ArrayList<>();
    private JSONObject manual, place, observation;
    private String positionId = "", phase = "", season = "", condition = "";
    private int sequence, request;
    private long next, reported;
    private boolean busy;
    String status = "Décor d’origine";
    Runnable change = () -> {};

    Weather(JadeSession s) {
        host = s;
        a = s.a;
        prefs = s.prefs;
        locations = (LocationManager) a.getSystemService(Context.LOCATION_SERVICE);
        try {
            manual = new JSONObject(prefs.getString("city", ""));
        } catch (JSONException ignored) {
        }
    }

    boolean enabled() {
        return prefs.getBoolean("weather", true);
    }

    void enable(boolean on) {
        prefs.edit().putBoolean("weather", on).apply();
        next = 0;
        request++;
        busy = false;
        if (!on) {
            place = null;
            observation = null;
            update("Décor d’origine");
            paint();
        } else refresh(true);
    }

    void select(JSONObject city) {
        manual = city;
        if (city == null) prefs.edit().remove("city").apply();
        else prefs.edit().putString("city", city.toString()).apply();
        place = null;
        observation = null;
        enable(true);
    }

    private void update(String label) {
        status = label;
        change.run();
    }

    void refresh(boolean forced) {
        long now = System.currentTimeMillis();
        if (!host.online || !a.foreground || !enabled() || busy) return;
        if (now < next && !forced) {
            paint();
            return;
        }
        busy = true;
        int n = ++request;
        next = now + 120000;
        update("Actualisation de la météo…");
        if (manual != null) {
            get(n, manual);
            return;
        }
        fix(
                forced || !prefs.getBoolean("askedWeather", false),
                loc -> {
                    if (request != n) return;
                    prefs.edit().putBoolean("askedWeather", true).apply();
                    if (loc == null) {
                        fallback("Position indisponible. Décor d’origine.");
                        return;
                    }
                    get(
                            n,
                            data(
                                    "latitude",
                                    Math.round(loc.getLatitude() * 100) / 100d,
                                    "longitude",
                                    Math.round(loc.getLongitude() * 100) / 100d,
                                    "label",
                                    "Téléphone"));
                });
    }

    private void get(int n, JSONObject selected) {
        host.api.post(
                PATH,
                data(
                        "action",
                        "weather",
                        "latitude",
                        selected.optDouble("latitude"),
                        "longitude",
                        selected.optDouble("longitude")),
                result -> {
                    if (request != n) return;
                    if (!result.optString("status").equals("ready")
                            || !result.optString("condition")
                                    .matches("clear|cloud|rain|snow|fog|storm")
                            || result.optLong("expires_at") * 1000L <= System.currentTimeMillis()) {
                        fallback("Météo indisponible. Décor d’origine.");
                        return;
                    }
                    place = selected;
                    observation = result;
                    busy = false;
                    next = observation.optLong("expires_at") * 1000L;
                    String name = result.optString("condition");
                    update(
                            place.optString("label")
                                    + " · "
                                    + (name.equals("clear")
                                            ? "Dégagé"
                                            : name.equals("cloud")
                                                    ? "Nuageux"
                                                    : name.equals("snow")
                                                            ? "Neige"
                                                            : name.equals("rain")
                                                                    ? "Pluie"
                                                                    : name.equals("storm")
                                                                            ? "Orage"
                                                                            : "Brouillard"));
                    paint();
                },
                e -> {
                    if (n == request) fallback("Météo indisponible. Décor d’origine.");
                });
    }

    private void fallback(String error) {
        busy = false;
        observation = null;
        place = manual;
        update(error);
        paint();
    }

    private void paint() {
        boolean display = observation != null && enabled() && System.currentTimeMillis() < next;
        Calendar cal = Calendar.getInstance();
        if (place != null && !place.isNull("time_zone"))
            cal.setTimeZone(TimeZone.getTimeZone(place.optString("time_zone")));
        int h = cal.get(Calendar.HOUR_OF_DAY);
        phase = h < 6 || h >= 21 ? "night" : h < 9 ? "dawn" : h < 18 ? "day" : "dusk";
        int index = ((cal.get(Calendar.MONTH) + 1) % 12) / 3;
        season = SEASONS[(index + (place != null && place.optDouble("latitude") < 0 ? 2 : 0)) % 4];
        condition = display ? observation.optString("condition") : "";
        String sky = display ? season + "/" + condition + "/" + phase : "";
        if (!host.sky.equals(sky)) {
            host.sky = sky;
            host.showRoom();
        } else if (SystemClock.elapsedRealtime() - reported > 120000) report();
    }

    void report() {
        if (!host.online || host.closed) return;
        reported = SystemClock.elapsedRealtime();
        boolean ok = !host.sky.isEmpty() && host.sky.equals(host.drawnSky) && observation != null;
        Object none = JSONObject.NULL;
        host.api.report(
                PATH,
                data(
                        "action",
                        "report",
                        "instance",
                        host.api.bodyId,
                        "sequence",
                        ++sequence,
                        "visible",
                        a.foreground && !host.scene.ar(),
                        "room",
                        host.drawnRoom,
                        "season",
                        ok ? season : none,
                        "phase",
                        ok ? phase : none,
                        "condition",
                        ok ? condition : none,
                        "observed_at",
                        ok ? observation.optLong("observed_at") : none,
                        "expires_at",
                        ok ? observation.optLong("expires_at") : none,
                        "latitude",
                        place != null ? place.optDouble("latitude") : none,
                        "longitude",
                        place != null ? place.optDouble("longitude") : none,
                        "label",
                        manual != null && place != null ? manual.optString("label") : none));
    }

    void position(JSONObject command) {
        if (command == null || positionId.equals(command.optString("id"))) return;
        String id = positionId = command.optString("id"), thread = host.api.thread;
        fix(
                true,
                loc -> {
                    if (!thread.equals(host.api.thread) || !a.foreground || !id.equals(positionId))
                        return;
                    JSONObject result;
                    if (loc == null)
                        result = data("id", id, "status", permitted() ? "unavailable" : "denied");
                    else {
                        a.notice(
                                String.format(
                                        Locale.FRANCE,
                                        "Position du téléphone · %.6f, %.6f · ±%.0f m",
                                        loc.getLatitude(),
                                        loc.getLongitude(),
                                        loc.getAccuracy()));
                        result =
                                command.optBoolean("display_only")
                                        ? data("id", id, "status", "displayed")
                                        : data(
                                                "id",
                                                id,
                                                "status",
                                                "ok",
                                                "latitude",
                                                loc.getLatitude(),
                                                "longitude",
                                                loc.getLongitude(),
                                                "accuracy_m",
                                                loc.getAccuracy(),
                                                "timestamp_ms",
                                                loc.getTime());
                    }
                    host.api.report(JadeSession.PRESENT, data("position", result));
                });
    }

    private boolean permitted() {
        return a.has(Manifest.permission.ACCESS_COARSE_LOCATION)
                || a.has(Manifest.permission.ACCESS_FINE_LOCATION);
    }

    private void fix(boolean ask, Consumer<Location> then) {
        if (!permitted() && !ask) {
            then.accept(null);
            return;
        }
        Runnable call =
                () -> {
                    if (!a.foreground || !permitted() || locations == null) {
                        then.accept(null);
                        return;
                    }
                    Fix task = new Fix(then);
                    active.add(task);
                    task.begin();
                };
        if (permitted()) call.run();
        else
            host.request(
                    new String[] {
                        Manifest.permission.ACCESS_COARSE_LOCATION,
                        Manifest.permission.ACCESS_FINE_LOCATION
                    },
                    call);
    }

    void pause() {
        request++;
        busy = false;
        for (Fix f : new ArrayList<>(active)) f.stop();
        report();
    }

    private final class Fix implements LocationListener {
        final Consumer<Location> result;
        final Runnable timeout = () -> finish(null);

        Fix(Consumer<Location> reply) {
            result = reply;
        }

        void begin() {
            boolean listening = false;
            for (String provider :
                    new String[] {LocationManager.NETWORK_PROVIDER, LocationManager.GPS_PROVIDER}) {
                try {
                    if (!locations.isProviderEnabled(provider)) continue;
                    Location known = locations.getLastKnownLocation(provider);
                    if (recent(known)) {
                        finish(known);
                        return;
                    }
                    locations.requestLocationUpdates(provider, 0, 0, this, Looper.getMainLooper());
                    listening = true;
                } catch (SecurityException | IllegalArgumentException ignored) {
                }
            }
            if (listening) ui.postDelayed(timeout, 8000);
            else finish(null);
        }

        boolean recent(Location loc) {
            if (loc == null) return false;
            long age = System.currentTimeMillis() - loc.getTime();
            return age >= -15000 && age <= 120000;
        }

        void finish(Location loc) {
            if (active.contains(this)) {
                stop();
                result.accept(loc);
            }
        }

        void stop() {
            active.remove(this);
            ui.removeCallbacks(timeout);
            try {
                locations.removeUpdates(this);
            } catch (SecurityException ignored) {
            }
        }

        public void onLocationChanged(Location loc) {
            if (recent(loc)) finish(loc);
        }

        public void onStatusChanged(String p, int s, Bundle b) {}

        public void onProviderEnabled(String p) {}

        public void onProviderDisabled(String p) {}
    }
}
