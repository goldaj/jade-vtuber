package fr.goldaj.jade;

import static fr.goldaj.jade.ArSpace.*;

public final class ArSpaceTest {
    private static void near(double a, double b) {
        if (!Double.isFinite(a) || Math.abs(a - b) > 1e-5) throw new AssertionError(a + " != " + b);
    }

    private static Basis facing(double angle) {
        return new Basis(
                new Vec(Math.cos(angle), 0, -Math.sin(angle)),
                new Vec(0, 1, 0),
                new Vec(Math.sin(angle), 0, Math.cos(angle)));
    }

    private static float[] uprightYaw(double angle) {
        float c = (float) Math.cos(angle), s = (float) Math.sin(angle);
        return new float[] {c, 0, s, s, 0, -c, 0, 1, 0};
    }

    private static void stationaryRecalibration() {
        SensorSync sync = new SensorSync();
        float[] still = {0, 0, 0};
        double last = -Math.PI / 2;
        long ms = 1000000L;
        // Stationary phone, a second orientation provider acquires north.
        // One sample can change by less than the instantaneous reset threshold.
        for (int i = 1; i <= 86; i++) {
            double elapsed = Math.max(0, i - 18) * .020;
            last = -Math.PI / 2 * Math.exp(-elapsed / .13);
            sync.angular(20 * i * ms, still);
            Basis pose = sync.orientation(20 * i * ms, uprightYaw(last));
            near(pose.back.x, -1);
            near(pose.back.z, 0);
        }
        // A real pan immediately after settling must retain all of its amplitude.
        for (int i = 1; i <= 25; i++) {
            long t = (86 + i) * 20 * ms;
            sync.angular(t, new float[] {0, 2, 0});
            Basis pose = sync.orientation(t, uprightYaw(last + .04 * i));
            near(pose.alignment(facing(-Math.PI / 2 + .04 * i)), 1);
        }
        // Do not mistake a slow yaw for a calibration if the gyro is quiet,
        // or suppress a turn on stale measurements.
        sync.clear();
        for (int i = 1; i <= 30; i++) {
            long t = i * 20 * ms;
            sync.angular(t, still);
            near(sync.orientation(t, uprightYaw(i * .0005)).alignment(facing(i * .0005)), 1);
        }
        sync.orientation(800 * ms, uprightYaw(0));
        near(sync.orientation(820 * ms, uprightYaw(.3)).alignment(facing(.3)), 1);
    }

    public static void main(String[] args) {
        stationaryRecalibration();
        Basis basis = facing(0);
        Vec eye = new Vec(0, 1.25, 2.4);
        Pin pin = Pin.place(basis, eye, .4, .7, .5, .5 + eye.y / (2 * .7 * eye.z));
        if (pin == null
                || Pin.place(basis, eye, .4, .7, .5, .2) != null
                || Pin.place(basis, eye, .4, .7, .5, .52) != null)
            throw new AssertionError("invalid floor or beyond reach");
        near(pin.position.norm(), 0);
        near(pin.yaw, 0);
        float[] output = new float[4];
        for (int step = 0; step < 24; step++) {
            double yaw = step * Math.PI / 12;
            Basis around = facing(yaw);
            Vec pos = around.back.mul(2.4).add(new Vec(0, 1.25, 0));
            Viewpoint v = new Viewpoint(around, pos, pin, .4, .7, 1);
            near(v.eye.x, pos.x);
            near(v.eye.z, pos.z);
            if (!v.visible() || !v.project(0, 0, 0, output, 0)) throw new AssertionError("orbit");
            for (double scale : new double[] {.5, 1.5, 2.7}) {
                if (!new Viewpoint(around, pos, pin, .4, .7, scale).project(0, 0, 0, output, 2))
                    throw new AssertionError("feet disappear");
                near(output[0], output[2]);
                near(output[1], output[3]);
            }
        }
        Viewpoint side = new Viewpoint(facing(Math.PI / 2), new Vec(2, 1.25, 0), pin, .4, .7, 1);
        near(side.eye.x, 2);
        near(side.eye.z, 0);
        if (new Viewpoint(facing(Math.PI), eye, pin, .4, .7, 1).visible())
            throw new AssertionError("behind camera");
        Viewpoint close = new Viewpoint(basis, new Vec(0, 1.25, 1.2), pin, .4, .7, 1);
        close.project(0, 0, 0, output, 0);
        close.project(0, 1.30, 0, output, 2);
        near(output[1] - output[3], 1.30 / (1.4 * 1.2));

        SensorSync history = new SensorSync();
        float[] upright = {1, 0, 0, 0, 0, -1, 0, 1, 0}, turned = {0, 0, 1, 1, 0, 0, 0, 1, 0};
        history.orientation(200000000L, upright);
        history.orientation(260000000L, turned);
        if (history.candidates(265000000L, false).length != 6
                || history.candidates(250000000L, true).length != 1)
            throw new AssertionError("candidate timing");
        near(history.at(200000000L).back.z, 1);
        near(history.at(260000000L).turn(1).right.y, -1);
        if (SensorSync.shared(false, 250000000L, 260000000L)
                || !SensorSync.shared(true, 250000000L, 260000000L)
                || SensorSync.shared(true, 3000000L, 650000000L)
                || history.at(800000000L) != null)
            throw new AssertionError("expired or unrelated clock");
        history.clear();
        if (history.at(300000000L) != null) throw new AssertionError("stale attitude");
        // With the camera stationary, a system heading reset by a quarter
        // turn must not eject the anchor. All subsequent real turns still count.
        history.orientation(0, upright);
        near(history.orientation(20000000L, turned).back.z, 1);
        near(history.at(10000000L).back.z, 1);
        for (int i = 1; i <= 16; i++) {
            double angle = Math.PI * i / 8;
            float c = (float) Math.cos(angle + Math.PI / 2),
                    s = (float) Math.sin(angle + Math.PI / 2);
            long now = (i + 1) * 20000000L;
            Basis measured = history.orientation(now, new float[] {c, 0, s, s, 0, -c, 0, 1, 0});
            near(measured.alignment(facing(angle)), 1);
            near(history.at(now).alignment(measured), 1);
        }
        // Do not infer an instantaneous reset across a real gap.
        near(history.orientation(1250000000L, upright).back.x, -1);
        history.clear();
        near(history.orientation(1300000000L, turned).back.x, 1);
        near(history.orientation(1320000000L, new float[] {1, 0, 0, 0, 1, 0, 0, 0, 1}).back.y, 1);
        System.out.println("Jade fixed pin / camera timing OK");
    }
}
