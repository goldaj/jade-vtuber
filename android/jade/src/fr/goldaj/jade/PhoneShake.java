package fr.goldaj.jade;

/**
 * Same two-peak gesture and damped displacement as avatar-shake.js. Uses accelerometer time for
 * detection and the render clock only for animation.
 */
final class PhoneShake {
    private float gx, gy, gz, px, py, pz, peak;
    private long previous = -1, peakAt, quietUntil;

    static final class Impulse {
        static final int DURATION_MS = 1050;
        final float x, y, lateral;
        final long start;

        Impulse(float x, float y, float strength, long start) {
            this.x = x;
            this.y = y;
            // Cloth and hair hang from lateral pivots. Pick one direction
            // for the whole gesture so diagonal axes cannot cancel out.
            lateral = Math.copySign(strength, Math.abs(x) >= .35f * strength ? x : -y);
            this.start = start;
        }

        float spring(long now) {
            return bounce(now, 27);
        }

        float hairSwing(long now) {
            // A slower pull travels through the four linked segments of each lock.
            return lateral * 1.2f * bounce(now, 17);
        }

        private float bounce(long now, float rate) {
            float age = (now - start) * .001f;
            if (age <= 0 || now - start >= DURATION_MS) return 0;
            float fade = 1 - age / (DURATION_MS / 1000f);
            return fade * fade * (float) Math.sin(rate * age);
        }
    }

    void reset() {
        previous = -1;
        peak = 0;
        quietUntil = 0;
    }

    Impulse sample(long time, float x, float y, float z, int rotation, long now) {
        if (!Float.isFinite(x) || !Float.isFinite(y) || !Float.isFinite(z)) return null;
        if (previous < 0 || time < previous || time - previous > 500) {
            gx = x;
            gy = y;
            gz = z;
            previous = time;
            peak = 0;
            return null;
        }
        float dt = time - previous;
        previous = time;
        float rate = Math.min(.18f, dt / (550 + dt));
        gx += (x - gx) * rate;
        gy += (y - gy) * rate;
        gz += (z - gz) * rate;
        if (time < quietUntil) return null;
        x -= gx;
        y -= gy;
        z -= gz;
        float length = (float) Math.sqrt(x * x + y * y + z * z);
        if (length < 7.5f) return null;
        if (peak == 0 || time - peakAt > 400) {
            px = x;
            py = y;
            pz = z;
            peak = length;
            peakAt = time;
            return null;
        }
        if (time - peakAt < 20 || x * px + y * py + z * pz > -.35f * peak * length) return null;
        float strength = Math.min(1, Math.max(length, peak) / 12);
        float scale = strength / length;
        peak = 0;
        quietUntil = time + 850;
        double angle = rotation * Math.PI / 2;
        float horizontal = (float) (x * Math.cos(angle) - y * Math.sin(angle));
        float vertical =
                Math.hypot(x, y) > .35f * length
                        ? (float) (x * Math.sin(angle) + y * Math.cos(angle))
                        : .65f * z;
        return new Impulse(horizontal * scale, vertical * scale, strength, now);
    }
}
