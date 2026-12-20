package fr.goldaj.jade;

import static fr.goldaj.jade.ArSpace.*;

import android.content.res.AssetManager;
import android.graphics.SurfaceTexture;
import android.os.*;
import android.view.Surface;
import android.view.TextureView;

import com.google.android.filament.*;
import com.google.android.filament.gltfio.*;

import java.io.*;
import java.nio.*;
import java.util.concurrent.ThreadLocalRandom;

/** Transparent 3D layer rendered in its own GL context, below the native controls. */
final class ArRenderer implements TextureView.SurfaceTextureListener {
    private final AssetManager files;
    private final HandlerThread thread = new HandlerThread("jade-filament");
    private final Handler gl;
    private final Runnable onFirstFrame, fail;
    private Engine engine;
    private Scene scene;
    private Renderer renderer;
    private ColorGrading grading;
    private ArLighting lighting;
    volatile RoomLight light = RoomLight.NEUTRAL;
    private View view;
    private Camera camera;
    private int cameraEntity, width, height, clip = -1, head, chest;
    private ArFace face;
    volatile Viewpoint sight = new Viewpoint(.5, .82, .66, .35, .65);
    volatile boolean tracking;
    private final BodyMotion motion;
    private final BodyMotion.Sample pose = new BodyMotion.Sample();
    private final float[] headLocal = new float[16];
    volatile boolean ready;
    private volatile boolean submitted;
    private long started, begin;
    private Surface surface;
    private SwapChain chain;
    private AssetLoader loader;
    private ResourceLoader resources;
    private UbershaderProvider materials;
    private FilamentAsset asset;
    private Animator animator;
    private boolean playing;
    private volatile boolean closed;
    volatile float voice;
    volatile String emotion = "";
    private String animation = "";
    private final float[] chestLocal = new float[16];

    ArRenderer(TextureView canvas, BodyMotion motion, Runnable onFirstFrame, Runnable fail) {
        this.onFirstFrame = onFirstFrame;
        this.motion = motion;
        files = canvas.getResources().getAssets();
        this.fail = fail;
        thread.start();
        gl = new Handler(thread.getLooper());
        canvas.setOpaque(false);
        canvas.setSurfaceTextureListener(this);
    }

    private void start() throws IOException {
        Filament.init();
        Gltfio.init();
        engine = Engine.create(Engine.Backend.OPENGL);
        scene = engine.createScene();
        renderer = engine.createRenderer();
        view = engine.createView();
        view.setScene(scene);
        view.setBlendMode(View.BlendMode.TRANSLUCENT);
        // glTF textures are decoded to linear light. TextureView expects the same
        // display transfer as the sRGB canvas in the salon. PBR Neutral rolls off
        // highlights near a bright window. Offset its linear toe by 0.11 stops.
        grading =
                new ColorGrading.Builder()
                        .exposure(.11f)
                        .toneMapper(new ToneMapper.PBRNeutral())
                        .build(engine);
        view.setColorGrading(grading);
        view.setPostProcessingEnabled(true);
        view.setAntiAliasing(View.AntiAliasing.NONE);
        view.setDithering(View.Dithering.NONE);
        View.MultiSampleAntiAliasingOptions aa = new View.MultiSampleAntiAliasingOptions();
        aa.enabled = true;
        aa.sampleCount = 4;
        view.setMultiSampleAntiAliasingOptions(aa);
        view.setShadowingEnabled(false);
        Renderer.ClearOptions options = new Renderer.ClearOptions();
        options.setClearColor(0, 0, 0, 0);
        options.clear = true;
        renderer.setClearOptions(options);
        cameraEntity = EntityManager.get().create();
        camera = engine.createCamera(cameraEntity);
        camera.setExposure(1f);
        view.setCamera(camera);
        materials = new UbershaderProvider(engine);
        loader = new AssetLoader(engine, materials, EntityManager.get());
        resources = new ResourceLoader(engine);
        ByteBuffer bytes;
        try (InputStream glb = files.open("jade.glb", AssetManager.ACCESS_STREAMING)) {
            bytes = ByteBuffer.allocateDirect(glb.available()).order(ByteOrder.nativeOrder());
            byte[] buf = new byte[65536];
            int n;
            while ((n = glb.read(buf)) != -1) bytes.put(buf, 0, n);
            bytes.flip();
        }
        asset = loader.createAsset(bytes);
        if (asset == null) throw new IOException();
        resources.loadResources(asset);
        scene.addEntities(asset.getEntities());
        lighting = new ArLighting(engine, scene, asset);
        animator = asset.getInstance().getAnimator();
        try {
            face =
                    new ArFace(
                            bytes,
                            asset,
                            engine.getRenderableManager(),
                            new ArBreath(asset, engine.getTransformManager()));
        } catch (org.json.JSONException e) {
            throw new IOException("Données du visage 3D illisibles.", e);
        }
        chest = asset.getFirstEntityByName("chest");
        head = asset.getFirstEntityByName("head");
        asset.releaseSourceData();
        begin = SystemClock.elapsedRealtime();
    }

