package fr.goldaj.jade;

import static fr.goldaj.jade.Ui.*;

import android.content.*;
import android.graphics.Outline;
import android.hardware.*;
import android.os.*;
import android.view.*;
import android.widget.*;

import org.json.*;

/** A stable composition. The renderers are never reparented during navigation. */
final class NativeScene extends FrameLayout implements SensorEventListener {
    final RoomView backdrop;
    final Avatar avatar;
    private final JadeSession host;
    private final JadeActivity a;
    private final SensorManager sensors;
    private final SharedPreferences prefs;
    private final ScaleGestureDetector pinch;
    private final GestureDetector taps;
    private float scale, tx, ty, downX, downY;
    private boolean small, playing, drag, pinching, shake, registered;
    private long shaken;
    private int sequence;
    private String intent = "neutral";
    private ArScene camera;
    private boolean ready;
    private final Runnable lookAway = () -> look(0, 0);
    private final Runnable idle =
            () -> {
                intent = "neutral";
                observe();
            };

    NativeScene(JadeActivity activity, JadeSession session) {
        super(activity);
        a = activity;
        host = session;
        prefs = host.prefs;
        setClipToOutline(true);
        setOutlineProvider(
                new ViewOutlineProvider() {
                    @Override
                    public void getOutline(View view, Outline out) {
                        out.setRoundRect(
                                0,
                                0,
                                view.getWidth(),
                                view.getHeight(),
                                a.fullscreen ? 0 : a.ui.dp(18));
                    }
                });
        backdrop = new RoomView(a);
        addView(backdrop, MATCH, MATCH);
        avatar =
                new Avatar(
                        a,
                        host.model,
                        info -> {
                            if (host.closed) return;
                            ready = info.isEmpty();
                            a.stageStatus(info);
                            observe();
                        });
        addView(avatar, MATCH, MATCH);
        tx = prefs.getFloat("tx", 0);
        ty = prefs.getFloat("ty", 0);
        scale = prefs.getFloat("scale", 1);
        sensors = (SensorManager) a.getSystemService(Context.SENSOR_SERVICE);
        shake = host.flag("avatar-shake-enabled");
        pose();
        avatar.hair(host.hair.equals("floral-long-bob"));
        backdrop.motion(host.flag("portrait-motion-enabled"));
        pinch =
                new ScaleGestureDetector(
                        a,
                        new ScaleGestureDetector.SimpleOnScaleGestureListener() {
                            @Override
                            public boolean onScaleBegin(ScaleGestureDetector d) {
                                pinching = true;
                                drag = false;
                                return true;
                            }

                            @Override
                            public boolean onScale(ScaleGestureDetector d) {
                                float old = scale;
                                scale = Math.max(.55f, Math.min(3.2f, scale * d.getScaleFactor()));
                                tx += (d.getFocusX() / getWidth() - .5f - tx) * (1 - scale / old);
                                ty += (d.getFocusY() / getHeight() - .35f - ty) * (1 - scale / old);
                                pose();
                                return true;
                            }
                        });
        taps =
                new GestureDetector(
                        a,
                        new GestureDetector.SimpleOnGestureListener() {
                            @Override
                            public boolean onDown(MotionEvent e) {
                                return true;
                            }

                            @Override
                            public boolean onDoubleTap(MotionEvent e) {
                                reset();
                                return true;
                            }

                            @Override
                            public void onLongPress(MotionEvent e) {
                                if (!pinching) {
                                    drag = true;
                                    performHapticFeedback(HapticFeedbackConstants.LONG_PRESS);
                                }
                            }

                            @Override
                            public boolean onSingleTapConfirmed(MotionEvent e) {
                                if (!pinching) {
                                    avatar.motion.clearGaze();
                                    look(
                                            2 * e.getX() / getWidth() - 1,
                                            1 - 2 * e.getY() / getHeight());
                                    performClick();
                                }
                                return true;
                            }
                        });
        setContentDescription(
                "Jade. Pince pour zoomer, maintiens pour déplacer, touche deux fois pour"
                    + " recentrer.");
    }

    void small(boolean value) {
        small = value;
        avatar.small(small);
        invalidateOutline();
    }

    @Override
    public boolean onTouchEvent(MotionEvent e) {
        if (small || camera != null) return false;
        int kind = e.getActionMasked();
        if (kind == MotionEvent.ACTION_DOWN) {
            pinching = drag = false;
            getParent().requestDisallowInterceptTouchEvent(true);
        }
        pinch.onTouchEvent(e);
        taps.onTouchEvent(e);
        if (drag && kind == MotionEvent.ACTION_MOVE && !pinching) {
            tx += (e.getX() - downX) / getWidth();
            ty += (e.getY() - downY) / getHeight();
            pose();
        }
        downX = e.getX();
        downY = e.getY();
        if (kind == MotionEvent.ACTION_UP || kind == MotionEvent.ACTION_CANCEL) {
            if (drag || pinching) save();
            drag = false;
            getParent().requestDisallowInterceptTouchEvent(false);
        }
        return true;
    }

    @Override
    public boolean performClick() {
        super.performClick();
        return true;
    }

    private void save() {
        prefs.edit().putFloat("tx", tx).putFloat("ty", ty).putFloat("scale", scale).apply();
    }

