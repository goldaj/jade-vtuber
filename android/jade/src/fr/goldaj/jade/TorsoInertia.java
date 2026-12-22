package fr.goldaj.jade;

/** Draw-only secondary motion, in r21 drawing pixels. Keep in sync with dressing.js. */
public final class TorsoInertia {
    public float x, y;
    private float springX, springY, vx, vy, slowX, slowY;
    private boolean started;

    public void reset() {
        started = false;
        x = y = springX = springY = vx = vy = 0;
    }

    /** Pose inputs exclude the head angles injected by the gesture itself. */
    public void step(float dt, float dx, float dy, float body, float roll, float weight,
            float lean, float yaw, float pitch, float breath) {
        if (dt > .25f) {
            reset();
            return;
        }
        if (!(dt > 0)) return;

        // Follow changes of support and voluntary gestures. A pose held for
        // several seconds must not keep pulling fabric to one side.
        float sway = 32 * weight + 1.6f * (body + roll) + 1.55f * yaw;
        float rise = 1.95f * pitch - 30 * lean;
        if (!started) {
            slowX = sway;
            slowY = rise;
            started = true;
        }
        float blend = 1 - (float) Math.exp(-5 * dt);
        slowX += (sway - slowX) * blend;
        slowY += (rise - slowY) * blend;

        // ParamBreath runs from .08 to .65 on the 36 s idle. Other clips
        // can omit it (zero). A short drag counts even below full speed.
        float lift = breath > 0 ? 46 * (Math.max(.08f, Math.min(.65f, breath)) - .35f) : 0;
        float tx = slowX - sway - 34 * dx * (2 - Math.abs(dx));
        float ty = slowY - rise + lift + 45 * dy * (2 - Math.abs(dy));
        int steps = (int) Math.ceil(dt * 120);
        float h = dt / steps;
        for (int i = 0; i < steps; i++) {
            vx += ((tx - springX) * 400 - 14 * vx) * h;
            vy += ((ty - springY) * 441 - 15 * vy) * h;
            springX += vx * h;
            springY += vy * h;
        }
        // Limit the visible excursion smoothly, without clipping the spring's return.
        x = 34 * (float) Math.tanh(springX / 34);
        y = 44 * (float) Math.tanh(springY / 44);
    }

    // One field shared by skin, seams and fabric in torso-relative coordinates.
    // Keep the collar, armholes and waist attached to the Cubism pose.
    public static float influence(float x, float y) {
        float side = Math.abs(x), height = Math.abs(y - 1520);
        if (side >= 322 || height >= 260) return 0;
        float edge = Math.min(1, (322 - side) / 180);
        float vertical = Math.min(1, (260 - height) / 207);
        float middle = Math.min(1, side / 138);
        return vertical * vertical * (3 - 2 * vertical) * edge * edge * (3 - 2 * edge)
                * (.91f + .09f * middle * middle);
    }
}
