package fr.goldaj.jade;

import static fr.goldaj.jade.ArSpace.*;

import java.nio.ByteBuffer;
import java.util.Arrays;

/**
 * Low frequency lighting, independent of the floor solver. Only moments of a sparse grid survive
 * this call. No thumbnails, per-room data or GPU readback.
 */
final class LightProbe {
    private static final int COLS = 24, ROWS = 16, N = COLS * ROWS;
    private static final double LOG2 = Math.log(2);
    private final int[] levels = new int[N], histogram = new int[256];
    private long previous, lastKey = -1, lastGood = -1;
    private double value = 1, key = .24, red = 1, green = 1, blue = 1;
    private Vec ray;
    private boolean oriented;

    static double exposure(long nanos, int iso, float aperture, int boost) {
        if (nanos <= 0 || iso < 1 || !(aperture > 0 && aperture < 64)) return Double.NaN;
        // YUV already includes any post-RAW gain (Camera2 expresses it as a percentage).
        double effective = iso * (boost > 0 ? boost / 100. : 1);
        return Math.log(aperture * aperture * 1.0e11 / (nanos * effective)) / LOG2;
    }

    // The light sensor faces the user. It is an ambient cue only. Exposure
    // compensates for the phone's automatic gain on the rear sensor.
    private static double roomLevel(double mid, double ev, double lux) {
        double base = Double.isFinite(mid) ? clamp(1 + .0021 * (mid - 125), .81, 1.18) : 1;
        double weight = 0, sum = 0;
        if (Double.isFinite(ev)) {
            weight += 2;
            sum += 2 * clamp(1 + .071 * (ev - 6.4), .61, 1.33);
        }
        if (Double.isFinite(lux) && lux >= 0) {
            weight++;
            sum += clamp(1 + .064 * Math.log((lux + 5) / 180) / LOG2, .62, 1.29);
        }
        double environmental = weight == 0 ? 1 : sum / weight;
        return clamp(base * environmental, .72, 1.27);
    }

    private int percentile(int index) {
        for (int i = 0; i < histogram.length; i++) {
            index -= histogram[i];
            if (index < 0) return i;
        }
        return 255;
    }

    // Transform a point on the Camera2 image into the phone's *natural*
    // orientation, just as for floor tracking, before applying device attitude.
    static Vec bearing(Basis pose, int turn, double x, double y) {
        double u = x, v = y;
        switch (turn & 3) {
            case 1:
                u = y;
                v = -x;
                break;
            case 2:
                u = -x;
                v = -y;
                break;
            case 3:
                u = -y;
                v = x;
                break;
            default:
                break;
        }
        return (pose == null ? new Vec(u, v, -1) : pose.ray(u, v)).unit();
    }

    RoomLight ambient(long now, double ev, double lux) {
        return adapt(now, roomLevel(Double.NaN, ev, lux), 1, 1, 1, null, null, 0);
    }

