package fr.goldaj.jade;

import java.util.Arrays;

/** Virtual menu choice. Only the study MOC interprets the extra parameters. */
final class DynamicOutfit {
    static final String ID = "dynamic";
    static final String FIELD = "avatar-outfit-physics";
    static final String DEFAULT = "B";
    static final int WINTER = R21Outfits.index("winter");
    private static final String[] MODES = {
        "A1", "A1 · Mouvement commun",
        "A2", "A2 · Ruban solidaire",
        "B", "B · Brins séparés"
    };

    private DynamicOutfit() {}

    static String[] options() {
        String[] standard = R21Outfits.options();
        String[] items = Arrays.copyOf(standard, standard.length + 2);
        items[standard.length] = ID;
        items[standard.length + 1] = "Test dynamique";
        return items;
    }

    static String[] modes() {
        return MODES.clone();
    }

    static boolean valid(String mode) {
        for (int i = 0; i < MODES.length; i += 2)
            if (MODES[i].equals(mode)) return true;
        return false;
    }

    static String restoredMode(String mode) {
        return valid(mode) ? mode : DEFAULT;
    }

    // Same physical times and amplitudes as experiments/hiver-v57/gestes.py in the Lab.
    // Interpolate at scene time, independently of the phone's frame rate.
    static final int DURATION = 13;
    static final int HZ = 60;

    static int tick(long elapsedMs) {
        return (int) (Math.max(0, Math.min(DURATION * 1000L, elapsedMs)) * HZ / 1000);
    }

    private static final float[] STEPS = {
        0, 0, .35f, 0, 1.30f, -.48f, 1.55f, -.48f, 2.25f, .67f, 2.64f, .67f,
        3.31f, -.62f, 3.51f, -.62f, 4.04f, .45f, 4.86f, .45f, 5.64f, -.25f,
        6.14f, 0, 7.22f, 0, 8.05f, .78f, 8.20f, .78f, 8.89f, -.53f,
        9.30f, -.53f, 9.83f, .30f, 10.45f, 0, DURATION, 0
    };

    static float shift(float t) {
        for (int i = 2; i < STEPS.length; i += 2) {
            if (t > STEPS[i]) continue;
            float a = STEPS[i - 2], x = STEPS[i - 1];
            double u = Math.max(0, t - a) / (STEPS[i] - a);
            return x + (STEPS[i + 1] - x) * (.5f - .5f * (float) Math.cos(Math.PI * u));
        }
        return 0;
    }

    static float drift(float t) {
        return (float) Math.sin(1.7 * t) * Math.max(0, Math.min(1, Math.min(t, 10.45f - t)));
    }
}
