package fr.goldaj.jade;

import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.content.pm.*;
import android.os.Build;

import okhttp3.Response;

import java.io.*;
import java.util.function.BooleanSupplier;
import java.util.function.IntConsumer;

/** No shared download folder. Only stage a newer Jade signed like the installed one. */
final class ApkInstaller {
    private ApkInstaller() {}

    static final class Refused extends IOException {
        Refused(String reason) {
            super(reason);
        }
    }

    static void recover(Context context) {
        // A crash between createSession and commit must not reserve a second
        // APK's worth of storage indefinitely. Never touch committed sessions.
        try {
            PackageInstaller installer = context.getPackageManager().getPackageInstaller();
            for (PackageInstaller.SessionInfo info : installer.getMySessions()) {
                if (!info.isSealed() && context.getPackageName().equals(info.getAppPackageName()))
                    discard(context, info.getSessionId());
            }
        } catch (RuntimeException unavailable) {
            // OEM package managers can restrict access to the session list.
        }
    }

    private static File directory(Context context) {
        return new File(context.getCacheDir(), "jade-update");
    }

    static void clean(Context context, String keep) {
        File[] files = directory(context).listFiles();
        if (files == null) return;
        for (File file : files) {
            if (file.getName().matches("[a-f0-9]{64}\\.apk")
                    && !file.getName().equals(keep + ".apk")) file.delete();
        }
    }

    private static File fetch(
            Context context,
            JadeApi api,
            UpdatePackage update,
            BooleanSupplier stop,
            IntConsumer progress)
            throws Exception {
        File dir = directory(context);
        if (!dir.isDirectory() && !dir.mkdirs()) throw new IOException();
        clean(context, update.digest);
        File file = new File(dir, update.digest + ".apk");
        if (update.matches(file)) return file;
        if (file.length() >= UpdatePackage.LIMIT) file.delete();
        byte[] buffer = new byte[65536];
        // At most one immediate retry, only if bytes were received. Leave a
        // partial in the private cache for an explicit retry after a long outage.
        for (int attempt = 0; attempt < 2; attempt++) {
            if (stop.getAsBoolean()) throw new InterruptedIOException();
            long start = file.length();
            try (Response response = api.apk(update, start)) {
                if (!"application/vnd.android.package-archive"
                        .equalsIgnoreCase(
                                response.header("Content-Type", "").split(";")[0].trim())) {
                    throw new Refused("Le PC n’a pas envoyé un paquet Android.");
                }
                long total =
                        update.total(
                                response.code(),
                                response.body().contentLength(),
                                start,
                                response.header("Content-Range"),
                                response.header("ETag"));
                long received = response.code() == 206 ? start : 0;
                if (dir.getUsableSpace() < 2 * total - received)
                    throw new Refused("Espace insuffisant pour la mise à jour de Jade.");
                try (InputStream input = response.body().byteStream();
                        OutputStream output = new FileOutputStream(file, received != 0)) {
                    int n, last = -1;
                    long nextCheck = received;
                    while ((n = input.read(buffer)) != -1) {
                        if (received >= nextCheck) {
                            if (stop.getAsBoolean()) throw new InterruptedIOException();
                            nextCheck = received + 1024 * 1024;
                        }
                        received += n;
                        if (received > total) throw new Refused("Fichier Android trop long.");
                        output.write(buffer, 0, n);
                        int percent = (int) (received * 100 / total);
                        if (percent > last) progress.accept(last = percent);
                    }
                }
                if (received != total) throw new EOFException();
            } catch (Refused e) {
                file.delete();
                throw e;
            } catch (JadeApi.Problem error) {
                if (error.code == 416 && start > 0 && attempt == 0 && file.delete()) continue;
                throw error;
            } catch (IOException e) {
                if (attempt == 0 && !stop.getAsBoolean() && file.length() > start) continue;
                throw e;
            }
            if (update.matches(file)) return file;
            file.delete();
            throw new Refused("Le fichier reçu ne correspond pas à la version proposée. Réessaie.");
        }
        throw new EOFException();
    }

