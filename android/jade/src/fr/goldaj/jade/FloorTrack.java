package fr.goldaj.jade;

import static fr.goldaj.jade.ArSpace.*;

import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.List;

/**
 * Sparse visual odometry in the camera worker. A missing measurement keeps the last centre, never
 * turns predicted motion into a real step and never moves the pin. The luma image and attitude
 * input use the phone's natural axes across UI rotations.
 */
final class FloorTrack {
    static final class Frame {
        final byte[] y;
        final int width, height;
        final double tx, ty, metres;
        final Basis[] bases;
        final MotionScale.Sample[] samples;
        final long time;

        Frame(byte[] y, int width, int height, float[] rotation, float tx, float ty, float phone) {
            this(y, width, height, new Basis[] {new Basis(rotation)}, tx, ty, phone, -1, null);
        }

        Frame(
                byte[] y,
                int width,
                int height,
                Basis[] bases,
                double tx,
                double ty,
                double phone,
                long time,
                MotionScale.Sample[] samples) {
            this.y = y;
            this.width = width;
            this.height = height;
            this.bases = bases;
            this.tx = tx;
            this.ty = ty;
            metres = phone;
            this.time = time;
            this.samples = samples;
        }
    }

    private final List<Landmarks> keys = new ArrayList<>(24);
    private MotionScale scale = new MotionScale();
    private Landmarks root, active, last, previous, quiet;
    private Odometry verification;
    private Vec step;
    private long checkedRoot = -10000;
    private boolean turning, held;
    int lag;
    float east, north, height;
    boolean acquired;

    void clear() {
        keys.clear();
        root = active = last = previous = quiet = null;
        scale = new MotionScale();
        verification = null;
        step = null;
        checkedRoot = -10000;
        turning = held = acquired = false;
        lag = 0;
        east = north = height = 0;
    }

    int keyCount() {
        return keys.size();
    }

    private void remember(Landmarks key) {
        active = key;
        if (root == null) root = key;
        if (!keys.contains(key)) keys.add(key);
        if (keys.size() > 24) keys.remove(keys.get(0) == root ? 1 : 0);
    }

    private Vec predict(long dt) {
        if (previous == null || dt <= 0 || dt >= 1650) return last.pose;
        long stride = last.image.time - previous.image.time;
        if (stride <= 0 || stride >= 350) return last.pose;
        Vec velocity = last.pose.sub(previous.pose);
        double frames = Math.min(14, .58 / Math.max(.001, velocity.norm()));
        return last.pose.add(velocity.mul(Math.min((double) dt / stride, frames)));
    }

    private Odometry recover(FloorImage view, long dt, Vec predicted) {
        Odometry fit = null;
        if (dt > 350) fit = Odometry.estimate(last, view, predicted, true, true);
        if (fit == null) fit = Odometry.estimate(last, view, predicted, true, false);
        if (fit == null && dt < 255) {
            Landmarks fresh = new Landmarks(last.image, last.pose, Collections.emptyList());
            fit = Odometry.estimate(fresh, view, last.pose, false, false);
        }
        if (fit != null) return fit;
        List<Landmarks> nearby = new ArrayList<>();
        for (Landmarks key : keys) {
            if (key != last && key != active && key.image.basis.back.dot(view.basis.back) > .9)
                nearby.add(key);
        }
        nearby.sort(Comparator.comparingDouble(k -> k.pose.distance(predicted)));
        for (int i = 0; i < Math.min(2, nearby.size()); i++) {
            Landmarks candidate = nearby.get(i);
            fit = Odometry.estimate(candidate, view, candidate.pose, true, false);
            if (fit != null) return fit;
        }
        return null;
    }

    /**
     * If the device has no shared sensor/camera clock, compare the same measured pixels against a
     * short, bounded history. A better fit must actually win.
     */
    private Odometry synchronize(Odometry initial, Vec predicted, Basis[] bases) {
        if (bases.length < 2 || initial.count < 8) return initial;
        Odometry best = initial;
        int prior = lag;
        double score = best.score(predicted);
        for (int i = 0; i < bases.length; i++) {
            if (i == prior || initial.image.basis.alignment(bases[i]) > .9999996) continue;
            Odometry result = initial.revised(new FloorImage(initial.image, bases[i]));
            if (result == null) continue;
            double quality = result.score(predicted) - .55 * Math.abs(i - prior);
            if (quality > score + Math.max(1.25, .085 * score)) {
                score = quality;
                best = result;
                lag = i;
            }
        }
        return best;
    }

