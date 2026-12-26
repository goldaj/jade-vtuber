package org.vtubephysicslab.hair;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.util.Arrays;

/**
 * Two-stage strand dynamics and skinning over already posed meshes. The caller owns model lifetime,
 * atlas, draw order and visibility. Times are milliseconds. Rendering never writes to the input
 * vertices.
 */
public final class StrandRig {
    private static void check(boolean ok) {
        if (!ok) throw new IllegalArgumentException("Incompatible hair profile");
    }

    private static double number(JSONArray a, int i) throws JSONException {
        double f = a.getDouble(i);
        check(Double.isFinite(f));
        return f;
    }

    private static int integer(JSONArray a, int i, int count) throws JSONException {
        double f = number(a, i);
        check(f >= 0 && f < count && f == (int) f);
        return (int) f;
    }

    private static float[] values(JSONArray a, int count) throws JSONException {
        check(a.length() == count);
        float[] result = new float[count];
        for (int i = 0; i < count; i++) {
            result[i] = (float) number(a, i);
            check(Float.isFinite(result[i]));
        }
        return result;
    }

    private static double limit(double x) {
        return x / Math.sqrt(1 + x * x);
    }

    private static final class Strand {
        final double omega, damping, travel, lift, spread;
        final double[] axis = new double[8];
        double mx, my, tx, ty;

        Strand(JSONArray p) throws JSONException {
            check(p.length() == 5);
            double hz = number(p, 0);
            omega = 2 * Math.PI * hz;
            damping = number(p, 1);
            travel = number(p, 2);
            lift = number(p, 3);
            spread = number(p, 4);
            check(
                    hz >= .5
                            && hz <= 7
                            && damping >= .28
                            && damping <= 1.3
                            && travel >= 0
                            && travel <= 600
                            && lift >= 0
                            && lift <= 240
                            && Math.abs(spread) <= 1);
        }

        void spring(int offset, double target, double dt) {
            double acc =
                    omega * omega * (target - axis[offset])
                            - 2 * damping * omega * axis[offset + 1];
            axis[offset + 1] += acc * dt;
            axis[offset] += axis[offset + 1] * dt;
        }

        void advance(double x, double y, double dt) {
            if (dt == 0) {
                Arrays.fill(axis, 0);
                axis[0] = axis[2] = x;
                axis[4] = axis[6] = y;
                return;
            }
            spring(0, x, dt);
            spring(2, axis[0], dt);
            spring(4, y, dt);
            spring(6, axis[4], dt);
        }

        void resolve(double x, double y, double roll) {
            double u = axis[0] - x, v = axis[2] - x, h = axis[4] - y, k = axis[6] - y;
            double mid = limit(1.48 * u + .2 * roll + spread * (.43 * h + .12 * Math.abs(u)));
            double tip = limit(1.55 * v + .29 * roll + spread * (.62 * k + .2 * Math.abs(v)));
            mx = travel * mid * .53;
            tx = travel * tip;
            my = lift * (.49 * limit(1.34 * h) - .18 * mid * mid);
            ty = lift * (limit(1.65 * k) - .48 * tip * tip);
        }
    }

    private static final class Wisp {
        final int root, tip, stride;

        Wisp(JSONObject p, int n) throws JSONException {
            root = p.getInt("root");
            tip = p.getInt("tip");
            stride = p.getInt("stride");
            check(
                    root == p.getDouble("root")
                            && tip == p.getDouble("tip")
                            && stride == p.getDouble("stride")
                            && (stride == 3 || stride == 5)
                            && root >= stride / 2
                            && tip > root
                            && tip < n - stride / 2
                            && (tip - root) % stride == 0);
        }
    }

    public final class Panel {
        public final String name;
        public final int count;
        public final float[] uv;
        public final short[] indices;
        private final float[] bind, weights, base, out, turn;
        private final int start, end, columns;
        private final Wisp[] free;

