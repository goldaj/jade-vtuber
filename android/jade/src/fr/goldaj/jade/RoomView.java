package fr.goldaj.jade;

import android.content.Context;
import android.content.res.AssetManager;
import android.graphics.*;
import android.os.SystemClock;
import android.view.View;

import org.json.*;

import java.io.*;
import java.util.*;
import java.util.concurrent.*;

/** Native, independent room layer. Only the final selection may install a new bitmap. */
final class RoomView extends View {
    private static final ExecutorService IMAGES = Executors.newSingleThreadExecutor();
    private final Paint brush = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.FILTER_BITMAP_FLAG);
    private static final int COLS = 28, ROWS = 42;
    private final float[] mesh = new float[(COLS + 1) * (ROWS + 1) * 2];
    private final RectF patch = new RectF();
    private final RectF dst = new RectF();
    private final Random rng = new Random(87);
    private final float[] px = new float[64], py = new float[64], speed = new float[64];
    private final AssetManager assets;
    private volatile long generation;
    private Bitmap room, sky;
    private Path pane;
    private String current = "", world = "";
    private boolean motion, active;
    private final HashMap<String, Path> masks = new HashMap<>();
    private boolean bedroom;
    private long started;
    private final Runnable tick = () -> invalidate();

    RoomView(Context c) {
        super(c);
        assets = c.getAssets();
        setBackgroundColor(0xffe6f0e2);
        for (int i = 0; i < px.length; i++) {
            px[i] = rng.nextFloat();
            py[i] = rng.nextFloat();
            speed[i] = .55f + rng.nextFloat();
        }
    }

    private Bitmap bitmap(String name) throws IOException {
        try (InputStream s = assets.open(name)) {
            Bitmap value = BitmapFactory.decodeStream(s);
            if (value == null) throw new IOException(name);
            return value;
        }
    }

    private Path mask(String name) throws IOException, JSONException {
        if (masks.containsKey(name)) return masks.get(name);
        JSONArray polygons =
                new JSONObject(new String(Avatar.read(assets, "windows.json"), "UTF-8"))
                        .getJSONArray(name);
        Path path = new Path();
        for (int n = 0; n < polygons.length(); n++) {
            String[] parts = polygons.getString(n).split(" ");
            for (int i = 0; i < parts.length; ) {
                String entry = parts[i++];
                char cmd = entry.charAt(0);
                if (cmd == 'Z') {
                    path.close();
                    continue;
                }
                float x = Float.parseFloat(entry.substring(1)), y = Float.parseFloat(parts[i++]);
                if (cmd == 'M') path.moveTo(x, y);
                else if (cmd == 'L') path.lineTo(x, y);
                else if (cmd == 'Q')
                    path.quadTo(x, y, Float.parseFloat(parts[i++]), Float.parseFloat(parts[i++]));
                else throw new IOException("tracé");
            }
        }
        Matrix m = new Matrix();
        if (name.equals("bedroom")) {
            m.setScale(1f / 3, 1f / 3);
            m.postTranslate(590, 230);
        } else m.setTranslate(0, 217);
        path.transform(m);
        masks.put(name, path);
        return path;
    }

    static boolean supports(String name) {
        return "bedroom".equals(name)
                || "living".equals(name)
                || "kitchen".equals(name)
                || "dressing".equals(name);
    }

    static String exterior(String name, String sky) {
        return "dressing".equals(name) ? "" : sky;
    }

    void select(String name, String weather, Runnable shown, Runnable error) {
        long request = ++generation;
        if (!supports(name)) {
            error.run();
            return;
        }
        if (name.equals(current) && world.equals(weather)) {
            shown.run();
            return;
        }
        Bitmap background = name.equals(current) ? room : null,
                landscape = weather.equals(world) ? sky : null;
        IMAGES.execute(
                () -> {
                    if (request != generation) return;
                    try {
                        Bitmap next =
                                background != null ? background : bitmap("rooms/" + name + ".webp");
                        if (request != generation) return;
                        Path glass = weather.isEmpty() ? null : mask(name);
                        Bitmap outside =
                                weather.isEmpty()
                                        ? null
                                        : landscape != null
                                                ? landscape
                                                : bitmap("exterior/" + weather + ".webp");
                        post(
                                () -> {
                                    if (request != generation) return;
                                    room = next;
                                    sky = outside;
                                    pane = glass;
                                    current = name;
                                    world = weather;
                                    bedroom = name.equals("bedroom");
                                    if (bedroom) patch.set(590, 230, 860, 800);
                                    else patch.set(0, 217, 180, 775);
                                    started = SystemClock.uptimeMillis();
                                    invalidate();
                                    shown.run();
                                });
                    } catch (IOException
                            | JSONException
                            | RuntimeException
                            | OutOfMemoryError bad) {
                        post(
                                () -> {
                                    if (request == generation) error.run();
                                });
                    }
                });
    }

    // Same cover transform as onDraw, including the vertical crop.
    PointF direction(JSONObject focus, float eyeX, float eyeY) {
        if (room == null || !current.equals(focus.optString("room"))) return null;
        double px = focus.optDouble("x"), py = focus.optDouble("y");
        if (!(px >= 0 && px <= 1 && py >= 0 && py <= 1)) return null;
        float zoom =
                Math.max(
                        getWidth() / (float) room.getWidth(),
                        getHeight() / (float) room.getHeight());
        if (zoom <= 0) return null;
        float width = room.getWidth() * zoom, height = room.getHeight() * zoom;
        float side = (float) (px + ((getWidth() - width) * .5f - eyeX) / width);
        float pitch = (float) ((eyeY - (getHeight() - height) * .38f) / height - py);
        return new PointF(
                Math.max(-1, Math.min(1, side * 3)), Math.max(-7, Math.min(6, pitch * 28)));
    }

    void motion(boolean value) {
        motion = value;
        invalidate();
    }

    void active(boolean value) {
        active = value;
        removeCallbacks(tick);
        if (value) invalidate();
    }

    void shutdown() {
        generation++;
        active(false);
    }

    private void curtains(Canvas canvas, int width, int height, float t) {
        // Move folds in the room layer itself. The day/night light reaches fabric,
        // wood and walls in the same pass, with no rectangular overdraw.
        float wind = (float) (Math.sin(.84 * t) + .31 * Math.sin(t * 1.72));
        int offset = 0;
        for (int j = 0; j <= ROWS; j++) {
            float y = (float) height * j / ROWS;
            float upper = Math.max(0, 1 - Math.abs(y - 465) / 146f);
            float lower = Math.max(0, 1 - Math.abs(y - 793) / 146f);
            float wave = (float) Math.sin(t * 1.3 - y * .017);
            for (int i = 0; i <= COLS; i++) {
                float x = (float) width * i / COLS;
                float fold =
                        Math.max(0, 1 - Math.abs(x - 552) / 54f) * upper
                                + Math.max(0, 1 - Math.abs(x - 540) / 62f) * lower;
                float right = Math.max(0, 1 - Math.abs(x - 832) / 32f) * upper;
                mesh[offset++] = x + (fold - right * .45f) * (wind * 10 + wave * 3);
                mesh[offset++] = y + (fold + right) * wave * 1.65f;
            }
        }
        canvas.drawBitmapMesh(room, COLS, ROWS, mesh, 0, null, 0, brush);
    }

    // Same 28 motes as the web layer. The first twelve drift in the sconce's beam.
    // Oscillation keeps them in the picture without spawning or recycling visible dots.
    private void dressingDust(Canvas c, int w, int h, double t) {
        brush.setColor(0xfffff8d6);
        for (int i = 0; i < 28; i++) {
            double phase = i * 2.39996;
            double x = i < 12 ? .075 + (i * 37 % 100) * .0025 : .08 + (i * 53 % 100) * .0084;
            double y = i < 12 ? .36 + (i * 61 % 100) * .0023 : .14 + (i * 41 % 100) * .0068;
            float cx = (float) (w * (x + .035 * Math.sin(.27 * t + phase)));
            float cy = (float) (h * (y + .026 * Math.sin(.22 * t + phase * .73)));
            float r = (1.3f + (i * 13 % 21) / 10f) * w / 864f;
            double pulse = .5 + .5 * Math.sin(.68 * t + phase);
            int alpha = (int) (255 * (.25 + .65 * pulse * pulse));
            brush.setAlpha(alpha / 3);
            c.drawCircle(cx, cy, r * 2.1f, brush);
            brush.setAlpha(alpha);
            c.drawCircle(cx, cy, r, brush);
        }
    }

    @Override
    protected void onDraw(Canvas c) {
        super.onDraw(c);
        if (room == null) return;
        long ms = SystemClock.uptimeMillis();
        float t = motion ? (ms % 360000L) * .001f : 0;
        int w = room.getWidth(), h = room.getHeight();
        float zoom = Math.max(getWidth() / (float) w, getHeight() / (float) h);
        c.save();
        c.translate((getWidth() - w * zoom) / 2, (getHeight() - h * zoom) * .38f);
        c.scale(zoom, zoom);
        brush.setColor(Color.WHITE);
        if (motion && bedroom) curtains(c, w, h, t);
        else c.drawBitmap(room, 0, 0, brush);
        boolean night = world.endsWith("/night"),
                storm = world.contains("/storm/"),
                snow = world.contains("/snow/"),
                wet = storm || world.contains("/rain/"),
                sun = world.isEmpty() || world.contains("/clear/");
        if (!world.isEmpty()) {
            int tint =
                    night
                            ? 0x68302153
                            : world.endsWith("/dusk")
                                    ? 0x39d64834
                                    : world.endsWith("/dawn")
                                            ? 0x33f89174
                                            : storm
                                                    ? 0x55223953
                                                    : wet || snow || !sun ? 0x342c425f : 0;
            if (tint != 0) c.drawColor(tint);
        }
        if (sky != null) {
            c.save();
            c.clipPath(pane);
            float x = patch.left + (bedroom ? -28 : -56) + 4 * (float) Math.sin(t * .53f);
            dst.set(x, patch.top - 6, x + 320, patch.bottom + 8);
            brush.setColor(Color.WHITE);
            c.drawBitmap(sky, null, dst, brush);
            c.translate(patch.left, patch.top);
            if (snow || wet) {
                brush.setColor(snow ? 0xdaf8faff : 0x9fe0f0ff);
                brush.setStrokeWidth(1.7f);
                for (int i = 0; i < px.length; i++) {
                    float y = (py[i] * 650 + t * speed[i] * (snow ? 42 : 420)) % 650 - 32;
                    float left =
                            px[i] * 310
                                    - 20
                                    + (snow ? 14 * (float) Math.sin(t * speed[i] + i) : -y * .09f);
                    if (snow) c.drawCircle(left, y, 1 + speed[i], brush);
                    else c.drawLine(left, y, left - 3, y + 17 * speed[i], brush);
                }
            } else if (sun) {
                brush.setColor(night ? 0xcfffe8a1 : 0xbcfff0cc);
                for (int i = 0; i < 11; i++) {
                    float left = px[i] * 260 + 22 * (float) Math.sin(i + t * .48);
                    float y =
                            night
                                    ? py[i] * 540 + 8 * (float) Math.cos(i + t * .6)
                                    : (py[i] * 610 + 18 * speed[i] * t) % 610 - 20;
                    brush.setAlpha((int) (100 + 93 * Math.cos(t * speed[i] + i)));
                    c.drawCircle(left, y, 1 + speed[i], brush);
                }
            }
            c.restore();
            if (storm && motion && t % 13.7 < .15) c.drawColor(0x33fcffff);
        }
        if (motion && current.equals("dressing")) {
            dressingDust(c, w, h, (ms - started) * .001);
        } else if (motion) {
            float sway = (float) Math.sin(t * .85) + .3f * (float) Math.sin(t * 1.72);
            int light = night ? 0x0affc36c : sun ? 0x10fff8cd : 0x08d3e8fa;
            brush.setColor(light);
            c.drawOval(60 + 18 * sway, h * .60f, w + 21 * sway, h * .94f, brush);
            brush.setColor(0x4cfff8d6);
            for (int i = 0; i < 21; i++) {
                float xx = px[i] * w + 12 * (float) Math.cos(i + t * .35),
                        yy = (py[i] * h + t * speed[i] * 7) % h;
                brush.setAlpha((int) (57 + 48 * Math.cos(t * speed[i] + i)));
                c.drawCircle(xx, yy, speed[i] * 1.65f, brush);
            }
        }
        c.restore();
        float reveal = 1 - (ms - started) / 250f;
        if (motion && reveal > 0) c.drawColor(Color.argb((int) (62 * reveal), 250, 247, 233));
        removeCallbacks(tick);
        if (active && motion && isShown()) postDelayed(tick, 42);
    }
}
