package fr.goldaj.jade;

import java.nio.ByteBuffer;
import java.util.Arrays;

/**
 * Single writer (the AudioRecord callback). Each cell holds ten milliseconds of mono 48 kHz PCM.
 * Keep the start of the sentence during SDP/ICE negotiation. Standby frames never leave the device
 * and no samples go to disk.
 */
final class LiveBuffer {
    static final int BYTES = 960, PRE = 28, LIMIT = 1050;
    private static final byte[] SILENT = new byte[BYTES];
    private final byte[][] ring = new byte[LIMIT][BYTES];
    private final boolean[] quiet = new boolean[LIMIT];
    private int start, count, above, below, gap;
    private float floor = 95;
    volatile boolean connected, muted, overflow, awake, speaking, sent;
    private final Runnable wake, change, error;

    LiveBuffer(Runnable wake, Runnable change, Runnable error) {
        this.wake = wake;
        this.change = change;
        this.error = error;
    }

    void input(ByteBuffer pcm) {
        if (pcm.capacity() != BYTES || count == LIMIT) {
            if (!overflow) {
                overflow = true;
                error.run();
            }
            pcm.clear();
            while (pcm.hasRemaining()) pcm.put((byte) 0);
            pcm.rewind();
            return;
        }
        pcm.clear();
        if (muted) {
            pcm.put(SILENT).rewind();
            return;
        }
        int last = (start + count) % LIMIT;
        byte[] raw = ring[last];
        pcm.get(raw);
        pcm.rewind();
        double power = 0;
        for (int p = 0; p < BYTES; p += 2) {
            int x = (raw[p] & 255) | (raw[p + 1] << 8);
            power += (double) x * x;
        }
        float rms = (float) Math.sqrt(power / (BYTES / 2));
        boolean speech = rms > Math.max(390f, 2.7f * floor);
        if (!speech && !speaking) floor += .025f * (Math.min(390f, rms) - floor);
        above = speech ? Math.min(12, above + 1) : Math.max(0, above - 2);
        below = speech ? 0 : Math.min(25, below + 1);
        quiet[last] = rms < Math.max(245f, 1.65f * floor);
        count++;
        if (!speaking && above >= 8) {
            speaking = true;
            if (!awake) {
                awake = true;
                wake.run();
            }
            change.run();
        } else if (speaking && below >= 20) {
            speaking = false;
            change.run();
        }
        if (!awake && count > PRE) discard();
        if (!connected || !awake) {
            pcm.put(SILENT).rewind();
            return;
        }
        // Reclaim the waiting time from long pauses only. Never skip consonants.
        gap = quiet[start] ? gap + 1 : 0;
        if (gap > 25 && count > 2 && quiet[(start + 1) % LIMIT] && quiet[(start + 2) % LIMIT])
            discard();
        pcm.put(ring[start]).rewind();
        if (!quiet[start] && !sent) {
            sent = true;
            change.run();
        }
        discard();
    }

    private void discard() {
        Arrays.fill(ring[start], (byte) 0);
        start = (start + 1) % LIMIT;
        count--;
    }

    void clear() {
        while (count > 0) discard();
    }
}