    private int accept(Frame frame) {
        Vec pose = scale.apply(last.image, last.pose, frame.samples, lag, frame.metres);
        east = (float) pose.x;
        north = (float) -pose.z;
        height = (float) pose.y;
        acquired = true;
        return last.count;
    }

    int advance(Frame frame) {
        if (frame.width < 24
                || frame.height < 24
                || frame.y.length != frame.width * frame.height
                || frame.bases.length == 0
                || !(frame.tx > 0 && frame.ty > 0 && frame.metres > 0)) return 0;
        if (lag >= frame.bases.length) lag = 0;
        long time = frame.time >= 0 ? frame.time : last == null ? 0 : last.image.time + 100;
        FloorImage image =
                new FloorImage(
                        frame.width,
                        frame.height,
                        frame.y,
                        frame.tx,
                        frame.ty,
                        time,
                        frame.bases[lag]);
        if (image.repeated()) return 0;
        if (root == null) {
            Landmarks key =
                    new Landmarks(image, new Vec(0, frame.metres, 0), Collections.emptyList());
            int n = 0;
            for (Landmarks.Point item : key.points) if (item.ground < 4.2) n++;
            if (n < 7) return 0;
            remember(key);
            last = key;
            return accept(frame);
        }
        double alignment = last.image.basis.alignment(image.basis);
        Odometry revised = null;
        if (alignment < .99998 && image.unchanged(last.image)) {
            // Gyro samples and pixels can arrive in either order. Never apply
            // the rotation of a fresh sensor sample to a duplicate exposure.
            if (verification == null || time - verification.image.time >= 420 || quiet == root)
                return 0;
            revised = verification.revised(image);
            if (revised == null
                    || revised.count < 10
                    || revised.quality
                            <= verification.quality + Math.max(3, .16 * verification.quality))
                return 0;
        }
        if (quiet != null
                && quiet.image.basis.alignment(image.basis) > .999999
                && image.unchanged(quiet.image)) {
            previous = last;
            last = new Landmarks(quiet, image);
            return accept(frame);
        }
        long dt = time - last.image.time;
        Vec predicted = predict(dt);
        Odometry fit = revised;
        if (fit == null
                && active != root
                && time - checkedRoot > 550
                && root.image.basis.back.dot(image.basis.back) > .98
                && last.pose.distance(root.pose) < .55) {
            checkedRoot = time;
            fit = Odometry.estimate(root, image, predicted, true, false);
        }
        if (fit == null)
            fit = Odometry.estimate(active, image, predicted, previous == null || dt > 200, false);
        if (fit == null && frame.bases.length >= 4 && dt < 280) {
            int index = lag < 2 ? 3 : 0;
            FloorImage other = new FloorImage(image, frame.bases[index]);
            fit = Odometry.estimate(last, other, predicted, true, false);
            if (fit != null) lag = index;
        }
        if (fit == null) fit = recover(image, dt, predicted);
        if (fit == null) return 0;
        if (revised == null) fit = synchronize(fit, predicted, frame.bases);
        else if (quiet != root) keys.remove(quiet);
        image = fit.image;
        Vec delta = fit.pose.sub(last.pose);
        if (revised == null
                && !held
                && turning
                && alignment > .99999
                && dt > 0
                && dt < 145
                && time - verification.image.time < 350
                && delta.norm() > .065
                && delta.dot(step) < -.001) {
            held = true;
            return 0;
        }
        held = false;
        turning = last.image.basis.alignment(image.basis) < .9999;
        step = delta;
        verification = fit;
        Landmarks key = new Landmarks(image, fit.pose, fit.propagate());
        key.count = fit.count;
        key.estimateRange(last, fit.bridge);
        Landmarks used = fit.reference;
        if (key.pose.distance(used.pose) > .17
                || used.image.basis.back.dot(image.basis.back) < .99
                || fit.count < 12) remember(key);
        else active = used;
        previous = last;
        last = quiet = key;
        return accept(frame);
    }
}
