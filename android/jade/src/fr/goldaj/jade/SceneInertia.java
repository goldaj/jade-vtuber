package fr.goldaj.jade;

/** Turns screen-relative gesture speeds into short-lived inputs for the existing Cubism springs. */
final class SceneInertia {
    private static final float SPEED_AT_FULL_STRENGTH = 2.2f;
    static final float SHAKE_TRAVEL = .19f;
    private static final int HOLD_MS = 44;
    private static final int FADE_MS = 120;

    static final class Drag {
        final float x, y;
        final long time;

        Drag(float dx, float dy, long elapsed, long time) {
            float gain = 1000f / (SPEED_AT_FULL_STRENGTH * Math.max(12, Math.min(80, elapsed)));
            float length = (float) Math.hypot(dx, dy) * gain;
            gain /= Math.max(1, length);
            x = dx * gain;
            y = dy * gain;
            this.time = time;
        }
    }

    private float dragX, dragY, shakeSpeed;
    float x, y, shakeX, shakeY, hairSwing;

    void reset() {
        dragX = dragY = x = y = shakeX = shakeY = shakeSpeed = hairSwing = 0;
    }

    void sample(Drag drag, long now, float dt, PhoneShake.Impulse shake) {
        float strength = drag == null ? 0
                : Math.max(0, 1 - Math.max(0, now - drag.time - HOLD_MS) / (float) FADE_MS);
        float targetX = strength > 0 ? drag.x * strength : 0;
        float targetY = strength > 0 ? drag.y * strength : 0;
        float blend = 1 - (float) Math.exp(-22 * dt);
        if (shake == null || now - shake.start >= PhoneShake.Impulse.DURATION_MS) {
            shakeX = shakeY = shakeSpeed = hairSwing = 0;
        } else {
            // Position still drives the frame and pose. Use the speed of the
            // bounce in screen spans/s for loose pieces, like a finger drag.
            float position = shake.spring(now);
            shakeX = shake.x * position;
            shakeY = shake.y * position;
            hairSwing = shake.hairSwing(now);
            float previous = shake.spring(now - Math.round(dt * 1000));
            float speed = SHAKE_TRAVEL * (position - previous) / Math.max(dt, .012f);
            shakeSpeed += (bound(shake.lateral * speed / SPEED_AT_FULL_STRENGTH) - shakeSpeed) * blend;
        }
        dragX += (targetX - dragX) * blend;
        dragY += (targetY - dragY) * blend;
        if (strength == 0 && Math.abs(dragX) + Math.abs(dragY) < .001f) dragX = dragY = 0;
        x = bound(dragX + shakeX);
        y = bound(dragY + shakeY);
    }

    float weightShift() {
        return weightShift(x, y);
    }

    float clothImpulse() {
        // Most of the positional load is already in the pose. Keeping both
        // at full strength pins the lightest ribbon at its travel limit.
        return .70f * shakeSpeed - .80f * weightShift(shakeX, shakeY);
    }

    private static float weightShift(float x, float y) {
        return bound(.78f * x - .34f * y);
    }

    private static float bound(float value) {
        return Math.max(-1, Math.min(1, value));
    }
}