    RoomLight sample(
            long now,
            int width,
            int height,
            int turn,
            double tangent,
            Basis pose,
            ByteBuffer y,
            int sy,
            int dy,
            ByteBuffer u,
            ByteBuffer v,
            int sc,
            int dc,
            double ev,
            double lux) {
        Arrays.fill(histogram, 0);
        // YUV_420_888 has separate logical U,V views. Shared NV21 storage,
        // byte offsets and row padding are all normal on a physical camera.
        int oy = y.position(), ou = u.position(), ov = v.position();
        double sum = 0, cb = 0, cr = 0;
        for (int j = 0, i = 0; j < ROWS; j++) {
            int row = ((2 * j + 1) * height) / (ROWS * 2);
            for (int k = 0; k < COLS; k++, i++) {
                int col = ((2 * k + 1) * width) / (COLS * 2);
                int l = y.get(oy + row * sy + col * dy) & 255;
                levels[i] = l;
                histogram[l]++;
                if (l < 70 || l > 232) continue;
                int ci = (row / 2) * sc + (col / 2) * dc;
                int b = (u.get(ou + ci) & 255) - 128, r = (v.get(ov + ci) & 255) - 128;
                // Keep near-neutral, well-exposed surfaces. A coloured wall,
                // the sky or a television must not dye the whole character.
                double w = (l - 65) * Math.max(0, 1 - (b * b + r * r) / 1225.);
                sum += w;
                cb += w * b;
                cr += w * r;
            }
        }
        int mid = percentile(N / 2), high = percentile(94 * N / 100);
        if (high <= 24 || percentile(N / 10) >= 239) {
            // Occlusion or clipped white. Do not follow an exposure transient.
            if (lastGood >= 0 && now - lastGood < 1300) return current();
            return ambient(now, Double.NaN, lux);
        }
        lastGood = now;
        double confidence = Math.min(1, sum / (N * 13.));
        cb *= confidence / Math.max(1, sum);
        cr *= confidence / Math.max(1, sum);
        double r = clamp(1 + .0100 * cr, .84, 1.16);
        double g = clamp(1 - .0025 * cb - .0050 * cr, .90, 1.10);
        double b = clamp(1 + .0125 * cb, .80, 1.20);

        // A broad bright cluster is more informative than a single hot pixel.
        // Estimate its incident direction, never a metric depth or lamp position.
        double x = 0, yUp = 0, total = 0;
        double cut = Math.max(145, mid + Math.max(22, (high - mid) * .53));
        for (int i = 0; i < N; i++) {
            double k = Math.max(0, levels[i] - cut);
            double weight = k * k;
            x += weight * ((i % COLS + .5) * 2 / COLS - 1);
            yUp += weight * (1 - (i / COLS + .5) * 2 / ROWS);
            total += weight;
        }
        double support =
                clamp(total / (N * 105), 0, 1)
                        * clamp((percentile(N * 98 / 100) - mid - 24) / 72., 0, 1);
        Vec source = null;
        if (support > .08) {
            Vec peak =
                    bearing(
                            pose,
                            turn,
                            tangent * x / total,
                            tangent * yUp * height / (total * width));
            // Bright floors contribute fill, not a lamp shining up into the chin.
            support *= clamp((peak.y + .40) / .56, 0, 1);
            if (support > .08) source = new Vec(peak.x, Math.max(.38, peak.y), peak.z).unit();
        }
        return adapt(now, roomLevel(mid, ev, lux), r, g, b, pose, source, support);
    }

    private RoomLight adapt(
            long now,
            double level,
            double r,
            double g,
            double b,
            Basis pose,
            Vec source,
            double confidence) {
        double dt = previous == 0 ? .12 : clamp((now - previous) / 1000., 0, .32);
        previous = now;
        double gain = 1 - Math.exp(-dt / .62);
        value += (level - value) * gain;
        red += (r - red) * gain;
        green += (g - green) * gain;
        blue += (b - blue) * gain;
        // A window that has left the frame is still in the same part of
        // the room. Keep its direction while circling the character.
        if (source != null && (!oriented || pose != null)) {
            boolean first = ray == null || (!oriented && pose != null);
            if (first) ray = source;
            else {
                double step = 1 - Math.exp(-dt / (ray.dot(source) < .3 ? .85 : .36));
                ray = ray.mul(1 - step).add(source.mul(step)).unit();
            }
            oriented = pose != null;
            lastKey = now;
            key += (.21 + .29 * confidence - key) * gain;
        } else {
            // No directional evidence at startup: use the soft studio rig.
            boolean outOfFrame =
                    oriented && pose != null && ray != null && pose.back.dot(ray) > -.61;
            boolean remember = lastKey >= 0 && now - lastKey < (outOfFrame ? 20000 : 1150);
            if (!remember) key += ((ray == null ? .24 : .13) - key) * gain;
        }
        return current();
    }

    private RoomLight current() {
        return new RoomLight(
                value, key, red, green, blue, ray == null ? RoomLight.SKY : ray, oriented);
    }
}
