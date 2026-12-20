package fr.goldaj.jade;

import static fr.goldaj.jade.ArSpace.*;

import java.util.ArrayDeque;

/**
 * Short in-memory sensor history in Android's monotonic clock. Render, touch and luma processing
 * query the same basis for a given exposure, including rotation.
 */
final class SensorSync {
    private static final long MS = 1000000L;

    private static final class Sample {
        final long time;
        final Basis basis;

        Sample(long time, Basis basis) {
            this.time = time;
            this.basis = basis;
        }
    }

    private final ArrayDeque<Sample> samples = new ArrayDeque<>();
    private final ArrayDeque<MotionScale.Sample> motion = new ArrayDeque<>();

    // Game rotation vectors can acquire a different horizontal reference
    // mid-session. Compensate a discontinuity of that reference only. Genuine
    // turns, tilt changes, and samples far apart retain their measured orientation.
    private double heading;
    private long gyroAt = -1, stillSince = -1, correctingUntil;

    synchronized void angular(long stamp, float[] rates) {
        double spin = rates[0] * rates[0] + rates[1] * rates[1] + rates[2] * rates[2];
        if (gyroAt < 0 || stamp < gyroAt || stamp - gyroAt > 100 * MS) stillSince = -1;
        gyroAt = stamp;
        if (!(spin < .035 * .035)) {
            stillSince = -1;
            correctingUntil = 0;
        } else if (stillSince < 0) stillSince = stamp;
    }

    private static Vec yaw(Vec v, double c, double s) {
        return new Vec(c * v.x + s * v.z, v.y, c * v.z - s * v.x);
    }

    private Basis adjusted(Basis raw) {
        if (heading == 0) return raw;
        double c = Math.cos(heading), s = Math.sin(heading);
        return new Basis(yaw(raw.right, c, s), yaw(raw.up, c, s), yaw(raw.back, c, s));
    }

    private Basis continuous(Basis raw, long stamp) {
        Basis current = adjusted(raw);
        if (samples.isEmpty()) return current;
        Sample last = samples.getLast();
        long delta = stamp - last.time;
        Basis previous = last.basis;
        boolean still =
                stillSince >= 0
                        && stamp - stillSince >= 150 * MS
                        && Math.abs(gyroAt - stamp) <= 75 * MS;
        if (delta > 60 * MS
                || (!still && previous.alignment(current) > .82)
                || Math.abs(previous.up.y - current.up.y) > .045
                || Math.abs(previous.back.y - current.back.y) > .045
                || Math.abs(previous.right.y - current.right.y) > .045) return current;

        boolean horizontal = Math.abs(previous.right.y) < Math.abs(previous.back.y);
        Vec old = horizontal ? previous.right : previous.back;
        Vec fresh = horizontal ? current.right : current.back;
        double jump =
                Math.atan2(old.x * fresh.z - old.z * fresh.x, old.x * fresh.x + old.z * fresh.z);
        // Some devices acquire a new north over several frames. Compensate
        // small increments only with recent, independently stationary gyro data.
        // A real turn ends the settling period immediately.
        boolean reset = Math.abs(jump) > Math.toRadians(Math.max(35, 1200 * delta * 1e-9));
        if (still && Math.abs(jump) > Math.toRadians(Math.max(.15, 6 * delta * 1e-9)))
            correctingUntil = stamp + 1500 * MS;
        if (!reset && !(still && stamp < correctingUntil)) return current;
        heading += jump;
        return adjusted(raw);
    }

    synchronized void clear() {
        samples.clear();
        motion.clear();
        heading = 0;
        gyroAt = stillSince = -1;
        correctingUntil = 0;
    }

    synchronized Basis orientation(long stamp, float[] matrix) {
        if (!samples.isEmpty() && stamp < samples.getLast().time) clear();
        Basis value = continuous(new Basis(matrix), stamp);
        samples.addLast(new Sample(stamp, value));
        while (samples.size() > 96 || stamp - samples.getFirst().time > 550 * MS)
            samples.removeFirst();
        return value;
    }

    synchronized void acceleration(long stamp, float[] a) {
        Basis b = at(stamp);
        if (b == null) return;
        Vec value = b.right.mul(a[0]).add(b.up.mul(a[1])).add(b.back.mul(a[2]));
        motion.addLast(new MotionScale.Sample(stamp / MS, value));
        while (motion.size() > 80 || stamp / MS - motion.getFirst().time > 460)
            motion.removeFirst();
    }

    synchronized MotionScale.Sample[] motion() {
        return motion.toArray(new MotionScale.Sample[0]);
    }

    synchronized Basis at(long stamp) {
        if (samples.isEmpty() || stamp - samples.getLast().time > 350 * MS) return null;
        Sample before = null;
        for (Sample s : samples) {
            if (s.time >= stamp) {
                if (before == null || s.time == stamp) return s.basis;
                if (s.time - before.time > 110 * MS || before.basis.alignment(s.basis) < .72)
                    return stamp - before.time < s.time - stamp ? before.basis : s.basis;
                return before.basis.between(
                        s.basis, (stamp - before.time) / (double) (s.time - before.time));
            }
            before = s;
        }
        return samples.getLast().basis;
    }

    // Only REALTIME Camera2 devices guarantee timestamps shared with SensorEvent.
    static boolean shared(boolean realtime, long exposure, long received) {
        return realtime
                && exposure > 0
                && exposure >= received - 310 * MS
                && exposure <= received + 5 * MS;
    }

    synchronized Basis[] candidates(long stamp, boolean shared) {
        if (samples.isEmpty() || stamp - samples.getLast().time > 350 * MS) return new Basis[0];
        Basis[] result = new Basis[shared ? 1 : 6];
        for (int i = 0; i < result.length; i++) result[i] = at(stamp - i * 20 * MS);
        return result;
    }
}
