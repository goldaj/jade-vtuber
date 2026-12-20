package fr.goldaj.jade;

import static fr.goldaj.jade.ArSpace.*;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

/**
 * A reference image, its metric camera centre and well-distributed corners. Mirrors the salon's
 * ar-lite-worker, without a WebView or a script engine.
 */
final class Landmarks {
    final FloorImage image;
    final Vec pose;
    final List<Point> points;
    double distance;
    long observed = -10000;
    int count;

    static final class Point {
        final double x, y, depth, weight, ground;
        final int age;
        final Vec ray;

        Point(
                FloorImage image,
                Vec pose,
                double x,
                double y,
                double depth,
                int age,
                double weight) {
            this.x = x;
            this.y = y;
            this.depth = depth;
            this.age = age;
            this.weight = weight;
            ray = image.bearing(x, y);
            ground = ray.y < -.1 ? -pose.y / ray.y : Double.POSITIVE_INFINITY;
        }
    }

    /** A stationary frame can share the previous feature list. */
    Landmarks(Landmarks old, FloorImage image) {
        this.image = image;
        pose = old.pose;
        points = old.points;
        distance = old.distance;
        observed = old.observed;
        count = old.count;
    }

    Landmarks(FloorImage image, Vec pose, List<Point> retained) {
        this.image = image;
        this.pose = pose;
        int w = image.w, h = image.h, nx = Math.round(w / 12f), ny = Math.round(h / 12f);
        Point[] cells = new Point[nx * ny];
        for (Point p : retained) {
            if (p.x < 5 || p.x >= w - 5 || p.y < 5 || p.y >= h - 5) continue;
            int k = (int) (p.x * nx / w) + nx * (int) (p.y * ny / h);
            if (cells[k] == null || p.age > cells[k].age) cells[k] = p;
        }
        points = new ArrayList<>(cells.length);
        for (int j = 0; j < ny; j++)
            for (int i = 0; i < nx; i++) {
                int k = i + j * nx;
                if (cells[k] != null) {
                    points.add(cells[k]);
                    continue;
                }
                int bx = -1, by = -1;
                double best = 5.5;
                for (int y = Math.max(5, Math.round((float) j * h / ny));
                        y < h - 5 && y * ny < (j + 1) * h;
                        y += 2) {
                    for (int x = Math.max(5, Math.round((float) i * w / nx));
                            x < w - 5 && x * nx < (i + 1) * w;
                            x += 2) {
                        double s = image.levels[0].corner(x, y);
                        if (s > best) {
                            bx = x;
                            by = y;
                            best = s;
                        }
                    }
                }
                if (bx >= 0) points.add(new Point(image, pose, bx, by, 0, 0, 0));
            }
    }

    void estimateRange(Landmarks previous, boolean bridge) {
        double[] depths = new double[points.size()];
        int n = 0;
        for (Point p : points) if (p.depth > 0 && p.weight >= 2) depths[n++] = p.depth;
        if (n >= 6 && !bridge) {
            Arrays.sort(depths, 0, n);
            distance = depths[n / 2];
            observed = image.time;
        } else if (image.time - previous.observed < 850) {
            distance = previous.distance;
            observed = previous.observed;
        }
    }

    static final class Match {
        final Point point;
        final double x, y, cost, u, v, zoom;
        final Vec a, b, ray;

        Match(Point p, FloorImage frame, double x, double y, double cost) {
            point = p;
            this.x = x;
            this.y = y;
            this.cost = cost;
            Basis basis = frame.basis;
            a = basis.right.add(basis.back.mul((x - frame.cx) / frame.fx));
            b = basis.up.add(basis.back.mul((frame.cy - y) / frame.fy));
            u = a.dot(p.ray);
            v = b.dot(p.ray);
            ray = frame.bearing(x, y);
            zoom = frame.fx / Math.max(.5, -p.ray.dot(basis.back));
        }
    }

    List<Match> follow(FloorImage frame, Vec prior, boolean wide, boolean forgetDepth) {
        Basis b = frame.basis;
        float[] patch = new float[49];
        List<Match> matches = new ArrayList<>(points.size());
        for (Point item : points) {
            Point p =
                    forgetDepth
                            ? new Point(image, pose, item.x, item.y, 0, item.age, item.weight)
                            : item;
            double d = p.depth > 0 ? p.depth : Math.min(p.ground, 3.8);
            Vec r = p.ray.sub(prior.mul(1 / d));
            double z = -r.dot(b.back);
            if (z < .2) continue;
            double[] warp =
                    wide && (p.depth == 0 || Math.abs(p.depth / p.ground - 1) < .25)
                            ? warp(frame, p, r)
                            : null;
            Match match =
                    align(
                            frame,
                            p,
                            frame.cx + frame.fx * b.right.dot(r) / z,
                            frame.cy - frame.fy * b.up.dot(r) / z,
                            wide,
                            warp,
                            patch);
            if (match != null) matches.add(match);
        }
        return matches;
    }

