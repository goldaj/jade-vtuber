package org.vtubephysicslab.gesture;

import static org.vtubephysicslab.gesture.MotionPlayer.*;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.Iterator;
import java.util.Map;

/**
 * Adapter-independent CPU skinning. The input already contains animated Cubism and garment
 * vertices, in the same model frame. Only visible surfaces need skinning.
 */
public final class MotionRig {
    public interface Input {
        int count();

        int index(String name);

        float[] vertices(int index);

        float[] uv(int index);

        short[] triangles(int index);

        boolean visible(int index);

        float opacity(int index);

        int[] order();
    }

    private static final float RAD = (float) (Math.PI / 180);
    private static final int UPPER = 1,
            FOREARM = 2,
            CAP = 3,
            CUFF = 4,
            RELAXED = 5,
            PALM = 6,
            WINGS = 7;
    private static final int TORSO = 0, SHORT = 1, YOKE = 2, SKIRT = 3, LEG = 4, FOOT = 6;
    private final Input input;
    private final String prefix;
    private final Map<String, Integer> targets = new HashMap<>();
    private final Panel[] panels;
    private final Arm[] arms = new Arm[2];
    private final float[][] buffer;
    private final int[] groups, order, ascending;
    private final boolean[] moved;
    private final ArrayList<Panel> lifted = new ArrayList<>();
    private final Map<String, Hand> hands = new HashMap<>();
    private boolean prepared;
    private final float[] shoulder, lift;
    private final float skirt, cuff;
    private final float ox, oy, units, u, cx, cy, yoke, width, height;
    private final float[] p;
    private final float[] point = new float[2];
    private boolean enabled;
    public final MotionPlayer player;
    public final int atlas;

    private int index(String name) {
        int i = input.index(prefix + name);
        if (i < 0 || i >= input.count()) throw new IllegalArgumentException("Absent panel " + name);
        return i;
    }

    private static short[] indices(JSONArray array) throws JSONException {
        short[] out = new short[array.length()];
        for (int i = 0; i < out.length; i++) out[i] = (short) array.getInt(i);
        return out;
    }

    private static float[][] rows(JSONArray a) throws JSONException {
        float[][] out = new float[a.length()][];
        for (int i = 0; i < out.length; i++) out[i] = values(a.getJSONArray(i));
        return out;
    }

    private static float coord(float[] v, float[] row, int n) {
        if (row.length == 1) return v[2 * (int) row[0] + n];
        float a = row[3], b = row[4];
        return v[2 * (int) row[0] + n] * a
                + v[2 * (int) row[1] + n] * b
                + v[2 * (int) row[2] + n] * (1 - a - b);
    }

    private static void map(float[] src, float[][] rows, float[] dst) {
        if (rows == null) System.arraycopy(src, 0, dst, 0, src.length);
        else
            for (int i = 0; i < rows.length; i++) {
                dst[2 * i] = coord(src, rows[i], 0);
                dst[2 * i + 1] = coord(src, rows[i], 1);
            }
    }

    static final class Hand {
        final float[] rect, scale, pivot;

        Hand(JSONObject o) throws JSONException {
            rect = values(o.getJSONArray("rect"));
            pivot = values(o.getJSONArray("pivot"));
            scale = values(o.getJSONArray("scale"));
        }
    }

    private final class Panel {
        final int slot, src, part, rank;
        final float[] verts, uv;
        final short[] triangles, covered;
        final float[][] rows;
        final Arm arm;
        final int offset, leftEnd, rightEnd;

        Panel(Arm a, int slot) {
            arm = a;
            this.slot = slot;
            src = a.skin;
            part = PALM;
            rank = 20;
            offset = leftEnd = rightEnd = 0;
            verts = new float[8];
            uv = new float[8];
            rows = null;
            covered = null;
            triangles = new short[] {0, 2, 1, 0, 3, 2};
        }

