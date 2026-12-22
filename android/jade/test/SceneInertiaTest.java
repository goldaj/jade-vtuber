package fr.goldaj.jade;

public final class SceneInertiaTest {
    // Normal 360 dp portrait and the most damped material (the cardigan).
    private static final float DP = 360f * 1.235f * 365 / 289 / 3840 * .84f;

    private static void follow(TorsoInertia chest, SceneInertia motion, float dt) {
        chest.step(dt, motion.x, motion.y, 15 * motion.x, -12 * motion.x,
                motion.weightShift(), 0, 0, 0, .35f);
    }

    private static void checkShake(float ax, float ay, float az, int stepMs) {
        PhoneShake detector = new PhoneShake();
        detector.sample(0, 0, 9.81f, 0, 0, 0);
        detector.sample(40, -ax, 9.81f - ay, -az, 0, 40);
        PhoneShake.Impulse shake = detector.sample(135, ax, 9.81f + ay, az, 0, 135);
        if (shake == null) throw new AssertionError("Reversal not detected");
        SceneInertia motion = new SceneInertia();
        TorsoInertia chest = new TorsoInertia();
        double maximum = 0;
        float min = 0, max = 0, hairMin = 0, hairMax = 0;
        for (int t = 0; t < 1150; t += stepMs) {
            long now = shake.start + t;
            motion.sample(null, now, stepMs * .001f, shake);
            follow(chest, motion, stepMs * .001f);
            maximum = Math.max(maximum, Math.hypot(chest.x, chest.y));
            float position = shake.spring(now);
            if (motion.x != shake.x * position || motion.y != shake.y * position
                    || motion.x != motion.shakeX || motion.y != motion.shakeY)
                throw new AssertionError("Secondary motion must not change the pose or framing");
            float load = motion.weightShift() + motion.clothImpulse();
            min = Math.min(min, load);
            max = Math.max(max, load);
            hairMin = Math.min(hairMin, motion.hairSwing);
            hairMax = Math.max(hairMax, motion.hairSwing);
        }
        if (!(maximum * DP > 2.2 && maximum * DP < 6.9) || Math.hypot(chest.x, chest.y) * DP > .12)
            throw new AssertionError("Torso shake and settling " + maximum);
        if (min > -.35f || max < .35f || min < -1 || max > 1 || motion.clothImpulse() != 0)
            throw new AssertionError("Expected bounded swing, reversal and rest: " + min + "/" + max);
        if (hairMin > -.45f || hairMax < .45f || motion.hairSwing != 0)
            throw new AssertionError("Hair did not follow and settle");
    }

    private static void checkDrag(int ms, boolean horizontal) {
        SceneInertia motion = new SceneInertia();
        TorsoInertia chest = new TorsoInertia();
        SceneInertia.Drag drag = null;
        float pull = 0, rebound = 0;
        for (int time = 0; time < 1350; time += ms) {
            if (time >= 70 && time < 280)
                drag = new SceneInertia.Drag(horizontal ? .03f : 0, horizontal ? 0 : .03f, 27, time);
            motion.sample(drag, time, ms * .001f, null);
            follow(chest, motion, ms * .001f);
            float dp = (horizontal ? -chest.x : chest.y) * DP;
            if (time < 370) pull = Math.max(pull, dp);
            if (time > 370) rebound = Math.max(rebound, -dp);
        }
        if (pull < 2.5f || rebound < .3f || Math.hypot(chest.x, chest.y) * DP > .04)
            throw new AssertionError("Drag, release and settling " + ms + " " + horizontal + " " + pull + "/" + rebound);
    }

