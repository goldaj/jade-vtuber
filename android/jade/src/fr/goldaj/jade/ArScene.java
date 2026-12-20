package fr.goldaj.jade;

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
    private final ArRenderer renderer;
    private final CameraManager cameras;
    private final SensorManager sensors;
    private final Sensor sensor;
    private final HandlerThread thread = new HandlerThread("jade-camera");
    private final Handler worker;
    private CameraDevice device;
    private CameraCaptureSession stream;
    private Surface target, floorTarget;
    private final CameraFloor floor = new CameraFloor(this::track);
    private final android.widget.TextView heightControl;
    private float east, north, depth = 1;
    private long placement;
    private int phoneCm;
    private volatile long generation;
    private volatile boolean playing, closed;
    private boolean pinned, measured, scaling;
    private final float[] matrix = new float[9], rotation = new float[9], point = new float[3];
    private float tx = .35f, ty = .65f, zoom = .66f, spin;
    private final ScaleGestureDetector pinch;
    private final GestureDetector taps;
    private Size size;
    private int orientation;
    private double tangent = .70;

    ArScene(JadeActivity activity, BodyMotion motion, Consumer<String> onError) {
        super(activity);
        a = activity;
        error = onError;
        preview = new TextureView(a);
        model = new TextureView(a);
        setBackgroundColor(0xff181d1b);
        addView(preview, -1, -1);
        addView(model, -1, -1);
        thread.start();
        worker = new Handler(thread.getLooper());
        renderer =
                new ArRenderer(
                        model,
                        motion,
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
                        a.ui.dp(102), a.ui.dp(50), Gravity.START | Gravity.BOTTOM);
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
                                zoom = Math.max(.12f, Math.min(1.8f, zoom * d.getScaleFactor()));
                                project();
                                return true;
                            }
                        });
        taps =
                new GestureDetector(
                        a,
                        new GestureDetector.SimpleOnGestureListener() {
                            public boolean onDown(MotionEvent e) {
                                return true;
                            }

                            public boolean onDoubleTap(MotionEvent e) {
                                reset();
                                return true;
                            }

                            public boolean onSingleTapConfirmed(MotionEvent e) {
                                pin(e.getX(), e.getY());
                                return true;
                            }

                            public boolean onScroll(
                                    MotionEvent one, MotionEvent two, float dx, float dy) {
                                if (!scaling && two.getPointerCount() == 1)
                                    pin(two.getX(), two.getY());
                                return true;
                            }
                        });
        setContentDescription(
                "Jade en 3D. Touche le sol pour la placer, pince pour modifier sa taille.");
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
        taps.onTouchEvent(event);
        return true;
    }

    void reset() {
        floor.place(++placement, 0);
        pinned = false;
        placementStatus(0);
        zoom = .66f;
        renderer.x = .5f;
        renderer.y = .86f;
        renderer.size = zoom;
        renderer.yaw = 0;
        renderer.roll = 0;
    }

    void mouth(float v) {
        renderer.voice = v;
    }

    boolean ready() {
        return playing && renderer.ready && preview.isAvailable();
    }

    void express(String next) {
        renderer.emotion = next;
    }

    void play(boolean on) {
        if (closed || playing == on) return;
        playing = on;
        renderer.play(on);
        measured = false;
        reset();
        if (on) {
            if (sensor != null)
                sensors.registerListener(this, sensor, SensorManager.SENSOR_DELAY_GAME);
            if (preview.isAvailable()) open(preview.getSurfaceTexture());
        } else {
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
                            if (pinned) pin(renderer.x * getWidth(), renderer.y * getHeight());
                            else placementStatus(0);
                        })
                .show();
    }

    private void placementStatus(int matches) {
        String hint =
                !pinned
                        ? "Touche le sol"
                        : renderer.x < 0 || renderer.x > 1
                                ? "Hors champ"
                                : matches < 7
                                        ? "Suivi limité"
                                        : String.format(
                                                java.util.Locale.FRANCE,
                                                "Sol ≈ %.1f m",
                                                Math.hypot(
                                                        point[0] * depth - east,
                                                        point[1] * depth - north));
        Ui.text(
                heightControl,
                String.format(java.util.Locale.FRANCE, "Haut. %.2f m\n%s", phoneCm / 100f, hint));
    }

    private void track(long n, float x, float y, int matches) {
        post(
                () -> {
                    if (n != placement || !pinned || !playing || closed) return;
                    east = x;
                    north = y;
                    project();
                    placementStatus(matches);
                });
    }

    private void pin(float x, float y) {
        float px = x / Math.max(1, getWidth()), py = y / Math.max(1, getHeight());
        renderer.x = px;
        renderer.y = py;
        if (!measured) return;
        float u = (2 * px - 1) * tx, v = (1 - 2 * py) * ty;
        for (int i = 0; i < 3; i++)
            point[i] = matrix[i * 3] * u + matrix[i * 3 + 1] * v - matrix[i * 3 + 2];
        float height = phoneCm / 100f;
        depth = height / Math.max(.05f, -point[2]);
        // A ray that misses the floor keeps manual, rotation-only placement.
        boolean grounded = point[2] < -.15f && depth * Math.hypot(point[0], point[1]) <= 4;
        east = north = 0;
        floor.place(++placement, grounded ? height : 0);
        spin = (float) Math.atan2(matrix[2], matrix[5]);
        pinned = true;
        project();
        placementStatus(0);
    }

    private void project() {
        renderer.size = zoom;
        if (!pinned || !measured) return;
        float x = 0, y = 0, z = 0;
        for (int i = 0; i < 3; i++) {
            float v = point[i] - (i == 0 ? east : i == 1 ? north : 0) / depth;
            x += v * matrix[i * 3];
            y += v * matrix[i * 3 + 1];
            z -= v * matrix[i * 3 + 2];
        }
        if (z < .1) {
            renderer.x = -3;
            return;
        }
        renderer.x = .5f + x / (2 * tx * z);
        renderer.y = .5f - y / (2 * ty * z);
        renderer.size = zoom / Math.max(.5f, z);
        renderer.yaw = .35f * (float) Math.sin(Math.atan2(matrix[2], matrix[5]) - spin);
        renderer.roll = (float) Math.atan2(matrix[6], matrix[7]);
    }

    public void onSensorChanged(SensorEvent event) {
        SensorManager.getRotationMatrixFromVector(rotation, event.values);
        int d = displayRotation();
        int x =
                d == 1
                        ? SensorManager.AXIS_Y
                        : d == 2
                                ? SensorManager.AXIS_MINUS_X
                                : d == 3 ? SensorManager.AXIS_MINUS_Y : SensorManager.AXIS_X;
        int y =
                d == 1
                        ? SensorManager.AXIS_MINUS_X
                        : d == 2
                                ? SensorManager.AXIS_MINUS_Y
                                : d == 3 ? SensorManager.AXIS_X : SensorManager.AXIS_Y;
        measured = SensorManager.remapCoordinateSystem(rotation, x, y, matrix);
        if (measured) floor.orientation(matrix, d);
        project();
    }

    public void onAccuracyChanged(Sensor s, int value) {}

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
        tx = (float) (tangent * w / denom);
        ty = (float) (tangent * h / denom);
    }

    private boolean valid(long n) {
        return n == generation && !closed && playing;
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
                            android.util.SizeF sensorSize =
                                    info.get(CameraCharacteristics.SENSOR_INFO_PHYSICAL_SIZE);
                            float[] focal =
                                    info.get(
                                            CameraCharacteristics
                                                    .LENS_INFO_AVAILABLE_FOCAL_LENGTHS);
                            if (sensorSize != null
                                    && focal != null
                                    && focal.length > 0
                                    && focal[0] > 0)
                                tangent = sensorSize.getWidth() / (2 * focal[0]);
                            surface.setDefaultBufferSize(size.getWidth(), size.getHeight());
                            post(this::transform);
                            target = new Surface(surface);
                            floorTarget =
                                    floor.open(map, size, worker, orientation, (float) tangent);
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
                                session.setRepeatingRequest(request.build(), null, worker);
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
        if (playing) open(t);
    }

    public void onSurfaceTextureSizeChanged(SurfaceTexture t, int w, int h) {
        transform();
    }

    public void onSurfaceTextureUpdated(SurfaceTexture t) {}

    public boolean onSurfaceTextureDestroyed(SurfaceTexture t) {
        if (closed) return true;
        generation++;
        worker.post(
                () -> {
                    closeCamera();
                    t.release();
                });
        return false;
    }
}
