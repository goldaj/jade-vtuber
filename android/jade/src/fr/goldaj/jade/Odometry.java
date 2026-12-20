package fr.goldaj.jade;

import static fr.goldaj.jade.ArSpace.*;
import static fr.goldaj.jade.Landmarks.*;

import java.util.ArrayList;
import java.util.List;

/**
 * A rigid displacement is accepted only when distributed landmarks agree. Ground intersections seed
 * scale. Parallax then gives off-floor details a depth.
 */
final class Odometry {
    final Landmarks reference;
    final FloorImage image;
    final Vec pose, move;
    final int count;
    final double quality;
    final boolean bridge;
    final List<Match> matches;

    private Odometry(
            Landmarks old, FloorImage image, Fit fit, boolean bridge, List<Match> matches) {
        reference = old;
        this.image = image;
        move = fit.move;
        pose = old.pose.add(move);
        count = fit.count;
        quality = count - 1.6 * fit.error;
        this.bridge = bridge;
        this.matches = matches;
    }

    static Odometry estimate(
            Landmarks key, FloorImage frame, Vec predicted, boolean wide, boolean forgetDepth) {
        if (key.image.basis.back.dot(frame.basis.back) < .89) return null;
        return measure(key, frame, key.follow(frame, predicted.sub(key.pose), wide, forgetDepth));
    }

    Odometry revised(FloorImage other) {
        List<Match> revised = new ArrayList<>(matches.size());
        for (Match m : matches) revised.add(new Match(m.point, other, m.x, m.y, m.cost));
        return measure(reference, other, revised);
    }

    double score(Vec predicted) {
        return quality - count * Math.min(.38, 3.8 * pose.distance(predicted));
    }

    private static Odometry measure(Landmarks key, FloorImage image, List<Match> matches) {
        if (matches.size() < 6) return null;
        List<Row> floor = new ArrayList<>(), scene = new ArrayList<>();
        for (Match m : matches) {
            Point p = m.point;
            if (p.depth > 0) scene.add(new Row(m, p.depth, 1));
            if (p.ground < 4.2
                    && p.ray.y < -.22
                    && m.ray.y < -.15
                    && (p.depth == 0 || Math.abs(p.depth / p.ground - 1) < .2))
                floor.add(new Row(m, p.ground, Math.min(1, p.ray.y * p.ray.y * 3.24)));
        }
        Fit fit = consensus(floor, .85);
        Fit mapped = consensus(scene, .85);
        if (mapped != null
                && (fit == null
                        || fit.count < 9
                        || mapped.count >= 12
                                && mapped.count >= .8 * fit.count
                                && mapped.move.distance(fit.move) > .045)) fit = mapped;
        boolean bridge = fit == null;
        if (bridge) {
            if (matches.size() < 12 || image.time - key.image.time > 240 || key.distance <= 0)
                return null;
            List<Row> near = new ArrayList<>(matches.size());
            for (Match m : matches) {
                double d = m.point.depth;
                near.add(new Row(m, d > 0 ? d : key.distance, d > 0 ? 1 : .52));
            }
            fit = consensus(near, .38);
            if (fit == null || fit.count < 8 || fit.count < matches.size() * .32) return null;
        }
        double height = key.pose.y + fit.move.y;
        if (height < .3 || height > 2.8) return null;
        return new Odometry(key, image, fit, bridge, matches);
    }

    // Each observed ray provides two equations perpendicular to the ray.
    private static final class Row {
        final Match match;
        final Vec a, b;
        final double u, v, w;

        Row(Match match, double depth, double weight) {
            this.match = match;
            a = match.a.mul(match.zoom / depth);
            b = match.b.mul(match.zoom / depth);
            u = match.u * match.zoom;
            v = match.v * match.zoom;
            w = weight / (1 + 4 * match.cost);
        }

        double error(Vec t) {
            double x = a.dot(t) - u, y = b.dot(t) - v;
            return x * x + y * y;
        }
    }

    private static final class Normal {
        double a, b, c, d, e, f, x, y, z;

        void add(Row r) {
            Vec p = r.a, q = r.b;
            double w = r.w;
            a += w * (p.x * p.x + q.x * q.x);
            b += w * (p.x * p.y + q.x * q.y);
            c += w * (p.x * p.z + q.x * q.z);
            d += w * (p.y * p.y + q.y * q.y);
            e += w * (p.y * p.z + q.y * q.z);
            f += w * (p.z * p.z + q.z * q.z);
            x += w * (p.x * r.u + q.x * r.v);
            y += w * (p.y * r.u + q.y * r.v);
            z += w * (p.z * r.u + q.z * r.v);
        }

