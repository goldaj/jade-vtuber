package fr.goldaj.jade;

import static android.opengl.EGL14.*;
import static android.opengl.GLES20.*;

import android.content.res.AssetManager;
import android.graphics.*;
import android.opengl.*;
import android.os.*;
import android.view.*;

import com.live2d.sdk.cubism.framework.CubismFramework;
import com.live2d.sdk.cubism.framework.math.CubismMatrix44;
import com.live2d.sdk.cubism.framework.model.CubismModel;
import com.live2d.sdk.cubism.framework.model.CubismUserModel;
import com.live2d.sdk.cubism.framework.model.JadeDressView;
import com.live2d.sdk.cubism.framework.model.JadeJointView;
import com.live2d.sdk.cubism.framework.motion.CubismMotion;
import com.live2d.sdk.cubism.framework.physics.CubismPhysics;
import com.live2d.sdk.cubism.framework.rendering.android.CubismRendererAndroid;

import org.json.*;
import org.vtubephysicslab.gesture.MotionPlayer;

import java.io.*;
import java.util.*;

/** One EGL owner. Neither room switches, keyboard insets nor a tab change load the rig. */
final class Avatar extends TextureView implements TextureView.SurfaceTextureListener {
    private static final HandlerThread ENGINE = new HandlerThread("jade-cubism");

    static {
        ENGINE.start();
    }

    private final Handler gl = new Handler(ENGINE.getLooper());
    private final AssetManager assets;
    private EGLDisplay display;
    private EGLContext context;
    private EGLSurface surface;
    private Rig rig;
    private final String cozyMotion;
    private long last;
    private int width, height;
    private boolean running;
    private volatile boolean small, floral, closed;
    private int outfit;
    private Garments garments = Garments.preset("green"), temporary;
    private volatile boolean hasOutfits;
    volatile boolean hasDressing;
    volatile String shoes = "auto", decoration = "auto";
    volatile java.util.List<String> jewels = Garments.jewelry("auto");
    volatile Dressing.Look presented;
    volatile Runnable onLook;
    volatile Dressing.Frame fitting;
    private volatile String outfitMoc;
    private volatile LocalPage localPage;

    private static final class LocalPage {
        final LocalOutfit offer;
        final byte[] png;
        final Runnable failed;

        LocalPage(LocalOutfit offer, byte[] png, Runnable failed) {
            this.offer = offer;
            this.png = png;
            this.failed = failed;
        }
    }
    private volatile float scale = 1, dx, dy, gazeX, gazeY, mouth;
    volatile PhoneShake.Impulse impulse;
    private volatile SceneInertia.Drag dragMotion;
    private final SceneInertia inertia = new SceneInertia();
    private final float maxTravel;
    private String selected;
    private final java.util.function.Consumer<String> status;
    final BodyMotion motion = new BodyMotion();
    private final BodyMotion.Sample cues = new BodyMotion.Sample();
    volatile float eyesX, eyesY;
    private static final int FRAME_MS = 34;
    private final Runnable frame = this::drawFrame;

