package fr.goldaj.jade;

/**
 * Independent motion tracks. A nod must not cancel an ongoing gaze. Commands are installed on the
 * main thread. Each render loop owns its Sample. All times are Android uptime in milliseconds,
 * including the completion check.
 */
final class BodyMotion {
    private static final float[] NOD = {
        0, 0, 120, 1.3f, 315, -8.7f, 520, 1.45f, 700, -3.6f, 910, .54f, 1040, 0
    };
    private static final float[] NO = {
        0, 0, 170, -6, 420, 8.3f, 650, -7, 850, 3.8f, 1030, -.74f, 1190, 0
    };

    static final class Cue {
        final String kind, value;
        final long start;
        final int duration;
        final float side, pitch;
        volatile boolean reached;
        volatile int frames;

        Cue(String kind, String value, long start, int duration, float side, float pitch) {
            this.kind = kind;
            this.value = value;
            this.start = start;
            this.duration = duration;
            this.side = side;
            this.pitch = pitch;
        }

        int age(long now) {
            long elapsed = now - start;
            if (elapsed < 0 || elapsed >= duration) return -1;
            frames++;
            if (elapsed >= 175 && elapsed <= duration * .74f) reached = true;
            return (int) elapsed;
        }
    }

    private volatile Cue gaze, gesture, posture;

    Cue begin(String kind, String value, long now, float side, float pitch) {
        if (kind.equals("gaze") && value.matches("left|center|right")) {
            return gaze =
                    new Cue(kind, value, now, value.equals("center") ? 1150 : 1810, side, pitch);
        }
        if (kind.equals("gesture") && value.matches("nod|shake_head")) {
            return gesture = new Cue(kind, value, now, value.equals("nod") ? 1040 : 1190, 0, 0);
        }
        if (kind.equals("posture") && value.equals("rest")) {
            return posture = new Cue(kind, value, now, 3580, 0, 0);
        }
        return null;
    }

    void interrupt() {
        gaze = gesture = posture = null;
    }

    void clearGaze() {
        gaze = null;
    }

    String result(Cue cue) {
        if (cue != gaze && cue != gesture && cue != posture) return "interrupted";
        return cue.reached && cue.frames >= 2 ? "confirmed" : "unknown";
    }

    static final class Sample {
        float yaw, pitch, roll, eye, weight, lean;

        void at(BodyMotion body, long now) {
            yaw = pitch = roll = eye = weight = lean = 0;
            Cue g = body.gaze, m = body.gesture, p = body.posture;
            int t;
            if (g != null && (t = g.age(now)) >= 0) {
                weight = fade(t / 155f) * fade((g.duration - t) / 310f);
                eye = g.side * .72f;
                float head = fade((t - 84) / 310f) * fade((g.duration - t) / 440f);
                yaw = g.side * 7.5f * head;
                pitch = g.pitch * head;
            }
            if (m != null && (t = m.age(now)) >= 0) {
                if (m.value.equals("nod")) pitch += curve(NOD, t);
                else yaw += curve(NO, t);
            }
            if (p != null && (t = p.age(now)) >= 0) {
                lean = fade(t / 720f) * fade((p.duration - t) / 880f);
                roll = 4.7f * fade((t - 160) / 670f) * fade((p.duration - t) / 790f);
                pitch -= 3 * lean;
            }
        }

        private static float fade(float f) {
            float t = Math.max(0, Math.min(1, f));
            return t * t * (3 - 2 * t);
        }

        private static float curve(float[] keys, int time) {
            for (int i = 2; i < keys.length; i += 2) {
                if (time > keys[i]) continue;
                return keys[i - 1]
                        + (keys[i + 1] - keys[i - 1])
                                * fade((time - keys[i - 2]) / (keys[i] - keys[i - 2]));
            }
            return 0;
        }
    }
}
