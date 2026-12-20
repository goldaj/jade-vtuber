package fr.goldaj.jade;

import android.content.Context;
import android.content.SharedPreferences;

/** Session tickets are renewed from the approved phone. Nothing to type or persist. */
final class DeviceAccess {
    static SharedPreferences prefs(Context c) {
        return c.getSharedPreferences("salon", Context.MODE_PRIVATE);
    }

    static String base(Context c) {
        return Destination.origin(prefs(c).getString("origin", Installation.SALON));
    }

    static void migrate(Context c) {
        SharedPreferences p = prefs(c);
        if (p.contains("ciphertext")) {
            p.edit().remove("ciphertext").apply();
            JadeApi.IO.execute(
                    () -> {
                        try {
                            java.security.KeyStore keys =
                                    java.security.KeyStore.getInstance("AndroidKeyStore");
                            keys.load(null);
                            keys.deleteEntry("jade.salon.v1");
                        } catch (Exception ignored) {
                        }
                    });
        }
    }
}
