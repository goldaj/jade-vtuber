package fr.goldaj.jade;

/** Secondary motion in r21 drawing pixels. The pose and the material drive one shared surface. */
public final class TorsoInertia {
    public float x, y;
    private float vx, vy;

    public void reset() {
        x = y = vx = vy = 0;
    }

    public void step(float dt, float dx, float dy, float body, float roll, float lean, float breath) {
        if (!(dt > 0) || dt > .15f) {
            reset();
            return;
        }
        // The finger and screen travel down in +Y, Cubism goes up. Keep small
        // movements from the motion tracks even with phone gestures turned off.
        float tx = Math.max(-8, Math.min(8, -6 * dx - .13f * body + .11f * roll));
        float ty = Math.max(-12, Math.min(12, 10 * dy - .19f * roll + 5 * lean + 6 * (breath - .43f)));
        int steps = (int) Math.ceil(dt * 120);
        float h = dt / steps;
        for (int i = 0; i < steps; i++) {
            vx += ((tx - x) * 484 - 27 * vx) * h;
            vy += ((ty - y) * 576 - 28 * vy) * h;
            x = Math.max(-10, Math.min(10, x + vx * h));
            y = Math.max(-14, Math.min(14, y + vy * h));
        }
    }

    // Same continuous field on skin, seams, fasteners and fabric. Zero at
    // the collar, armholes and waist. x is relative to the canvas midline.
    public static float influence(float x, float y) {
        float side = Math.abs(x), height = (y - 1520) / 293;
        if (side >= 342 || Math.abs(height) >= 1) return 0;
        float edge = Math.min(1, (342 - side) / 155);
        float middle = Math.min(1, side / 138);
        float vertical = 1 - height * height;
        return vertical * vertical * edge * edge * (3 - 2 * edge) * (.78f + .22f * middle * middle);
    }
}