        Panel(Arm a, JSONObject data, int i) throws JSONException {
            arm = a;
            src = a == null ? i : index(data.getString("src"));
            slot = a == null ? i : index(data.getString("slot"));
            rank = data.optInt("rank", 0);
            if (input.uv(src).length != data.getInt("count") * 2)
                throw new IllegalArgumentException("Changed vertex count");
            offset = data.optInt("elbowOffset", 0);
            if (a == null) {
                part = WINGS;
                leftEnd = data.getJSONArray("ends").getInt(0) * 2;
                rightEnd = data.getJSONArray("ends").getInt(1) * 2;
                for (Arm b : arms) b.caps.add(src);
            } else {
                leftEnd = rightEnd = 0;
                switch (data.getString("part")) {
                    case "fore":
                        part = FOREARM;
                        if (data.has("elbowOffset")) a.covers.add(src);
                        break;
                    case "cap":
                        part = CAP;
                        a.caps.add(src);
                        break;
                    case "upper":
                        part = UPPER;
                        break;
                    case "cuff":
                        part = CUFF;
                        break;
                    case "relaxed":
                        part = RELAXED;
                        break;
                    default:
                        throw new IllegalArgumentException("Unknown panel");
                }
            }
            rows = data.has("points") ? rows(data.getJSONArray("points")) : null;
            verts = new float[rows == null ? input.uv(src).length : 2 * rows.length];
            uv = new float[verts.length];
            map(input.uv(src), rows, uv);
            triangles =
                    rows == null ? input.triangles(src) : indices(data.getJSONArray("triangles"));
            covered = data.has("covered") ? indices(data.getJSONArray("covered")) : null;
        }
    }

    private void add(Panel item) {
        if (panels[item.slot] != null) throw new IllegalArgumentException("Shared output slot");
        panels[item.slot] = item;
        if (item.part != UPPER && item.part != CAP && item.part != WINGS) {
            lifted.add(item);
            moved[item.slot] = true;
        }
    }

    private final class Arm {
        final int s, b, skin, out, palm;
        final float[][] anchors;
        final ArrayList<Integer> covers = new ArrayList<>(), caps = new ArrayList<>();
        final float knee, ankle, toeX, toeY;
        float sx,
                sy,
                ex,
                ey,
                wx,
                wy,
                x,
                y,
                upper,
                fore,
                scale,
                conform,
                elbowX,
                elbowY,
                wristX,
                wristY,
                bend,
                turn;
        float co, si;
        boolean replace, covered, capped;

        Arm(JSONObject a, JSONObject leg) throws JSONException {
            s = side(a.getString("side"));
            b = base(s);
            out = a.getInt("out");
            skin = index(a.getString("skin"));
            palm = index(a.getString("palm"));
            anchors = rows(a.getJSONArray("anchors"));
            knee = (float) leg.getJSONArray("knee").getDouble(1);
            ankle = (float) leg.getJSONArray("ankle").getDouble(1) - cuff;
            toeX = (float) leg.getJSONArray("toe").getDouble(0);
            toeY = (float) leg.getJSONArray("toe").getDouble(1);
            add(new Panel(this, palm));
            JSONArray pieces = a.getJSONArray("panels");
            for (int i = 0; i < pieces.length(); i++)
                add(new Panel(this, pieces.getJSONObject(i), 0));
        }

        boolean any(ArrayList<Integer> options) {
            for (int n = 0; n < options.size(); n++) {
                int i = options.get(n);
                if (input.visible(i) && input.opacity(i) > .1f) return true;
            }
            return false;
        }

        void prepare() {
            float[] v = input.vertices(skin);
            sx = ox + units * coord(v, anchors[0], 0);
            sy = oy - units * coord(v, anchors[0], 1);
            ex = ox + units * coord(v, anchors[1], 0);
            ey = oy - units * coord(v, anchors[1], 1);
            wx = ox + units * coord(v, anchors[2], 0);
            wy = oy - units * coord(v, anchors[2], 1);
            trunk(sx, sy);
            x = point[0];
            y = point[1] - u * (p[b + LIFT] + out * p[TWIST] * 15);
            upper = (p[LEAN] - out * p[b + ARM]) * RAD;
            fore = (p[LEAN] - out * p[b + FORE]) * RAD;
            covered = any(covers);
            capped = any(caps);
            scale = 1 - p[b + CURL];
            if (player.contact[s] != null) {
                solve(player.contact[s]);
                p[b + ARM] = (p[LEAN]-upper/RAD)*out;
                p[b + FORE] = (p[LEAN]-fore/RAD)*out;
            }
            conform = ease(Math.abs(upper - fore) / 1.3f);
            co = (float) Math.cos(upper);
            si = (float) Math.sin(upper);
            elbowX = x + co * (ex - sx) - si * (ey - sy);
            elbowY = y + si * (ex - sx) + co * (ey - sy);
            float dx = wx - ex, dy = wy - ey;
            float ax = (float) (Math.cos(fore) * dx - Math.sin(fore) * dy);
            float ay = (float) (Math.sin(fore) * dx + Math.cos(fore) * dy);
            wristX = elbowX + ax * scale;
            wristY = elbowY + ay * scale;
            bend = -out * p[b + WRIST] * RAD;
            turn = p[b + TURN];
            Hand h = hands.get(player.hands[s]);
            replace = h != null && turn >= .5f;
            if (replace) hand(h, panels[palm], Math.atan2(ax, -ay) + bend);
        }

