package org.vtubephysicslab.gesture;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.util.Arrays;
import java.util.HashMap;
import java.util.Iterator;
import java.util.Map;

/**
 * Render-thread companion of articulation.js. The only clock is the caller's monotonic clock.
 * Compiled arrays and contact anchors are read once. No strings or JSON are parsed per frame.
 */
public final class MotionPlayer {
    public interface Listener {
        void stage(String state);
    }

    static final int SWAY = 0, RISE = 1, LEAN = 2, HIPS = 3, BEND = 4, TWIST = 5;
    static final int LIFT = 0,
            ARM = 1,
            FORE = 2,
            CURL = 3,
            WRIST = 4,
            TURN = 5,
            KNEE = 6,
            STEP = 7,
            TIP = 8,
            TRAVEL = 9;
    static final int ROOT = 6, STRIDE = 10, COUNT = ROOT + STRIDE * 2;
    static final String[] KEYS = {
        "sway", "rise", "lean", "hips", "bend", "twist", "lift", "arm", "fore", "curl", "wrist",
        "turn", "knee", "step", "tip", "travel"
    };

    static int base(int side) {
        return ROOT + side * STRIDE;
    }

    static int side(String token) {
        if (token.equals("R")) return 0;
        if (token.equals("L")) return 1;
        throw new IllegalArgumentException("Invalid side");
    }

    static String name(int key) {
        return key < ROOT
                ? KEYS[key]
                : (key < base(1) ? "R." : "L.") + KEYS[ROOT + (key - ROOT) % STRIDE];
    }

    static float clamp(float x) {
        return Math.min(1f, Math.max(0f, x));
    }

    static float ease(float x) {
        float t = clamp(x);
        return t * t * (3 - 2 * t);
    }

    static float mix(float a, float b, float t) {
        return a + (b - a) * t;
    }

    static float[] values(JSONArray source) throws JSONException {
        float[] floats = new float[source.length()];
        for (int i = 0; i < floats.length; i++) floats[i] = (float) source.getDouble(i);
        return floats;
    }

    static final class Contact {
        final String mesh;
        final int side, branch, in, out, ramp;
        final float[][] anchors = new float[2][];

        Contact(JSONObject o) throws JSONException {
            mesh = o.getString("mesh");
            side = side(o.getString("side"));
            branch = o.getInt("branch");
            in = o.getInt("start");
            out = o.getInt("stop");
            ramp = o.getInt("ramp");
            for (int s = 0; s < 2; s++)
                anchors[s] = values(o.getJSONArray("anchors").getJSONArray(s));
        }
    }

    static final class Clip {
        final int duration, frames, accent, hold;
        final float[][] tracks = new float[COUNT][];
        final String[] hands = new String[2];
        final Contact[] contacts;

        Clip(JSONObject c) throws JSONException {
            duration = c.getInt("duration");
            frames = c.getInt("frames");
            accent = c.getInt("accent");
            hold = c.optInt("hold", 0);
            if (frames < 2 || duration <= 0) throw new IllegalArgumentException("Invalid timing");
            JSONObject paths = c.getJSONObject("tracks");
            for (int i = 0; i < COUNT; i++) {
                String key = name(i);
                if (!paths.has(key)) continue;
                tracks[i] = values(paths.getJSONArray(key));
                if (tracks[i].length != frames) throw new IllegalArgumentException("Bad key count");
            }
            JSONObject h = c.getJSONObject("hands");
            if (h.has("R")) hands[0] = h.getString("R");
            if (h.has("L")) hands[1] = h.getString("L");
            JSONArray goals = c.optJSONArray("contacts");
            contacts = new Contact[goals == null ? 0 : goals.length()];
            for (int i = 0; i < contacts.length; i++)
                contacts[i] = new Contact(goals.getJSONObject(i));
        }
    }

    final Map<String, Clip> clips = new HashMap<>();
    final float[] pose = new float[COUNT];
    final String[] hands = new String[2];
    final Contact[] contact = new Contact[2];
    final float[] influence = new float[2];
    final int[] mirror = new int[COUNT];
    final float[] sign = new float[COUNT];
    private final String[] oldHands = new String[2];
    private final float[] previous = new float[COUNT];
    private Clip clip;
    private Listener listener;
    private boolean phrase, exiting, started, reached, blending, last;
    private long start, offset, mixedAt, prior, grace;
    private float crop;
    private float oldX, oldY;
    private final float[] oldFore = new float[2];
    final float[] sleeve = new float[2];
    int flip;
    public float inertiaX, inertiaY;

    public MotionPlayer(JSONObject data) throws JSONException {
        JSONArray channels = data.getJSONArray("channels");
        if (channels.length() != COUNT) throw new IllegalArgumentException("Unsupported channels");
        for (int i = 0; i < COUNT; i++) {
            if (!name(i).equals(channels.getString(i)))
                throw new IllegalArgumentException("Unknown channel");
            mirror[i] = i < ROOT ? i : i < base(1) ? i + STRIDE : i - STRIDE;
            sign[i] = i == LEAN || i == SWAY || i == HIPS || i == TWIST ? -1f : 1f;
        }
        JSONObject catalog = data.getJSONObject("clips");
        Iterator<String> it = catalog.keys();
        while (it.hasNext()) {
            String id = it.next();
            clips.put(id, new Clip(catalog.getJSONObject(id)));
        }
    }

    public boolean accepts(String value) {
        return clips.containsKey(value);
    }

