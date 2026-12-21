package fr.goldaj.jade;

import java.io.IOException;
import java.io.InputStream;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.text.Collator;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Locale;

/** A short-lived offer for the current model. No local ID is ever a saved rig index. */
final class LocalOutfit {
    static final String PATH = "/api/avatar/outfit-local";
    static final int PAGE = 4;
    static final int EDGE = 2048;
    static final long TTL = 5500;
    private static final String[] PUBLIC = ordered(R21Outfits.options());
    final String digest, moc;
    final int bytes;
    volatile long until;

    private LocalOutfit(String digest, String moc, int bytes, long until) {
        this.digest = digest;
        this.moc = moc;
        this.bytes = bytes;
        this.until = until;
    }

    static String[] ordered(String[] items) {
        Collator sorter = Collator.getInstance(Locale.FRENCH);
        ArrayList<Integer> indices = new ArrayList<>();
        for (int i = 0; i < items.length; i += 2) indices.add(i);
        indices.sort((i, j) -> {
            boolean left = "base".equals(items[i]), right = "base".equals(items[j]);
            return left != right ? (left ? 1 : -1) : sorter.compare(items[i + 1], items[j + 1]);
        });
        String[] result = new String[items.length];
        int n = 0;
        for (int i : indices) {
            result[n++] = items[i];
            result[n++] = items[i + 1];
        }
        return result;
    }

    static String restored(String id, boolean wasTesting) {
        return wasTesting || "dynamic".equals(id) ? "winter" : R21Outfits.restored(id);
    }

    // Honour the old comparison preference without exposing a second outfit.
    static String cozyMotion(String saved) {
        return "A1".equals(saved) || "A2".equals(saved) ? saved : "B";
    }

    static String[] menu(boolean local) {
        if (!local) return PUBLIC.clone();
        String[] out = Arrays.copyOf(PUBLIC, PUBLIC.length + 2);
        out[PUBLIC.length] = "local";
        out[PUBLIC.length + 1] = "Local";
        return out;
    }

    static LocalOutfit renew(LocalOutfit previous, String digest, int bytes, String moc,
            String loadedMoc, long requested, long now) {
        if (now < requested || now - requested >= TTL || bytes < 32 || bytes > 17_000_000
                || !moc.equals(loadedMoc) || !moc.matches("[0-9a-f]{64}")
                || !digest.matches("[0-9a-f]{64}")) return null;
        if (previous != null && previous.valid(now) && digest.equals(previous.digest)
                && moc.equals(previous.moc) && bytes == previous.bytes) {
            previous.until = requested + TTL;
            return previous;
        }
        return new LocalOutfit(digest, moc, bytes, requested + TTL);
    }

    boolean valid(long now) {
        return now < until;
    }

    static String sha(byte[] data) {
        try {
            byte[] sum = MessageDigest.getInstance("SHA-256").digest(data);
            StringBuilder result = new StringBuilder(64);
            for (byte b : sum) {
                result.append(Character.forDigit((b & 255) >> 4, 16));
                result.append(Character.forDigit(b & 15, 16));
            }
            return result.toString();
        } catch (NoSuchAlgorithmException impossible) {
            throw new AssertionError(impossible);
        }
    }

    byte[] read(InputStream input) throws IOException {
        byte[] data = new byte[bytes];
        int offset = 0;
        while (offset < bytes) {
            int n = input.read(data, offset, bytes - offset);
            if (n <= 0) throw new IOException("Incomplete atlas");
            offset += n;
        }
        if (input.read() != -1 || !sha(data).equals(digest)) throw new IOException("Changed atlas");
        return data;
    }
}
