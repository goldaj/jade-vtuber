package fr.goldaj.jade;

import static fr.goldaj.jade.ArSpace.*;

import com.google.android.filament.RenderableManager;
import com.google.android.filament.gltfio.FilamentAsset;

import org.json.*;

import java.nio.*;
import java.nio.charset.StandardCharsets;
import java.util.*;

/**
 * Filament applies the skeletal animation. Sample the painted face tracks from the same GLB to
 * layer live articulation and eye contact without erasing a wink.
 */
final class ArFace {
    private static final String[] PARTS = {
        "iris.L | paint",
        "iris.R | paint",
        "lid.L | paint",
        "lid.R | paint",
        "mouth | paint",
        "lips | paint",
        "Larme | paupière gauche"
    };
    private static final int[] BLINKS = {3390, 7520, 13240, 16420, 16910, 22260, 26450, 32210};
    private final int[] meshes = new int[PARTS.length];
    private final float[][] values = {
        new float[6],
        new float[6],
        new float[3],
        new float[3],
        new float[9],
        new float[5],
        new float[1]
    };
    private final Map<String, Expression> expressions = new HashMap<>();
    private final RenderableManager render;
    private double gazeX, gazeY, attention;
    float yaw, pitch;
    private long previous, spoken;
    private float openness;
    private Track breath;
    private final float[] chest = new float[3];
    private final ArBreath body;

    private static float[] data(JSONObject gltf, ByteBuffer binary, int index)
            throws JSONException {
        JSONObject accessor = gltf.getJSONArray("accessors").getJSONObject(index);
        JSONObject view =
                gltf.getJSONArray("bufferViews").getJSONObject(accessor.getInt("bufferView"));
        if (accessor.getInt("componentType") != 5126 || view.has("byteStride"))
            throw new JSONException("Unsupported facial keys");
        int offset = view.optInt("byteOffset", 0) + accessor.optInt("byteOffset", 0);
        float[] result = new float[accessor.getInt("count")];
        binary.position(offset);
        binary.asFloatBuffer().get(result);
        return result;
    }

    private static final class Track {
        final float[] times, keys;

        Track(JSONObject gltf, ByteBuffer binary, JSONObject sampler) throws JSONException {
            times = data(gltf, binary, sampler.getInt("input"));
            keys = data(gltf, binary, sampler.getInt("output"));
        }

        void sample(float time, float weight, float[] out) {
            int span = out.length;
            if (times.length < 2 || keys.length != span * times.length) return;
            int k = Arrays.binarySearch(times, time);
            k = Math.max(0, Math.min(times.length - 2, k < 0 ? -k - 2 : k));
            float blend = limit((time - times[k]) / (times[k + 1] - times[k]));
            for (int i = 0; i < span; i++)
                out[i] =
                        weight
                                * ((1 - blend) * keys[k * span + i]
                                        + blend * keys[(k + 1) * span + i]);
        }
    }

    private static final class Expression {
        final Track[] tracks = new Track[PARTS.length];
        final float[] eyes = {1, 1}, tension = {0, 0};
        float mouth, tear, wide, round, travel;

        Expression(JSONObject gltf, ByteBuffer binary, JSONObject animation) throws JSONException {
            JSONArray channels = animation.getJSONArray("channels");
            for (int k = 0; k < channels.length(); k++) {
                JSONObject channel = channels.getJSONObject(k),
                        target = channel.getJSONObject("target");
                if (!"weights".equals(target.optString("path"))) continue;
                String name =
                        gltf.getJSONArray("nodes")
                                .getJSONObject(target.getInt("node"))
                                .optString("name");
                for (int i = 0; i < PARTS.length; i++)
                    if (PARTS[i].equals(name)) {
                        JSONObject sampler =
                                animation
                                        .getJSONArray("samplers")
                                        .getJSONObject(channel.getInt("sampler"));
                        tracks[i] = new Track(gltf, binary, sampler);
                    }
            }
            JSONObject extras = animation.optJSONObject("extras");
            if (extras == null) return;
            JSONObject face = extras.optJSONObject("heldFace"),
                    details = extras.optJSONObject("heldDetails");
            travel = (float) extras.optDouble("mouthFormTravel", 0);
            if (face != null) {
                mouth = (float) face.optDouble("mouth", 0);
                for (int s = 0; s < 2; s++) {
                    if (face.has("eyes"))
                        eyes[s] = (float) face.getJSONArray("eyes").optDouble(s, 1);
                    if (face.has("lidTension"))
                        tension[s] = (float) face.getJSONArray("lidTension").optDouble(s, 0);
                }
            }
            if (details != null) {
                tear = (float) details.optDouble("tear", 0);
                wide = (float) details.optDouble("wide", 0);
                round = (float) details.optDouble("round", 0);
            }
        }
    }