        float fit(float from, double to) {
            return from
                    + (float)
                            (player.influence[s]
                                    * Math.atan2(Math.sin(to - from), Math.cos(to - from)));
        }

        void solve(Contact goal) {
            float[] v = input.vertices(targets.get(goal.mesh));
            float[] row = goal.anchors[player.flip];
            trunk(ox + units * coord(v, row, 0), oy - units * coord(v, row, 1));
            double dx = point[0] - x, dy = point[1] - y;
            if (Math.hypot(dx, dy) < .001) {
                dx = 0;
                dy = .001;
            }
            double ux = ex - sx, uy = ey - sy, vx = wx - ex, vy = wy - ey;
            double a = Math.hypot(ux, uy),
                    f = Math.hypot(vx, vy) * scale,
                    r = Math.max(.001, Math.hypot(dx, dy));
            double d = Math.min(a + f, Math.max(Math.abs(a - f) + .001, r));
            double along = (a * a + d * d - f * f) / (2 * d);
            double h =
                    (player.flip == 1 ? -1 : 1)
                            * goal.branch
                            * Math.sqrt(Math.max(0, a * a - along * along));
            double tx = (dx * along - dy * h) / r, ty = (dy * along + dx * h) / r;
            upper = fit(upper, Math.atan2(ty, tx) - Math.atan2(uy, ux));
            fore = fit(fore, Math.atan2(dy * d / r - ty, dx * d / r - tx) - Math.atan2(vy, vx));
        }

        void hand(Hand h, Panel panel, double angle) {
            float c = (float) Math.cos(angle), d = (float) Math.sin(angle);
            for (int k = 0; k < 4; k++) {
                float a = h.rect[k == 0 || k == 3 ? 0 : 2], v = h.rect[k < 2 ? 1 : 3];
                float dx =
                        (a - h.pivot[0])
                                * h.scale[0]
                                * (-out)
                                * (.53f + .47f * ease((turn - .5f) * 2));
                float dy = (v - h.pivot[1]) * h.scale[1];
                panel.uv[2 * k] = a / width;
                panel.uv[2 * k + 1] = 1 - v / height;
                panel.verts[2 * k] = (wristX + c * dx - d * dy - ox) / units;
                panel.verts[2 * k + 1] = (oy - wristY - d * dx - c * dy) / units;
            }
        }

        float[] segment(Panel layer) {
            float[] dst = layer.verts;
            if (layer.part == PALM) return dst;
            map(input.vertices(layer.src), layer.rows, dst);
            boolean top = layer.part == UPPER || layer.part == CAP, edge = layer.part == RELAXED;
            float theta = top ? upper : fore + (edge ? bend : 0);
            float c = (float) Math.cos(theta), d = (float) Math.sin(theta);
            float bx = top ? sx : edge ? wx : ex, by = top ? sy : edge ? wy : ey;
            float tx = top ? x : edge ? wristX : elbowX, ty = top ? y : edge ? wristY : elbowY;
            float vx = wx - ex, vy = wy - ey, shrink = (1 - scale) / (vx * vx + vy * vy);
            for (int k = 0; k < dst.length; k += 2) {
                float dx = ox + units * dst[k] - bx, dy = oy - units * dst[k + 1] - by;
                if (top && layer.src == skin && capped) {
                    float axis = dy * (ex - sx) / (ey - sy);
                    dx = mix(dx, axis, .54f * ease((.42f - dy / (ey - sy)) / .24f));
                }
                if (layer.offset != 0)
                    dx -=
                            conform
                                    * layer.offset
                                    * ease(1 - Math.abs(oy - units * dst[k + 1] - ey) / (wy - ey));
                if (edge) dx *= 1 - .43f * ease(2 * turn) * ease(Math.max(0, dy) / (u * 8));
                else if (!top) {
                    float h = (dx * vx + dy * vy) * shrink;
                    dx -= vx * h;
                    dy -= vy * h;
                }
                dst[k] = (tx + c * dx - d * dy - ox) / units;
                dst[k + 1] = (oy - ty - d * dx - c * dy) / units;
            }
            return dst;
        }

