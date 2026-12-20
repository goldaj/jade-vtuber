package fr.goldaj.jade;

import android.content.Context;
import android.graphics.*;
import android.view.View;

/** Project soft floor contact in the same model coordinates as the two shoes. */
final class ContactShadow extends View {
    private static final float[] FLOOR = {-.22f, -.18f, .22f, -.18f, .22f, .18f, -.22f, .18f};
    private final float[] corners = new float[8];
    private final Matrix transform = new Matrix();
    private final Paint soft = paint(0x30110a12), sole = paint(0x40110a12);
    private ArSpace.Viewpoint camera;
    private RoomLight light;

    ContactShadow(Context c) {
        super(c);
        setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);
    }

    private static Paint paint(int color) {
        Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
        p.setShader(
                new RadialGradient(
                        0,
                        0,
                        1,
                        new int[] {color, color, color & 0xffffff},
                        new float[] {0, .24f, 1},
                        Shader.TileMode.CLAMP));
        return p;
    }

    void show(ArSpace.Viewpoint camera, RoomLight light) {
        if (this.camera == null && camera == null) return;
        this.camera = camera;
        this.light = light;
        invalidate();
    }

    private void ellipse(Canvas canvas, Paint paint, float x, float z, float rx, float rz) {
        canvas.save();
        canvas.translate(x, z);
        canvas.scale(rx, rz);
        canvas.drawCircle(0, 0, 1, paint);
        canvas.restore();
    }

    @Override
    protected void onDraw(Canvas canvas) {
        if (camera == null) return;
        for (int i = 0; i < 8; i += 2) {
            if (!camera.project(FLOOR[i], .001, FLOOR[i + 1], corners, i)) return;
            corners[i] *= getWidth();
            corners[i + 1] *= getHeight();
        }
        if (!transform.setPolyToPoly(FLOOR, 0, corners, 0, 4)) return;
        int alpha = Math.min(255, Math.round(255 * (.65f + .35f * light.level)));
        sole.setAlpha(alpha);
        soft.setAlpha(alpha);
        canvas.save();
        canvas.concat(transform);
        // A short penumbra extends away from the measured source. The two
        // contact patches stay exactly under the shoes at every light angle.
        float x = (float) light.source.x, z = (float) light.source.z;
        float reach = Math.min(.38f, light.direct * .45f / (float) light.source.y);
        canvas.save();
        canvas.translate(-x * reach * .56f, -z * reach * .56f);
        canvas.rotate((float) Math.toDegrees(Math.atan2(z, x)));
        soft.setAlpha(Math.round(alpha * light.direct * 1.45f));
        ellipse(canvas, soft, 0, 0, .185f + reach * .76f, .14f);
        canvas.restore();
        soft.setAlpha(alpha);
        ellipse(canvas, soft, -.005f, .008f, .22f, .18f);
        ellipse(canvas, sole, -.05f, .031f, .046f, .091f);
        ellipse(canvas, sole, .04f, .031f, .046f, .091f);
        canvas.restore();
    }
}
