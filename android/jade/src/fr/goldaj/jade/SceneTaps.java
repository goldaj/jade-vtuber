package fr.goldaj.jade;

import android.view.MotionEvent;
import android.view.View;

/**
 * Recognise the same two short releases as on the web. Keep single-tap placement pending until the
 * second tap can no longer turn it into a fullscreen gesture.
 */
final class SceneTaps {
    interface Tap {
        void at(float x, float y);
    }

    private final View scene;
    private final float slop, radius;
    private final Tap single;
    private final Runnable toggle, confirm;
    private boolean tracking, pending;
    private float downX, downY, x, y;
    private long release;

    SceneTaps(View scene, JadeActivity activity, Tap single) {
        this.scene = scene;
        this.single = single;
        slop = activity.ui.dp(12);
        radius = activity.ui.dp(32);
        toggle = activity::toggleSceneFullscreen;
        confirm =
                () -> {
                    pending = false;
                    if (scene.isShown()) this.single.at(x, y);
                };
    }

    void cancel() {
        tracking = pending = false;
        scene.removeCallbacks(confirm);
    }

    void touch(MotionEvent e) {
        int kind = e.getActionMasked();
        if (kind == MotionEvent.ACTION_DOWN) {
            tracking = true;
            downX = e.getX();
            downY = e.getY();
            return;
        }
        if (!tracking) return;
        if (e.getPointerCount() != 1
                || kind == MotionEvent.ACTION_CANCEL
                || e.getEventTime() - e.getDownTime() > 300
                || Math.hypot(e.getX() - downX, e.getY() - downY) > slop) {
            cancel();
            return;
        }
        if (kind != MotionEvent.ACTION_UP) return;
        tracking = false;
        scene.removeCallbacks(confirm);
        if (pending
                && e.getEventTime() - release <= 350
                && Math.hypot(e.getX() - x, e.getY() - y) <= radius) {
            pending = false;
            toggle.run();
            return;
        }
        pending = true;
        release = e.getEventTime();
        x = e.getX();
        y = e.getY();
        scene.postDelayed(confirm, 351);
    }
}