        Vec solve() {
            double aa = d * f - e * e,
                    ab = c * e - b * f,
                    ac = b * e - c * d,
                    bb = a * f - c * c,
                    bc = b * c - a * e,
                    cc = a * d - b * b;
            double det = a * aa + b * ab + c * ac, trace = a + d + f;
            if (!(det > .00001 * trace * trace * trace)) return null;
            return new Vec(
                    (aa * x + ab * y + ac * z) / det,
                    (ab * x + bb * y + bc * z) / det,
                    (ac * x + bc * y + cc * z) / det);
        }
    }

    private static final class Fit {
        Vec move;
        double quality, error;
        int count;

        void consider(List<Row> rows, Vec proposal, double limit) {
            if (proposal == null || proposal.norm() > limit) return;
            double q = 0;
            for (int i = 0; i < rows.size(); i++) {
                Row r = rows.get(i);
                q += r.w * Math.max(0, 1 - r.error(proposal) / 1.44);
            }
            if (q > quality) {
                quality = q;
                move = proposal;
            }
        }
    }

    private static final double[] LIMITS = {1.32, .82, .59};

    private static Fit consensus(List<Row> rows, double limit) {
        int n = rows.size();
        if (n < 6) return null;
        Fit fit = new Fit();
        fit.consider(rows, ZERO, limit);
        Normal all = new Normal();
        for (Row row : rows) all.add(row);
        fit.consider(rows, all.solve(), limit);
        int seed = 3123;
        for (int i = 0; i < 80; i++) {
            // Same deterministic pair sequence as ar-lite-worker.js.
            seed = seed * 1664525 + 1013904223;
            Row a = rows.get((seed >>> 8) % n);
            seed = seed * 1664525 + 1013904223;
            Row b = rows.get((seed >>> 8) % n);
            if (a == b) continue;
            Normal pair = new Normal();
            pair.add(a);
            pair.add(b);
            fit.consider(rows, pair.solve(), limit);
        }
        if (fit.move == null) return null;
        for (double cap : LIMITS) {
            Normal model = new Normal();
            int k = 0;
            for (Row r : rows)
                if (r.error(fit.move) <= cap * cap) {
                    model.add(r);
                    k++;
                }
            if (k < 5) return null;
            fit.move = model.solve();
            if (fit.move == null) return null;
        }
        if (fit.move.norm() > limit) return null;
        double x = 0, y = 0, xx = 0, yy = 0, xy = 0;
        for (Row r : rows) {
            double err = r.error(fit.move);
            if (err >= .64) continue;
            Match p = r.match;
            x += p.x;
            y += p.y;
            xx += p.x * p.x;
            yy += p.y * p.y;
            xy += p.x * p.y;
            fit.error += err;
            fit.count++;
        }
        int k = fit.count;
        if (k < 6 || k < .28 * n) return null;
        xx = xx / k - x * x / (k * k);
        yy = yy / k - y * y / (k * k);
        xy = xy / k - x * y / (k * k);
        // Reject points concentrated on a single edge.
        if ((xx + yy - Math.hypot(xx - yy, 2 * xy)) * .5 < 14) return null;
        return fit;
    }

    List<Point> propagate() {
        List<Point> retained = new ArrayList<>();
        for (Match m : matches) {
            Point p = m.point;
            double d = p.depth, weight = p.weight, du = m.a.dot(move), dv = m.b.dot(move);
            double change = m.zoom * Math.hypot(m.u, m.v);
            double error = d > 0 ? m.zoom * Math.hypot(m.u - du / d, m.v - dv / d) : 0;
            if (error > 1.15) d = 0;
            if (change > 1.8) {
                double range = (m.u * du + m.v * dv) / (m.u * m.u + m.v * m.v);
                if (range > .32
                        && range < 9
                        && m.zoom * Math.hypot(m.u - du / range, m.v - dv / range) < .57) {
                    double vote = Math.min(100, change * change);
                    if (d > 0 && error < .83) d = (d * weight + range * vote) / (weight + vote);
                    else if (d == 0) {
                        d = range;
                        weight = 0;
                    }
                    weight = Math.min(400, weight + vote);
                }
            }
            if (d <= 0) continue;
            double depth = -image.basis.back.dot(p.ray.mul(d).sub(move));
            if (depth > .32 && depth < 9)
                retained.add(new Point(image, pose, m.x, m.y, depth, p.age + 1, weight));
        }
        return retained;
    }
}
