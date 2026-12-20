package fr.goldaj.jade;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageInstaller;

/** Explicit, non-exported target of PackageInstaller's mutable status PendingIntent. */
public final class InstallStatus extends BroadcastReceiver {
    static final String ACTION = "fr.goldaj.jade.INSTALL_STATUS";
    static final String EXPECTED = "jadeSession";

    @Override
    public void onReceive(Context context, Intent intent) {
        if (!ACTION.equals(intent.getAction())) return;
        int id = intent.getIntExtra(PackageInstaller.EXTRA_SESSION_ID, -1);
        if (id < 0 || id != intent.getIntExtra(EXPECTED, -1)) return;
        AppUpdates.get(context).result(id, intent);
    }
}