    ArFace(ByteBuffer buffer, FilamentAsset asset, RenderableManager render, ArBreath body)
            throws JSONException {
        this.render = render;
        this.body = body;
        for (int i = 0; i < PARTS.length; i++) {
            int id = asset.getFirstEntityByName(PARTS[i]);
            if (id != 0) {
                int instance = render.getInstance(id);
                if (instance != 0 && render.getMorphTargetCount(instance) == values[i].length)
                    meshes[i] = instance;
            }
        }
        ByteBuffer bytes = buffer.duplicate().order(ByteOrder.LITTLE_ENDIAN);
        int length = bytes.getInt(12);
        byte[] raw = new byte[length];
        bytes.position(20);
        bytes.get(raw);
        JSONObject gltf = new JSONObject(new String(raw, StandardCharsets.UTF_8));
        bytes.position(28 + length);
        ByteBuffer binary = bytes.slice().order(ByteOrder.LITTLE_ENDIAN);
        JSONArray list = gltf.getJSONArray("animations");
        JSONObject idle = list.getJSONObject(0);
        JSONArray channels = idle.getJSONArray("channels");
        for (int i = 0; i < channels.length(); i++) {
            JSONObject c = channels.getJSONObject(i), target = c.getJSONObject("target");
            if (!"weights".equals(target.optString("path"))) continue;
            JSONObject node = gltf.getJSONArray("nodes").getJSONObject(target.getInt("node"));
            if ("torso | paint".equals(node.optString("name"))) {
                breath =
                        new Track(
                                gltf,
                                binary,
                                idle.getJSONArray("samplers").getJSONObject(c.getInt("sampler")));
                break;
            }
        }
        for (int i = 1; i < list.length(); i++) {
            JSONObject clip = list.getJSONObject(i);
            expressions.put(clip.getString("name"), new Expression(gltf, binary, clip));
        }
    }

    /**
     * Read the original rib and shoulder curves and delay their secondary movement. Loop sampling
     * also works during a gesture or a spoken reply.
     */
    void breathe(float time, float period) {
        if (breath == null) return;
        breath.sample(time, 1, chest);
        float ribs = chest[1], shoulders = chest[2];
        breath.sample((time + period - .10f) % period, 1, chest);
        float arms = chest[2];
        breath.sample((time + period - .23f) % period, 1, chest);
        body.breathe(ribs, shoulders, arms, chest[2]);
    }

    private static float limit(double f) {
        return (float) clamp(f, 0, 1);
    }

    private static float ease(double f) {
        float t = limit(f);
        return t * t * (3 - 2 * t);
    }

    private static float blink(long elapsed) {
        int clock = (int) (elapsed % 36000);
        for (int start : BLINKS) {
            int age = clock - start;
            if (age >= 0 && age < 235) return ease(age / 70.) * (1 - ease((age - 105) / 130.));
        }
        return 0;
    }

    private void follow(Viewpoint camera, boolean tracking, boolean talking, long dt) {
        Vec eye = camera.eye;
        double distance = Math.hypot(eye.x, eye.z),
                angle = Math.toDegrees(Math.atan2(eye.x, eye.z));
        double focus =
                tracking
                        ? (1 - ease((Math.abs(angle) - 48) / 30))
                                * ease((distance - .2) / .32)
                                * (1 - ease((distance - 4) / 1.5))
                        : 0;
        double x = clamp(angle / 38, -1, 1) * focus;
        double y = clamp(Math.toDegrees(Math.atan2(eye.y - 1.11, distance)) / 32, -1, 1) * focus;
        attention +=
                ((focus > 0 ? 1 : 0) - attention) * -Math.expm1(-dt / (focus > 0 ? 90. : 230.));
        gazeX += (x * .62 - gazeX) * -Math.expm1(-dt / (focus > 0 ? 120. : 260.));
        gazeY += (y * .48 - gazeY) * -Math.expm1(-dt / (focus > 0 ? 135. : 260.));
        yaw += ((talking ? 9 * x : 0) - yaw) * -Math.expm1(-dt / 375.);
        pitch += ((talking ? 5 * y : 0) - pitch) * -Math.expm1(-dt / 375.);
    }

