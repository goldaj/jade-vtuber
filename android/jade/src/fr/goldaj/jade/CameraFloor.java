package fr.goldaj.jade;

import static fr.goldaj.jade.ArSpace.*;

import android.graphics.ImageFormat;
import android.hardware.camera2.params.StreamConfigurationMap;
import android.media.Image;
import android.media.ImageReader;
import android.os.Handler;
import android.os.SystemClock;
import android.util.Size;
import android.view.Surface;

import java.nio.ByteBuffer;

/**
 * An optional low-resolution secondary stream. Release each hardware image before solving the pose.
 * No image, sensor trace or scene map leaves the phone.
 */
final class CameraFloor {
    interface Update {
        void accept(long placement, Vec eye, int matches, int lag);
    }

    private final FloorTrack tracker = new FloorTrack();
    private final Update update;
    private final CameraLight meter;
    private final SensorSync history;
    private ImageReader reader;
    private long last, tracking;
    private int turn;
    private float lens;
    private boolean realtime;
    private long placement;
    private float height;

    CameraFloor(SensorSync history, CameraLight meter, Update update) {
        this.meter = meter;
        this.history = history;
        this.update = update;
    }

    synchronized void place(long n, float metres) {
        placement = n;
        height = metres;
    }

    static float field(float horizontal, float vertical, int width, int h) {
        return Math.min(horizontal, vertical * width / h);
    }

    Surface open(
            StreamConfigurationMap map,
            Size preview,
            Handler worker,
            int degrees,
            float horizontal,
            float vertical,
            boolean realtime) {
        Size[] choices = map.getOutputSizes(ImageFormat.YUV_420_888);
        if (choices == null) return null;
        Size best = null;
        float score = Float.MAX_VALUE;
        float aspect = preview.getWidth() / (float) preview.getHeight();
        for (Size s : choices) {
            int w = s.getWidth(), h = s.getHeight();
            if (w < 160 || w > 1280 || h < 112 || h > 800) continue;
            // Keep tracking available if a phone advertises only 4:3 YUV and 16:9 preview.
            float cost = Math.abs(w - 424) + 800 * Math.abs(w / (float) h - aspect);
            if (cost < score) {
                best = s;
                score = cost;
            }
        }
        if (best == null) return null;
        turn = degrees / 90;
        lens = field(horizontal, vertical, best.getWidth(), best.getHeight());
        this.realtime = realtime;
        try {
            reader =
                    ImageReader.newInstance(
                            best.getWidth(), best.getHeight(), ImageFormat.YUV_420_888, 3);
            reader.setOnImageAvailableListener(this::read, worker);
            return reader.getSurface();
        } catch (IllegalArgumentException | IllegalStateException unavailable) {
            close();
            return null;
        }
    }

    void close() {
        if (reader != null) {
            reader.close();
            reader = null;
        }
        tracker.clear();
        last = 0;
    }

    private static byte[] downsample(Image image, int cols, int rows, int turn) {
        Image.Plane luma = image.getPlanes()[0];
        ByteBuffer data = luma.getBuffer();
        int stride = luma.getRowStride(), step = luma.getPixelStride(), origin = data.position();
        int w = image.getWidth(), h = image.getHeight();
        byte[] pixels = new byte[cols * rows];
        // Average a 2x2 grid in each cell before the pyramid to avoid aliasing.
        for (int y = 0; y < rows; y++) {
            int top = origin + (4 * y + 1) * h / (4 * rows) * stride,
                    bottom = origin + (4 * y + 3) * h / (4 * rows) * stride;
            for (int x = 0; x < cols; x++) {
                int left = (4 * x + 1) * w / (4 * cols) * step,
                        right = (4 * x + 3) * w / (4 * cols) * step;
                int value =
                        (data.get(top + left) & 255)
                                + (data.get(top + right) & 255)
                                + (data.get(bottom + left) & 255)
                                + (data.get(bottom + right) & 255);
                int i =
                        turn == 0
                                ? y * cols + x
                                : turn == 1
                                        ? x * rows + (rows - 1 - y)
                                        : turn == 2
                                                ? (rows - 1 - y) * cols + cols - 1 - x
                                                : (cols - 1 - x) * rows + y;
                pixels[i] = (byte) ((value + 2) / 4);
            }
        }
        return pixels;
    }

    private void read(ImageReader source) {
        if (source != reader) return;
        long n;
        FloorTrack.Frame sample;
        try (Image frame = source.acquireLatestImage()) {
            long now = SystemClock.elapsedRealtimeNanos();
            if (frame == null || now - last < 50000000L) return;
            last = now;
            float phone;
            synchronized (this) {
                n = placement;
                phone = height;
            }
            if (tracking != n) {
                tracker.clear();
                tracking = n;
            }
            long stamp = frame.getTimestamp();
            boolean shared = SensorSync.shared(realtime, stamp, now);
            if (!shared) stamp = now;
            Basis[] candidates = history.candidates(stamp, shared);
            Basis measured =
                    candidates.length == 0
                            ? null
                            : candidates[Math.min(candidates.length - 1, Math.max(0, tracker.lag))];
            meter.read(frame, turn, lens, measured);
            if (phone <= 0 || candidates.length == 0) return;
            int cols = 160, rows = Math.round(cols * frame.getHeight() / (float) frame.getWidth());
            int w = turn % 2 == 0 ? cols : rows, h = turn % 2 == 0 ? rows : cols;
            byte[] pixels = downsample(frame, cols, rows, turn);
            sample =
                    new FloorTrack.Frame(
                            pixels,
                            w,
                            h,
                            candidates,
                            lens * w / cols,
                            lens * h / cols,
                            phone,
                            stamp / 1000000L,
                            history.motion());
        } catch (IllegalStateException | IndexOutOfBoundsException ignored) {
            // A capture can finish while the camera is shutting down.
            return;
        }
        int support = tracker.advance(sample);
        if (SystemClock.elapsedRealtime() - sample.time > 310) return;
        Vec eye = tracker.acquired ? new Vec(tracker.east, tracker.height, -tracker.north) : null;
        update.accept(n, eye, support, tracker.lag);
    }
}