    private void update(long now, Viewpoint camera) {
        String request = emotion;
        if (!request.isEmpty()) {
            emotion = "";
            String name = request + (ThreadLocalRandom.current().nextBoolean() ? "_A" : "_B");
            for (int i = 1; i < animator.getAnimationCount(); i++) {
                if (name.equalsIgnoreCase(animator.getAnimationName(i))) {
                    if (clip > 0)
                        animator.applyAnimation(clip, animator.getAnimationDuration(clip));
                    clip = i;
                    animation = animator.getAnimationName(i);
                    started = now;
                    break;
                }
            }
        }
        float period = Math.max(.05f, animator.getAnimationDuration(0));
        float idleTime = ((now - begin) / 1000f) % period;
        animator.applyAnimation(0, idleTime);
        float age = 0, duration = 0;
        if (clip > 0) {
            age = (now - started) * .001f;
            duration = animator.getAnimationDuration(clip);
            if (age < duration) animator.applyAnimation(clip, age);
            else if (age < duration + .05f) animator.applyAnimation(clip, duration);
            if (age >= 3.7f) {
                animator.applyAnimation(clip, duration);
                clip = -1;
                animation = "";
            }
        }
        face.breathe(idleTime, period);
        pose.at(motion, SystemClock.uptimeMillis());
        face.update(now - begin, animation, age, duration, voice, pose, camera, tracking);
        // Idle rewrites the head and chest transforms each frame. Keep the
        // body facing its original heading and let only the eyes and head follow.
        TransformManager transforms = engine.getTransformManager();
        if (head != 0) {
            float yaw = pose.yaw + (1 - pose.weight) * face.yaw,
                    pitch = pose.pitch + (1 - pose.weight) * face.pitch;
            int instance = transforms.getInstance(head);
            transforms.getTransform(instance, headLocal);
            android.opengl.Matrix.rotateM(headLocal, 0, (float) clamp(yaw, -16, 16), 0, 1, 0);
            android.opengl.Matrix.rotateM(headLocal, 0, (float) clamp(-pitch, -10, 10), 1, 0, 0);
            android.opengl.Matrix.rotateM(headLocal, 0, pose.roll, 0, 0, 1);
            transforms.setTransform(instance, headLocal);
        }
        if (chest != 0 && pose.lean > 0) {
            int instance = transforms.getInstance(chest);
            transforms.getTransform(instance, chestLocal);
            android.opengl.Matrix.rotateM(chestLocal, 0, -2.2f * pose.lean, 0, 0, 1);
            transforms.setTransform(instance, chestLocal);
        }
        animator.updateBoneMatrices();
    }