    void update(
            long elapsed,
            String name,
            float t,
            float duration,
            float voice,
            BodyMotion.Sample pose,
            Viewpoint camera,
            boolean tracking) {
        Expression clip = expressions.get(name);
        long dt = Math.max(0, Math.min(125, elapsed - previous));
        previous = elapsed;
        if (voice > .012f) spoken = elapsed;
        boolean talking = spoken > 0 && elapsed - spoken < 230;
        openness += (limit(voice) - openness) * -Math.expm1(-dt / 36.);
        follow(camera, tracking, talking, dt);
        float weight = clip == null ? 0 : ease(t / .14) * (1 - ease((t - 3.48) / .22));
        float hold = clip == null ? 0 : weight * ease((t - duration + .52) / .52);
        float accent = weight - hold;
        float blinking = blink(elapsed) * (1 - accent);
        for (int i = 0; i < values.length; i++) {
            Arrays.fill(values[i], 0);
            if (clip != null && clip.tracks[i] != null) clip.tracks[i].sample(t, accent, values[i]);
        }
        double follow = attention * (1 - pose.weight) * (1 - accent * .85) * .72;
        for (int side = 0; side < 2; side++) {
            float[] iris = values[side], lid = values[2 + side];
            float gap =
                    (1 - blinking) * (1 - (clip == null ? 0 : limit(1 - clip.eyes[side]) * hold));
            float aperture = gap * ease((gap - .05) / .2);
            iris[5] = 1 - (1 - iris[5]) * aperture;
            lid[0] = 1 - (1 - lid[0]) * aperture;
            lid[1] = limit(lid[1] + (clip == null ? 0 : clip.tension[side] * hold)) * aperture;
            if (clip != null) {
                iris[4] = limit(iris[4] + clip.wide * hold) * aperture;
                lid[2] = limit(lid[2] + clip.wide * hold) * aperture;
            }
            float show = ease((1 - iris[5] - .14) / .64);
            for (int i = 0; i < 4; i++) {
                double direction = i == 0 ? -gazeX : i == 1 ? gazeX : i == 2 ? gazeY : -gazeY;
                double look = i == 0 ? -pose.eye : i == 1 ? pose.eye : 0;
                iris[i] =
                        show
                                * limit(
                                        iris[i] * (1 - follow - pose.weight)
                                                + limit(direction) * follow
                                                + limit(look) * pose.weight);
            }
        }
        if (clip != null)
            values[6][0] = limit(values[6][0] + clip.tear * hold) * (1 - values[2][0]);
        mouth(clip, hold, accent, talking);
        for (int i = 0; i < meshes.length; i++)
            if (meshes[i] != 0) render.setMorphWeights(meshes[i], values[i], 0);
    }

    private void mouth(Expression clip, float hold, float accent, boolean talking) {
        float[] jaw = values[4], line = values[5];
        if (!talking && openness < .004f && hold == 0) return;
        float open = talking || openness > .004f ? limit(openness) : limit(jaw[0]);
        float form =
                line[0]
                        - line[1]
                        + line[4]
                                * (jaw[1] - jaw[2])
                                / Math.max(.001f, jaw[0] * (1.68f - .68f * jaw[0]));
        if (clip != null) form += hold * clip.mouth + clip.travel * accent * open;
        float smile = limit(form), frown = limit(-form);
        float hide = limit(open / .09), corners = open * (1.68f - .68f * open);
        jaw[0] = open * (.77f + .23f * ease(open / .7));
        jaw[1] = smile * corners;
        jaw[2] = frown * corners;
        jaw[3] = line[0] = smile * (1 - hide);
        jaw[4] = line[1] = frown * (1 - hide);
        jaw[5] = line[2] = 0;
        jaw[6] = limit(jaw[6] + frown * hold) * (1 - .58f * open);
        line[3] = jaw[6] * (1 - hide);
        line[4] = hide;
        if (clip != null) jaw[8] = Math.max(jaw[8], clip.round * hold * ease(open / .055));
        jaw[7] = ease((open - .055) / .225) * (1 - ease((open - .35) / .65)) * (1 - jaw[8]);
    }
}
