package fr.goldaj.jade;

import static fr.goldaj.jade.ArSpace.*;

import java.util.ArrayDeque;
import java.util.Arrays;

/**
 * Short-window evidence from the phone. Acceleration can correct the scale of a table mistaken for
 * the floor, but never invents a translation on its own.
 */
final class MotionScale {
    static final class Sample {
        final long time;
        final Vec acceleration;

        Sample(long time, Vec acceleration) {
            this.time = time;
            this.acceleration = acceleration;
        }
    }

    private static final class Interval {
        final long time;
        final Vec speed, local, visual;

        Interval(long time, Vec speed, Vec local, Vec visual) {
            this.time = time;
            this.speed = speed;
            this.local = local;
            this.visual = visual;
        }
    }

    private static final class Vote {
        final long time;
        final double scale;

        Vote(long time, double scale) {
            this.time = time;
            this.scale = scale;
        }
    }

    private static final class Turn {
        final long time;
        final double angle, travel;

        Turn(long time, double angle, double travel) {
            this.time = time;
            this.angle = angle;
            this.travel = travel;
        }
    }

    private final ArrayDeque<Interval> intervals = new ArrayDeque<>();
    private final ArrayDeque<Vote> votes = new ArrayDeque<>();
    private final ArrayDeque<Turn> turns = new ArrayDeque<>();
    private double ratio = 1, gain = 1, correlation;
    private long lastTime, lastVote = -10000, lastFrame;
    private Vec last, previous, filtered;
    private Basis previousBasis;
    private boolean turning;

    Vec apply(FloorImage image, Vec pose, Sample[] samples, int lag, double height) {
        observe(image.time - lag * 20L, pose, samples);
        Vec scaled =
                gain == 1
                        ? pose
                        : new Vec(pose.x * gain, height + gain * (pose.y - height), pose.z * gain);
        return condition(image, scaled);
    }

    private void observe(long time, Vec pos, Sample[] samples) {
        long first = lastTime;
        Vec before = last;
        lastTime = time;
        last = pos;
        long duration = time - first;
        if (before == null
                || samples == null
                || samples.length == 0
                || duration < 24
                || duration >= 245) {
            intervals.clear();
            correlation = 0;
            return;
        }

        Vec speed = ZERO, shift = ZERO, a = null;
        long start = first;
        for (Sample s : samples) {
            if (s.time <= start || s.time > time) continue;
            a = s.acceleration;
            if (s.time - start > 60 || !(a.norm() <= 24)) {
                intervals.clear();
                return;
            }
            double dt = (s.time - start) * .001;
            Vec change = a.mul(dt);
            shift = shift.add(speed.add(change.mul(.5)).mul(dt));
            speed = speed.add(change);
            start = s.time;
        }
        if (a == null || time - start > 44) {
            intervals.clear();
            return;
        }
        double tail = (time - start) * .001;
        Vec change = a.mul(tail);
        shift = shift.add(speed.add(change.mul(.5)).mul(tail));
        speed = speed.add(change);
        Vec optical = pos.sub(before);
        double travel = optical.norm();
        if (travel * 1000 / duration > 4) {
            intervals.clear();
            return;
        }
        intervals.addLast(
                new Interval(
                        first, speed, shift.mul(1000. / duration), optical.mul(1000. / duration)));
        while (intervals.size() > 24 || time - intervals.getFirst().time > 1180)
            intervals.removeFirst();
        if (intervals.size() >= 7 && time - intervals.getFirst().time >= 680) compare(time);
        double step = Math.min(.09, .7 * travel / Math.max(.35, Math.hypot(pos.x, pos.z)));
        if (travel > .002) gain += clamp(ratio - gain, -step, step);
    }

    private void compare(long time) {
        Vec dv = ZERO, v = ZERO, w = ZERO;
        double vi = 0, vo = 0, mixed = 0;
        for (Interval row : intervals) {
            Vec a = dv.add(row.local);
            dv = dv.add(row.speed);
            vi += a.dot(a);
            vo += row.visual.dot(row.visual);
            mixed += a.dot(row.visual);
            v = v.add(a);
            w = w.add(row.visual);
        }
        int n = intervals.size();
        vi -= v.dot(v) / n;
        vo -= w.dot(w) / n;
        mixed -= v.dot(w) / n;
        if (vo / n <= .022 || vi / n <= .006) return;
        correlation = mixed / Math.sqrt(vi * vo);
        double observed = Math.sqrt(vi / vo) * (.5 + .5 * correlation);
        if (correlation <= .83 || observed <= .2 || observed >= 1.6 || time - lastVote < 90) return;
        votes.addLast(new Vote(time, observed));
        lastVote = time;
        while (votes.size() > 20 || time - votes.getFirst().time > 5000) votes.removeFirst();
        if (votes.size() < 4) return;
        double[] sorted = new double[votes.size()];
        int index = 0;
        for (Vote item : votes) sorted[index++] = item.scale;
        Arrays.sort(sorted);
        double median = sorted[index / 2];
        int support = 0;
        for (double value : sorted) if (Math.abs(value - median) < .16) support++;
        if (support >= Math.max(4, .6 * sorted.length)) {
            if (median < .73) ratio = clamp(median, .25, .76);
            else if (median > .86) ratio = 1;
        }
    }

    // Reject the apparent step caused by a wrist pivot while keeping real arcs.
    private Vec condition(FloorImage image, Vec pos) {
        Basis a = previousBasis, b = image.basis;
        Vec from = previous;
        long time = image.time, dt = time - lastFrame;
        previousBasis = b;
        previous = pos;
        lastFrame = time;
        if (from == null || dt > 260 || dt <= 0) {
            turns.clear();
            turning = false;
            filtered = pos;
            return pos;
        }
        double angle =
                Math.acos(
                        clamp(
                                (a.right.dot(b.right) + a.up.dot(b.up) + a.back.dot(b.back) - 1)
                                        * .5,
                                -1,
                                1));
        double d = pos.distance(from);
        turns.addLast(new Turn(time, angle, d));
        while (turns.size() > 36 || time - turns.getFirst().time > 1150) turns.removeFirst();
        double travel = 0, arc = 0, step = 0, sweep = 0;
        for (Turn turn : turns) {
            travel += turn.travel;
            arc += turn.angle;
            if (time - turn.time < 240) {
                step += turn.travel;
                sweep += turn.angle;
            }
        }
        if (gain != 1
                || travel > Math.max(.32, arc * .55)
                || step > Math.max(.1, sweep * .55) && (step > .13 || sweep < .09)
                || d > .025 && angle < .035) turning = false;
        else if (arc > .56 && travel < Math.min(.37, .33 * arc) && correlation < .62)
            turning = true;
        else if (arc < .11 && travel > .025) turning = false;

        if (!turning && filtered == from) filtered = pos;
        else if (gain != 1) {
            Vec offset = filtered.sub(from);
            double distance = offset.norm();
            filtered = distance <= d * .4 ? pos : pos.add(offset.mul(1 - d * .4 / distance));
        } else filtered = filtered.add(pos.sub(from).mul(turning ? .2 : 1));
        return filtered;
    }
}