    private final Runnable frame =
            new Runnable() {
                public void run() {
                    if (!playing || closed || chain == null || width < 1 || height < 1) return;
                    long time = SystemClock.elapsedRealtime();
                    try {
                        Viewpoint v = sight;
                        double near = .06;
                        camera.setProjection(
                                Camera.Projection.PERSPECTIVE,
                                -v.tx * near,
                                v.tx * near,
                                -v.ty * near,
                                v.ty * near,
                                near,
                                30);
                        Vec p = v.eye, b = v.back, u = v.up;
                        camera.lookAt(
                                p.x, p.y, p.z, p.x - b.x, p.y - b.y, p.z - b.z, u.x, u.y, u.z);
                        if (v.visible()) {
                            lighting.apply(light);
                            update(time, v);
                        }
                        if (renderer.beginFrame(chain, System.nanoTime())) {
                            renderer.render(view);
                            submitted = head != 0;
                            renderer.endFrame();
                        }
                    } catch (RuntimeException | LinkageError problem) {
                        error(problem);
                        return;
                    }
                    gl.postDelayed(this, Math.max(4, 33 - (SystemClock.elapsedRealtime() - time)));
                }
            };

    void play(boolean on) {
        gl.post(
                () -> {
                    playing = on;
                    gl.removeCallbacks(frame);
                    if (on) gl.post(frame);
                });
    }

    private void error(Throwable e) {
        android.util.Log.w(
                "JadeAR", "Rendu 3D indisponible (" + e.getClass().getSimpleName() + ")");
        if (!closed) fail.run();
    }

    public void onSurfaceTextureAvailable(SurfaceTexture t, int w, int h) {
        gl.post(
                () -> {
                    if (closed) return;
                    try {
                        if (engine == null) start();
                        if (closed) return;
                        surface = new Surface(t);
                        chain = engine.createSwapChain(surface, SwapChain.CONFIG_TRANSPARENT);
                        resize(w, h);
                        gl.removeCallbacks(frame);
                        gl.post(frame);
                    } catch (Exception | LinkageError e) {
                        error(e);
                    }
                });
    }

    private void resize(int w, int h) {
        width = w;
        height = h;
        if (view != null) view.setViewport(new Viewport(0, 0, w, h));
    }

    public void onSurfaceTextureSizeChanged(SurfaceTexture t, int w, int h) {
        gl.post(
                () -> {
                    if (!closed) resize(w, h);
                });
    }

    public void onSurfaceTextureUpdated(SurfaceTexture t) {
        // A submitted frame can still be waiting for shader compilation or a buffer.
        if (!closed && submitted && !ready) {
            ready = true;
            onFirstFrame.run();
        }
    }

    public boolean onSurfaceTextureDestroyed(SurfaceTexture t) {
        if (closed) return true;
        gl.post(
                () -> {
                    detach();
                    t.release();
                });
        return false;
    }

    private void detach() {
        submitted = ready = false;
        gl.removeCallbacks(frame);
        if (chain != null) {
            engine.destroySwapChain(chain);
            engine.flushAndWait();
            chain = null;
        }
        if (surface != null) {
            surface.release();
            surface = null;
        }
    }

    void close() {
        closed = true;
        gl.post(
                () -> {
                    detach();
                    if (engine != null) {
                        if (lighting != null) lighting.close(engine, scene);
                        if (asset != null) {
                            scene.removeEntities(asset.getEntities());
                            loader.destroyAsset(asset);
                        }
                        if (resources != null) resources.destroy();
                        if (loader != null) loader.destroy();
                        if (materials != null) {
                            materials.destroyMaterials();
                            materials.destroy();
                        }
                        if (cameraEntity != 0) {
                            engine.destroyCameraComponent(cameraEntity);
                            EntityManager.get().destroy(cameraEntity);
                        }
                        if (view != null) engine.destroyView(view);
                        if (grading != null) engine.destroyColorGrading(grading);
                        if (scene != null) engine.destroyScene(scene);
                        if (renderer != null) engine.destroyRenderer(renderer);
                        engine.destroy();
                    }
                    thread.quitSafely();
                });
    }
}
