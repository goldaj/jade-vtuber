package fr.goldaj.jade;

public final class SceneInertiaTest {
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
            chest.step(stepMs * .001f, motion.x, motion.y, 15 * motion.x, -12 * motion.x, 0, .43f);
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
        if (!(maximum > 1 && maximum < 18) || Math.hypot(chest.x, chest.y) > .05)
            throw new AssertionError("Torso shake and settling " + maximum);
        if (min > -.35f || max < .35f || min < -1 || max > 1 || motion.clothImpulse() != 0)
            throw new AssertionError("Expected bounded swing, reversal and rest: " + min + "/" + max);
        if (hairMin > -.45f || hairMax < .45f || motion.hairSwing != 0)
            throw new AssertionError("Hair did not follow and settle");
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
        chest.step(.034f, fast.x, 0, 0, 0, 0, .43f);
        if (!(chest.x < -.5f && chest.x > -6 && chest.y == 0)) throw new AssertionError("Touch lag");
        chest.step(.3f, 0, 0, 0, 0, 0, .43f);
        if (chest.x != 0 || chest.y != 0) throw new AssertionError("Resume without a kick");
        for (int i = 0; i < 10; i++) chest.step(.02f, 0, 0, 2, 0, .12f, .72f);
        if (!(chest.y > 1 && chest.y < 3 && chest.x < 0)) throw new AssertionError("Autonomous motion");
        if (TorsoInertia.influence(140, 1520) < .99f || TorsoInertia.influence(-140, 1520) < .99f ||
                TorsoInertia.influence(0, 1160) != 0 || TorsoInertia.influence(0, 1850) != 0 ||
                TorsoInertia.influence(350, 1520) != 0) throw new AssertionError("Anchored edges");
        for (int step : new int[]{16, 34, 50, 80}) {
            checkShake(16, 0, 0, step);
            checkShake(0, -16, 0, step);
            checkShake(0, 0, 16, step);
            checkShake(7, 16, 0, step);
        }
        System.out.println("Jade gesture inertia OK");
    }
}
