package fr.goldaj.jade;

/**
 * Camera geometry in metres. Convert Android east, north, up once, at the edge, to the glTF and
 * salon convention X east, Y up, Z south.
 */
final class ArSpace {
    private ArSpace() {}

    static final Vec ZERO = new Vec(0, 0, 0);

    static double clamp(double x, double low, double high) {
        return Math.max(low, Math.min(x, high));
    }

    static final class Vec {
        final double x, y, z;

        Vec(double x, double y, double z) {
            this.x = x;
            this.y = y;
            this.z = z;
        }

        Vec add(Vec v) {
            return new Vec(x + v.x, y + v.y, z + v.z);
        }

        Vec sub(Vec v) {
            return new Vec(x - v.x, y - v.y, z - v.z);
        }

        Vec mul(double k) {
            return new Vec(x * k, y * k, z * k);
        }

        Vec cross(Vec v) {
            return new Vec(y * v.z - z * v.y, z * v.x - x * v.z, x * v.y - y * v.x);
        }

        double dot(Vec v) {
            return x * v.x + y * v.y + z * v.z;
        }

        double norm() {
            return Math.sqrt(dot(this));
        }

        Vec unit() {
            return mul(1 / Math.max(1e-10, norm()));
        }

        double distance(Vec v) {
            return sub(v).norm();
        }
    }

    static final class Basis {
        final Vec right, up, back;

        Basis(Vec right, Vec up, Vec back) {
            this.right = right;
            this.up = up;
            this.back = back;
        }

        Basis(float[] rotation) {
            this(axis(rotation, 0), axis(rotation, 1), axis(rotation, 2));
        }

        private static Vec axis(float[] m, int i) {
            return new Vec(m[i], m[i + 6], -m[i + 3]);
        }

        Vec ray(double u, double v) {
            return new Vec(
                    right.x * u + up.x * v - back.x,
                    right.y * u + up.y * v - back.y,
                    right.z * u + up.z * v - back.z);
        }

        Basis between(Basis other, double t) {
            Vec z = back.mul(1 - t).add(other.back.mul(t)).unit();
            Vec r = right.mul(1 - t).add(other.right.mul(t));
            Vec x = r.sub(z.mul(z.dot(r))).unit();
            return new Basis(x, z.cross(x), z);
        }

        // Counter-rotate the display axes while keeping the optical axis.
        Basis turn(int quarter) {
            switch (quarter & 3) {
                case 1:
                    return new Basis(up.mul(-1), right, back);
                case 2:
                    return new Basis(right.mul(-1), up.mul(-1), back);
                case 3:
                    return new Basis(up, right.mul(-1), back);
                default:
                    return this;
            }
        }

        double alignment(Basis b) {
            return Math.min(back.dot(b.back), right.dot(b.right));
        }
    }

    static final class Pin {
        final Vec position;
        final double yaw;

        Pin(Vec position, double yaw) {
            this.position = position;
            this.yaw = yaw;
        }

        static Pin place(Basis basis, Vec eye, double tx, double ty, double x, double y) {
            if (basis == null || !(x >= 0 && x <= 1 && y >= 0 && y <= 1 && eye.y > 0)) return null;
            Vec ray = basis.ray((2 * x - 1) * tx, (1 - 2 * y) * ty);
            if (!(ray.y < -.06)) return null;
            Vec hit = eye.add(ray.mul(-eye.y / ray.y));
            double distance = Math.hypot(hit.x - eye.x, hit.z - eye.z);
            if (!(distance <= 4 && distance >= .10)) return null;
            return new Pin(new Vec(hit.x, 0, hit.z), Math.atan2(eye.x - hit.x, eye.z - hit.z));
        }

        Vec local(Vec world) {
            double c = Math.cos(yaw), s = Math.sin(yaw);
            return new Vec(c * world.x - s * world.z, world.y, s * world.x + c * world.z);
        }
    }

    /**
     * Immutable optical snapshot passed from the camera to Filament. The measured GLB already spans
     * 0 to 1.30 m. Move the viewer around the fixed model, scaling about the soles only when the
     * user explicitly pinches.
     */
    static final class Viewpoint {
        final Vec eye, up, back, right;
        final double tx, ty;

        Viewpoint(Basis b, Vec pose, Pin pin, double tx, double ty, double scale) {
            this.tx = tx;
            this.ty = ty;
            eye = pin.local(pose.sub(pin.position)).mul(1 / scale);
            up = pin.local(b.up);
            back = pin.local(b.back);
            right = pin.local(b.right);
        }

        // Non-metric preview before the first touch, or on a phone without an attitude sensor.
        Viewpoint(double x, double y, double fraction, double tx, double ty) {
            this.tx = tx;
            this.ty = ty;
            double distance = 1.30 / (2 * ty * fraction);
            eye = new Vec((1 - 2 * x) * distance * tx, (2 * y - 1) * distance * ty, distance);
            right = new Vec(1, 0, 0);
            up = new Vec(0, 1, 0);
            back = new Vec(0, 0, 1);
        }

        boolean project(double x, double y, double z, float[] out, int off) {
            double u = x - eye.x, v = y - eye.y, w = z - eye.z;
            double depth = -(u * back.x + v * back.y + w * back.z);
            if (!(depth > .06)) return false;
            out[off] = (float) (.5 + (u * right.x + v * right.y + w * right.z) / (2 * depth * tx));
            out[off + 1] = (float) (.5 - (u * up.x + v * up.y + w * up.z) / (2 * depth * ty));
            return true;
        }

        boolean visible() {
            // Intersect the actual dress / head bounds with the five near/side planes.
            Vec center = new Vec(-eye.x, .65 - eye.y, -eye.z);
            if (-back.dot(center) + extent(back) < .06) return false;
            return inside(center, right, tx) && inside(center, up, ty);
        }

        private boolean inside(Vec center, Vec axis, double tan) {
            Vec normal = back.mul(-tan);
            Vec a = normal.add(axis), b = normal.sub(axis);
            return a.dot(center) + extent(a) >= 0 && b.dot(center) + extent(b) >= 0;
        }

        private double extent(Vec d) {
            return .245 * Math.abs(d.x) + .70 * Math.abs(d.y) + .245 * Math.abs(d.z);
        }
    }
}
