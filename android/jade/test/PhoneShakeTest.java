package fr.goldaj.jade;

public final class PhoneShakeTest {
    private static PhoneShake.Impulse shake(PhoneShake detector, int rotation, long t) {
        if (detector.sample(t, 0, 9.81f, 0, rotation, t) != null
                || detector.sample(t + 20, 10, 9.81f, 0, rotation, t + 20) != null)
            throw new AssertionError("single shock");
        return detector.sample(t + 110, -10, 9.81f, 0, rotation, t + 110);
    }

    public static void main(String[] args) {
        PhoneShake d = new PhoneShake();
        PhoneShake.Impulse s = shake(d, 0, 0);
        if (s == null || s.x > -.65f || Math.abs(s.y) > .001f)
            throw new AssertionError("portrait shake");
        if (s.spring(110) != 0 || s.spring(165) < .8 || s.spring(282) >= 0 || s.spring(1160) != 0)
            throw new AssertionError("spring");
        if (shake(d, 0, 145) != null) throw new AssertionError("cooldown");
        s = shake(d, 1, 1000);
        if (s == null || s.y > -.65f || Math.abs(s.x) > .001f)
            throw new AssertionError("landscape shake");
        d.reset();
        d.sample(0, 0, 0, 9.81f, 0, 0);
        d.sample(30, 0, 0, 19, 0, 30);
        if (d.sample(36, 0, 0, 0, 0, 36) != null || d.sample(450, 0, 0, 0, 0, 450) != null)
            throw new AssertionError("out of window");
        s = d.sample(512, 0, 0, 19, 0, 512);
        if (s == null || s.y < .45f) throw new AssertionError("depth motion");
        d.reset();
        if (d.sample(0, 10, 0, 0, 0, 0) != null || d.sample(40, -10, 0, 0, 0, 40) != null)
            throw new AssertionError("stale impulse");
        System.out.println("Jade phone shake OK");
    }
}