    private void pose() {
        tx = Math.max(-.55f, Math.min(.55f, tx));
        ty = Math.max(-.6f, Math.min(.75f, ty));
        avatar.position(tx, ty, scale);
    }

    void reset() {
        avatar.motion.interrupt();
        if (camera != null) {
            camera.reset();
            return;
        }
        tx = ty = 0;
        scale = 1;
        avatar.gesture("stand");
        pose();
        save();
    }

    void shake(boolean enabled) {
        shake = enabled;
        monitor();
    }

    private void monitor() {
        boolean start = playing && shake && camera == null;
        if (start == registered || sensors == null) return;
        if (!start) {
            sensors.unregisterListener(this);
            registered = false;
            return;
        }
        Sensor sensor = sensors.getDefaultSensor(Sensor.TYPE_ACCELEROMETER);
        if (sensor != null)
            registered = sensors.registerListener(this, sensor, SensorManager.SENSOR_DELAY_GAME);
    }

    @Override
    public void onAccuracyChanged(Sensor s, int value) {}

    @Override
    public void onSensorChanged(SensorEvent event) {
        float[] v = event.values;
        long now = SystemClock.elapsedRealtime();
        if (now - shaken > 2500 && v[0] * v[0] + v[1] * v[1] + v[2] * v[2] > 390) {
            shaken = now;
            express("surprised");
            avatar.gesture("shake_head");
        }
    }

    void play(boolean on) {
        if (!on) avatar.motion.interrupt();
        playing = on;
        monitor();
        backdrop.active(on && camera == null);
        avatar.animate(on && camera == null);
        if (camera != null) camera.play(on);
    }

    void look(float x, float y) {
        avatar.look(x, y);
        removeCallbacks(lookAway);
        if (x != 0 || y != 0) postDelayed(lookAway, 1800);
    }

    void mouth(float open) {
        avatar.speak(open);
        if (camera != null) camera.mouth(open);
    }

    void express(String next) {
        if (!next.matches(
                "neutral|excited|playful|tender|reassuring|serious|curious|surprised|angry|sad"))
            next = "neutral";
        intent = next;
        avatar.intent(next);
        if (camera != null) camera.express(next);
        removeCallbacks(idle);
        postDelayed(idle, 3700);
        observe();
    }

    void observe() {
        if (!host.online || host.closed) return;
        boolean show = bodyShown();
        JSONObject body =
                data(
                        "version",
                        1,
                        "sequence",
                        ++sequence,
                        "instance",
                        host.api.bodyId,
                        "model",
                        !show ? "unavailable" : camera == null ? "r21" : "jade-3d",
                        "phase",
                        !show ? "unavailable" : intent.equals("neutral") ? "idle" : "started",
                        "intent",
                        show ? intent : "neutral",
                        "visible",
                        show);
        JSONArray supported = new JSONArray();
        if (show)
            for (String s : new String[] {"intent", "gesture", "gaze", "posture", "reset"})
                supported.put(s);
        try {
            body.put("capabilities", supported);
        } catch (JSONException ignored) {
        }
        host.api.report("/api/body-state", body);
    }

    private boolean bodyShown() {
        return playing && (camera != null ? camera.ready() : ready && host.model.equals("next"));
    }

    void cue(JSONObject ticket) {
        JSONObject cmd = ticket.optJSONObject("command");
        if (cmd == null) return;
        String id = ticket.optString("id"),
                kind = cmd.optString("kind"),
                v = cmd.optString("value");
        if (!bodyShown()) {
            ack(id, "unavailable");
            return;
        }
        float side = v.equals("left") ? -1 : v.equals("right") ? 1 : 0, pitch = 0;
        JSONObject focus = ticket.optJSONObject("focus");
        if (focus != null) {
            android.graphics.PointF point =
                    camera == null && kind.equals("gaze")
                            ? backdrop.direction(focus, avatar.eyesX, avatar.eyesY)
                            : null;
            if (point == null) {
                ack(id, "unavailable");
                return;
            }
            side = point.x;
            pitch = point.y;
        }
        BodyMotion motion = avatar.motion;
        BodyMotion.Cue cue = motion.begin(kind, v, SystemClock.uptimeMillis(), side, pitch);
        if (cue == null) {
            ack(id, "unavailable");
            return;
        }
        String thread = host.api.thread;
        postDelayed(
                () -> {
                    if (host.closed || !thread.equals(host.api.thread)) return;
                    ack(id, bodyShown() ? motion.result(cue) : "interrupted");
                },
                cue.duration);
    }

    private void ack(String id, String status) {
        host.api.report(JadeSession.PRESENT, data("motion", data("id", id, "status", status)));
    }

    boolean ar() {
        return camera != null;
    }

    void toggleAr() {
        avatar.motion.interrupt();
        if (camera == null) {
            camera =
                    new ArScene(
                            a,
                            avatar.motion,
                            err -> {
                                a.notice(err);
                                if (ar()) toggleAr();
                            });
            addView(camera, MATCH, MATCH);
        } else {
            camera.dispose();
            removeView(camera);
            camera = null;
            a.stageStatus("");
        }
        avatar.setAlpha(camera == null ? 1 : 0);
        play(playing);
        observe();
        host.render();
    }

    void close() {
        removeCallbacks(lookAway);
        removeCallbacks(idle);
        play(false);
        backdrop.shutdown();
        avatar.close();
        if (camera != null) camera.dispose();
    }
}
