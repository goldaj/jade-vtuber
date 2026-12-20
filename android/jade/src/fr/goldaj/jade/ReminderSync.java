package fr.goldaj.jade;

import static fr.goldaj.jade.Ui.data;

import android.app.job.*;
import android.content.Context;

import org.json.*;

import java.io.*;
import java.util.Map;

/**
 * Periodic refresh for reminders set on the PC or other channels. No open connection and no network
 * job without opt-in notifications.
 */
public final class ReminderSync extends JobService {
    private volatile Thread current;

    private static JSONObject request(Context c, JSONObject body)
            throws IOException, JSONException {
        if (!Alerts.enabled(c) || DeviceAccess.prefs(c).getBoolean("signedOut", false)) return null;
        return new JadeApi(c).json("/api/reminders", body);
    }

    static void report(Context c, int limit) {
        try {
            for (Map.Entry<String, Long> e : Alerts.outstanding(c).entrySet()) {
                if (limit-- <= 0 || Thread.currentThread().isInterrupted()) return;
                JSONObject result =
                        request(
                                c,
                                data(
                                        "action",
                                        "android_posted",
                                        "id",
                                        e.getKey(),
                                        "due_at",
                                        e.getValue()));
                if (result != null && result.optBoolean("posted"))
                    Alerts.confirm(c, e.getKey(), e.getValue());
            }
        } catch (IOException | JSONException ignored) {
        } // the next online sync retries the same pair
    }

    @Override
    public boolean onStartJob(JobParameters args) {
        if (!Alerts.enabled(this)) return false;
        current =
                new Thread(
                        () -> {
                            try {
                                JSONObject result =
                                        request(this, data("action", "android_schedule"));
                                if (current == Thread.currentThread() && result != null) {
                                    Alerts.accept(this, result.optJSONArray("items"));
                                    report(this, 16);
                                }
                            } catch (IOException | JSONException ignored) {
                                // Preserve local alarms offline.
                            } finally {
                                if (current == Thread.currentThread()) jobFinished(args, false);
                            }
                        },
                        "jade-reminders");
        current.start();
        return true;
    }

    @Override
    public boolean onStopJob(JobParameters args) {
        Thread t = current;
        current = null;
        if (t != null) t.interrupt();
        return false;
    }
}