        void leg(boolean foot, float x, float y) {
            float step = p[b + STEP], q = 1 - step * .006f;
            float tx = toeX + out * p[b + TRAVEL] * u + (x - toeX) * q;
            float ty = toeY - step * u + (y - toeY) * (q + p[b + TIP] * .016f);
            if (foot) {
                point[0] = tx;
                point[1] = ty;
                return;
            }
            float t = ease((y - cy) / (ankle - cy));
            float w = y < knee ? ease((y - cy) / (knee - cy)) : ease((ankle - y) / (ankle - knee));
            point[0] = mix(x + u * p[HIPS], tx, t) + out * u * p[b + KNEE] * w;
            point[1] = mix(y + u * p[BEND], ty, t);
        }
    }

    public MotionRig(Input input, JSONObject data, int atlas) throws JSONException {
        this.input = input;
        this.atlas = atlas;
        int n = input.count();
        if (data.getInt("version") != 1 || data.getInt("meshCount") != n)
            throw new IllegalArgumentException("Incompatible joint export");
        JSONObject zone = data.getJSONObject("envelope");
        shoulder = values(zone.getJSONArray("shoulder"));
        lift = values(zone.getJSONArray("lift"));
        skirt = (float) zone.getDouble("skirt");
        cuff = (float) zone.getDouble("cuff");
        prefix = data.getString("prefix");
        player = new MotionPlayer(data);
        p = player.pose;
        float[] canvas = values(data.getJSONArray("canvas"));
        ox = canvas[2];
        oy = canvas[3];
        units = canvas[4];
        u = (float) data.getDouble("unit") / 100;
        float[] root = values(data.getJSONArray("root"));
        cx = root[0];
        cy = root[1];
        yoke = (float) data.getDouble("yoke");
        width = data.getJSONArray("atlas").getInt(0);
        height = data.getJSONArray("atlas").getInt(1);
        groups = new int[n];
        panels = new Panel[n];
        buffer = new float[n][];
        order = new int[n];
        ascending = new int[n];
        moved = new boolean[n];
        JSONObject pages = data.getJSONObject("hands");
        Iterator<String> keys = pages.keys();
        while (keys.hasNext()) {
            String key = keys.next();
            hands.put(key, new Hand(pages.getJSONObject(key)));
        }
        String[] classes = {"torso", "short", "yoke", "skirt", "legR", "legL", "footR", "footL"};
        JSONObject map = data.getJSONObject("groups");
        for (int i = 0; i < classes.length; i++) {
            JSONArray ids = map.optJSONArray(classes[i]);
            if (ids == null) continue;
            for (int j = 0; j < ids.length(); j++) groups[index(ids.getString(j))] = i;
        }
        for (Clip c : player.clips.values())
            for (Contact goal : c.contacts) targets.put(goal.mesh, index(goal.mesh));
        for (int i = 0; i < 2; i++) {
            JSONObject a = data.getJSONArray("arms").getJSONObject(i);
            Arm arm = new Arm(a, data.getJSONObject("legs").getJSONObject(a.getString("side")));
            arms[arm.s] = arm;
        }
        JSONObject wings = data.getJSONObject("wings");
        keys = wings.keys();
        while (keys.hasNext()) {
            String key = keys.next();
            add(new Panel(null, wings.getJSONObject(key), index(key)));
        }
        Collections.sort(lifted, (a, b) -> Integer.compare(a.rank, b.rank));
    }

    private void trunk(float x, float y) {
        float w = ease((cy - y) / (cy - yoke)), a = p[LEAN] * RAD * w;
        float dx = (x - cx) * (1 - w * Math.abs(p[TWIST])), dy = y - cy;
        float c = (float) Math.cos(a), d = (float) Math.sin(a);
        point[0] = cx + c * dx - d * dy + u * (p[HIPS] + w * p[SWAY]);
        point[1] = cy + d * dx + c * dy + u * (p[BEND] - w * p[RISE]);
    }

