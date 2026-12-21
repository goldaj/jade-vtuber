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
import com.live2d.sdk.cubism.framework.model.CubismUserModel;
import com.live2d.sdk.cubism.framework.motion.CubismMotion;
import com.live2d.sdk.cubism.framework.physics.CubismPhysics;
import com.live2d.sdk.cubism.framework.rendering.android.CubismRendererAndroid;

import org.json.*;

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
    // The test owns its MOC, solver and last texture. Only the EGL thread touches these.
    private static final String STUDY = "models/dynamic/";
    private Rig study;
    private String studyMode;
    private volatile Runnable studyFailed;
    private boolean replay;
    private long last;
    private int width, height;
    private boolean running;
    private volatile boolean small, floral, closed;
    private int outfit;
    private volatile boolean hasOutfits;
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

    private volatile long gestureTime;
    private volatile String signal = "";
    private volatile float seat;

    void gesture(String value) {
        if (value.equals("sit") || value.equals("rest") || value.equals("stand"))
            seat = value.equals("stand") ? 0 : value.equals("sit") ? .12f : .055f;
        else {
            gestureTime = SystemClock.uptimeMillis();
            signal = value;
            if (value.equals("wave")) intent("playful");
        }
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

    void outfit(String id, String mode, Runnable failed) {
        int next = R21Outfits.index(id);
        boolean testing = DynamicOutfit.ID.equals(id);
        if (next < 0 && !testing) return;
        gl.post(() -> {
            if (closed) return;
            localPage = null;
            if (rig != null) rig.dropLocal();
            studyMode = testing ? DynamicOutfit.restoredMode(mode) : null;
            studyFailed = testing ? failed : null;
            if (!testing) {
                outfit = next;
                replay = false;
                dropStudy();
            }
        });
    }

    void replayOutfit() {
        gl.post(() -> {
            if (studyMode != null && localPage == null) replay = true;
        });
    }

    String outfitMoc() {
        return hasOutfits ? outfitMoc : null;
    }

    void localOutfit(LocalOutfit offer, byte[] png, Runnable failed) {
        gl.post(() -> {
            if (closed) return;
            replay = false;
            dropStudy();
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
                    if (study != null) study.play(id);
                    else if (rig != null) rig.play(id);
                });
    }

    void animate(boolean on) {
        gl.post(
                () -> {
                    running = on;
                    if (!on && study != null) study.started = -1;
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
        dropStudy();
        if (rig != null) {
            rig.free();
            rig = null;
        }
        hasOutfits = false;
        outfitMoc = null;
        state("Préparation de Jade…");
        Rig next = new Rig();
        try {
            next.open(selected, null);
            rig = next;
            outfitMoc = next.mocHash;
            hasOutfits = next.outfitIndex >= 0;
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
                    if (study != null) study.setRenderTargetSize(w, h);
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
        dropStudy();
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

    private void dropStudy() {
        if (study != null) {
            study.free();
            study = null;
        }
    }

    private void paintSelected(float dt, long now) {
        if (studyMode != null && localPage == null && rig.outfitIndex >= 0) {
            try {
                if (study == null) {
                    study = new Rig();
                    study.open(selected, rig);
                }
                study.configure(studyMode, replay);
                replay = false;
                study.paint(dt, now);
                return;
            } catch (IOException | JSONException | RuntimeException | LinkageError | OutOfMemoryError error) {
                android.util.Log.e("JadeScene", "Test dynamique", error);
                replay = false;
                dropStudy();
                studyMode = null;
                Runnable failed = studyFailed;
                post(() -> {
                    if (!closed && studyFailed == failed) failed.run();
                });
                glClear(GL_COLOR_BUFFER_BIT);
            }
        }
        rig.paint(dt, now);
    }

    private void drawFrame() {
        if (!running || rig == null || closed || surface == null) return;
        long now = SystemClock.uptimeMillis();
        try {
            float dt = last == 0 ? 1f / 30 : Math.min(.08f, (now - last) * .001f);
            last = now;
            glViewport(0, 0, width, height);
            glClearColor(0, 0, 0, 0);
            glClear(GL_COLOR_BUFFER_BIT);
            paintSelected(dt, now);
            if (!eglSwapBuffers(display, surface)) return;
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
        private LocalPage bound;
        private final HashMap<String, CubismMotion[]> motions = new HashMap<>();
        private final CubismMatrix44 matrix = CubismMatrix44.create();
        private int[] textures;
        private int shared;
        private CubismPhysics textile;
        private String profile;
        private long started = -1;
        private int nextTick;
        private boolean settle;
        private int weight = -1;
        private int bodyY, relaxL, relaxR;
        private int hair, mouthOpen, eyeLX, eyeRX, eyeX, eyeY, tilt, body;
        private int outfitIndex = -1;
        private int yaw, pitch, lean, roll, arms;
        private float openness, eyeTargetX, eyeTargetY;
        private boolean next;
        private float phase, offset;

        private int index(String key) {
            return model.getParameterIndex(CubismFramework.getIdManager().getId(key));
        }

        void open(String id, Rig owner) throws IOException, JSONException {
            next = id.equals("next");
            String root = "models/" + id + "/";
            JSONObject files =
                    new JSONObject(new String(read(assets, root + "Jade.model3.json"), "UTF-8"))
                            .getJSONObject("FileReferences");
            byte[] binary = read(assets, owner == null ? root + files.getString("Moc")
                    : STUDY + "Jade_Hiver_Etude.moc3");
            if (next && owner == null) mocHash = LocalOutfit.sha(binary);
            loadModel(binary, true);
            if (model == null) throw new IOException("MOC");
            setupRenderer(CubismRendererAndroid.create(width, height));
            CubismRendererAndroid renderer = getRenderer();
            renderer.isPremultipliedAlpha(true);
            JSONArray atlas = files.getJSONArray("Textures");
            textures = new int[atlas.length()];
            int[] limit = new int[1];
            glGetIntegerv(GL_MAX_TEXTURE_SIZE, limit, 0);
            if (owner != null) {
                if (textures.length != 5 || owner.textures.length != 5) throw new IOException("atlas");
                shared = 4;
                for (int i = 0; i < shared; i++) {
                    textures[i] = owner.textures[i];
                    renderer.bindTexture(i, textures[i]);
                }
            }
            glGenTextures(textures.length - shared, textures, shared);
            for (int i = shared; i < textures.length; i++) {
                BitmapFactory.Options opts = new BitmapFactory.Options();
                opts.inScaled = false;
                // The 4096 sheets contain mostly transparent padding. Preserve
                // the smaller hair atlas and avoid exceeding the device GPU limit.
                opts.inJustDecodeBounds = true;
                String asset = owner == null ? root + atlas.getString(i) : STUDY + "texture_04.png";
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
            if (files.has("Physics")) loadPhysics(read(assets, root + files.getString("Physics")));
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
            }
            if (owner != null) {
                if (outfitIndex < 0 || DynamicOutfit.WINTER < 0 || weight < 0)
                    throw new IOException("tenue");
                for (String channel : new String[]{"ParamJadeKnitHem", "ParamJadeTieL", "ParamJadeTieR"}) {
                    int slot = index(channel);
                    if (slot < 0 || slot >= model.getParameterCount()) throw new IOException(channel);
                }
                bodyY = index("ParamBodyAngleY");
                relaxL = index("ParamJadeLegRelaxL");
                relaxR = index("ParamJadeLegRelaxR");
            }
            model.saveParameters();
            play("idle");
        }

        void configure(String mode, boolean restart) throws IOException {
            if (!restart && mode.equals(profile)) return;
            textile = CubismPhysics.create(read(assets, STUDY + mode + ".physics3.json"));
            profile = mode;
            settle = !restart;
            started = restart ? SystemClock.uptimeMillis() : -1;
            nextTick = 0;
        }

        // Every variant receives the same 780 inputs, even when a frame is late.
        // Only the three textile drivers are substepped. The face remains live.
        private boolean step(long now) {
            if (started < 0) return false;
            int tick = DynamicOutfit.tick(now - started);
            int end = DynamicOutfit.DURATION * DynamicOutfit.HZ;
            float initialWeight = model.getParameterValue(weight);
            float initialRoll = model.getParameterValue(roll);
            float initialBody = model.getParameterValue(body);
            while (nextTick <= tick && nextTick < end) {
                float t = (float) nextTick++ / DynamicOutfit.HZ;
                float w = DynamicOutfit.shift(t), drift = DynamicOutfit.drift(t);
                model.setParameterValue(weight, w);
                model.setParameterValue(roll, 4.2f * DynamicOutfit.shift(t - .092f) + .6f * drift);
                model.setParameterValue(body, 4.9f * w - 1.6f * drift);
                textile.evaluate(model, 1f / DynamicOutfit.HZ);
            }
            float t = (float) tick / DynamicOutfit.HZ;
            float w = DynamicOutfit.shift(t), u = DynamicOutfit.shift(t - .092f);
            float head = DynamicOutfit.shift(t + .12f);
            float blend = Math.min(1, Math.min(t, DynamicOutfit.DURATION - t) / .3f);
            model.setParameterValue(weight, initialWeight, 1 - blend);
            model.setParameterValue(roll, initialRoll, 1 - blend);
            model.setParameterValue(body, initialBody, 1 - blend);
            if (tick == end) {
                started = -1;
                return false;
            }
            model.setParameterValue(bodyY, 1.5f * Math.abs(u), blend);
            model.setParameterValue(yaw, 11.6f * head, blend);
            model.setParameterValue(tilt, -5.4f * u, blend);
            model.setParameterValue(pitch, -3.6f * Math.abs(head), blend);
            model.setParameterValue(relaxL, Math.max(0, w) * .32f, blend);
            model.setParameterValue(relaxR, Math.max(0, -w) * .32f, blend);
            return true;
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
            renderer.bindTexture(LocalOutfit.PAGE, textures[LocalOutfit.PAGE]);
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
                renderer.bindTexture(LocalOutfit.PAGE, extra[0]);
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

        void paint(float dt, long now) {
            phase += dt;
            model.loadParameters();
            if (motionManager.isFinished()) play("idle");
            motionManager.updateMotion(model, dt);
            PhoneShake.Impulse shake = impulse;
            SceneInertia.Drag drag = dragMotion;
            boolean interactive = next && !small;
            if (interactive && started >= 0
                    && ((drag != null && drag.time >= started) || (shake != null && shake.start >= started))) {
                started = -1;
            }
            boolean demo = step(now);
            float swayX = 0, swayY = 0;
            if (interactive && !demo) {
                if (shake != null) {
                    float spring = shake.spring(now);
                    swayX = shake.x * spring;
                    swayY = shake.y * spring;
                }
                inertia.sample(drag, now, dt, swayX, swayY);
                // Feed both solvers before drawing. Coupling to the torso uses the
                // original garment anchors shared by the skirt and A1/A2/B.
                model.addParameterValue(yaw, 30 * inertia.x);
                model.addParameterValue(pitch, 26 * inertia.y);
                model.addParameterValue(tilt, -22 * inertia.x);
                model.addParameterValue(body, 15 * inertia.x);
                model.addParameterValue(roll, -12 * inertia.x);
                if (weight >= 0) model.addParameterValue(weight, inertia.weightShift());
            } else {
                inertia.reset();
            }
            if (physics != null) physics.evaluate(model, dt);
            float easing = 1 - (float) Math.exp(-dt * 12);
            eyeTargetX += (gazeX - eyeTargetX) * easing;
            eyeTargetY += (gazeY - eyeTargetY) * easing;
            model.addParameterValue(eyeX, eyeTargetX * .72f);
            model.addParameterValue(eyeY, eyeTargetY * .58f);
            model.addParameterValue(tilt, (float) Math.sin(phase * 1.23f) * 1.3f + eyeTargetX * 3);
            if (!demo) model.addParameterValue(body, (float) Math.sin(phase * .92) * 1.6f);
            if (next) {
                cues.at(motion, now);
                if (cues.weight > 0) model.setParameterValue(eyeX, cues.eye, cues.weight);
                model.addParameterValue(yaw, cues.yaw);
                model.addParameterValue(pitch, cues.pitch);
                model.addParameterValue(tilt, cues.roll);
                if (!demo && cues.lean > 0) {
                    model.addParameterValue(roll, -2.6f * cues.lean);
                    model.addParameterValue(lean, .32f * cues.lean);
                    model.addParameterValue(arms, -.16f * cues.lean);
                }
            }
            float age = (now - gestureTime) * .001f;
            if (age >= 0 && age < 1.38f) {
                float wave = (float) (Math.sin(age * 10.4) * Math.sin(Math.PI * age / 1.38f));
                if (signal.equals("nod")) model.addParameterValue(index("ParamAngleY"), wave * 13);
                if (signal.equals("shake_head"))
                    model.addParameterValue(index("ParamAngleX"), wave * 16);
                if (signal.equals("wave")) model.addParameterValue(tilt, wave * 8);
            }
            offset += (seat - offset) * easing * .45f;
            float blink = Math.abs(phase % 4.36f - 3.8f);
            if (blink < .105f) {
                model.setParameterValue(eyeLX, model.getParameterValue(eyeLX) * blink / .105f);
                model.setParameterValue(eyeRX, model.getParameterValue(eyeRX) * blink / .105f);
            }
            if (next) model.setParameterValue(hair, floral ? 1 : 0);
            if (textile != null) {
                model.setParameterValue(outfitIndex, DynamicOutfit.WINTER);
                if (settle) {
                    // SDK 5-r.5 stabilization() indexes settings by output (A1 has 3 for 1).
                    // Settle at the current pose before making a new solver visible.
                    for (int i = 0; i < DynamicOutfit.HZ; i++)
                        textile.evaluate(model, 1f / DynamicOutfit.HZ);
                    settle = false;
                }
                if (!demo) textile.evaluate(model, dt);
            } else if (outfitIndex >= 0) model.setParameterValue(outfitIndex, frameOutfit());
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
                x += dx * w;
                y = h * .35f + (y - h * .35f) * scale + (dy + offset) * h;
                size *= scale;
                // Only offset the frame. Never persist an impulse as a new framing.
                float travel = Math.min(maxTravel, .19f * Math.min(w, h));
                x += shift(swayX * travel, x, w);
                y += shift(swayY * travel * .8f, y - size * (2500 - 761) / 3840, h);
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
            dropLocal();
            if (textures != null) glDeleteTextures(textures.length - shared, textures, shared);
            delete();
        }
    }
}
