package fr.goldaj.jade;

import java.nio.ByteBuffer;

/** Synthetic ten-millisecond frames. This test never opens a microphone or a connection. */
public final class LiveBufferTest {
    private static final ByteBuffer PCM = ByteBuffer.allocateDirect(LiveBuffer.BYTES);

    private static int frame(LiveBuffer fifo, int amplitude) {
        PCM.clear();
        while (PCM.hasRemaining()) {
            PCM.put((byte) amplitude);
            PCM.put((byte) (amplitude >> 8));
        }
        fifo.input(PCM);
        return (PCM.get(0) & 255) | (PCM.get(1) << 8);
    }

    private static void check(boolean ok) {
        if (!ok) throw new AssertionError();
    }

    public static void main(String[] args) {
        if (!"idle".equals(LiveIndicator.tone(false, "active", true, true, true))
                || !"standby".equals(LiveIndicator.tone(true, "absent", false, false, false))
                || !"red".equals(LiveIndicator.tone(true, "opening", false, false, false))
                || !"red".equals(LiveIndicator.tone(true, "active", false, false, false))
                || !"red".equals(LiveIndicator.tone(true, "standby", true, false, false))
                || !"red".equals(LiveIndicator.tone(true, "standby", false, true, false))
                || !"red".equals(LiveIndicator.tone(true, "standby", false, false, true))
                || !"standby".equals(LiveIndicator.tone(true, "standby", false, false, false))) {
            throw new AssertionError(
                    "The live indicator must follow activity, not the peer lifetime");
        }
        int[] events = {0, 0, 0};
        LiveBuffer f = new LiveBuffer(() -> events[0]++, () -> events[1]++, () -> events[2]++);
        for (int i = 0; i < 100; i++) check(frame(f, 32) == 0);
        check(frame(f, 5800) == 0);
        for (int i = 0; i < 60; i++) check(frame(f, 13) == 0);
        check(events[0] == 0);
        for (int i = 0; i < 120; i++) check(frame(f, 1200 + i) == 0);
        check(events[0] == 1 && f.speaking && !f.sent);
        f.connected = true;
        int voiced = 0;
        for (int i = 0; i < 175; i++) {
            int next = frame(f, 0);
            if (next >= 1200) {
                check(next == 1200 + voiced);
                voiced++;
            }
        }
        check(voiced == 120 && f.sent && !f.speaking);
        for (int i = 0; i < 50; i++) frame(f, 1220);
        f.muted = true;
        for (int i = 0; i < 55; i++) check(frame(f, 4200) == 0);
        f.clear();
        check(events[2] == 0);
        f = new LiveBuffer(() -> {}, () -> {}, () -> events[2]++);
        for (int i = 0; i < 1200; i++) check(frame(f, 2500) == 0);
        check(f.overflow && events[2] == 1);
        System.out.println("Jade Live pre-roll OK");
    }
}
