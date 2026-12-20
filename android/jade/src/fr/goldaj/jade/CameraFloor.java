package fr.goldaj.jade;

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
 * Low-resolution luma stream parallel to the camera preview. Optional on devices that cannot
 * deliver both streams at once.
 */
final class CameraFloor {
    interface Update {
        void accept(long placement, float east, float north, int matches);
    }

    private final FloorTrack tracker = new FloorTrack();
    private final Update update;
    private ImageReader reader;
    private long last, tracking;
    private int rotation;
    private float lens;
    private final float[] orientation = new float[9];
    private int screen;
    private float height;
    private long placement;

    CameraFloor(Update update) {
        this.update = update;
    }

    synchronized void orientation(float[] matrix, int screen) {
        System.arraycopy(matrix, 0, orientation, 0, 9);
        this.screen = screen;
    }

    synchronized void place(long n, float metres) {
        placement = n;
        height = metres;
    }

    Surface open(
            StreamConfigurationMap map, Size preview, Handler worker, int degrees, float lens) {
        Size[] choices = map.getOutputSizes(ImageFormat.YUV_420_888);
        if (choices == null) return null;
        Size best = null;
        float requested = preview.getWidth() / (float) preview.getHeight();
        for (Size s : choices) {
            if (s.getWidth() < 240
                    || s.getWidth() > 720
                    || s.getHeight() < 120
                    || Math.abs(s.getWidth() / (float) s.getHeight() - requested) > .045f) continue;
            if (best == null || Math.abs(s.getWidth() - 424) < Math.abs(best.getWidth() - 424))
                best = s;
        }
        if (best == null) return null;
        rotation = degrees;
        this.lens = lens;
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

    private void read(ImageReader source) {
        if (source != reader) return;
        try (Image frame = source.acquireLatestImage()) {
            long now = SystemClock.elapsedRealtime();
            if (frame == null || now - last < 125) return;
            last = now;
            final long n;
            final float[] basis;
            final int turn;
            final float phone;
            synchronized (this) {
                if (height <= 0) {
                    tracker.clear();
                    return;
                }
                n = placement;
                basis = orientation.clone();
                turn = (rotation / 90 - screen + 4) % 4;
                phone = height;
            }
            if (tracking != n) {
                tracker.clear();
                tracking = n;
            }
            int width = frame.getWidth(), h = frame.getHeight();
            int cols = 208, rows = Math.round(cols * h / (float) width);
            int w2 = turn % 2 == 0 ? cols : rows, h2 = turn % 2 == 0 ? rows : cols;
            byte[] pixels = new byte[w2 * h2];
            Image.Plane luma = frame.getPlanes()[0];
            ByteBuffer data = luma.getBuffer();
            // The camera sensor is landscape. Match the remapped display basis.
            for (int y = 0; y < rows; y++) {
                int row = y * h / rows * luma.getRowStride();
                for (int x = 0; x < cols; x++) {
                    int i =
                            turn == 0
                                    ? y * cols + x
                                    : turn == 1
                                            ? x * rows + (rows - 1 - y)
                                            : turn == 2
                                                    ? (rows - 1 - y) * cols + cols - 1 - x
                                                    : (cols - 1 - x) * rows + y;
                    pixels[i] = data.get(row + x * width / cols * luma.getPixelStride());
                }
            }
            FloorTrack.Frame sample =
                    new FloorTrack.Frame(
                            pixels, w2, h2, basis, lens * w2 / cols, lens * h2 / cols, phone);
            int support = tracker.advance(sample);
            update.accept(n, tracker.east, tracker.north, support);
        } catch (IllegalStateException | IndexOutOfBoundsException ignored) {
            // A capture can finish while the camera is shutting down.
        }
    }
}