    Avatar(JadeActivity activity, String name, java.util.function.Consumer<String> status) {
        super(activity);
        this.status = status;
        cozyMotion =
                LocalOutfit.cozyMotion(DeviceAccess.prefs(activity).getString("dynamicMode", null));
        maxTravel = activity.ui.dp(82);
        selected = name;
        assets = activity.getApplicationContext().getAssets();
        setOpaque(false);
        setSurfaceTextureListener(this);
        setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);
    }

    static byte[] read(AssetManager assets, String file) throws IOException {
        try (InputStream input = assets.open(file);
                ByteArrayOutputStream data = new ByteArrayOutputStream()) {
            byte[] buf = new byte[32768];
            int n;
            while ((n = input.read(buf)) != -1) data.write(buf, 0, n);
            return data.toByteArray();
        }
    }

    private volatile float seat;
    volatile boolean hasJoints;
    volatile boolean phrase;
    private volatile long jointSequence;

    void voice(boolean audible) {
        phrase = audible;
    }

    void interruptGesture(boolean immediately) {
        jointSequence++;
        phrase = false;
        gl.post(
                () -> {
                    if (rig != null && rig.joints != null)
                        rig.joints.rig.player.stop(SystemClock.uptimeMillis(), immediately);
                });
    }

    void perform(
            String value, String side, boolean hold, java.util.function.Consumer<String> receipt) {
        final long submitted = SystemClock.uptimeMillis(), revision = jointSequence;
        gl.post(
                () -> {
                    long now = SystemClock.uptimeMillis();
                    if (revision != jointSequence
                            || !running
                            || rig == null
                            || rig.joints == null
                            || closed
                            || now - submitted > 1500) {
                        post(() -> receipt.accept("unavailable"));
                        return;
                    }
                    boolean flip =
                            side.equals("auto")
                                    && java.util.concurrent.ThreadLocalRandom.current()
                                            .nextBoolean();
                    boolean ok =
                            rig.joints.rig.player.start(
                                    value,
                                    side,
                                    now,
                                    flip,
                                    hold,
                                    state -> post(() -> receipt.accept(state)));
                    post(() -> receipt.accept(ok ? "accepted" : "unavailable"));
                });
    }

    void restoreStanding() {
        seat = 0;
    }

    void select(String name) {
        gl.post(
                () -> {
                    if (!selected.equals(name)) {
                        dragMotion = null;
                        impulse = null;
                        inertia.reset();
                        motion.interrupt();
                        selected = name;
                        if (surface != null) load();
                    }
                });
    }

    void small(boolean on) {
        small = on;
    }

    void hair(boolean bob) {
        floral = bob;
    }

    void outfit(Garments selection) {
        int next = R21Outfits.index(selection.outfit);
        if (next < 0) return;
        gl.post(() -> {
            if (closed) return;
            localPage = null;
            if (rig != null) rig.dropLocal();
            outfit = next;
            garments = selection;
            temporary = null;
        });
    }

    String outfitMoc() {
        return hasOutfits ? outfitMoc : null;
    }

    void updateLocal(Garments selection) {
        gl.post(() -> {
            if (!closed && localPage != null) temporary = selection;
        });
    }

    void localOutfit(LocalOutfit offer, byte[] png, Garments selection, Runnable failed) {
        gl.post(() -> {
            if (closed) return;

            temporary = selection;
            localPage = new LocalPage(offer, png, failed);
        });
    }

    boolean hasOutfits() {
        return hasOutfits;
    }

    void speak(float value) {
        mouth = Math.min(1, Math.max(0, value));
    }

    void look(float x, float y) {
        gazeX = x;
        gazeY = y;
    }

    private static float shift(float delta, float anchor, float size) {
        // At an edge allow a bounce inward only, without snapping a user crop.
        return Math.max(
                Math.min(0, .06f * size - anchor),
                Math.min(delta, Math.max(0, .94f * size - anchor)));
    }

    void position(float x, float y, float zoom) {
        dx = x;
        dy = y;
        scale = zoom;
    }

    void dragBy(float x, float y, long elapsed, long time) {
        dragMotion = x != 0 || y != 0 ? new SceneInertia.Drag(x, y, elapsed, time) : null;
    }

    void clearDrag() {
        dragMotion = null;
        gl.post(inertia::reset);
    }

    void intent(String id) {
        gl.post(
                () -> {
                    if (rig != null) rig.play(id);
                });
    }

    void animate(boolean on) {
        gl.post(
                () -> {
                    running = on;

                    gl.removeCallbacks(frame);
                    if (on && rig != null) gl.post(frame);
                });
    }

    void close() {
        closed = true;
        localPage = null;
        gl.post(
                () -> {
                    running = false;
                    release();
                });
    }

    private void state(String value) {
        post(
                () -> {
                    if (!closed) status.accept(value);
                });
    }

    @Override
    public void onSurfaceTextureAvailable(SurfaceTexture t, int w, int h) {
        gl.post(
                () -> {
                    if (closed) return;
                    try {
                        width = w;
                        height = h;
                        display = eglGetDisplay(EGL_DEFAULT_DISPLAY);
                        if (!eglInitialize(display, null, 0, null, 0))
                            throw new IllegalStateException();
                        int[] attr = {
                            EGL_RED_SIZE,
                            8,
                            EGL_GREEN_SIZE,
                            8,
                            EGL_BLUE_SIZE,
                            8,
                            EGL_ALPHA_SIZE,
                            8,
                            EGL_RENDERABLE_TYPE,
                            EGL_OPENGL_ES2_BIT,
                            EGL_SURFACE_TYPE,
                            EGL_WINDOW_BIT,
                            EGL_NONE
                        };
                        EGLConfig[] configs = new EGLConfig[1];
                        int[] count = new int[1];
                        if (!eglChooseConfig(display, attr, 0, configs, 0, 1, count, 0)
                                || count[0] == 0) throw new IllegalStateException();
                        context =
                                eglCreateContext(
                                        display,
                                        configs[0],
                                        EGL_NO_CONTEXT,
                                        new int[] {EGL_CONTEXT_CLIENT_VERSION, 2, EGL_NONE},
                                        0);
                        surface =
                                eglCreateWindowSurface(
                                        display, configs[0], t, new int[] {EGL_NONE}, 0);
                        if (!eglMakeCurrent(display, surface, surface, context))
                            throw new IllegalStateException();
                        if (!CubismFramework.isInitialized()) {
                            AssetManager app = assets;
                            CubismFramework.Option opt = new CubismFramework.Option();
                            opt.loadFileFunction =
                                    file -> {
                                        try {
                                            return read(app, file);
                                        } catch (IOException e) {
                                            return null;
                                        }
                                    };
                            CubismFramework.startUp(opt);
                            CubismFramework.initialize();
                        }
                        load();
                    } catch (RuntimeException | LinkageError failure) {
                        android.util.Log.e("JadeScene", "Initialisation de Cubism", failure);
                        state("Rendu 2D indisponible sur cet appareil.");
                        release();
                    }
                });
    }

    private void load() {
        gl.removeCallbacks(frame);

        if (rig != null) {
            rig.free();
            rig = null;
        }
        hasOutfits = false;
        hasDressing = false;
        hasJoints = false;
        presented = null;
        outfitMoc = null;
        state("Préparation de Jade…");
        Rig next = new Rig();
        try {
            next.open(selected);
            rig = next;
            hasJoints = next.joints != null;
            outfitMoc = next.mocHash;
            hasOutfits = next.outfitIndex >= 0;
            hasDressing = hasOutfits && next.dress != null && next.dress.compatible;
            last = 0;
            if (running) gl.post(frame);
            state("");
        } catch (Exception | LinkageError | OutOfMemoryError failure) {
            next.free();
            android.util.Log.e("JadeScene", "Lecture du modèle", failure);
            state("Le modèle n’a pas pu être affiché. Change de modèle dans Config.");
        }
    }

    @Override
    public void onSurfaceTextureSizeChanged(SurfaceTexture t, int w, int h) {
        gl.post(
                () -> {
                    width = w;
                    height = h;
                    if (rig != null) rig.setRenderTargetSize(w, h);

                });
    }

    @Override
    public void onSurfaceTextureUpdated(SurfaceTexture t) {}

    @Override
    public boolean onSurfaceTextureDestroyed(SurfaceTexture t) {
        gl.post(
                () -> {
                    release();
                    t.release();
                });
        return false;
    }

    private void release() {
        gl.removeCallbacks(frame);
        if (display == null) return;

        if (rig != null) {
            rig.free();
            rig = null;
        }
        if (surface != null && surface != EGL_NO_SURFACE) CubismRendererAndroid.staticRelease();
        eglMakeCurrent(display, EGL_NO_SURFACE, EGL_NO_SURFACE, EGL_NO_CONTEXT);
        if (surface != null) eglDestroySurface(display, surface);
        if (context != null) eglDestroyContext(display, context);
        eglTerminate(display);
        eglReleaseThread();
        display = null;
        surface = null;
        context = null;
    }

    private void drawFrame() {
        if (!running || rig == null || closed || surface == null) return;
        long now = SystemClock.uptimeMillis();
        try {
            float dt = last == 0 ? 1f / 30 : Math.min(.08f, (now - last) * .001f);
            if ((last == 0 || now - last > 1000) && rig.dress != null) rig.dress.torsoMotion.reset();
            last = now;
            glViewport(0, 0, width, height);
            glClearColor(0, 0, 0, 0);
            glClear(GL_COLOR_BUFFER_BIT);
            rig.paint(dt, now);
            if (!eglSwapBuffers(display, surface)) return;
            if (presented != rig.frameLook) {
                presented = rig.frameLook;
                if (onLook != null) post(onLook);
            }
            int ms = small ? 65 : FRAME_MS;
            gl.postDelayed(frame, Math.max(4, ms + now - SystemClock.uptimeMillis()));
        } catch (RuntimeException | LinkageError failure) {
            android.util.Log.e("JadeScene", "Dessin du modèle", failure);
            state("Le rendu s’est interrompu. Relance la scène.");
        }
    }

    private final class Rig extends CubismUserModel {
        private final int[] extra = new int[1];
        private String mocHash;
        private Dressing.Look frameLook;
        private LocalPage bound;
        private final HashMap<String, CubismMotion[]> motions = new HashMap<>();
        private final CubismMatrix44 matrix = CubismMatrix44.create();
        private int[] textures;
        private CubismPhysics hairSkirt, textile;
        private boolean settle;
        private int weight = -1, breath = -1;
        private int hair, mouthOpen, eyeLX, eyeRX, eyeX, eyeY, tilt, body;
        private int outfitIndex = -1, decorationIndex = -1;
        private JadeDressView dress;
        private JadeJointView joints;
        private final int[] handAtlas = new int[1];
        private final int[] wisps = new int[6];
        private int yaw, pitch, lean, roll, arms;
        private float openness, eyeTargetX, eyeTargetY;
        private boolean next;
        private float phase, offset;

        private int index(String key) {
            return model.getParameterIndex(CubismFramework.getIdManager().getId(key));
        }

        // Fade only the small overlap at each wrist once, before GL upload.
        private void blendWrists(Bitmap image, JSONObject layout) throws JSONException {
            Canvas mask = new Canvas(image);
            Paint paint = new Paint();
            paint.setXfermode(new PorterDuffXfermode(PorterDuff.Mode.DST_IN));
            for (Iterator<String> it = layout.keys(); it.hasNext(); ) {
                JSONObject hand = layout.getJSONObject(it.next());
                JSONArray edge = hand.optJSONArray("blend");
                if (edge == null) continue;
                JSONArray r = hand.getJSONArray("rect");
                paint.setShader(
                        new LinearGradient(
                                (float) edge.getDouble(0),
                                (float) edge.getDouble(1),
                                (float) edge.getDouble(2),
                                (float) edge.getDouble(3),
                                0x00ffffff,
                                0xffffffff,
                                Shader.TileMode.CLAMP));
                mask.drawRect(r.getInt(0), r.getInt(1), r.getInt(2), r.getInt(3), paint);
            }
            mask.setBitmap(null);
        }

        void open(String id) throws IOException, JSONException {
            next = id.equals("next");
            String root = "models/" + id + "/";
            JSONObject files =
                    new JSONObject(new String(read(assets, root + "Jade.model3.json"), "UTF-8"))
                            .getJSONObject("FileReferences");
            byte[] binary = read(assets, root + files.getString("Moc"));
            if (next) mocHash = LocalOutfit.sha(binary);
            loadModel(binary, true);
            if (model == null) throw new IOException("MOC");
            // setupRenderer retains this lightweight view. Keep the original
            // model as the sole update target and the one freed by delete().
            CubismModel owner = model;
            JSONObject handLayout = null;
            try {
                if (next) {
                    dress = new JadeDressView(owner, files.getJSONArray("Textures").length());
                    if (dress.compatible) {
                        model = dress;
                        try {
                            JSONObject data =
                                    new JSONObject(
                                            new String(read(assets, "r21-joints.json"), "UTF-8"));
                            if (mocHash.equals(data.getString("export"))) {
                                handLayout = data.getJSONObject("hands");
                                joints =
                                        new JadeJointView(
                                                dress,
                                                data,
                                                files.getJSONArray("Textures").length() + 1);
                                model = joints;
                            }
                        } catch (Exception failure) {
                            android.util.Log.w("JadeScene", "Articulations indisponibles", failure);
                        }
                        if (joints != null) {
                            try {
                                JSONObject profile =
                                        new JSONObject(new String(read(assets, "r21-hair.json"), "UTF-8"));
                                if (mocHash.equals(profile.getString("export"))) joints.bindHair(profile);
                            } catch (Exception failure) {
                                android.util.Log.w("JadeScene", "Mèches indisponibles", failure);
                            }
                        }
                    }
                }
                setupRenderer(CubismRendererAndroid.create(width, height));
                if (joints != null) joints.allocated();
            } finally {
                model = owner;
            }
            CubismRendererAndroid renderer = getRenderer();
            renderer.isPremultipliedAlpha(true);
            JSONArray atlas = files.getJSONArray("Textures");
            textures = new int[atlas.length()];
            int[] limit = new int[1];
            glGetIntegerv(GL_MAX_TEXTURE_SIZE, limit, 0);
            glGenTextures(textures.length, textures, 0);
            for (int i = 0; i < textures.length; i++) {
                BitmapFactory.Options opts = new BitmapFactory.Options();
                opts.inScaled = false;
                // The 4096 sheets contain mostly transparent padding. Preserve
                // the smaller hair atlas and avoid exceeding the device GPU limit.
                opts.inJustDecodeBounds = true;
                String asset = root + atlas.getString(i);
                try (InputStream input = assets.open(asset)) {
                    BitmapFactory.decodeStream(input, null, opts);
                }
                opts.inJustDecodeBounds = false;
                int maximum = Math.max(1024, Math.min(2048, limit[0]));
                opts.inSampleSize = 1;
                while (Math.max(opts.outWidth, opts.outHeight) / opts.inSampleSize > maximum)
                    opts.inSampleSize *= 2;
                Bitmap image;
                try (InputStream input = assets.open(asset)) {
                    image = BitmapFactory.decodeStream(input, null, opts);
                }
                if (image == null) throw new IOException("texture");
                upload(textures[i], image);
                renderer.bindTexture(i, textures[i]);
            }
            if (joints != null) {
                try (InputStream input = assets.open("r21-hands.png")) {
                    glGenTextures(1, handAtlas, 0);
                    if (handAtlas[0] == 0) throw new IOException("Missing hand atlas slot");
                    BitmapFactory.Options opts = new BitmapFactory.Options();
                    opts.inMutable = true;
                    Bitmap image = BitmapFactory.decodeStream(input, null, opts);
                    if (image == null) throw new IOException("Invalid hand atlas");
                    blendWrists(image, handLayout);
                    upload(handAtlas[0], image);
                    renderer.bindTexture(joints.rig.atlas, handAtlas[0]);
                    String[] ids = {
                        "LockL", "LockR", "BangCenterL", "BangCenterR", "BackTips", "Ahoge"
                    };
                    for (int i = 0; i < ids.length; i++) wisps[i] = index("ParamJadeHair" + ids[i]);
                } catch (IOException failure) {
                    android.util.Log.w("JadeScene", "Mains indisponibles", failure);
                    joints = null;
                }
            }
            if (next) {
                // All groups share this model. Only the textile solver uses a fixed 60 Hz step.
                loadPhysics(read(assets, "garments/body.physics3.json"));
                hairSkirt = CubismPhysics.create(read(assets, "garments/hair-skirt.physics3.json"));
                textile =
                        CubismPhysics.create(
                                read(assets, "garments/" + cozyMotion + ".physics3.json"));
                settle = true;
            } else if (files.has("Physics")) {
                loadPhysics(read(assets, root + files.getString("Physics")));
            }
            JSONObject groups = files.optJSONObject("Motions");
            if (groups != null)
                for (Iterator<String> it = groups.keys(); it.hasNext(); ) {
                    String label = it.next();
                    JSONArray entries = groups.getJSONArray(label);
                    CubismMotion[] clips = new CubismMotion[entries.length()];
                    for (int i = 0; i < clips.length; i++) {
                        clips[i] =
                                loadMotion(
                                        read(
                                                assets,
                                                root + entries.getJSONObject(i).getString("File")),
                                        false);
                        clips[i].setFadeInTime(.17f);
                        clips[i].setFadeOutTime(.22f);
                    }
                    motions.put(label.toLowerCase(Locale.ROOT), clips);
                }
            hair = index("ParamJadeHairStyle");
            decorationIndex = index("ParamJadeHairAccessory");
            if (next) {
                int candidate = index("ParamJadeOutfit");
                // A virtual parameter allocated by Cubism cannot switch clothes.
                if (candidate >= 0 && candidate < model.getParameterCount()) outfitIndex = candidate;
            }
            mouthOpen = index("ParamMouthOpenY");
            eyeLX = index("ParamEyeLOpen");
            eyeRX = index("ParamEyeROpen");
            eyeX = index("ParamEyeBallX");
            eyeY = index("ParamEyeBallY");
            tilt = index("ParamAngleZ");
            body = index("ParamBodyAngleX");
            yaw = index("ParamAngleX");
            pitch = index("ParamAngleY");
            if (next) {
                lean = index("ParamJadeIdleLean");
                roll = index("ParamBodyAngleZ");
                arms = index("ParamJadeArmFollow");
                int candidate = index("ParamJadeWeightShift");
                if (candidate >= 0 && candidate < model.getParameterCount()) weight = candidate;
                candidate = index("ParamBreath");
                if (candidate >= 0 && candidate < model.getParameterCount()) breath = candidate;
            }
            model.saveParameters();
            play("idle");
        }

        private void upload(int texture, Bitmap image) throws IOException {
            try {
                glBindTexture(GL_TEXTURE_2D, texture);
                glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
                glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR);
                glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE);
                glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE);
                GLUtils.texImage2D(GL_TEXTURE_2D, 0, image, 0);
                // Cubism selects GL_LINEAR_MIPMAP_LINEAR before every draw.
                glGenerateMipmap(GL_TEXTURE_2D);
                if (glGetError() != GL_NO_ERROR) throw new IOException("texture mipmaps");
            } finally {
                image.recycle();
            }
        }

        void dropLocal() {
            if (extra[0] == 0) return;
            CubismRendererAndroid renderer = getRenderer();
            renderer.bindTexture(textures.length, 0);
            glDeleteTextures(1, extra, 0);
            extra[0] = 0;
            bound = null;
        }

        // All binding and the parameter write happen in the same EGL frame.
        private int frameOutfit() {
            LocalPage page = localPage;
            if (page == null || !page.offer.valid(SystemClock.elapsedRealtime())
                    || !page.offer.moc.equals(mocHash) || textures.length <= LocalOutfit.PAGE) {
                dropLocal();
                return outfit;
            }
            if (page == bound) return R21Outfits.index("base");
            dropLocal();
            try {
                BitmapFactory.Options opts = new BitmapFactory.Options();
                opts.inScaled = false;
                opts.inJustDecodeBounds = true;
                BitmapFactory.decodeByteArray(page.png, 0, page.png.length, opts);
                if (opts.outWidth != LocalOutfit.EDGE || opts.outHeight != LocalOutfit.EDGE
                        || !"image/png".equals(opts.outMimeType)) throw new IOException("atlas");
                opts.inJustDecodeBounds = false;
                Bitmap image = BitmapFactory.decodeByteArray(page.png, 0, page.png.length, opts);
                if (image == null) throw new IOException("texture");
                glGenTextures(1, extra, 0);
                upload(extra[0], image);
                if (extra[0] == 0) throw new IOException("texture");
                if (localPage != page || !page.offer.valid(SystemClock.elapsedRealtime())) {
                    dropLocal();
                    return outfit;
                }
                CubismRendererAndroid renderer = getRenderer();
                renderer.bindTexture(textures.length, extra[0]);
                bound = page;
                return R21Outfits.index("base");
            } catch (IOException | RuntimeException | OutOfMemoryError error) {
                dropLocal();
                page.offer.until = 0;
                post(page.failed);
                return outfit;
            }
        }

        void play(String intent) {
            CubismMotion[] clips = motions.get(intent.toLowerCase(Locale.ROOT));
            if (clips == null || clips.length == 0) return;
            int priority = intent.equals("idle") ? 1 : 3;
            motionManager.setReservationPriority(priority);
            motionManager.startMotionPriority(
                    clips[java.util.concurrent.ThreadLocalRandom.current().nextInt(clips.length)],
                    priority);
        }

        // Restore the anchor inputs before other physics, expressions or draw.
        private void secondary(CubismPhysics solver, float dt) {
            float swing = solver == hairSkirt ? inertia.hairSwing : 0;
            float cloth = inertia.clothImpulse();
            if (swing == 0 && cloth == 0) {
                solver.evaluate(model, dt);
                return;
            }
            float head = model.getParameterValue(yaw);
            float angle = model.getParameterValue(tilt);
            float shift = weight >= 0 ? model.getParameterValue(weight) : 0;
            try {
                model.addParameterValue(yaw, 30 * swing);
                model.addParameterValue(tilt, -22 * swing);
                if (weight >= 0) model.addParameterValue(weight, cloth);
                solver.evaluate(model, dt);
            } finally {
                model.setParameterValue(yaw, head);
                model.setParameterValue(tilt, angle);
                if (weight >= 0) model.setParameterValue(weight, shift);
            }
        }

        void paint(float dt, long now) {
            phase += dt;
            model.loadParameters();
            if (motionManager.isFinished()) play("idle");
            motionManager.updateMotion(model, dt);
            PhoneShake.Impulse shake = impulse;
            SceneInertia.Drag drag = dragMotion;
            boolean interactive = next && !small;
            if (interactive) {
                inertia.sample(drag, now, dt, shake);
                // One torso impulse drives the hair, base skirt and material-specific motion.
                model.addParameterValue(yaw, 30 * inertia.x);
                model.addParameterValue(pitch, 26 * inertia.y);
                model.addParameterValue(tilt, -22 * inertia.x);
                model.addParameterValue(body, 15 * inertia.x);
                model.addParameterValue(roll, -12 * inertia.x);
                if (weight >= 0) model.addParameterValue(weight, inertia.weightShift());
            } else {
                inertia.reset();
            }
            if (hairSkirt != null) secondary(hairSkirt, dt);
            if (physics != null) physics.evaluate(model, dt);
            float easing = 1 - (float) Math.exp(-dt * 12);
            eyeTargetX += (gazeX - eyeTargetX) * easing;
            eyeTargetY += (gazeY - eyeTargetY) * easing;
            model.addParameterValue(eyeX, eyeTargetX * .72f);
            model.addParameterValue(eyeY, eyeTargetY * .58f);
            model.addParameterValue(tilt, (float) Math.sin(phase * 1.23f) * 1.3f + eyeTargetX * 3);
            model.addParameterValue(body, (float) Math.sin(phase * .92) * 1.6f);
            if (next) {
                cues.at(motion, now);
                if (cues.weight > 0) model.setParameterValue(eyeX, cues.eye, cues.weight);
                model.addParameterValue(yaw, cues.yaw);
                model.addParameterValue(pitch, cues.pitch);
                model.addParameterValue(tilt, cues.roll);
                if (cues.lean > 0) {
                    model.addParameterValue(roll, -2.6f * cues.lean);
                    model.addParameterValue(lean, .32f * cues.lean);
                    model.addParameterValue(arms, -.16f * cues.lean);
                }
            }
            float jx = 0, jy = 0;
            if (joints != null) {
                Dressing.Frame preview = fitting;
                float widthOnScreen =
                        small
                                ? .95f
                                : preview == null
                                        ? 1.235f * 365f / 289 * scale
                                        : preview.size / width * scale;
                joints.rig.step(now, phrase, widthOnScreen > 1.52f);
                MotionPlayer player = joints.rig.player;
                jx = player.inertiaX;
                jy = player.inertiaY;
                if (jx != 0 || jy != 0)
                    for (int i = 0; i < wisps.length; i++)
                        if (wisps[i] >= 0 && wisps[i] < model.getParameterCount())
                            model.addParameterValue(
                                    wisps[i],
                                    i == 5
                                            ? .21f * jy
                                            : .2f * jx + (i == 0 || i == 2 ? .11f : -.11f) * jy);
            }
            offset += (seat - offset) * easing * .45f;
            float blink = Math.abs(phase % 4.36f - 3.8f);
            if (blink < .105f) {
                model.setParameterValue(eyeLX, model.getParameterValue(eyeLX) * blink / .105f);
                model.setParameterValue(eyeRX, model.getParameterValue(eyeRX) * blink / .105f);
            }
            boolean bob = floral;
            if (next) model.setParameterValue(hair, bob ? 1 : 0);
            if (joints != null && joints.strands != null) {
                // Both drag and shake have already been applied to the head.
                // Sample its final pose, including any expression and gesture.
                double turn = model.getParameterValue(yaw);
                double angle = model.getParameterValue(tilt);
                double balance = model.getParameterValue(roll);
                double sway = model.getParameterValue(lean);
                joints.strands.step(
                        now,
                        bob,
                        .029 * turn + .018 * angle + .024 * model.getParameterValue(body)
                                + .55 * (weight < 0 ? 0 : model.getParameterValue(weight))
                                + .36 * sway + .4 * jx,
                        -.031 * model.getParameterValue(pitch)
                                - .15 * (breath < 0 ? 0 : model.getParameterValue(breath)) + .47 * jy,
                        .033 * angle + .021 * balance,
                        turn / 30,
                        .00873 * angle + .0031 * balance + .14 * sway);
            }
            if (textile != null) {
                if (settle) {
                    // SDK 5-r.5 stabilization() indexes settings by output (A1 has 3 for 1).
                    // Settle at the current pose before making a new solver visible.
                    for (int i = 0; i < 60; i++)
                        textile.evaluate(model, 1f / 60);
                    settle = false;
                }
                secondary(textile, dt);
            }
            if (outfitIndex >= 0) {
                int value = frameOutfit();
                model.setParameterValue(outfitIndex, value);
                String pair = shoes;
                java.util.List<String> jewelry = jewels;
                Garments fit = bound == null ? garments : temporary;
                String clip = decoration;
                if (decorationIndex >= 0) model.setParameterValue(decorationIndex, fit.hairAccessory(clip));
                dress.select(fit, pair, jewelry);
                dress.torsoMotion.step(
                        dt,
                        Math.max(-1f, Math.min(1f, inertia.x + jx)),
                        Math.max(-1f, Math.min(1f, inertia.y + jy)),
                        model.getParameterValue(body),
                        model.getParameterValue(roll),
                        weight < 0 ? 0 : model.getParameterValue(weight),
                        model.getParameterValue(lean),
                        model.getParameterValue(yaw) - 30 * inertia.x,
                        model.getParameterValue(pitch) - 26 * inertia.y,
                        breath < 0 ? 0 : model.getParameterValue(breath));
                String style = bob ? "floral-long-bob" : "classic";
                if (hasDressing && (frameLook == null || !frameLook.matches(fit, pair, style, jewelry, clip)))
                    frameLook = new Dressing.Look(fit, pair, style, jewelry, clip);
            }
            openness += (mouth - openness) * Math.min(1, dt * 22);
            if (openness > .01f) model.setParameterValue(mouthOpen, openness);
            model.update();
            float w = width, h = height;
            // Preserve the portrait crop. On a wide stage, leave headroom for
            // the tuft even while the idle motion lifts the model.
            float unit =
                    Math.min(w * (small ? .95f : 1.235f) / 3840, h * (small ? 1.6f : 1.40f) / 4160);
            float size = unit * 3840 * (next ? 365f / 289 : 1f);
            float x = small ? w * .5f : w * .555f;
            float y = small ? h * .04f + 2080 * unit : Math.max(h * .584f, h * .064f + 2080 * unit);
            if (next) {
                x -= 175 * unit;
                y += -1209 * unit + size * (2500 - 761) / 3840;
            }
            if (!small) {
                Dressing.Frame preview = fitting;
                if (preview != null && next) {
                    x = preview.x;
                    y = preview.y;
                    size = preview.size;
                }
                x += dx * w;
                y = h * .35f + (y - h * .35f) * scale + (dy + offset) * h;
                size *= scale;
                // Only offset the frame. Never persist an impulse as a new framing.
                float travel = Math.min(maxTravel, SceneInertia.SHAKE_TRAVEL * Math.min(w, h));
                x += shift(inertia.shakeX * travel, x, w);
                y += shift(inertia.shakeY * travel * .8f, y - size * (2500 - 761) / 3840, h);
            }
            eyesX = x;
            eyesY = y - size * (2500 - 761) / 3840;
            float[] m = matrix.getArray();
            m[0] = size / model.getCanvasWidth() * 2 / w;
            m[5] = size / model.getCanvasWidth() * 2 / h;
            m[12] = 2 * x / w - 1;
            m[13] = 1 - 2 * y / h;
            CubismRendererAndroid renderer = getRenderer();
            renderer.setMvpMatrix(matrix);
            renderer.drawModel();
        }

        void free() {
            if (joints != null) joints.rig.player.stop(0, true);
            if (handAtlas[0] != 0) glDeleteTextures(1, handAtlas, 0);
            dropLocal();
            if (textures != null) glDeleteTextures(textures.length, textures, 0);
            delete();
        }
    }
}
