package fr.goldaj.jade;

import static fr.goldaj.jade.ArSpace.*;

import android.annotation.SuppressLint;
import android.graphics.*;
import android.hardware.*;
import android.hardware.camera2.*;
import android.hardware.camera2.params.StreamConfigurationMap;
import android.os.*;
import android.util.Size;
import android.view.*;
import android.widget.FrameLayout;

import java.util.Arrays;
import java.util.Collections;
import java.util.function.Consumer;

/** Camera2 preview, rotation sensors and a local floor anchor. No camera frames leave Android. */
final class ArScene extends FrameLayout
        implements SensorEventListener, TextureView.SurfaceTextureListener {
    private final JadeActivity a;
    private final Consumer<String> error;
    private final TextureView preview, model;
    private SurfaceTexture requested;
    private final ArRenderer renderer;
    private final CameraManager cameras;
    private final SensorManager sensors;
    private final Sensor sensor;
    private final HandlerThread thread = new HandlerThread("jade-camera");
    private final Handler worker;
    private CameraDevice device;
    private CameraCaptureSession stream;
    private Surface target, floorTarget;
    private final SensorSync history = new SensorSync();
    private final CameraLight meter = new CameraLight(this::illuminate);
    private final CameraFloor floor = new CameraFloor(history, meter, this::track);
    private final ContactShadow shadow;
    private final Runnable visibility;
    private final android.widget.TextView heightControl;
    private Vec eye = ZERO;
    private Pin anchor;
    private Basis basis;
    private boolean inView = true, loaded;
    private volatile boolean realtime;
    private int support, previewLag;
    private long lastMatched, lastPreview, lastLabel, hintUntil;
    private RoomLight measuredLight = RoomLight.NEUTRAL;
    private long lightTime;
    private float fixedAperture;
    private float manualX = .5f, manualY = -1;
    private long placement;
    private int phoneCm;
    private volatile long generation;
    private volatile boolean playing, closed;
    private boolean scaling;
    private final float[] rotation = new float[9];
    private float tx = .35f, ty = .65f, zoom = 1;
    private final ScaleGestureDetector pinch;
    private final GestureDetector drag;
    private final SceneTaps taps;
    private Size size;
    private int orientation;
    private float tangent = .70f;

    ArScene(
            JadeActivity activity,
            BodyMotion motion,
            Runnable visibility,
            Consumer<String> onError) {
        super(activity);
        this.visibility = visibility;
        a = activity;
        error = onError;
        preview = new TextureView(a);
        model = new TextureView(a);
        setBackgroundColor(0xff181d1b);
        addView(preview, -1, -1);
        shadow = new ContactShadow(a);
        addView(shadow, -1, -1);
        addView(model, -1, -1);
        thread.start();
        worker = new Handler(thread.getLooper());
        renderer =
                new ArRenderer(
                        model,
                        motion,
                        this::openWhenReady,
                        () -> problem("Le modèle 3D ne peut pas être affiché sur cet appareil."));
        cameras = a.getSystemService(CameraManager.class);
        sensors = a.getSystemService(SensorManager.class);
        Sensor attitude = sensors.getDefaultSensor(Sensor.TYPE_GAME_ROTATION_VECTOR);
        sensor =
                attitude == null ? sensors.getDefaultSensor(Sensor.TYPE_ROTATION_VECTOR) : attitude;
        phoneCm = DeviceAccess.prefs(a).getInt("cameraHeight", 125);
        heightControl = a.ui.action("", false, v -> heightDialog());
        heightControl.setMaxLines(2);
        heightControl.setSingleLine(false);
        heightControl.setTextSize(12);
        a.ui.pad(heightControl, 7, 5);
        heightControl.setContentDescription("Hauteur du téléphone et suivi du sol");
        FrameLayout.LayoutParams hp =
                new FrameLayout.LayoutParams(
                        a.ui.dp(116), a.ui.dp(50), Gravity.START | Gravity.BOTTOM);
        hp.leftMargin = hp.bottomMargin = a.ui.dp(12);
        addView(heightControl, hp);
        placementStatus(0);
        preview.setSurfaceTextureListener(this);
        pinch =
                new ScaleGestureDetector(
                        a,
                        new ScaleGestureDetector.SimpleOnScaleGestureListener() {
                            public boolean onScaleBegin(ScaleGestureDetector d) {
                                scaling = true;
                                return true;
                            }

                            public boolean onScale(ScaleGestureDetector d) {
                                zoom = Math.max(.20f, Math.min(2.8f, zoom * d.getScaleFactor()));
                                project();
                                return true;
                            }
                        });
        pinch.setQuickScaleEnabled(false);
        taps = new SceneTaps(this, a, this::pin);
        drag =
                new GestureDetector(
                        a,
                        new GestureDetector.SimpleOnGestureListener() {
                            @Override
                            public boolean onDown(MotionEvent e) {
                                return true;
                            }

                            @Override
                            public boolean onScroll(
                                    MotionEvent one, MotionEvent two, float dx, float dy) {
                                if (!scaling && two.getPointerCount() == 1) {
                                    taps.cancel();
                                    pin(two.getX(), two.getY());
                                }
                                return true;
                            }
                        });
        drag.setOnDoubleTapListener(null);
        drag.setIsLongpressEnabled(false);
        setContentDescription(
                "Jade en 3D. Touche le sol pour la placer, pince pour modifier sa taille. Touche"
                        + " deux fois pour basculer le plein écran.");
    }

    private void problem(String message) {
        a.runOnUiThread(
                () -> {
                    if (!closed && playing) error.accept(message);
                });
    }

    @Override
    public boolean onTouchEvent(MotionEvent event) {
        if (event.getActionMasked() == MotionEvent.ACTION_DOWN) scaling = false;
        pinch.onTouchEvent(event);
        drag.onTouchEvent(event);
        taps.touch(event);
        return true;
    }

    void reset() {
        taps.cancel();
        floor.place(++placement, 0);
        anchor = null;
        eye = ZERO;
        support = previewLag = 0;
        zoom = 1;
        refreshLight();
        manualX = .5f;
        manualY = -1;
        hintUntil = 0;
        project();
        placementStatus(0);
    }

    void mouth(float v) {
        renderer.voice = v;
    }

    boolean ready() {
        return playing && renderer.ready && inView && lastPreview != 0 && preview.isAvailable();
    }

    void express(String next) {
        renderer.emotion = next;
    }

    void play(boolean on) {
        if (closed || playing == on) return;
        playing = on;
        taps.cancel();
        renderer.play(on);
        history.clear();
        basis = null;
        measuredLight = RoomLight.NEUTRAL;
        lightTime = 0;
        meter.lux(Float.NaN);
        lastMatched = lastPreview = 0;
        reset();
        if (on) {
            if (sensor != null)
                sensors.registerListener(this, sensor, SensorManager.SENSOR_DELAY_GAME);
            Sensor lux = sensors.getDefaultSensor(Sensor.TYPE_LIGHT);
            if (lux != null) sensors.registerListener(this, lux, SensorManager.SENSOR_DELAY_NORMAL);
            Sensor gyro = sensors.getDefaultSensor(Sensor.TYPE_GYROSCOPE);
            if (sensor != null && gyro != null)
                sensors.registerListener(this, gyro, SensorManager.SENSOR_DELAY_GAME);
            Sensor motion = sensors.getDefaultSensor(Sensor.TYPE_LINEAR_ACCELERATION);
            if (sensor != null && motion != null)
                sensors.registerListener(this, motion, SensorManager.SENSOR_DELAY_GAME);
            openWhenReady();
        } else {
            requested = null;
            generation++;
            sensors.unregisterListener(this);
            worker.post(this::closeCamera);
        }
    }

    void dispose() {
        if (closed) return;
        play(false);
        closed = true;
        renderer.close();
        worker.post(thread::quitSafely);
    }

    private int displayRotation() {
        return a.getWindowManager().getDefaultDisplay().getRotation();
    }

    private void heightDialog() {
        android.widget.SeekBar bar = new android.widget.SeekBar(a);
        bar.setMax(24);
        bar.setProgress((phoneCm - 65) / 5);
        android.widget.LinearLayout column = a.ui.col();
        a.ui.pad(column, 20, 16);
        android.widget.TextView label = a.ui.label("", 17, Ui.FG);
        label.setGravity(Gravity.CENTER);
        a.ui.add(column, label, 6);
        a.ui.add(column, bar, 8);
        Runnable describe =
                () ->
                        label.setText(
                                String.format(
                                        java.util.Locale.FRANCE,
                                        "%.2f m au-dessus du sol",
                                        (65 + 5 * bar.getProgress()) / 100f));
        bar.setOnSeekBarChangeListener(
                new android.widget.SeekBar.OnSeekBarChangeListener() {
                    public void onProgressChanged(android.widget.SeekBar s, int n, boolean user) {
                        describe.run();
                    }

                    public void onStartTrackingTouch(android.widget.SeekBar s) {}

                    public void onStopTrackingTouch(android.widget.SeekBar s) {}
                });
        describe.run();
        new android.app.AlertDialog.Builder(a)
                .setTitle("Hauteur du téléphone")
                .setView(column)
                .setNegativeButton("Annuler", null)
                .setPositiveButton(
                        "Appliquer",
                        (dialog, choice) -> {
                            phoneCm = 65 + 5 * bar.getProgress();
                            DeviceAccess.prefs(a).edit().putInt("cameraHeight", phoneCm).apply();
                            placementStatus(support);
                            if (anchor != null)
                                a.notice(
                                        "La nouvelle hauteur sera utilisée au prochain placement.");
                        })
                .show();
    }

    private void placementStatus(int matches) {
        if (SystemClock.elapsedRealtime() < hintUntil) {
            Ui.text(heightControl, "Vise le sol\nà moins de 4 m");
            return;
        }
        String hint;
        if (!renderer.ready) hint = "Chargement 3D…";
        else if (lastPreview == 0) hint = "Ouverture caméra…";
        else if (anchor == null) hint = sensor == null ? "Pose manuelle" : "Touche le sol";
        else if (!inView) hint = "Hors champ";
        else if (matches < 6) hint = "Suivi limité";
        else
            hint =
                    String.format(
                            java.util.Locale.FRANCE,
                            "%.1f m · %d rep.",
                            Math.hypot(eye.x - anchor.position.x, eye.z - anchor.position.z),
                            matches);
        Ui.text(
                heightControl,
                String.format(java.util.Locale.FRANCE, "Haut. %.2f m\n%s", phoneCm / 100f, hint));
    }

    private void refreshLight() {
        renderer.light = measuredLight.forModel(anchor, basis);
    }

    private void illuminate(long n, RoomLight light) {
        post(
                () -> {
                    if (!valid(n)) return;
                    long now = SystemClock.elapsedRealtime();
                    measuredLight = light;
                    renderer.light =
                            light.forModel(anchor, basis)
                                    .fromDirection(
                                            renderer.light.source,
                                            lightTime == 0 ? 120 : now - lightTime);
                    lightTime = now;
                    project();
                });
    }

    private void track(long n, Vec pose, int matches, int lag) {
        post(
                () -> {
                    if (n != placement || anchor == null || !playing || closed) return;
                    if (pose != null) eye = pose;
                    if (matches >= 6) {
                        lastMatched = SystemClock.elapsedRealtime();
                        support = matches;
                        previewLag = lag;
                    }
                    project();
                });
    }

    private void pin(float x, float y) {
        if (!playing || closed || lastPreview == 0) return;
        float px = x / Math.max(1, getWidth()), py = y / Math.max(1, getHeight());
        if (basis == null) {
            manualX = px;
            manualY = py;
            project();
            return;
        }
        Vec origin = new Vec(0, phoneCm / 100., 0);
        Pin next = Pin.place(basis, origin, tx, ty, px, py);
        if (next == null) {
            hintUntil = SystemClock.elapsedRealtime() + 2300;
            placementStatus(support);
            return;
        }
        eye = origin;
        hintUntil = 0;
        anchor = next;
        refreshLight();
        support = 0;
        lastMatched = 0;
        floor.place(++placement, phoneCm / 100f);
        project();
        placementStatus(0);
    }

    private void project() {
        if (closed) return;
        // Leave the soles above the microphone before the first placement.
        // Never offset an explicit touch or a world-space anchor.
        double feet = manualY;
        if (feet < 0) {
            feet =
                    getWidth() > getHeight()
                            ? .86
                            : clamp(1. - a.ui.dp(103) / Math.max(1., getHeight()), .68, .82);
        }
        Viewpoint view =
                anchor != null && basis != null
                        ? new Viewpoint(basis, eye, anchor, tx, ty, zoom)
                        : new Viewpoint(
                                manualX,
                                feet,
                                (manualY < 0 ? Math.min(.66, feet - .095) : .66) * zoom,
                                tx,
                                ty);
        renderer.sight = view;
        boolean visible = view.visible();
        long now = SystemClock.elapsedRealtime();
        // Allow short gaps between matches on slower phones. Geometry never
        // extrapolates from this grace period. Only the label and gaze use it.
        if (now - lastMatched > 750) support = 0;
        renderer.tracking = anchor != null && support >= 6;
        shadow.show(anchor == null || !visible ? null : view, renderer.light);
        boolean available = renderer.ready && lastPreview != 0;
        if (visible != inView || available != loaded || now - lastLabel >= 480) {
            boolean changed = visible != inView || available != loaded;
            inView = visible;
            loaded = available;
            placementStatus(support);
            lastLabel = now;
            if (changed && playing) visibility.run();
        }
    }

    public void onSensorChanged(SensorEvent event) {
        if (!playing || closed) return;
        if (event.sensor.getType() == Sensor.TYPE_LIGHT) {
            meter.lux(event.values[0]);
            return;
        }
        if (event.sensor.getType() == Sensor.TYPE_GYROSCOPE) {
            history.angular(event.timestamp, event.values);
            return;
        }
        if (event.sensor.getType() == Sensor.TYPE_LINEAR_ACCELERATION) {
            history.acceleration(event.timestamp, event.values);
            return;
        }
        SensorManager.getRotationMatrixFromVector(rotation, event.values);
        Basis current = history.orientation(event.timestamp, rotation);
        if (basis == null || SystemClock.elapsedRealtime() - lastPreview > 200) {
            basis = current.turn(displayRotation());
            project();
        }
    }

    public void onAccuracyChanged(Sensor s, int value) {}

    public void onSurfaceTextureUpdated(SurfaceTexture t) {
        if (!playing || closed) return;
        long arrival = SystemClock.elapsedRealtimeNanos(), exposure = t.getTimestamp();
        long stamp =
                SensorSync.shared(realtime, exposure, arrival)
                        ? exposure
                        : arrival - previewLag * 20000000L;
        Basis matched = history.at(stamp);
        if (matched != null) basis = matched.turn(displayRotation());
        lastPreview = arrival / 1000000L;
        project();
    }

    private void transform() {
        if (size == null || getWidth() == 0 || getHeight() == 0) return;
        float w = getWidth(), h = getHeight();
        int d = displayRotation();
        boolean flip = (orientation - d * 90) % 180 != 0;
        float bw = flip ? size.getHeight() : size.getWidth(),
                bh = flip ? size.getWidth() : size.getHeight();
        float cover = Math.max(w / bw, h / bh);
        Matrix m = new Matrix();
        if (d % 2 != 0) m.setScale(bh * cover / w, bw * cover / h, w / 2, h / 2);
        else m.setScale(bw * cover / w, bh * cover / h, w / 2, h / 2);
        m.postRotate(-90 * d, w / 2, h / 2);
        preview.setTransform(m);
        float denom = cover * Math.max(bw, bh);
        tx = tangent * w / denom;
        ty = tangent * h / denom;
        project();
    }

    private boolean valid(long n) {
        return n == generation && !closed && playing;
    }

    // As in the Lite camera, wait for the renderer before taking camera buffers.
    // On cold startup Filament is still compiling shaders and uploading textures.
    // Both TextureView callbacks run on the UI thread, in either order.
    private void openWhenReady() {
        if (closed || !playing || !renderer.ready || !preview.isAvailable()) return;
        SurfaceTexture surface = preview.getSurfaceTexture();
        if (surface == null || requested == surface) return;
        requested = surface;
        placementStatus(support);
        open(surface);
    }

    @SuppressLint("MissingPermission")
    private void open(SurfaceTexture surface) {
        long n = ++generation;
        worker.post(
                () -> {
                    if (!valid(n)) return;
                    closeCamera();
                    try {
                        for (String id : cameras.getCameraIdList()) {
                            CameraCharacteristics info = cameras.getCameraCharacteristics(id);
                            if (!Integer.valueOf(CameraCharacteristics.LENS_FACING_BACK)
                                    .equals(info.get(CameraCharacteristics.LENS_FACING))) continue;
                            StreamConfigurationMap map =
                                    info.get(CameraCharacteristics.SCALER_STREAM_CONFIGURATION_MAP);
                            if (map == null) continue;
                            Size selected = null;
                            long score = Long.MAX_VALUE;
                            for (Size s : map.getOutputSizes(SurfaceTexture.class)) {
                                long diff = Math.abs(1280 * 720 - s.getWidth() * s.getHeight());
                                if (diff < score) {
                                    score = diff;
                                    selected = s;
                                }
                            }
                            if (selected == null) continue;
                            size = selected;
                            orientation = info.get(CameraCharacteristics.SENSOR_ORIENTATION);
                            float[] apertures =
                                    info.get(CameraCharacteristics.LENS_INFO_AVAILABLE_APERTURES);
                            fixedAperture =
                                    apertures != null && apertures.length == 1
                                            ? apertures[0]
                                            : Float.NaN;
                            android.util.SizeF sensorSize =
                                    info.get(CameraCharacteristics.SENSOR_INFO_PHYSICAL_SIZE);
                            float[] focal =
                                    info.get(
                                            CameraCharacteristics
                                                    .LENS_INFO_AVAILABLE_FOCAL_LENGTHS);
                            float horizontal = .70f, vertical = .525f;
                            if (sensorSize != null
                                    && focal != null
                                    && focal.length > 0
                                    && focal[0] > 0
                                    && sensorSize.getWidth() > 0
                                    && sensorSize.getHeight() > 0) {
                                horizontal = sensorSize.getWidth() / (2 * focal[0]);
                                vertical = sensorSize.getHeight() / (2 * focal[0]);
                            }
                            realtime =
                                    Integer.valueOf(
                                                    CameraCharacteristics
                                                            .SENSOR_INFO_TIMESTAMP_SOURCE_REALTIME)
                                            .equals(
                                                    info.get(
                                                            CameraCharacteristics
                                                                    .SENSOR_INFO_TIMESTAMP_SOURCE));
                            tangent =
                                    CameraFloor.field(
                                            horizontal,
                                            vertical,
                                            size.getWidth(),
                                            size.getHeight());
                            surface.setDefaultBufferSize(size.getWidth(), size.getHeight());
                            post(this::transform);
                            target = new Surface(surface);
                            floorTarget =
                                    floor.open(
                                            map,
                                            size,
                                            worker,
                                            orientation,
                                            horizontal,
                                            vertical,
                                            realtime);
                            cameras.openCamera(
                                    id,
                                    new CameraDevice.StateCallback() {
                                        public void onOpened(CameraDevice cam) {
                                            if (!valid(n)) {
                                                cam.close();
                                                return;
                                            }
                                            device = cam;
                                            showCamera(n);
                                        }

                                        public void onDisconnected(CameraDevice cam) {
                                            cam.close();
                                            if (valid(n)) problem("Caméra déconnectée.");
                                        }

                                        public void onError(CameraDevice cam, int error) {
                                            cam.close();
                                            if (valid(n))
                                                problem("La caméra est occupée ou indisponible.");
                                        }
                                    },
                                    worker);
                            return;
                        }
                        problem("Aucune caméra arrière disponible.");
                    } catch (Exception e) {
                        if (valid(n)) problem("Accès à la caméra impossible.");
                    }
                });
    }

    private void showCamera(long n) {
        try {
            device.createCaptureSession(
                    floorTarget == null
                            ? Collections.singletonList(target)
                            : Arrays.asList(target, floorTarget),
                    new CameraCaptureSession.StateCallback() {
                        public void onConfigured(CameraCaptureSession session) {
                            if (!valid(n)) {
                                session.close();
                                return;
                            }
                            stream = session;
                            try {
                                CaptureRequest.Builder request =
                                        device.createCaptureRequest(CameraDevice.TEMPLATE_PREVIEW);
                                request.addTarget(target);
                                if (floorTarget != null) request.addTarget(floorTarget);
                                session.setRepeatingRequest(
                                        request.build(), meter.start(n, fixedAperture), worker);
                            } catch (Exception e) {
                                session.close();
                                fallback(n);
                            }
                        }

                        public void onConfigureFailed(CameraCaptureSession s) {
                            s.close();
                            fallback(n);
                        }
                    },
                    worker);
        } catch (Exception e) {
            fallback(n);
        }
    }

    private void fallback(long n) {
        if (!valid(n)) return;
        if (floorTarget == null) {
            problem("La caméra ne répond pas.");
            return;
        }
        floor.close();
        floorTarget = null;
        showCamera(n);
    }

    private void closeCamera() {
        meter.stop();
        if (stream != null) {
            stream.close();
            stream = null;
        }
        if (device != null) {
            device.close();
            device = null;
        }
        floor.close();
        floorTarget = null;
        if (target != null) {
            target.release();
            target = null;
        }
    }

    public void onSurfaceTextureAvailable(SurfaceTexture t, int w, int h) {
        openWhenReady();
    }

    public void onSurfaceTextureSizeChanged(SurfaceTexture t, int w, int h) {
        transform();
    }

    public boolean onSurfaceTextureDestroyed(SurfaceTexture t) {
        if (closed) return true;
        requested = null;
        lastPreview = 0;
        generation++;
        worker.post(
                () -> {
                    closeCamera();
                    t.release();
                });
        return false;
    }
}
