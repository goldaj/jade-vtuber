package fr.goldaj.jade;

public final class SceneInertiaTest {
    public static void main(String[] args) {
        SceneInertia.Drag slow = new SceneInertia.Drag(.07f, 0, 70, 100);
        SceneInertia.Drag fast = new SceneInertia.Drag(.07f, 0, 26, 100);
        SceneInertia.Drag diagonal = new SceneInertia.Drag(2, 2, 0, 100);
        if (slow.x <= 0 || slow.x >= fast.x || Math.hypot(diagonal.x, diagonal.y) > 1.001)
            throw new AssertionError("Drag speed must have bounded, directional strength");

        SceneInertia motion = new SceneInertia();
        motion.sample(fast, 126, .034f, 0, 0);
        float loaded = motion.weightShift();
        if (motion.y != 0 || loaded < .25f)
            throw new AssertionError("A quick horizontal drag must load the garment");
        SceneInertia.Drag reverse = new SceneInertia.Drag(-.07f, 0, 26, 140);
        motion.sample(reverse, 160, .034f, 0, 0);
        if (motion.weightShift() >= 0)
            throw new AssertionError("The garment input must follow a reversal");
        motion.sample(reverse, 194, .034f, 0, 0);
        if (motion.weightShift() >= 0)
            throw new AssertionError("Release must not reset the load in one frame");
        for (long now = 228; now < 700; now += 34) motion.sample(reverse, now, .034f, 0, 0);
        if (motion.x != 0 || motion.y != 0 || motion.weightShift() != 0)
            throw new AssertionError("The load must settle after release");

        motion.sample(null, 700, .034f, 0, .8f);
        if (motion.weightShift() > -.25f || motion.x != 0)
            throw new AssertionError("A vertical shake must also feed the garment");
        motion.reset();
        motion.sample(fast, 900, .034f, 0, 0);
        if (motion.x != 0 || motion.y != 0)
            throw new AssertionError("An old movement must not replay");
        System.out.println("Jade gesture inertia OK");
    }
}
