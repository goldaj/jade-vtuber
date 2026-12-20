package fr.goldaj.jade;

import static fr.goldaj.jade.ArSpace.*;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.Locale;

/** Offline replay of the browser's synthetic room, never packaged in Jade. */
public final class ArPresenceReplay {
    private static Vec point(DataInputStream d) throws IOException {
        return new Vec(d.readDouble(), d.readDouble(), d.readDouble());
    }

    private static Basis basis(DataInputStream d) throws IOException {
        return new Basis(point(d), point(d), point(d));
    }

    private static void run(DataInputStream d, int length) throws IOException {
        int size = d.readInt();
        if (size < 1 || size > 256 || length > 2000) throw new IOException("Invalid scenario");
        byte[] raw = new byte[size];
        d.readFully(raw);
        String name = new String(raw, StandardCharsets.UTF_8);
        FloorTrack tracker = new FloorTrack();
        double peak = 0, last = 0, contact = 0;
        float[] p = new float[4];
        Pin pin = null;
        for (int i = 0; i < length; i++) {
            int t = d.readInt(), w = d.readInt(), h = d.readInt();
            double tx = d.readDouble(), ty = d.readDouble();
            int count = d.readInt();
            if (w > 320 || h > 320 || w < 24 || h < 24 || count < 1 || count > 6)
                throw new IOException("Invalid frame");
            Basis[] candidates = new Basis[count];
            for (int k = 0; k < count; k++) candidates[k] = basis(d);
            byte[] data = new byte[w * h];
            d.readFully(data);
            FloorTrack.Frame frame =
                    new FloorTrack.Frame(data, w, h, candidates, tx, ty, 1.25, t, null);
            int support = tracker.advance(frame);
            if (!tracker.acquired || i > 0 && support < 6 || tracker.keyCount() > 24)
                throw new AssertionError(name + " lost tracking at " + i);
            Vec observed = new Vec(tracker.east, tracker.height, -tracker.north);
            Basis chosen = candidates[tracker.lag];

            // Only the evaluator sees the camera path, target and actual orientation.
            Vec truth = point(d);
            Pin target = new Pin(new Vec(d.readDouble(), 0, d.readDouble()), 0);
            Viewpoint camera = new Viewpoint(basis(d), truth, target, tx, ty, 1);
            last = truth.distance(observed);
            peak = Math.max(peak, last);
            if (!camera.project(0, 0, 0, p, 0)) continue;
            if (i == 0) pin = Pin.place(chosen, observed, tx, ty, p[0], p[1]);
            if (pin == null) throw new AssertionError(name + " no floor");
            if (p[0] < 0 || p[0] > 1 || p[1] < 0 || p[1] > 1) continue;
            if (!new Viewpoint(chosen, observed, pin, tx, ty, 1).project(0, 0, 0, p, 2))
                throw new AssertionError(name + " feet not visible");
            contact = Math.max(contact, Math.hypot(w * (p[0] - p[2]), h * (p[1] - p[3])));
        }
        System.out.printf(
                Locale.ROOT,
                "%s · max %.3f m · final %.3f m · feet %.2f px%n",
                name,
                peak,
                last,
                contact);
        boolean high = name.equals("passing above horizon");
        double max =
                high
                        ? .16
                        : name.startsWith("4 cm")
                                ? .019
                                : name.equals("approach")
                                        ? .06
                                        : name.startsWith("stationary")
                                                ? .018
                                                : name.startsWith("turn in place")
                                                        ? .04
                                                        : name.startsWith("late video")
                                                                ? .035
                                                                : .11;
        if (!(peak < max && last < .035 && contact < (high ? 10 : 4)))
            throw new AssertionError(name);
    }

    public static void main(String[] args) throws IOException {
        try (DataInputStream stream =
                new DataInputStream(new BufferedInputStream(new FileInputStream(args[0])))) {
            int cases = 0;
            for (int n = stream.readInt(); n > 0; n = stream.readInt()) {
                run(stream, n);
                cases++;
            }
            if (cases < 12) throw new AssertionError("Incomplete trajectory suite");
        }
    }
}