    public void step(long now, boolean speaking, boolean tight) {
        prepared = false;
        enabled = player.tick(now, speaking, tight);
    }

    public int[] ranks() {
        int[] source = input.order();
        if (!enabled) return source;
        if (!prepared) {
            for (Arm a : arms) a.prepare();
            prepared = true;
        }
        int z = 0;
        for (int i = 0; i < source.length; i++) ascending[source[i]] = i;
        for (int i : ascending) if (!moved[i]) order[i] = z++;
        for (int k = 0; k < lifted.size(); k++) order[lifted.get(k).slot] = z++;
        return order;
    }

    public int source(int i) {
        return enabled && panels[i] != null ? panels[i].src : i;
    }

    public boolean palm(int i) {
        return enabled && panels[i] != null && panels[i].part == PALM;
    }

    public boolean visible(int i) {
        Panel layer = enabled ? panels[i] : null;
        if (layer == null || layer.part == WINGS) return input.visible(i);
        if (layer.part == PALM && !layer.arm.replace || layer.part == RELAXED && layer.arm.replace)
            return false;
        if (layer.arm.covered && layer.part == UPPER && layer.src == layer.arm.skin) return false;
        return input.visible(layer.src);
    }

    public float opacity(int i) {
        return enabled && panels[i] != null && !visible(i) ? 0 : input.opacity(source(i));
    }

    // Sizing mode exposes the maximum streams once, when an SDK reserves its draw caches.
    public short[] triangles(int i, boolean sizing) {
        Panel layer = panels[i];
        if (layer == null || (!sizing && !enabled)) return input.triangles(i);
        if (sizing && input.triangles(i).length > layer.triangles.length) return input.triangles(i);
        return !sizing && layer.covered != null && layer.arm.covered
                ? layer.covered
                : layer.triangles;
    }

    public float[] uv(int i, boolean sizing) {
        Panel layer = panels[i];
        if (layer == null || (!sizing && !enabled)) return input.uv(i);
        if (sizing && input.uv(i).length > layer.uv.length) return input.uv(i);
        return layer.uv;
    }

    public float[] vertices(int i, boolean sizing) {
        Panel layer = panels[i];
        if (sizing) {
            float[] original = input.vertices(i);
            return layer != null && layer.verts.length > original.length ? layer.verts : original;
        }
        if (!enabled) return input.vertices(i);
        if (layer != null && layer.part != WINGS) return layer.arm.segment(layer);
        float[] v = input.vertices(i);
        int group = groups[i];
        if (layer != null) {
            map(v, layer.rows, layer.verts);
            v = layer.verts;
        }
        if (buffer[i] == null) buffer[i] = new float[v.length];
        float[] dst = buffer[i];
        for (int k = 0; k < v.length; k += 2) {
            float x = ox + units * v[k], y = oy - units * v[k + 1];
            if (layer != null && k < layer.rightEnd) {
                Arm a = arms[k < layer.leftEnd ? 0 : 1];
                float dx = x - a.sx, dy = y - a.sy;
                point[0] = a.x + a.co * dx - a.si * dy;
                point[1] = a.y + a.si * dx + a.co * dy;
            } else if (group >= LEG) arms[group % 2].leg(group >= FOOT, x, y);
            else {
                trunk(x, y);
                if (group == SHORT || group == YOKE) {
                    Arm a = arms[x < cx ? 0 : 1];
                    float w =
                            ease((Math.abs(x - cx) - shoulder[0]) / (shoulder[1]-shoulder[0]))
                                    * ease((y - lift[0]) / (lift[1]-lift[0]))
                                    * ease((lift[3] - y) / (lift[3]-lift[2]));
                    point[1] -= w * u * (p[a.b + LIFT] + a.out * p[TWIST] * 15);
                }
                if (group == SKIRT) {
                    float tip = ease((y - cy) / skirt);
                    point[0] +=
                            tip
                                    * u
                                    * (p[SWAY] * .24f
                                            + (p[base(1) + KNEE] - p[base(0) + KNEE]) * .19f);
                    point[1] -= tip * u * .22f * p[base(x < cx ? 0 : 1) + STEP];
                }
            }
            dst[k] = (point[0] - ox) / units;
            dst[k + 1] = (oy - point[1]) / units;
        }
        return dst;
    }
}
