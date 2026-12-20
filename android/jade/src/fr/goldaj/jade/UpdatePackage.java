package fr.goldaj.jade;

import java.io.*;
import java.security.*;
import java.util.Arrays;

/** The salon advertises a version and digest. Only the installed app can be updated. */
final class UpdatePackage {
    static final long LIMIT = 128L * 1024 * 1024;
    final String version, digest;

    private UpdatePackage(String version, String digest) {
        this.version = version;
        this.digest = digest;
    }

    static UpdatePackage from(String version, String digest) {
        return number(version) >= 0 && digest != null && digest.matches("[0-9a-f]{64}")
                ? new UpdatePackage(version, digest)
                : null;
    }

    private static long number(String name) {
        if (name == null || !name.matches("[0-9]{1,4}\\.[0-9]{1,4}\\.[0-9]{1,4}")) return -1;
        long value = 0;
        for (String part : name.split("\\.")) value = value * 10000 + Integer.parseInt(part);
        return value;
    }

    boolean newer(String installed) {
        long current = number(installed);
        return current >= 0 && number(version) > current;
    }

    boolean accepts(
            String app,
            long code,
            byte[] signer,
            String archiveApp,
            String archiveVersion,
            long archiveCode,
            byte[] archiveSigner) {
        return app.equals(archiveApp)
                && version.equals(archiveVersion)
                && archiveCode > code
                && signer != null
                && signer.length != 0
                && Arrays.equals(signer, archiveSigner);
    }

    // Only resume a range that belongs to this exact file. A full HTTP 200
    // response to a range request replaces the partial file from byte zero.
    long total(int status, long length, long offset, String range, String tag) throws IOException {
        if (length <= 0
                || length > LIMIT
                || offset < 0
                || offset >= LIMIT
                || tag != null && !tag.equals("\"" + digest + "\"")) throw new IOException();
        if (status == 200) return length;
        long size = offset + length;
        if (status != 206
                || offset == 0
                || size > LIMIT
                || !("bytes " + offset + "-" + (size - 1) + "/" + size).equals(range))
            throw new IOException();
        return size;
    }

    boolean matches(File file) throws IOException {
        if (!file.isFile() || file.length() == 0 || file.length() > LIMIT) return false;
        MessageDigest sha;
        try {
            sha = MessageDigest.getInstance("SHA-256");
        } catch (NoSuchAlgorithmException impossible) {
            throw new AssertionError(impossible);
        }
        try (InputStream stream = new FileInputStream(file)) {
            byte[] buffer = new byte[65536];
            int n;
            while ((n = stream.read(buffer)) != -1) sha.update(buffer, 0, n);
        }
        byte[] expected = new byte[32];
        for (int i = 0; i < expected.length; i++)
            expected[i] = (byte) Integer.parseInt(digest.substring(i * 2, i * 2 + 2), 16);
        return MessageDigest.isEqual(expected, sha.digest());
    }
}
