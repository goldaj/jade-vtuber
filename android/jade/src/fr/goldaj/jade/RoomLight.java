package fr.goldaj.jade;

import static fr.goldaj.jade.ArSpace.*;

/** Immutable light sample. All multipliers are in linear RGB, not display RGB. */
final class RoomLight {
    static final Vec SKY = new Vec(-.38, .78, .54).unit();
    static final RoomLight NEUTRAL = new RoomLight(1, .24, 1, 1, 1, SKY, false);

    final float level, direct, red, green, blue;
    private final boolean oriented;
    final Vec source; // Unit vector towards the light, not the direction photons travel.

    RoomLight(
            double level,
            double direct,
            double red,
            double green,
            double blue,
            Vec source,
            boolean oriented) {
        this.level = (float) level;
        this.direct = (float) direct;
        this.red = (float) red;
        this.green = (float) green;
        this.blue = (float) blue;
        this.source = source;
        this.oriented = oriented;
    }

    RoomLight forModel(Pin anchor, Basis preview) {
        if (!oriented) return this;
        Vec d;
        if (anchor != null) d = anchor.local(source);
        else if (preview != null) {
            // Before placement the preview faces the screen.
            d =
                    new Vec(
                                    source.dot(preview.right),
                                    Math.max(.25, source.dot(preview.up)),
                                    source.dot(preview.back))
                            .unit();
        } else d = SKY;
        return new RoomLight(level, direct, red, green, blue, d, false);
    }

    /**
     * Limit a sudden change when a window first enters the image. Operate only after both source
     * vectors are in model space.
     */
    RoomLight fromDirection(Vec previous, long millis) {
        double angle = Math.acos(clamp(previous.dot(source), -1, 1));
        double step = Math.toRadians(145) * clamp(millis, 0, 300) / 1000;
        if (angle < 1e-4 || angle <= step) return this;
        Vec d = previous.mul(Math.sin(angle - step)).add(source.mul(Math.sin(step))).unit();
        return new RoomLight(level, direct, red, green, blue, d, false);
    }

    /**
     * Rotate a broad sky lobe towards the dominant area of the room. A second term in the
     * irradiance field still reaches a fold that faces away from the narrow key. Both terms stay in
     * the model's coordinates.
     */
    void diffuseFrame(float[] rotation) {
        double support = clamp((direct - .20) / .30, 0, 1);
        Vec sky =
                new Vec(
                                source.x * support,
                                1.0 - support * .76 + source.y * support,
                                source.z * support)
                        .unit();
        Vec right = new Vec(sky.y, -sky.x, 0).unit();
        Vec back = right.cross(sky);
        put(rotation, 0, right);
        put(rotation, 3, sky);
        put(rotation, 6, back);
    }

    private static void put(float[] m, int offset, Vec v) {
        m[offset] = (float) v.x;
        m[offset + 1] = (float) v.y;
        m[offset + 2] = (float) v.z;
    }

    // Keep an artist-controlled floor to the fill. The textures themselves contain
    // some painted shadow. Avoid multiplying those by a second deep shadow.
    float fill() {
        return level * (1.0f - .27f * direct);
    }

    float key() {
        return (float) Math.PI * level * direct;
    }
}