        private Panel(JSONObject data, String prefix) throws JSONException {
            name = prefix + data.getString("name");
            count = data.getInt("count");
            JSONArray texture = data.getJSONArray("uv"), order = data.getJSONArray("indices");
            int n = texture.length() / 2;
            check(
                    count >= 3
                            && n >= 3
                            && n <= 16000
                            && order.length() > 0
                            && order.length() % 3 == 0);
            uv = values(texture, 2 * n);
            JSONArray fit = data.getJSONArray("turn");
            turn = values(fit, fit.length() == 0 ? 0 : 2 * n);
            for (float q : turn) check(Math.abs(q) <= 600);
            for (float q : uv) check(q >= 0 && q <= 1);
            indices = new short[order.length()];
            for (int i = 0; i < indices.length; i++) indices[i] = (short) integer(order, i, n);
            base = new float[n * 2];
            out = new float[n * 2];
            JSONArray b = data.getJSONArray("bind"), w = data.getJSONArray("weights");
            bind = values(b, n * 5);
            weights = values(w, n * 6);
            for (int i = 0; i < n; i++) {
                for (int j = 0; j < 3; j++) integer(b, i * 5 + j, count);
                integer(w, i * 6, strands.length);
                integer(w, i * 6 + 3, strands.length);
            }
            JSONArray grid = data.optJSONArray("grid");
            if (grid == null) {
                start = 0;
                end = uv.length;
                columns = 0;
            } else {
                check(grid.length() == 3);
                start = integer(grid, 0, n) * 2;
                columns = integer(grid, 1, 82);
                int rows = integer(grid, 2, 82);
                end = start + columns * rows * 2;
                check(columns > 1 && rows > 1 && end <= uv.length);
            }
            JSONArray probes = data.getJSONArray("probes");
            Wisp[] tmp = new Wisp[probes.length()];
            int k = 0;
            for (int i = 0; i < tmp.length; i++) {
                JSONObject p = probes.getJSONObject(i);
                if ("free".equals(p.getString("kind"))) tmp[k++] = new Wisp(p, n);
            }
            free = Arrays.copyOf(tmp, k);
        }

        public float[] pose(float[] v) {
            check(v.length == count * 2);
            for (int i = 0, j = 0; i < base.length; i += 2, j += 5) {
                int a = (int) bind[j] * 2, u = (int) bind[j + 1] * 2, t = (int) bind[j + 2] * 2;
                for (int c = 0; c < 2; c++) {
                    double p = v[a + c];
                    base[i + c] =
                            (float)
                                    (p
                                            + (v[u + c] - p) * bind[j + 3]
                                            + (v[t + c] - p) * bind[j + 4]);
                }
            }
            if (turn.length > 0 && fitX != 0) {
                for (int i = 0; i < base.length; i += 2) {
                    double d = turn[i + side];
                    base[i] = (float) (base[i] + fitX * d);
                    base[i + 1] = (float) (base[i + 1] + fitY * d);
                }
            }
            float[] w = weights;
            for (int i = start, k = start * 3; i < end; i += 2, k += 6) {
                Strand l = strands[(int) w[k]], r = strands[(int) w[k + 3]];
                out[i] =
                        (float)
                                (base[i]
                                        + unit
                                                * (l.mx * w[k + 1]
                                                        + l.tx * w[k + 2]
                                                        + r.mx * w[k + 4]
                                                        + r.tx * w[k + 5]));
                out[i + 1] =
                        (float)
                                (base[i + 1]
                                        - unit
                                                * (l.my * w[k + 1]
                                                        + l.ty * w[k + 2]
                                                        + r.my * w[k + 4]
                                                        + r.ty * w[k + 5]));
            }
            if (columns > 0) constrain();
            for (Wisp lock : free) curl(lock);
            return out;
        }

