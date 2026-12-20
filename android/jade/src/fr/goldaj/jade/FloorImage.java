package fr.goldaj.jade;

import static fr.goldaj.jade.ArSpace.*;

/**
 * Three luma levels. The tracker only retains this small image, never a camera buffer. Focal
 * lengths and patch coordinates are expressed at pixel centres.
 */
final class FloorImage {
    final int w, h;
    final double cx, cy, fx, fy;
    final long time;
    final byte[] grey;
    final Level[] levels;
    final Basis basis;

    FloorImage(int w, int h, byte[] grey, double tx, double ty, long time, Basis basis) {
        this.w = w;
        this.h = h;
        this.grey = grey;
        this.time = time;
        this.basis = basis;
        fx = .5 * w / tx;
        fy = .5 * h / ty;
        cx = (w - 1) * .5;
        cy = (h - 1) * .5;
        float[] raw = new float[grey.length];
        for (int i = 0; i < grey.length; i++) raw[i] = grey[i] & 255;
        levels = new Level[3];
        levels[0] = new Level(raw, w, h, false);
        for (int i = 1; i < levels.length; i++) {
            Level previous = levels[i - 1];
            levels[i] = new Level(previous.data, previous.w, previous.h, true);
        }
    }

    FloorImage(FloorImage source, Basis basis) {
        w = source.w;
        h = source.h;
        grey = source.grey;
        levels = source.levels;
        time = source.time;
        cx = source.cx;
        cy = source.cy;
        fx = source.fx;
        fy = source.fy;
        this.basis = basis;
    }

    Vec bearing(double x, double y) {
        return basis.ray((x - cx) / fx, (cy - y) / fy);
    }

    boolean unchanged(FloorImage old) {
        if (w != old.w || h != old.h) return false;
        int n = 0, sum = 0;
        for (int i = 11; i < grey.length; i += 31) {
            int d = Math.abs((grey[i] & 255) - (old.grey[i] & 255));
            if (d > 3) return false;
            sum += d;
            n++;
        }
        return sum < n * .65;
    }

    boolean repeated() {
        for (int d = 3; d <= 16; d++) if (shift(d, d) || shift(w * d, d)) return true;
        return false;
    }

    private boolean shift(int step, int span) {
        int n = 0;
        double sum = 0;
        float[] data = levels[0].data;
        for (int y = 5; y < h - span - 4; y += 7)
            for (int x = 5; x < w - span - 4; x += 7) {
                int k = y * w + x;
                sum += Math.abs(data[k] - data[k + step]);
                if (sum > 65) return false;
                n++;
            }
        return n > 30 && sum < n * .4;
    }

    static final class Level {
        final float[] data;
        final int w, h;

        Level(float[] src, int width, int height, boolean half) {
            w = half ? width / 2 : width;
            h = half ? height / 2 : height;
            float[] tmp = new float[w * height];
            data = new float[w * h];
            for (int y = 0; y < height; y++)
                for (int x = 0; x < w; x++) {
                    int k = y * width + (half ? 2 * x : x);
                    float left = src[x > 0 ? k - 1 : k],
                            right = src[x + 1 < w ? k + (half ? 2 : 1) : k + (half ? 1 : 0)];
                    tmp[y * w + x] =
                            half
                                    ? (left + right + 3 * (src[k] + src[k + 1])) * .125f
                                    : (left + right + 2 * src[k]) * .25f;
                }
            for (int y = 0; y < h; y++)
                for (int x = 0; x < w; x++) {
                    int k = (half ? 2 * y : y) * w + x;
                    float above = tmp[y > 0 ? k - w : k],
                            below = tmp[y + 1 < h ? k + (half ? 2 : 1) * w : k + (half ? w : 0)];
                    data[y * w + x] =
                            half
                                    ? (above + below + 3 * (tmp[k] + tmp[k + w])) * .125f
                                    : (above + below + 2 * tmp[k]) * .25f;
                }
        }

        double corner(int x, int y) {
            double xx = 0, yy = 0, xy = 0;
            for (int j = -2; j <= 2; j++)
                for (int i = -2; i <= 2; i++) {
                    int k = (y + j) * w + x + i;
                    double u = data[k + 1] - data[k - 1], v = data[k + w] - data[k - w];
                    xx += u * u;
                    yy += v * v;
                    xy += u * v;
                }
            return (xx + yy - Math.hypot(xx - yy, 2 * xy)) / 50;
        }

        double sample(double x, double y) {
            int ix = (int) x, iy = (int) y, k = ix + w * iy;
            double a = x - ix, b = y - iy;
            return (data[k] * (1 - a) + data[k + 1] * a) * (1 - b)
                    + (data[k + w] * (1 - a) + data[k + w + 1] * a) * b;
        }

        boolean window(double x, double y, int r, double[] warp, float[] values) {
            if (x < r || y < r || x >= w - 1 - r || y >= h - 1 - r) return false;
            double sum = 0, squares = 0;
            int n = 0;
            for (int j = -r; j <= r; j++)
                for (int i = -r; i <= r; i++) {
                    double u = warp == null ? x + i : x + warp[0] * i + warp[1] * j;
                    double v = warp == null ? y + j : y + warp[2] * i + warp[3] * j;
                    if (!(u >= 0 && v >= 0 && u < w - 1 && v < h - 1)) return false;
                    double a = sample(u, v);
                    values[n++] = (float) a;
                    sum += a;
                    squares += a * a;
                }
            double variance = squares - sum * sum / n;
            if (variance < n * 2.7) return false;
            double inv = 1 / Math.sqrt(variance);
            for (int i = 0; i < n; i++) values[i] = (float) ((values[i] - sum / n) * inv);
            return true;
        }

        double cost(float[] values, double x, double y, int r) {
            if (x < r || y < r || x >= w - 1 - r || y >= h - 1 - r) return 2;
            boolean discrete = x == (int) x && y == (int) y;
            double sum = 0, squares = 0, t = 0;
            int n = 0;
            for (int j = -r; j <= r; j++) {
                int row = ((int) y + j) * w + (int) x;
                for (int i = -r; i <= r; i++) {
                    double a = discrete ? data[row + i] : sample(x + i, y + j);
                    sum += a;
                    squares += a * a;
                    t += values[n++] * a;
                }
            }
            double variance = squares - sum * sum / n;
            return variance < 1.8 * n ? 2 : 1 - t / Math.sqrt(variance);
        }
    }
}
