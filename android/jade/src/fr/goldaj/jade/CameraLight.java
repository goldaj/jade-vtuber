package fr.goldaj.jade;

import android.hardware.camera2.*;
import android.media.Image;
import android.os.SystemClock;

/**
 * Uses the existing Camera2 session and optional ambient sensor. Metering lives on the camera
 * handler. Sensor events have a separate, read-only snapshot on it.
 */
final class CameraLight {
    interface Update {
        void accept(long generation, RoomLight light);
    }

    private final Update update;
    private LightProbe probe = new LightProbe();
    private double ev = Double.NaN;
    private long generation, last, lastExposure;
    private volatile double lux = Double.NaN;

    CameraLight(Update update) {
        this.update = update;
    }

    void lux(float sample) {
        lux = Float.isFinite(sample) && sample >= 0 ? sample : Double.NaN;
    }

    CameraCaptureSession.CaptureCallback start(long sessionId, float fixedAperture) {
        generation = sessionId;
        ev = Double.NaN;
        probe = new LightProbe();
        last = lastExposure = 0;
        return new CameraCaptureSession.CaptureCallback() {
            @Override
            public void onCaptureCompleted(
                    CameraCaptureSession session,
                    CaptureRequest request,
                    TotalCaptureResult result) {
                if (generation != sessionId) return;
                long now = SystemClock.elapsedRealtime();
                if (now - lastExposure < 110) return;
                lastExposure = now;
                Long time = result.get(CaptureResult.SENSOR_EXPOSURE_TIME);
                Integer iso = result.get(CaptureResult.SENSOR_SENSITIVITY);
                Float aperture = result.get(CaptureResult.LENS_APERTURE);
                Integer boost = result.get(CaptureResult.CONTROL_POST_RAW_SENSITIVITY_BOOST);
                ev =
                        time == null || iso == null
                                ? Double.NaN
                                : LightProbe.exposure(
                                        time,
                                        iso,
                                        aperture == null ? fixedAperture : aperture,
                                        boost == null ? 100 : boost);
                // Some Camera2 implementations only accept a preview surface.
                // Keep useful intensity adaptation without requesting a second camera.
                if (now - last > 550) {
                    update.accept(sessionId, probe.ambient(now, ev, lux));
                    last = now;
                }
            }
        };
    }

    void read(Image image, int turn, float tangent, ArSpace.Basis pose) {
        long now = SystemClock.elapsedRealtime();
        if (now - last < 115) return;
        try {
            Image.Plane[] channels = image.getPlanes();
            if (channels.length < 3) return;
            Image.Plane y = channels[0], u = channels[1], v = channels[2];
            RoomLight light =
                    probe.sample(
                            now,
                            image.getWidth(),
                            image.getHeight(),
                            turn,
                            tangent,
                            pose,
                            y.getBuffer(),
                            y.getRowStride(),
                            y.getPixelStride(),
                            u.getBuffer(),
                            v.getBuffer(),
                            u.getRowStride(),
                            u.getPixelStride(),
                            ev,
                            lux);
            last = now;
            update.accept(generation, light);
        } catch (IllegalStateException | IndexOutOfBoundsException ignored) {
            // Some devices pad or truncate chroma. Luma tracking can still work.
        }
    }

    void stop() {
        generation = -1;
        probe = new LightProbe();
        ev = Double.NaN;
    }
}
