package fr.goldaj.jade;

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
    private final Runnable fail;
    private Engine engine;
    private Scene scene;
    private Renderer renderer;
    private View view;
    private Camera camera;
    private int cameraEntity, width, height, clip = -1, lips, mouth, head;
    private final BodyMotion motion;
    private final BodyMotion.Sample pose = new BodyMotion.Sample();
    private final float[] headLocal = new float[16];
    volatile boolean ready;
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
    volatile float x = .5f, y = .86f, size = .66f, yaw, roll, voice;
    volatile String emotion = "";
    private String animation = "";
    private final float[] jaw = new float[9], line = new float[5];

    ArRenderer(TextureView canvas, BodyMotion motion, Runnable fail) {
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
        view.setPostProcessingEnabled(false);
        view.setShadowingEnabled(false);
        Renderer.ClearOptions options = new Renderer.ClearOptions();
        options.setClearColor(0, 0, 0, 0);
        options.clear = true;
        renderer.setClearOptions(options);
        cameraEntity = EntityManager.get().create();
        camera = engine.createCamera(cameraEntity);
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
        animator = asset.getInstance().getAnimator();
        mouth = mesh("mouth | paint");
        lips = mesh("lips | paint");
        int headId = asset.getFirstEntityByName("head");
        head = headId == 0 ? 0 : engine.getTransformManager().getInstance(headId);
        asset.releaseSourceData();
        begin = SystemClock.elapsedRealtime();
    }

    private int mesh(String name) {
        int entity = asset.getFirstEntityByName(name);
        return entity == 0 ? 0 : engine.getRenderableManager().getInstance(entity);
    }

    private void update(long now) {
        String request = emotion;
        if (!request.isEmpty()) {
            emotion = "";
            animation = request;
            String name = request + (ThreadLocalRandom.current().nextBoolean() ? "_A" : "_B");
            for (int i = 1; i < animator.getAnimationCount(); i++) {
                if (name.equalsIgnoreCase(animator.getAnimationName(i))) {
                    clip = i;
                    started = now;
                    break;
                }
            }
        }
        animator.applyAnimation(
                0, ((now - begin) / 1000f) % Math.max(.05f, animator.getAnimationDuration(0)));
        if (clip > 0) {
            float t = (now - started) / 1000f;
            float duration = animator.getAnimationDuration(clip);
            if (t < duration) animator.applyAnimation(clip, t);
            else {
                animator.applyAnimation(clip, duration);
                clip = -1;
                animation = "";
            }
        }
        boolean frown = animation.matches("sad|angry|serious");
        float amplitude = Math.max(0, Math.min(1, voice));
        jaw[0] = amplitude;
        jaw[1] = frown ? 0 : .32f;
        jaw[2] = frown ? .56f : 0;
        jaw[3] = frown ? 0 : 1 - amplitude;
        jaw[4] = frown ? 1 - amplitude : 0;
        line[0] = jaw[1];
        line[1] = jaw[2];
        line[4] = Math.min(1, amplitude * 4);
        if (mouth != 0) engine.getRenderableManager().setMorphWeights(mouth, jaw, 0);
        if (lips != 0) engine.getRenderableManager().setMorphWeights(lips, line, 0);
        // Idle supplies a fresh local head rotation every frame. Layer the
        // voluntary motion on the actual bone before skinning the meshes.
        if (head != 0) {
            pose.at(motion, SystemClock.uptimeMillis());
            if (pose.yaw != 0 || pose.pitch != 0 || pose.roll != 0) {
                TransformManager transforms = engine.getTransformManager();
                transforms.getTransform(head, headLocal);
                android.opengl.Matrix.rotateM(headLocal, 0, pose.yaw, 0, 1, 0);
                android.opengl.Matrix.rotateM(headLocal, 0, -pose.pitch, 1, 0, 0);
                android.opengl.Matrix.rotateM(headLocal, 0, pose.roll, 0, 0, 1);
                transforms.setTransform(head, headLocal);
            }
        }
        animator.updateBoneMatrices();
    }

    private final Runnable frame =
            new Runnable() {
                public void run() {
                    if (!playing || closed || chain == null || width < 1 || height < 1) return;
                    long time = SystemClock.elapsedRealtime();
                    try {
                        double h = 1.28 / Math.max(.1f, size), w = h * width / height;
                        camera.setProjection(
                                Camera.Projection.ORTHO,
                                -x * w,
                                (1 - x) * w,
                                (y - 1) * h,
                                y * h,
                                .05,
                                30);
                        double eye = 4 * Math.sin(yaw), front = 4 * Math.cos(yaw);
                        camera.lookAt(eye, 0, front, 0, 0, 0, Math.sin(roll), Math.cos(roll), 0);
                        update(time);
                        if (renderer.beginFrame(chain, System.nanoTime())) {
                            renderer.render(view);
                            renderer.endFrame();
                            ready = head != 0;
                        }
                    } catch (RuntimeException | LinkageError problem) {
                        error(problem);
                        return;
                    }
                    gl.postDelayed(this, Math.max(4, 40 - (SystemClock.elapsedRealtime() - time)));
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

    public void onSurfaceTextureUpdated(SurfaceTexture t) {}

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
        ready = false;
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
                        if (scene != null) engine.destroyScene(scene);
                        if (renderer != null) engine.destroyRenderer(renderer);
                        engine.destroy();
                    }
                    thread.quitSafely();
                });
    }
}
