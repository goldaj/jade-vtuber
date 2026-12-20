package fr.goldaj.jade;

/**
 * Translation of the rear camera over a horizontal, textured floor. Rotation comes from Android.
 * Everything here runs on the camera worker, on a small luma grid. There is no map or pixel data on
 * disk.
 */
final class FloorTrack {
    static final class Frame {
        final byte[] y;
        final int width, height;
        final float[] basis;
        final float tx, ty, metres;

        Frame(
                byte[] luma,
                int width,
                int height,
                float[] rotation,
                float tx,
                float ty,
                float phone) {
            y = luma;
            this.width = width;
            this.height = height;
            basis = rotation;
            this.tx = tx;
            this.ty = ty;
            metres = phone;
        }

        // East, north and up. Reject points near the horizon: their
        // intersection with the floor is too sensitive to slight pitch errors.
        boolean ground(int x, int y, float[] out) {
            float u = ((2 * x + 1f) / width - 1) * tx, v = (1 - (2 * y + 1f) / height) * ty;
            float down = basis[8] - basis[6] * u - basis[7] * v;
            if (down < .18f) return false;
            float d = metres / down;
            out[0] = (basis[0] * u + basis[1] * v - basis[2]) * d;
            out[1] = (basis[3] * u + basis[4] * v - basis[5]) * d;
            float r = out[0] * out[0] + out[1] * out[1];
            return r < 20.25f && r > .04f;
        }

        boolean pixel(float east, float north, int[] out) {
            float depth = -east * basis[2] - north * basis[5] + metres * basis[8];
            if (depth < .12f) return false;
            float u = east * basis[0] + north * basis[3] - metres * basis[6];
            float v = east * basis[1] + north * basis[4] - metres * basis[7];
            out[0] = Math.round(width * (1 + u / (depth * tx)) * .5f - .5f);
            out[1] = Math.round(height * (1 - v / (depth * ty)) * .5f - .5f);
            return out[0] >= 3 && out[0] < width - 3 && out[1] >= 3 && out[1] < height - 3;
        }
    }

    private Frame key;
    float east, north;
    private float baseX, baseY;
    private final float[] ex = new float[64],
            ny = new float[64],
            p = new float[2],
            q = new float[2];
    private final int[] pixel = new int[2];

    void clear() {
        key = null;
        east = north = baseX = baseY = 0;
    }

    private static int gray(Frame f, int i) {
        return f.y[i] & 255;
    }

    private static int corner(Frame f, int x, int y) {
        int w = f.width, xx = 0, yy = 0, xy = 0;
        for (int r = y - 1; r <= y + 1; r++)
            for (int s = x - 1; s <= x + 1; s++) {
                int i = r * w + s,
                        dx = gray(f, i + 1) - gray(f, i - 1),
                        dy = gray(f, i + w) - gray(f, i - w);
                xx += dx * dx;
                yy += dy * dy;
                xy += dx * dy;
            }
        return (int) (((long) xx * yy - (long) xy * xy) / (xx + yy + 1));
    }

    private static int difference(Frame a, int i, Frame b, int k) {
        int sum = 0, squares = 0;
        for (int dy = -2; dy <= 2; dy++)
            for (int dx = -2; dx <= 2; dx++) {
                int delta = gray(a, i + dy * a.width + dx) - gray(b, k + dy * b.width + dx);
                sum += delta;
                squares += delta * delta;
            }
        // Subtract a constant exposure shift in the patch.
        return squares - sum * sum / 25;
    }

    private static int match(Frame a, int point, Frame b, int x, int y) {
        int first = Integer.MAX_VALUE, runner = Integer.MAX_VALUE, at = -1;
        int x0 = Math.max(2, x - 8), x1 = Math.min(b.width - 3, x + 8);
        int y0 = Math.max(2, y - 8), y1 = Math.min(b.height - 3, y + 8);
        for (int v = y0; v <= y1; v++)
            for (int u = x0; u <= x1; u++) {
                int i = v * b.width + u, c = difference(a, point, b, i);
                if (c < first) {
                    runner = first;
                    first = c;
                    at = i;
                } else if (c < runner) runner = c;
            }
        return first < 25 * 26 * 26 && first < .82f * runner ? at : -1;
    }

    int advance(Frame now) {
        if (key == null) {
            key = now;
            return 0;
        }
        Frame old = key;
        int count = 0;
        // A feature per grid cell prevents a single object dominating the fit.
        for (int row = 0; row < 8; row++)
            for (int col = 0; col < 8; col++) {
                int best = 640, bx = -1, by = -1;
                int y1 = Math.min(old.height - 3, old.height * (row + 1) / 8);
                int x1 = Math.min(old.width - 3, old.width * (col + 1) / 8);
                for (int y = Math.max(3, old.height * row / 8); y < y1; y += 3) {
                    for (int x = Math.max(3, old.width * col / 8); x < x1; x += 3) {
                        int score = corner(old, x, y);
                        if (score > best && old.ground(x, y, p)) {
                            best = score;
                            bx = x;
                            by = y;
                        }
                    }
                }
                if (bx < 0
                        || !old.ground(bx, by, p)
                        || !now.pixel(p[0] + baseX - east, p[1] + baseY - north, pixel)) continue;
                int at = match(old, by * old.width + bx, now, pixel[0], pixel[1]);
                if (at < 0 || !now.ground(at % now.width, at / now.width, q)) continue;
                ex[count] = baseX + p[0] - q[0];
                ny[count] = baseY + p[1] - q[1];
                count++;
            }
        if (count < 7) return 0;
        // Robust translation, in metres. Inconsistent matches freeze the last
        // position instead of moving the model with a passing shoe or a wall.
        int support = 0, centre = 0;
        for (int i = 0; i < count; i++) {
            int votes = 0;
            for (int j = 0; j < count; j++) if (near(i, j)) votes++;
            if (votes > support) {
                support = votes;
                centre = i;
            }
        }
        if (support < 7 || support * 2 < count) return 0;
        float x = 0, y = 0;
        for (int j = 0; j < count; j++)
            if (near(centre, j)) {
                x += ex[j];
                y += ny[j];
            }
        x /= support;
        y /= support;
        if (Math.hypot(x - east, y - north) > .38) return 0;
        east = x;
        north = y;
        float rotation =
                old.basis[2] * now.basis[2]
                        + old.basis[5] * now.basis[5]
                        + old.basis[8] * now.basis[8];
        if (Math.hypot(east - baseX, north - baseY) > .065
                || rotation < .998f
                || old.width != now.width) {
            key = now;
            baseX = east;
            baseY = north;
        }
        return support;
    }

    private boolean near(int a, int b) {
        float dx = ex[a] - ex[b], dy = ny[a] - ny[b];
        return dx * dx + dy * dy < .052f * .052f;
    }
}
