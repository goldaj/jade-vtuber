package fr.goldaj.jade;

import android.app.Activity;
import android.content.*;
import android.graphics.*;
import android.net.Uri;
import android.util.Base64;

import java.io.*;

/** System document chooser only. No local paths, storage permission or automatic upload. */
final class Documents {
    static final int PICK = 91, SAVE = 92;
    private final JadeActivity a;
    private byte[] ready;
    private static final int PACKAGE = 93;
    private String pendingDigest;
    private java.util.function.Consumer<String> packageStatus;

    void packageFile(
            JadeApi api,
            String digest,
            String version,
            java.util.function.Consumer<String> status) {
        if (pendingDigest != null) {
            status.accept("Un téléchargement est en cours.");
            return;
        }
        pendingDigest = digest;
        packageStatus = status;
        Intent picker =
                new Intent(Intent.ACTION_CREATE_DOCUMENT)
                        .addCategory(Intent.CATEGORY_OPENABLE)
                        .setType("application/vnd.android.package-archive")
                        .putExtra(Intent.EXTRA_TITLE, "Jade-" + version + ".apk");
        try {
            a.startActivityForResult(picker, PACKAGE);
        } catch (ActivityNotFoundException e) {
            pendingDigest = null;
            status.accept("Enregistrement indisponible.");
        }
    }

    private void download(Uri uri) {
        String digest = pendingDigest;
        if (digest == null) return;
        if (uri == null || !"content".equals(uri.getScheme())) {
            pendingDigest = null;
            packageStatus.accept("Téléchargement annulé.");
            return;
        }
        JadeApi api = a.session.api;
        JadeApi.IO.execute(
                () -> {
                    boolean ok = false;
                    try (okhttp3.Response r =
                                    api.call(
                                            "/api/android/" + digest + ".apk",
                                            null,
                                            null,
                                            false,
                                            false,
                                            api.thread);
                            InputStream in = r.body().byteStream();
                            OutputStream out = a.getContentResolver().openOutputStream(uri, "wt")) {
                        if (out == null) throw new IOException();
                        java.security.MessageDigest check =
                                java.security.MessageDigest.getInstance("SHA-256");
                        byte[] chunk = new byte[65536];
                        int count;
                        while ((count = in.read(chunk)) != -1) {
                            check.update(chunk, 0, count);
                            out.write(chunk, 0, count);
                        }
                        String actual =
                                String.format(
                                        java.util.Locale.ROOT,
                                        "%064x",
                                        new java.math.BigInteger(1, check.digest()));
                        if (!actual.equals(digest)) throw new IOException();
                        out.flush();
                        ok = true;
                    } catch (Exception e) {
                        ok = false;
                    }
                    if (!ok) {
                        try {
                            android.provider.DocumentsContract.deleteDocument(
                                    a.getContentResolver(), uri);
                        } catch (Exception ignored) {
                        }
                    }
                    String label =
                            ok
                                    ? "Jade enregistrée. Ouvre le fichier pour l’installer."
                                    : "Téléchargement incomplet. Réessaie.";
                    a.runOnUiThread(
                            () -> {
                                pendingDigest = null;
                                packageStatus.accept(label);
                                a.notice(label);
                            });
                });
    }

    Documents(JadeActivity app) {
        a = app;
    }

    void choose() {
        Intent pick =
                new Intent(Intent.ACTION_OPEN_DOCUMENT)
                        .addCategory(Intent.CATEGORY_OPENABLE)
                        .setType("image/*")
                        .putExtra(
                                Intent.EXTRA_MIME_TYPES,
                                new String[] {"image/png", "image/jpeg", "image/webp"});
        try {
            a.startActivityForResult(pick, PICK);
        } catch (ActivityNotFoundException ex) {
            a.notice("Sélecteur de photos indisponible.");
        }
    }

    void save(String name, String mime, byte[] content) {
        if (ready != null) {
            a.notice("Termine l’enregistrement du document ouvert.");
            return;
        }
        ready = content;
        Intent save =
                new Intent(Intent.ACTION_CREATE_DOCUMENT)
                        .addCategory(Intent.CATEGORY_OPENABLE)
                        .setType(mime)
                        .putExtra(Intent.EXTRA_TITLE, new File(name).getName());
        try {
            a.startActivityForResult(save, SAVE);
        } catch (ActivityNotFoundException ex) {
            ready = null;
            a.notice("Enregistrement indisponible.");
        }
    }

    void result(int request, int result, Intent intent) {
        Uri uri = result == Activity.RESULT_OK && intent != null ? intent.getData() : null;
        if (request == PACKAGE) {
            download(uri);
            return;
        }
        if (request == SAVE) {
            byte[] data = ready;
            ready = null;
            if (data == null || uri == null || !"content".equals(uri.getScheme())) return;
            new Thread(
                            () -> {
                                try (OutputStream stream =
                                        a.getContentResolver().openOutputStream(uri, "wt")) {
                                    if (stream == null) throw new IOException();
                                    stream.write(data);
                                    a.runOnUiThread(() -> a.notice("Fichier enregistré."));
                                } catch (Exception ex) {
                                    a.runOnUiThread(() -> a.notice("Enregistrement impossible."));
                                }
                            },
                            "jade-document")
                    .start();
        } else if (request == PICK && uri != null && "content".equals(uri.getScheme())) {
            JadeSession owner = a.session;
            new Thread(
                            () -> {
                                try (InputStream input =
                                        a.getContentResolver().openInputStream(uri)) {
                                    String format = a.getContentResolver().getType(uri);
                                    if (input == null
                                            || format == null
                                            || !format.matches("image/(png|jpeg|webp)"))
                                        throw new IOException();
                                    BitmapFactory.Options size = new BitmapFactory.Options();
                                    size.inJustDecodeBounds = true;
                                    BitmapFactory.decodeStream(input, null, size);
                                    if (size.outWidth <= 0 || size.outHeight <= 0)
                                        throw new IOException();
                                    size.inJustDecodeBounds = false;
                                    while (Math.max(size.outWidth, size.outHeight)
                                                    / Math.max(size.inSampleSize, 1)
                                            > 1280)
                                        size.inSampleSize = Math.max(size.inSampleSize, 1) * 2;
                                    try (InputStream fresh =
                                            a.getContentResolver().openInputStream(uri)) {
                                        Bitmap image =
                                                BitmapFactory.decodeStream(fresh, null, size);
                                        if (image == null) throw new IOException();
                                        ByteArrayOutputStream png = new ByteArrayOutputStream();
                                        do {
                                            png.reset();
                                            image.compress(Bitmap.CompressFormat.PNG, 100, png);
                                            if (png.size() <= 720000) break;
                                            Bitmap next =
                                                    Bitmap.createScaledBitmap(
                                                            image,
                                                            Math.max(1, image.getWidth() * 3 / 4),
                                                            Math.max(1, image.getHeight() * 3 / 4),
                                                            true);
                                            image.recycle();
                                            image = next;
                                        } while (true);
                                        image.recycle();
                                        String encoded =
                                                Base64.encodeToString(
                                                        png.toByteArray(), Base64.NO_WRAP);
                                        a.runOnUiThread(
                                                () -> {
                                                    if (owner == a.session) owner.photo(encoded);
                                                });
                                    }
                                } catch (Exception | OutOfMemoryError ex) {
                                    a.runOnUiThread(
                                            () ->
                                                    a.notice(
                                                            "Cette image ne peut pas être lue."
                                                                + " Choisis un PNG, JPEG ou"
                                                                + " WebP."));
                                }
                            },
                            "jade-image")
                    .start();
        }
    }
}