    private static void checkPose(int ms) {
        TorsoInertia chest = new TorsoInertia();
        float low = 0, high = 0, nod = 0, turn = 0;
        for (int t = 0; t <= 4800; t += ms) {
            // First cycle of Jade_r21_idle, from .10 to .52 and back.
            float breath = .31f - .21f * (float) Math.cos(2 * Math.PI * t / 4700);
            chest.step(ms * .001f, 0, 0, 0, 0, 0, 0, 0, 0, breath);
            if (t > 360) {
                low = Math.min(low, chest.y * DP);
                high = Math.max(high, chest.y * DP);
            }
        }
        if (high - low < 2 || high - low > 3 || chest.x != 0)
            throw new AssertionError("Idle in dp " + (high - low));
        chest.reset();
        for (int t = 0; t <= 2400; t += ms) {
            float pitch = t < 600 ? -9 * (float) Math.sin(Math.PI * t / 600) : 0;
            float pose = Math.max(0, Math.min(1, (t - 710) / 360f));
            chest.step(ms * .001f, 0, 0, 2 * pose, 0, .43f * pose, .3f * pose, 8 * pose, pitch, .35f);
            if (t < 610) nod = Math.max(nod, Math.abs(chest.y) * DP);
            turn = Math.max(turn, Math.abs(chest.x) * DP);
        }
        if (nod < .75f || turn < .95f || Math.hypot(chest.x, chest.y) * DP > .07)
            throw new AssertionError("Nod, change of support, held pose " + ms + " " + nod + "/" + turn);
    }

    public static void main(String[] args) {
        SceneInertia.Drag slow = new SceneInertia.Drag(.07f, 0, 70, 100);
        SceneInertia.Drag fast = new SceneInertia.Drag(.07f, 0, 26, 100);
        SceneInertia.Drag diagonal = new SceneInertia.Drag(2, 2, 0, 100);
        if (slow.x <= 0 || slow.x >= fast.x || Math.hypot(diagonal.x, diagonal.y) > 1.001)
            throw new AssertionError("Drag speed must have bounded, directional strength");

        SceneInertia motion = new SceneInertia();
        motion.sample(fast, 126, .034f, null);
        float loaded = motion.weightShift();
        if (motion.y != 0 || loaded < .25f)
            throw new AssertionError("A quick horizontal drag must load the garment");
        SceneInertia.Drag reverse = new SceneInertia.Drag(-.07f, 0, 26, 140);
        motion.sample(reverse, 160, .034f, null);
        if (motion.weightShift() >= 0)
            throw new AssertionError("The garment input must follow a reversal");
        motion.sample(reverse, 194, .034f, null);
        if (motion.weightShift() >= 0)
            throw new AssertionError("Release must not reset the load in one frame");
        for (long now = 228; now < 700; now += 34) motion.sample(reverse, now, .034f, null);
        if (motion.x != 0 || motion.y != 0 || motion.weightShift() != 0)
            throw new AssertionError("The load must settle after release");

        motion.sample(null, 700, .034f, new PhoneShake.Impulse(0, 1, 1, 655));
        if (motion.weightShift() > -.25f || motion.x != 0 || motion.clothImpulse() == 0)
            throw new AssertionError("A vertical shake must also feed the garment");
        motion.reset();
        motion.sample(fast, 900, .034f, null);
        if (motion.x != 0 || motion.y != 0 || motion.clothImpulse() != 0 || motion.hairSwing != 0)
            throw new AssertionError("An old movement must not replay");
        TorsoInertia chest = new TorsoInertia();
        chest.step(.034f, fast.x, 0, 0, 0, 0, 0, 0, 0, .35f);
        if (!(chest.x < -.5f && chest.x > -12 && chest.y == 0)) throw new AssertionError("Touch lag");
        chest.step(.3f, 0, 0, 0, 0, 0, 0, 0, 0, .35f);
        if (chest.x != 0 || chest.y != 0) throw new AssertionError("Resume without a kick");
        if (TorsoInertia.influence(140, 1520) < .99f || TorsoInertia.influence(-140, 1520) < .99f ||
                TorsoInertia.influence(0, 1160) != 0 || TorsoInertia.influence(0, 1850) != 0 ||
                TorsoInertia.influence(350, 1520) != 0) throw new AssertionError("Anchored edges");
        for (int step : new int[]{16, 34, 50, 80}) {
            checkPose(step);
            checkDrag(step, true);
            checkDrag(step, false);
            checkShake(16, 0, 0, step);
            checkShake(0, -16, 0, step);
            checkShake(0, 0, 16, step);
            checkShake(7, 16, 0, step);
        }
        System.out.println("Jade gesture inertia OK");
    }
}