    public boolean active() {
        return clip != null || blending;
    }

    public boolean start(
            String value, String side, long now, boolean reflect, boolean hold, Listener stage) {
        if ("keep".equals(value)) {
            if (clip == null || exiting || clip.hold <= 0) return false;
            phrase = true;
            grace = now + 900;
            return true;
        }
        Clip next = clips.get(value);
        if (next == null || !("auto".equals(side) || "left".equals(side) || "right".equals(side)))
            return false;
        if (clip != null) stop(now, false);
        clip = next;
        start = now;
        offset = 0;
        flip = "left".equals(side) || ("auto".equals(side) && reflect) ? 1 : 0;
        phrase = hold;
        grace = now + next.hold + 900;
        listener = stage;
        started = exiting = reached = false;
        return true;
    }

    private void complete(String status) {
        Listener previousListener = listener;
        listener = null;
        clip = null;
        if (previousListener != null) previousListener.stage(status);
    }

    public void stop(long now, boolean immediate) {
        if (immediate) {
            Arrays.fill(pose, 0f);
            Arrays.fill(hands, null);
            Arrays.fill(contact, null);
            inertiaX = inertiaY = 0f;
            Arrays.fill(sleeve, 0f);
            last = blending = false;
        } else if (clip != null) {
            System.arraycopy(pose, 0, previous, 0, COUNT);
            System.arraycopy(hands, 0, oldHands, 0, 2);
            mixedAt = now;
            blending = true;
        }
        complete("interrupted");
    }

    public boolean tick(long now, boolean speaking, boolean tight) {
        if (!active() && !last) return false;
        Arrays.fill(pose, 0f);
        Arrays.fill(contact, null);
        if (clip != null) {
            long t = Math.max(0, now - start);
            if (speaking) grace = now + 280;
            if (!exiting && phrase && clip.hold > 0 && t >= clip.hold) {
                if (speaking || now < grace) offset = t - clip.hold;
                else exiting = true;
            }
            t -= offset;
            if (t >= clip.duration) complete(reached ? "confirmed" : "unavailable");
            else {
                float index = (float) (clip.frames - 1) * t / clip.duration;
                int n = Math.min((int) index, clip.frames - 2);
                for (int i = 0; i < COUNT; i++) {
                    float[] track = clip.tracks[i];
                    if (track == null) continue;
                    float v = mix(track[n], track[n + 1], index - n);
                    if (flip != 0) pose[mirror[i]] = sign[i] * v;
                    else pose[i] = v;
                }
                hands[0] = clip.hands[flip];
                hands[1] = clip.hands[1 - flip];
                for (Contact goal : clip.contacts) {
                    int side = goal.side ^ flip;
                    float w =
                            ease(
                                    (float)
                                                    Math.min(
                                                            t - goal.in + goal.ramp,
                                                            goal.out + goal.ramp - t)
                                            / goal.ramp);
                    if (w > 0) {
                        contact[side] = goal;
                        influence[side] = w;
                    }
                }
                if (t >= clip.accent * .65 && t <= clip.accent + (clip.duration - clip.accent) * .6)
                    reached = true;
                if (!started && t > 0) {
                    started = true;
                    if (listener != null) listener.stage("started");
                }
            }
        }
        float target = tight ? 1f : 0f;
        crop = last ? mix(crop, target, clamp((now - prior) / 140f)) : target;
        if (crop > 0)
            for (int s = 0; s < 2; s++) {
                int b = base(s);
                pose[b + ARM] -= Math.max(0, pose[b + ARM] - 7) * .53f * crop;
                float inward = clamp((pose[b + FORE] - 50) / 65) * 14 * crop;
                pose[b + FORE] += inward;
                pose[b + WRIST] -= inward * .77f;
            }
        if (blending) {
            float w = ease((now - mixedAt) / 360f);
            for (int i = 0; i < COUNT; i++) pose[i] = mix(previous[i], pose[i], w);
            for (int s = 0; s < 2; s++) {
                if (w < .56f && oldHands[s] != null) hands[s] = oldHands[s];
                if (contact[s] != null) influence[s] *= w;
            }
            if (w >= 1) blending = false;
        }
        float x = pose[HIPS] + pose[SWAY] - pose[LEAN] * .8f;
        float y = pose[BEND] - pose[RISE] - (pose[base(0) + LIFT] + pose[base(1) + LIFT]) * .2f;
        if (last) {
            long dt = Math.max(1, now - prior);
            float decay = (float) Math.exp(-dt / 92.);
            inertiaX = mix(speed(x, oldX, dt), inertiaX, decay);
            inertiaY = mix(speed(y, oldY, dt), inertiaY, decay);
            for (int s = 0; s < 2; s++) {
                float rate = (pose[base(s) + FORE] - oldFore[s]) / (.38f * dt);
                sleeve[s] = dt > 160 ? 0 : mix(Math.min(1, Math.max(-1, rate)), sleeve[s], decay);
            }
        }
        last = active() || Math.abs(inertiaX) > .001f || Math.abs(inertiaY) > .001f;
        if (!last) {
            inertiaX = inertiaY = 0;
            Arrays.fill(sleeve, 0f);
        }
        for (int s = 0; s < 2; s++) oldFore[s] = pose[base(s) + FORE];
        prior = now;
        oldX = x;
        oldY = y;
        return active();
    }

    private float speed(float x, float last, long dt) {
        return dt > 160 ? 0 : Math.min(1, Math.max(-1, (x - last) * 23 / dt));
    }
}