    @SuppressWarnings("deprecation")
    private static byte[] signer(PackageInfo info) {
        Signature[] values =
                Build.VERSION.SDK_INT >= 28
                        ? (info.signingInfo == null
                                ? null
                                : info.signingInfo.getApkContentsSigners())
                        : info.signatures;
        return values != null && values.length == 1 ? values[0].toByteArray() : null;
    }

    @SuppressWarnings("deprecation")
    private static long code(PackageInfo info) {
        return Build.VERSION.SDK_INT >= 28 ? info.getLongVersionCode() : info.versionCode;
    }

    @SuppressWarnings("deprecation")
    static int stage(
            Context context,
            JadeApi api,
            UpdatePackage update,
            boolean automatic,
            BooleanSupplier stop,
            IntConsumer progress)
            throws Exception {
        File apk = fetch(context, api, update, stop, progress);
        if (stop.getAsBoolean()) throw new InterruptedIOException();
        progress.accept(100);
        PackageManager pm = context.getPackageManager();
        int flags =
                Build.VERSION.SDK_INT >= 28
                        ? PackageManager.GET_SIGNING_CERTIFICATES
                        : PackageManager.GET_SIGNATURES;
        String app = context.getPackageName();
        PackageInfo here = pm.getPackageInfo(app, flags);
        // AOSP Android 13 only collects archive certificates if GET_SIGNATURES
        // is also present. Still compare the current signers, not legacy lineage.
        PackageInfo candidate =
                pm.getPackageArchiveInfo(apk.getPath(), flags | PackageManager.GET_SIGNATURES);
        if (candidate == null
                || !update.newer(here.versionName)
                || !update.accepts(
                        app,
                        code(here),
                        signer(here),
                        candidate.packageName,
                        candidate.versionName,
                        code(candidate),
                        signer(candidate))) {
            apk.delete();
            throw new Refused("Cette version ou cette signature ne correspond pas à Jade.");
        }
        if (apk.getUsableSpace() < apk.length())
            throw new Refused("Espace insuffisant pour installer la mise à jour de Jade.");
        PackageInstaller installer = pm.getPackageInstaller();
        PackageInstaller.SessionParams params =
                new PackageInstaller.SessionParams(
                        PackageInstaller.SessionParams.MODE_FULL_INSTALL);
        params.setAppPackageName(app);
        params.setSize(apk.length());
        if (Build.VERSION.SDK_INT >= 31) {
            params.setRequireUserAction(
                    automatic
                            ? PackageInstaller.SessionParams.USER_ACTION_NOT_REQUIRED
                            : PackageInstaller.SessionParams.USER_ACTION_REQUIRED);
        }
        int id = installer.createSession(params);
        try (PackageInstaller.Session session = installer.openSession(id);
                InputStream input = new FileInputStream(apk);
                OutputStream output = session.openWrite("base.apk", 0, apk.length())) {
            byte[] buffer = new byte[65536];
            int n;
            while ((n = input.read(buffer)) != -1) output.write(buffer, 0, n);
            session.fsync(output);
        } catch (Exception e) {
            discard(context, id);
            throw e;
        }
        return id;
    }

    static void submit(Context context, int id) throws IOException {
        PackageInstaller installer = context.getPackageManager().getPackageInstaller();
        try (PackageInstaller.Session session = installer.openSession(id)) {
            // Android fills in status and, if necessary, the confirmation intent.
            // This callback targets a single non-exported receiver.
            Intent status =
                    new Intent(context, InstallStatus.class)
                            .setAction(InstallStatus.ACTION)
                            .putExtra(InstallStatus.EXPECTED, id);
            int flags = PendingIntent.FLAG_UPDATE_CURRENT;
            if (Build.VERSION.SDK_INT >= 31) flags |= PendingIntent.FLAG_MUTABLE;
            PendingIntent reply = PendingIntent.getBroadcast(context, id, status, flags);
            session.commit(reply.getIntentSender());
        }
    }

    static void discard(Context context, int id) {
        if (id < 0) return;
        try {
            context.getPackageManager().getPackageInstaller().abandonSession(id);
        } catch (RuntimeException ignored) {
            // Already completed or removed by the system.
        }
    }
}