    // Resample a floor patch along the image-plane axes of the new exposure.
    private double[] warp(FloorImage target, Point p, Vec ray) {
        if (ray.y > -.18 || p.ray.y > -.18) return null;
        Basis from = image.basis, to = target.basis;
        double[] out = new double[4];
        for (int i = 0; i < 2; i++) {
            Vec u = i == 0 ? to.right : to.up;
            Vec dir = u.sub(ray.mul(u.y / ray.y));
            double scale = (i == 0 ? -1 : 1) * to.back.dot(ray);
            double b = from.back.dot(dir);
            out[i] =
                    scale
                            * (from.right.dot(dir) + from.right.dot(p.ray) * b)
                            * image.fx
                            / target.fx;
            out[i + 2] =
                    -scale * (from.up.dot(dir) + from.up.dot(p.ray) * b) * image.fy / target.fy;
        }
        double det = out[0] * out[3] - out[1] * out[2];
        return det < .3 || det > 3.1 ? null : out;
    }

    private static double offset(double minus, double best, double plus) {
        double curvature = minus + plus - 2 * best;
        return curvature > .002 && minus < 1.7 && plus < 1.7
                ? clamp(.5 * (minus - plus) / curvature, -.65, .65)
                : 0;
    }

    // Correlation tolerates auto-exposure. A second equally good peak is ambiguous.
    private Match align(
            FloorImage frame,
            Point p,
            double x,
            double y,
            boolean wide,
            double[] warp,
            float[] values) {
        if (x < -12 || x > frame.w + 12 || y < -12 || y > frame.h + 12) return null;
        boolean ambiguous = false;
        double confidence = 2;
        for (int l = wide ? 2 : 1; l >= 0; l--) {
            int scale = 1 << l, r = l == 0 ? 3 : 2;
            FloorImage.Level a = image.levels[l], b = frame.levels[l];
            if (!a.window((p.x + .5) / scale - .5, (p.y + .5) / scale - .5, r, warp, values)) {
                if (l == 0) return null;
                continue;
            }
            double cx = (x + .5) / scale - .5, cy = (y + .5) / scale - .5, bx = cx, by = cy;
            double best = b.cost(values, cx, cy, r);
            if (best > 1e-5 || l == 1) {
                int span = l == 2 || l == 1 && !wide ? 4 : 2;
                int x0 = Math.max(r, (int) Math.round(cx) - span),
                        x1 = Math.min(b.w - r - 2, (int) Math.round(cx) + span);
                int y0 = Math.max(r, (int) Math.round(cy) - span),
                        y1 = Math.min(b.h - r - 2, (int) Math.round(cy) + span);
                double alt = 2;
                for (int iy = y0; iy <= y1; iy++)
                    for (int ix = x0; ix <= x1; ix++) {
                        double cost = b.cost(values, ix, iy, r);
                        boolean apart = (bx - ix) * (bx - ix) + (by - iy) * (by - iy) > 5;
                        if (cost < best) {
                            if (apart) alt = best;
                            best = cost;
                            bx = ix;
                            by = iy;
                        } else if (apart && cost < alt) alt = cost;
                    }
                if (l == 1) ambiguous = alt - best < .006;
                if (l == 2 && best > .58) continue;
                if (l == 0 && best > .32) return null;
                if (best > .00001 && best < .48) {
                    double ox =
                            offset(
                                    b.cost(values, bx - 1, by, r),
                                    best,
                                    b.cost(values, bx + 1, by, r));
                    double oy =
                            offset(
                                    b.cost(values, bx, by - 1, r),
                                    best,
                                    b.cost(values, bx, by + 1, r));
                    bx += ox;
                    by += oy;
                }
            }
            confidence = best;
            x = (bx + .5) * scale - .5;
            y = (by + .5) * scale - .5;
        }
        return ambiguous || confidence > .22 || !Double.isFinite(x + y)
                ? null
                : new Match(p, frame, x, y, confidence);
    }
}
