package fr.goldaj.jade;

import android.app.*;
import android.app.job.*;
import android.content.*;
import android.net.Uri;

import fr.goldaj.jade.recette.R;

import org.json.*;

import java.util.*;

/** The handset only caches reminder identifiers and deadlines. Titles stay on the PC. */
public final class Alerts extends BroadcastReceiver {
    private static final String CHANNEL = "jade-reminders", ACTION = "fr.goldaj.jade.DUE";
    private static final int NOTICE = 2, JOB = 721, WINDOW = 86400;
    static final String OPEN = "fr.goldaj.jade.recette.OPEN_REMINDER";

    static boolean id(String s) {
        return s != null && s.matches("[a-f0-9]{24}");
    }

    static boolean allowed(Context c) {
        NotificationManager m = c.getSystemService(NotificationManager.class);
        NotificationChannel channel = m.getNotificationChannel(CHANNEL);
        return m.areNotificationsEnabled()
                && (channel == null
                        || channel.getImportance() != NotificationManager.IMPORTANCE_NONE);
    }

    static boolean enabled(Context c) {
        return DeviceAccess.prefs(c).getBoolean("alerts", false) && allowed(c);
    }

    private static SharedPreferences cache(Context c) {
        return c.getSharedPreferences("deadlines", Context.MODE_PRIVATE);
    }

    private static PendingIntent timer(Context c) {
        Intent alarm = new Intent(c, Alerts.class).setAction(ACTION);
        return PendingIntent.getBroadcast(
                c, 0, alarm, PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
    }

    static synchronized void opt(Context c, boolean on) {
        NotificationManager nm = c.getSystemService(NotificationManager.class);
        nm.createNotificationChannel(
                new NotificationChannel(
                        CHANNEL, "Rappels de Jade", NotificationManager.IMPORTANCE_HIGH));
        DeviceAccess.prefs(c).edit().putBoolean("alerts", on).apply();
        JobScheduler jobs = c.getSystemService(JobScheduler.class);
        if (!on) {
            jobs.cancel(JOB);
            c.getSystemService(AlarmManager.class).cancel(timer(c));
            cache(c).edit().clear().apply();
            nm.cancelAll();
            return;
        }
        if (jobs.getPendingJob(JOB) == null) {
            jobs.schedule(
                    new JobInfo.Builder(JOB, new ComponentName(c, ReminderSync.class))
                            .setRequiredNetworkType(JobInfo.NETWORK_TYPE_ANY)
                            .setPersisted(true)
                            .setPeriodic(15 * 60 * 1000L)
                            .build());
        }
        arm(c);
    }

    static synchronized void accept(Context c, JSONArray items) {
        if (!enabled(c) || items == null) return;
        long now = System.currentTimeMillis() / 1000;
        SharedPreferences store = cache(c);
        SharedPreferences.Editor edit = store.edit();
        Set<String> seen = new HashSet<>();
        for (int i = 0; i < items.length(); i++) {
            JSONObject row = items.optJSONObject(i);
            if (row == null) continue;
            String name = row.optString("id");
            long due = row.optLong("due_at");
            if (!id(name) || !"mobile".equals(row.optString("destination")) || due < now - WINDOW)
                continue;
            seen.add(name);
            if (store.getLong(name, 0) != due) {
                cancel(c, name);
                edit.putLong(name, due).remove("posted:" + name).remove("confirmed:" + name);
            }
        }
        for (String name : store.getAll().keySet())
            if (id(name) && !seen.contains(name)) {
                edit.remove(name).remove("posted:" + name).remove("confirmed:" + name);
                cancel(c, name);
            }
        edit.apply();
        arm(c);
    }

    private static void cancel(Context c, String name) {
        c.getSystemService(NotificationManager.class).cancel(name, NOTICE);
    }

    private static void arm(Context c) {
        if (!enabled(c)) return;
        AlarmManager alarms = c.getSystemService(AlarmManager.class);
        long now = System.currentTimeMillis() / 1000;
        long nearest = Long.MAX_VALUE;
        SharedPreferences store = cache(c);
        for (Map.Entry<String, ?> entry : store.getAll().entrySet()) {
            String name = entry.getKey();
            if (!id(name)) continue;
            long time = store.getLong(name, 0);
            if (store.getLong("posted:" + name, 0) == time || time < now - WINDOW) continue;
            if (time > now) {
                nearest = Math.min(nearest, time);
                continue;
            }
            Intent show =
                    new Intent(c, JadeActivity.class)
                            .setAction(OPEN)
                            .setData(Uri.parse("jade:reminder/" + name))
                            .putExtra("reminder", name);
            PendingIntent handle =
                    PendingIntent.getActivity(
                            c,
                            0,
                            show,
                            PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
            Notification n =
                    new Notification.Builder(c, CHANNEL)
                            .setSmallIcon(R.drawable.i_bell)
                            .setColor(Ui.GREEN)
                            .setContentTitle("Jade  ·  Rappel")
                            .setContentText("Ton rappel est arrivé. Ouvre Jade pour le lire.")
                            .setContentIntent(handle)
                            .setAutoCancel(true)
                            .setCategory(Notification.CATEGORY_REMINDER)
                            .setOnlyAlertOnce(true)
                            .setVisibility(Notification.VISIBILITY_PRIVATE)
                            .addAction(
                                    new Notification.Action.Builder(null, "Voir le rappel", handle)
                                            .build())
                            .build();
            try {
                c.getSystemService(NotificationManager.class).notify(name, NOTICE, n);
                store.edit().putLong("posted:" + name, time).apply();
            } catch (SecurityException denied) {
                return;
            }
        }
        if (nearest == Long.MAX_VALUE) alarms.cancel(timer(c));
        else alarms.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, nearest * 1000, timer(c));
    }

    static synchronized Map<String, Long> outstanding(Context c) {
        Map<String, Long> needs = new HashMap<>();
        SharedPreferences store = cache(c);
        for (String name : store.getAll().keySet())
            if (id(name)) {
                long due = store.getLong("posted:" + name, 0);
                if (due > 0 && store.getLong("confirmed:" + name, 0) != due) needs.put(name, due);
            }
        return needs;
    }

    static synchronized void confirm(Context c, String id, long when) {
        if (id(id) && cache(c).getLong(id, -1) == when)
            cache(c).edit().putLong("confirmed:" + id, when).apply();
    }

    @Override
    public void onReceive(Context c, Intent intent) {
        if (Intent.ACTION_MY_PACKAGE_REPLACED.equals(intent.getAction())) AppUpdates.replaced(c);
        if (!enabled(c)) return;
        synchronized (Alerts.class) {
            arm(c);
        }
        if (!outstanding(c).isEmpty()) {
            PendingResult result = goAsync();
            Context app = c.getApplicationContext();
            new Thread(
                            () -> {
                                try {
                                    ReminderSync.report(app, 1);
                                } finally {
                                    result.finish();
                                }
                            },
                            "jade-reminder-posted")
                    .start();
        }
    }
}
