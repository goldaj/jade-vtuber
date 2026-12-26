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
    private boolean prepared, moving;
    private static final int COLUMNS = 5;
    private final int palmSize;
    private final short[] handIndices;
    private final ArrayList<Integer> restCuffs = new ArrayList<>();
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
        final float[] rect, scale, pivot, edge;
        final float rootWidth;
        final float[][] strips;

        Hand(JSONObject o) throws JSONException {
            rect = values(o.getJSONArray("rect"));
            pivot = values(o.getJSONArray("pivot"));
            scale = values(o.getJSONArray("scale"));
            strips = o.has("strips") ? rows(o.getJSONArray("strips")) : null;
            edge = strips == null ? null : values(o.getJSONArray("edge"));
            rootWidth = (float) o.optDouble("rootWidth", 0);
        }
    }

    private final class Panel {
        final int slot, src, part, rank;
        final float[] verts, uv;
        final short[] triangles, covered;
        final float[][] rows;
        final Arm arm;
        final int offset, leftEnd, rightEnd;
        final float[] roll, crown;
        final float seat, drape;
        final float[] surface;

        Panel(Arm a, int slot) {
            arm = a;
            this.slot = slot;
            src = a.skin;
            part = PALM;
            rank = 20;
            offset = leftEnd = rightEnd = 0;
            roll = crown = null;
            seat = drape = 0;
            surface = null;
            verts = new float[palmSize];
            uv = new float[palmSize];
            rows = null;
            covered = null;
            triangles = handIndices;
        }

        Panel(Arm a, JSONObject data, int i) throws JSONException {
            arm = a;
            src = a == null ? i : index(data.getString("src"));
            slot = a == null ? i : index(data.getString("slot"));
            rank = data.optInt("rank", 0);
            if (input.uv(src).length != data.getInt("count") * 2)
                throw new IllegalArgumentException("Changed vertex count");
            offset = data.optInt("elbowOffset", 0);
            seat = (float) data.optDouble("seat", 0);
            drape = (float) data.optDouble("drape", 0);
            roll = data.has("roll") ? values(data.getJSONArray("roll")) : null;
            crown = data.has("crown") ? values(data.getJSONArray("crown")) : null;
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
            // Deform the original triangles before interpolating any cut edges.
            surface =
                    a != null && a.articulate && seat > 0 && rows != null
                            ? new float[input.uv(src).length]
                            : null;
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
        final float knee, ankle, toeX, toeY, wristWidth;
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
        final boolean articulate;
        float unitX, unitY, inside, flex, roll, recede, lag;
        boolean replace, covered, capped;

        Arm(JSONObject a, JSONObject leg) throws JSONException {
            s = side(a.getString("side"));
            b = base(s);
            out = a.getInt("out");
            articulate = a.optBoolean("articulate", false);
            skin = index(a.getString("skin"));
            palm = index(a.getString("palm"));
            wristWidth = (float) a.optDouble("wristWidth", 0);
            JSONArray cuffs = a.optJSONArray("seatAtRest");
            if (cuffs != null)
                for (int i = 0; i < cuffs.length(); i++) restCuffs.add(index(cuffs.getString(i)));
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
                p[b + ARM] = (p[LEAN] - upper / RAD) * out;
                p[b + FORE] = (p[LEAN] - fore / RAD) * out;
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
            if (articulate) {
                float dv = (float) Math.max(.001, Math.hypot(dx, dy));
                float delta = fore - upper;
                unitX = dx / dv;
                unitY = dy / dv;
                inside = Math.min(1, Math.max(-1, -delta / .75f));
                flex = ease(Math.abs(delta) / 1.86f);
                roll = Math.max(-1.14f, Math.min(1.14f, delta));
                recede = ease((1 - scale) / .62f);
                lag = -out * player.sleeve[s];
            }
            bend = -out * p[b + WRIST] * RAD * (1 - .41f * recede);
            turn = p[b + TURN];
            Hand h = hands.get(player.hands[s]);
            replace = h != null && turn >= .5f;
            if (replace) {
                double theta = Math.atan2(ax, -ay);
                if (h.strips != null) flexHand(h, panels[palm], theta);
                else hand(h, panels[palm], theta + bend);
            }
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

        // The wrist stays aligned with the garment while the fingers turn.
        void flexHand(Hand h, Panel panel, double angle) {
            float edge = 1 - ease(2 * turn - 1);
            float fit = wristWidth / (h.scale[0] * h.rootWidth);
            float hinge = .39f * wristWidth;
            float x0 = wristX + hinge * (float) Math.sin(angle);
            float y0 = wristY - hinge * (float) Math.cos(angle);
            for (int j = 0; j < h.strips.length; j++) {
                float[] row = h.strips[j];
                float w = row[1];
                float rise = row[0] * mix(1, h.edge[1], edge * w) * (1 - .35f * recede);
                float span = mix(fit, mix(1, h.edge[2], edge), w);
                float roll = h.edge[0] * edge * w * Math.max(0, rise - hinge * .5f);
                double theta = angle + bend * w;
                float c = (float) Math.cos(theta), d = (float) Math.sin(theta);
                float x = x0 + (rise - hinge) * d;
                float y = y0 - (rise - hinge) * c;
                for (int t = 0; t < COLUMNS; t++) {
                    int k = 2 * (j * COLUMNS + t);
                    float f = t / (float) (COLUMNS - 1);
                    float lateral = -out * (mix(row[2], row[5], f) * span + roll);
                    panel.verts[k] = (x + lateral * c - ox) / units;
                    panel.verts[k + 1] = (oy - y - lateral * d) / units;
                    panel.uv[k] = mix(row[3], row[6], f);
                    panel.uv[k + 1] = mix(row[4], row[7], f);
                }
            }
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

        // Bend the two overlapping panels in one local frame. Only the rest
        // of a deep flexion uses the front/back ordering. Apply projection last.
        void shapeElbow(Panel layer, boolean top, float dx, float dy) {
            float bx = top ? ex - sx : 0, by = top ? ey - sy : 0, r = layer.seat;
            float xx = (dx - bx) / r, yy = (dy - by) / r;
            float along = xx * unitX + yy * unitY, lateral = xx * unitY - yy * unitX;
            if ((along <= -2.8f && top) || (flex == 0 && scale == 1 && lag == 0)) {
                point[0] = dx;
                point[1] = dy;
                return;
            }
            if (along >= 2.8f && !top) {
                float shift = r * along * (1 - scale);
                point[0] = dx - unitX * shift;
                point[1] = dy - unitY * shift;
                return;
            }
            float cloth = layer.drape, h = along, w = lateral;
            if (Math.abs(along) < 2.8f) {
                float side = inside * lateral, inner = ease(.5f + .5f * side);
                float load = flex * ease(1 - Math.abs(along) / 1.65f);
                w -= load * (.10f * lateral + .05f * inside) * (1 - .58f * cloth);
                if (cloth != 0) {
                    float bias = Math.abs(along) - .33f * side - .11f * lag * inside;
                    float crease = ease(1 - Math.abs(bias - .55f) / .62f);
                    float ridge = ease(1 - Math.abs(bias - 1.19f) / .65f);
                    float pull =
                            flex
                                    * cloth
                                    * (.18f + .82f * inner)
                                    * ease((2.8f - Math.abs(along)) / .72f);
                    w += inside * pull * (.095f * ridge - .109f * crease);
                    h += pull * along * (.053f * crease - .027f * ridge);
                    w += .085f * cloth * lag * ease(1 - Math.abs(along - 1.36f) / 1.30f);
                }
            }
            float span = Math.min(2.8f, 1.73f + .89f * Math.max(0, Math.abs(lateral) - .88f));
            float turnWeight = ease(.5f + .5f * along / span);
            float arc = roll * (1 - (.22f + .46f * (1 - scale)) * cloth);
            float theta = arc * (turnWeight - (top ? 0 : 1));
            float c = (float) Math.cos(theta), d = (float) Math.sin(theta);
            float axial = d * w + c * h, width = c * w - d * h;
            if (!top) {
                if (axial > 0) axial *= scale;
            } else if (along > -1.65f && scale < 1) {
                float ca = (float) Math.cos(arc), sa = (float) Math.sin(arc);
                float projection =
                        Math.max(0, ca * axial - sa * width)
                                * (1 - scale)
                                * ease((along + 1.65f) / .8f);
                axial -= ca * projection;
                width += sa * projection;
            }
            point[0] = bx + r * (unitX * axial + unitY * width);
            point[1] = by + r * (unitY * axial - unitX * width);
        }

        float[] segment(Panel layer) {
            if (layer.part == PALM) return layer.verts;
            float[] dst = layer.surface == null ? layer.verts : layer.surface;
            map(input.vertices(layer.src), layer.surface == null ? layer.rows : null, dst);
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
                if (top && layer.seat != 0 && !articulate) {
                    float rx = dx - (ex - sx), ry = dy - (ey - sy);
                    float fold = .365f * conform * ease(.52f + ry / (1.87f * layer.seat));
                    dx -= fold * rx;
                    dy -= fold * ry;
                }
                if (articulate && layer.seat > 0) {
                    shapeElbow(layer, top, dx, dy);
                    dx = point[0];
                    dy = point[1];
                } else if (edge) {
                    float roll = ease(2 * turn) * ease(dy / (u * 9));
                    float center = vx * dy / vy;
                    dx = mix(dx, center * .68f + dx * .65f, roll);
                    float depth = 1 - .36f * recede * ease(dy / (u * 9));
                    dy *= (1 - .29f * roll) * depth;
                    dx -= center * .68f * roll * (1 - depth);
                } else if (!top) {
                    float h = Math.max(0, dx * vx + dy * vy) * shrink;
                    dx -= vx * h;
                    dy -= vy * h;
                }
                float ca = c, sa = d;
                if (articulate && top) {
                    float span = ey - sy;
                    if (layer.drape != 0) {
                        float spread = (float) Math.abs(Math.sin(upper - p[LEAN] * RAD));
                        float load =
                                layer.drape * spread * ease(1 - Math.abs(dy / span - .26f) / .26f);
                        float inner = ease(.55f - 3 * out * dx / span);
                        dx += out * load * span * (.027f * inner - .011f);
                        dy += load * span * (.032f * inner - .009f);
                    }
                    float weight = ease((dy + .39f * out * dx + .21f * span) / (.52f * span));
                    if (weight != 1) {
                        float angle = mix(p[LEAN] * RAD, upper, .22f + .78f * weight);
                        ca = (float) Math.cos(angle);
                        sa = (float) Math.sin(angle);
                    }
                }
                dst[k] = (tx + ca * dx - sa * dy - ox) / units;
                dst[k + 1] = (oy - ty - sa * dx - ca * dy) / units;
            }
            if (layer.surface != null) map(dst, layer.rows, layer.verts);
            return layer.verts;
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
        int rowCount = 0;
        for (Hand h : hands.values()) {
            int count = h.strips == null ? 2 : h.strips.length;
            if (rowCount != 0 && rowCount != count)
                throw new IllegalArgumentException("Incompatible hand topology");
            rowCount = count;
        }
        palmSize = rowCount > 2 ? 2 * COLUMNS * rowCount : 8;
        if (rowCount <= 2) handIndices = new short[] {0, 2, 1, 0, 3, 2};
        else {
            handIndices = new short[(rowCount - 1) * (COLUMNS - 1) * 6];
            for (int r = 0, pos = 0; r < rowCount - 1; r++) {
                for (int j = 0; j < COLUMNS - 1; j++) {
                    int k = r * COLUMNS + j, next = k + COLUMNS;
                    handIndices[pos++] = (short) k;
                    handIndices[pos++] = (short) (k + 1);
                    handIndices[pos++] = (short) next;
                    handIndices[pos++] = (short) next;
                    handIndices[pos++] = (short) (k + 1);
                    handIndices[pos++] = (short) (next + 1);
                }
            }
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
        enabled = moving = player.tick(now, speaking, tight);
    }

    public int[] ranks() {
        int[] source = input.order();
        if (!prepared) {
            enabled = moving || arms[0].any(restCuffs);
            if (!enabled) return source;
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
        if (sizing || layer.covered == null) return layer.triangles;
        boolean underSleeves =
                layer.part == WINGS
                        ? arms[0].covered && arms[1].covered
                        : (layer.part == UPPER ? layer.arm.capped : layer.arm.covered);
        return underSleeves ? layer.covered : layer.triangles;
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
                float f = layer.roll == null ? 1 : layer.roll[k / 2];
                float angle = mix(p[LEAN] * RAD, a.upper, f);
                float co = (float) Math.cos(angle), si = (float) Math.sin(angle);
                float spread = (float) Math.sin(a.upper - p[LEAN] * RAD);
                float crown = layer.crown == null ? 0 : layer.crown[k / 2] * spread * spread;
                point[0] = a.x + co * dx - si * dy + a.out * crown * .23f;
                point[1] = a.y + si * dx + co * dy - crown;
                if (f < 1) {
                    float w =
                            ease((Math.abs(x - cx) - shoulder[0]) / (shoulder[1] - shoulder[0]))
                                    * ease((y - lift[0]) / (lift[1] - lift[0]));
                    point[1] += (1 - f) * (1 - w) * u * (p[a.b + LIFT] + a.out * p[TWIST] * 15);
                }
            } else if (group >= LEG) arms[group % 2].leg(group >= FOOT, x, y);
            else {
                trunk(x, y);
                if (group == SHORT || group == YOKE || group == SKIRT) {
                    Arm a = arms[x < cx ? 0 : 1];
                    float w =
                            ease((Math.abs(x - cx) - shoulder[0]) / (shoulder[1] - shoulder[0]))
                                    * ease((y - lift[0]) / (lift[1] - lift[0]))
                                    * ease((lift[3] - y) / (lift[3] - lift[2]));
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
