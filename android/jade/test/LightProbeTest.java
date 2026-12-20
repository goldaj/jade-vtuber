package fr.goldaj.jade;

import static fr.goldaj.jade.ArSpace.*;

import java.nio.ByteBuffer;

/** Synthetic YUV and independent device poses, no camera or network. */
public final class LightProbeTest {
    static final Basis NORTH = new Basis(new Vec(1, 0, 0), new Vec(0, 1, 0), new Vec(0, 0, 1));
    static final Basis SOUTH = new Basis(new Vec(-1, 0, 0), new Vec(0, 1, 0), new Vec(0, 0, -1));

    private static void check(boolean ok, String what) {
        if (!ok) throw new AssertionError(what);
    }

    private static final class Scene {
        final LightProbe meter = new LightProbe();
        final ByteBuffer y = ByteBuffer.allocate(96 * 174 + 17);
        final ByteBuffer cb = ByteBuffer.allocate(48 * 176 + 13);
        final ByteBuffer cr = cb.duplicate();
        long time = 100;
        double ev = 6.4, lux = 175;

        Scene fill(int value, int u, int v, int light) {
            y.position(17);
            cb.position(13);
            cr.position(12);
            for (int j = 0; j < 96; j++) {
                for (int i = 0; i < 160; i++) {
                    boolean bright = j < 46 && (light < 0 && i < 40 || light > 0 && i >= 120);
                    y.put(17 + 174 * j + i, (byte) (bright ? 229 : value));
                    int at = 12 + j / 2 * 176 + 2 * (i / 2);
                    cb.put(at + 1, (byte) (u + 128));
                    cr.put(at, (byte) (v + 128));
                }
            }
            return this;
        }

        RoomLight read(Basis basis, int frames) {
            RoomLight l = null;
            while (frames-- > 0) {
                time += 125;
                l = meter.sample(time, 160, 96, 0, .76, basis, y, 174, 1, cb, cr, 176, 2, ev, lux);
                check(
                        l.source.y > 0 && Math.abs(l.source.norm() - 1) < 1e-6,
                        "finite, upward direction");
                check(
                        l.level >= .719 && l.level < 1.271 && l.fill() > .56,
                        "preserve painted midtones");
            }
            check(
                    cb.position() == 13 && cr.position() == 12 && y.position() == 17,
                    "tracking buffers moved");
            return l;
        }
    }

    private static Vec axis(float[] m, int i) {
        return new Vec(m[i], m[i + 1], m[i + 2]);
    }

    private static Vec diffuse(RoomLight light) {
        float[] m = new float[9];
        light.diffuseFrame(m);
        Vec x = axis(m, 0), y = axis(m, 3), z = axis(m, 6);
        check(Math.abs(y.norm() - 1) < 1e-6 && y.y > 0, "upper sky direction");
        check(
                Math.abs(x.norm() - 1) < 1e-6
                        && Math.abs(z.norm() - 1) < 1e-6
                        && x.cross(y).distance(z) < 1e-6,
                "Filament needs a rigid, right-handed rotation");
        return y;
    }

    public static void main(String[] args) {
        check(Double.isNaN(LightProbe.exposure(0, 100, 2, 100)), "missing Camera2 values");
        check(Math.abs(LightProbe.exposure(15625000, 100, 2, 100) - 8) < 1e-6, "EV100");
        check(
                Math.abs(LightProbe.exposure(15625000, 100, 2, 200) - 7) < 1e-6,
                "post RAW gain in YUV");
        check(Double.isNaN(LightProbe.exposure(8000000, 100, Float.NaN, 100)), "aperture absent");
        RoomLight neutral = new Scene().fill(125, 0, 0, 0).read(NORTH, 32);
        check(
                Math.abs(neutral.level - 1) < .01 && neutral.red == 1 && neutral.blue == 1,
                "neutral input");
        Scene dim = new Scene().fill(125, 0, 0, 0);
        dim.ev = 1;
        dim.lux = 4;
        RoomLight dark = dim.read(NORTH, 32);
        dim.ev = 12;
        dim.lux = 1900;
        RoomLight step = dim.read(NORTH, 1);
        RoomLight bright = dim.read(NORTH, 32);
        check(
                dark.level < .79 && bright.level > 1.20,
                "camera gain must not hide a change of exposure");
        check(
                step.level > dark.level && step.level - dark.level < .13,
                "no flash on exposure step");
        RoomLight covered = dim.fill(16, 0, 0, 0).read(NORTH, 6);
        check(covered.level == bright.level, "brief occlusion");
        RoomLight warm = new Scene().fill(125, -15, 12, -1).read(NORTH, 32);
        RoomLight cold = new Scene().fill(125, 15, -12, 1).read(NORTH, 32);
        check(
                warm.red > warm.blue + .18 && cold.blue > cold.red + .18,
                "white balance, chroma order and padding");
        check(
                warm.source.x < -.33 && cold.source.x > .33 && warm.key() > neutral.key(),
                "mirrored windows");
        check(diffuse(warm).x < -.29 && diffuse(cold).x > .29, "window lobe over shadowed folds");
        RoomLight first = cold.fromDirection(neutral.source, 120);
        check(
                Math.acos(first.source.dot(neutral.source)) < Math.toRadians(18),
                "light jumped on discovery");
        for (int i = 0; i < 20; i++) first = cold.fromDirection(first.source, 120);
        check(first.source.distance(cold.source) < 1e-7, "never converged");
        RoomLight wall = new Scene().fill(140, -61, 82, 0).read(NORTH, 32);
        check(wall.red == 1 && wall.blue == 1 && wall.green == 1, "reject saturated walls");
        Scene specular = new Scene().fill(115, 0, 0, 0);
        specular.y.put(17 + 3 * 174 + 3, (byte) 255);
        check(specular.read(NORTH, 24).direct <= .25, "do not track a glint");
        check(
                LightProbe.bearing(NORTH, 1, .3, .2).distance(new Vec(.2, -.3, -1).unit()) < 1e-7,
                "portrait YUV");
        check(
                LightProbe.bearing(NORTH, 3, .3, .2).distance(new Vec(-.2, .3, -1).unit()) < 1e-7,
                "inverted YUV");
        Scene walk = new Scene().fill(115, 0, 0, -1);
        RoomLight before = walk.read(NORTH, 36);
        Pin pin = new Pin(new Vec(0, 0, -2), .87);
        RoomLight back = walk.fill(120, 0, 0, 0).read(SOUTH, 90);
        check(
                back.forModel(pin, SOUTH).source.distance(before.forModel(pin, NORTH).source)
                        < 1e-7,
                "the light followed the camera around the anchor");
        check(back.direct > .40, "forgot a window outside the camera view");
        check(
                diffuse(back.forModel(pin, SOUTH)).distance(diffuse(before.forModel(pin, NORTH)))
                        < 1e-6,
                "diffuse direction drifted around the pin");
        check(
                before.forModel(pin, NORTH).source.distance(pin.local(before.source)) < 1e-7,
                "world to model");
        check(new LightProbe().ambient(100, Double.NaN, Double.NaN).level == 1, "missing sensors");
        RoomLight bare = new Scene().fill(120, 0, 0, -1).read(null, 32);
        check(bare.source.x < 0 && bare.forModel(pin, null) == bare, "preview without orientation");
        System.out.println(
                "Jade ambient light, YUV, exposure, orientation and soft transitions OK");
    }
}