        // Share tension across neighbouring columns before the cloth-like grid folds.
        private void constrain() {
            int stride = columns * 2;
            for (int row = start; row < end; row += stride) {
                for (int i = row + 2; i < row + stride; i += 2) {
                    double dx = (double) base[i] - base[i - 2],
                            dy = (double) base[i + 1] - base[i - 1];
                    double limit2 = .20 * (dx * dx + dy * dy);
                    double x = (double) out[i] - out[i - 2] - dx,
                            y = (double) out[i + 1] - out[i - 1] - dy;
                    double size = x * x + y * y;
                    if (size > limit2) {
                        double gain = Math.sqrt(limit2 / size);
                        out[i] = (float) (out[i - 2] + dx + x * gain);
                        out[i + 1] = (float) (out[i - 1] + dy + y * gain);
                    }
                }
            }
        }

        private void curl(Wisp lock) {
            int root = lock.root * 2, step = lock.stride * 2, width = lock.stride - 1;
            Strand d = strands[(int) weights[root * 3]];
            double x = base[root], y = base[root + 1];
            for (int i = root; i <= lock.tip * 2; i += step) {
                double m = weights[i * 3 + 1], t = weights[i * 3 + 2];
                double angle = .72 * limit((d.mx * m + d.tx * t) / .72);
                double co = Math.cos(angle), si = Math.sin(angle);
                if (i > root) {
                    double dx = (double) base[i] - base[i - step],
                            dy = (double) base[i + 1] - base[i + 1 - step];
                    double bounce = 1 + .054 * limit((d.my * m + d.ty * t) * 10);
                    x += (co * dx - si * dy) * bounce;
                    y += (si * dx + co * dy) * bounce;
                }
                for (int k = i - width; k <= i + width; k += 2) {
                    double vx = (double) base[k] - base[i], vy = (double) base[k + 1] - base[i + 1];
                    out[k] = (float) (x + co * vx - si * vy);
                    out[k + 1] = (float) (y + si * vx + co * vy);
                }
            }
        }
    }

    public final Panel[] panels;
    public final double unit;
    private final Strand[] strands;
    private double last = Double.NaN, x, y, fitX, fitY;
    private int side;

    public StrandRig(JSONObject data) throws JSONException {
        double ppu = data.getDouble("ppu");
        JSONArray response = data.getJSONArray("response"), parts = data.getJSONArray("panels");
        check(
                "hair-v1".equals(data.getString("format"))
                        && Double.isFinite(ppu)
                        && ppu > 0
                        && parts.length() > 0
                        && parts.length() <= 32
                        && response.length() > 0
                        && response.length() <= 96);
        unit = 1 / ppu;
        strands = new Strand[response.length()];
        for (int i = 0; i < strands.length; i++) strands[i] = new Strand(response.getJSONArray(i));
        panels = new Panel[parts.length()];
        String prefix = data.getString("prefix");
        for (int i = 0; i < panels.length; i++)
            panels[i] = new Panel(parts.getJSONObject(i), prefix);
    }

    public boolean active() {
        return !Double.isNaN(last);
    }

    public void step(
            double now, boolean active, double x, double y, double roll, double turn, double tilt) {
        if (!active) {
            last = Double.NaN;
            return;
        }
        check(
                Double.isFinite(now)
                        && Double.isFinite(x)
                        && Double.isFinite(y)
                        && Double.isFinite(roll)
                        && Double.isFinite(turn)
                        && Double.isFinite(tilt));
        double mag = Math.min(1, Math.abs(turn)) * unit;
        fitX = mag * Math.cos(tilt);
        fitY = -mag * Math.sin(tilt);
        side = turn > 0 ? 1 : 0;
        double ms = active() ? now - last : 0;
        if (ms <= 0 || ms > 250) {
            if (ms == 0 && active()) return;
            for (Strand s : strands) s.advance(x, y, 0);
        } else {
            int n = Math.max(1, (int) Math.ceil(ms * .12 - 1e-8));
            for (int i = 1; i <= n; i++) {
                double ax = this.x + (x - this.x) * i / n, ay = this.y + (y - this.y) * i / n;
                for (Strand s : strands) s.advance(ax, ay, ms / (n * 1000));
            }
        }
        last = now;
        this.x = x;
        this.y = y;
        for (Strand s : strands) s.resolve(x, y, roll);
    }
}
