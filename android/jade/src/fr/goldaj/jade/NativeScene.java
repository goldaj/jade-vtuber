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
    private final GestureDetector hold;
    private final SceneTaps taps;
    private float scale, tx, ty, downX, downY;
    private long touchTime;
    private boolean small, playing, drag, pinching, shake, registered;
    private final PhoneShake detector = new PhoneShake();
    private boolean sensorWarning;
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
                            monitor();
                            a.stageStatus(info);
                            observe();
                            host.render();
                        });
        avatar.onLook = this::lookChanged;
        addView(avatar, MATCH, MATCH);
        tx = prefs.getFloat("tx", 0);
        ty = prefs.getFloat("ty", 0);
        scale = prefs.getFloat("scale", 1);
        sensors = (SensorManager) a.getSystemService(Context.SENSOR_SERVICE);
        shake = host.flag("avatar-shake-enabled");
        pose();
        avatar.hair(host.hair.equals("floral-long-bob"));
        avatar.decoration =
                Garments.initialDecoration(prefs.getString("decoration", null), host.hair);
        if (!prefs.contains("decoration"))
            prefs.edit().putString("decoration", avatar.decoration).apply();
        avatar.shoes = Dressing.shoes(prefs.getString("shoes", "auto"));
        avatar.jewels = Garments.jewelry(prefs.getString("jewels", "auto"));
        avatar.outfit(host.garments);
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
        pinch.setQuickScaleEnabled(false);
        taps =
                new SceneTaps(
                        this,
                        a,
                        (x, y) -> {
                            if (small || !playing || camera != null) return;
                            avatar.motion.clearGaze();
                            look(2 * x / getWidth() - 1, 1 - 2 * y / getHeight());
                            performClick();
                        });
        hold =
                new GestureDetector(
                        a,
                        new GestureDetector.SimpleOnGestureListener() {
                            @Override
                            public boolean onDown(MotionEvent e) {
                                return true;
                            }

                            @Override
                            public void onLongPress(MotionEvent e) {
                                if (playing && !pinching && !small) {
                                    taps.cancel();
                                    drag = true;
                                    performHapticFeedback(HapticFeedbackConstants.LONG_PRESS);
                                }
                            }
                        });
        hold.setOnDoubleTapListener(null);
        setContentDescription(
                "Jade. Touche deux fois pour basculer le plein écran, pince pour zoomer, maintiens"
                    + " pour déplacer.");
    }

    void small(boolean value) {
        if (small != value) {
            taps.cancel();
            stopDrag();
        }
        small = value;
        monitor();
        avatar.small(small);
        invalidateOutline();
    }

    @Override
    public boolean onTouchEvent(MotionEvent e) {
        if (camera != null || !playing) return false;
        if (small) {
            taps.touch(e);
            return true;
        }
        int kind = e.getActionMasked();
        if (kind == MotionEvent.ACTION_DOWN) {
            pinching = drag = false;
            getParent().requestDisallowInterceptTouchEvent(true);
        }
        if (kind == MotionEvent.ACTION_POINTER_DOWN) {
            if (drag) save();
            stopDrag();
        }
        pinch.onTouchEvent(e);
        hold.onTouchEvent(e);
        taps.touch(e);
        int width = getWidth(), height = getHeight();
        if (drag && kind == MotionEvent.ACTION_MOVE && !pinching && width > 0 && height > 0) {
            float beforeX = tx, beforeY = ty;
            tx += (e.getX() - downX) / width;
            ty += (e.getY() - downY) / height;
            pose();
            if (ready && host.model.equals("next")) {
                float span = Math.min(width, height);
                avatar.dragBy((tx - beforeX) * width / span, (ty - beforeY) * height / span,
                        e.getEventTime() - touchTime, e.getEventTime());
            }
        }
        downX = e.getX();
        downY = e.getY();
        touchTime = e.getEventTime();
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

    private float oldScale, oldX, oldY;

    void fitting(Dressing.Frame next) {
        Dressing.Frame old = avatar.fitting;
        avatar.fitting = next;
        if ((old == null && next == null) || (old != null && next != null && old.slot == next.slot)) return;
        taps.cancel();
        stopDrag();
        if (old == null) {
            oldScale = scale;
            oldX = tx;
            oldY = ty;
        }
        tx = next == null ? oldX : 0;
        ty = next == null ? oldY : 0;
        scale = next == null ? oldScale : 1;
        pose();
    }

    private void save() {
        if (avatar.fitting != null) return;
        prefs.edit().putFloat("tx", tx).putFloat("ty", ty).putFloat("scale", scale).apply();
    }

    private void pose() {
        tx = Math.max(-.55f, Math.min(.55f, tx));
        ty = Math.max(-.6f, Math.min(.75f, ty));
        avatar.position(tx, ty, scale);
    }

    private void stopDrag() {
        drag = false;
        avatar.clearDrag();
    }

    void reset() {
        taps.cancel();
        detector.reset();
        avatar.impulse = null;
        stopDrag();
        avatar.motion.interrupt();
        cancelPerformance();
        if (camera != null) {
            camera.reset();
            return;
        }
        tx = ty = 0;
        scale = 1;
        avatar.restoreStanding();
        pose();
        save();
    }

    void shake(boolean enabled) {
        shake = enabled;
        monitor();
    }

    private void monitor() {
        boolean start =
                playing && !small && shake && camera == null && ready && host.model.equals("next");
        if (!start) {
            if (registered) sensors.unregisterListener(this);
            registered = false;
            detector.reset();
            avatar.impulse = null;
            return;
        }
        if (registered) return;
        Sensor sensor =
                sensors == null ? null : sensors.getDefaultSensor(Sensor.TYPE_ACCELEROMETER);
        if (sensor != null)
            registered = sensors.registerListener(this, sensor, SensorManager.SENSOR_DELAY_GAME);
        if (!registered && !sensorWarning) {
            sensorWarning = true;
            a.notice("L’accéléromètre n’est pas disponible sur ce téléphone.");
        }
    }

    @Override
    public void onAccuracyChanged(Sensor s, int value) {}

    @Override
    public void onSensorChanged(SensorEvent event) {
        if (!registered) return;
        float[] v = event.values;
        PhoneShake.Impulse motion =
                detector.sample(
                        event.timestamp / 1000000L,
                        v[0],
                        v[1],
                        v[2],
                        a.getWindowManager().getDefaultDisplay().getRotation(),
                        SystemClock.uptimeMillis());
        if (motion != null) avatar.impulse = motion;
    }

    void play(boolean on) {
        if (!on) {
            taps.cancel();
            stopDrag();
            avatar.motion.interrupt();
            retireGesture();
            avatar.interruptGesture(true);
        }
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

    // The expression and the optional gesture may settle on different frames.
    // Submission never owns an audio buffer. A new performance supersedes a queued one.
    private JSONObject lastGesture;
    private long gestureSerial;

    // A stopped GL queue may never deliver its callback. Close the pending
    // receipt here before the next gesture takes ownership of this channel.
    private long retireGesture() {
        gestureSerial++;
        if (lastGesture != null && lastGesture.optString("status").matches("accepted|started")) {
            stage(lastGesture.optString("value"), lastGesture.optString("side"), "interrupted");
        }
        return gestureSerial;
    }

    void cancelPerformance() {
        retireGesture();
        avatar.interruptGesture(false);
    }

    private void stage(String value, String side, String state) {
        if (host.closed || value.equals("keep")) return;
        lastGesture =
                data(
                        "value",
                        value,
                        "side",
                        side,
                        "status",
                        state.equals("unknown") ? "unavailable" : state);
        observe();
    }

    private static boolean pilot(String value) {
        return value.matches("wave|offer_palm|hand_to_heart|shrug|step_back|victory");
    }

    void perform(JSONObject gesture, boolean phrase) {
        if (gesture == null || !host.model.equals("next") || camera != null) return;
        String value = gesture.optString("value"), side = gesture.optString("side", "auto");
        if (!(pilot(value) || value.matches("nod|shake_head|keep"))
                || !side.matches("auto|left|right")) return;
        if (value.equals("keep")) {
            if (bodyShown()) avatar.perform(value, side, phrase, ignored -> {});
            return;
        }
        long serial = retireGesture();
        String thread = host.api.thread;
        long deadline = SystemClock.uptimeMillis() + 1500;
        Runnable pending =
                new Runnable() {
                    @Override
                    public void run() {
                        if (host.closed
                                || serial != gestureSerial
                                || !thread.equals(host.api.thread)) return;
                        if (playing && !ready && SystemClock.uptimeMillis() < deadline) {
                            postDelayed(this, 60);
                            return;
                        }
                        if (!bodyShown()
                                || camera != null
                                || SystemClock.uptimeMillis() >= deadline) {
                            stage(value, side, "unavailable");
                            return;
                        }
                        if (value.equals("nod") || value.equals("shake_head")) {
                            BodyMotion.Cue cue =
                                    avatar.motion.begin(
                                            "gesture", value, SystemClock.uptimeMillis(), 0, 0);
                            if (cue == null) {
                                stage(value, side, "unavailable");
                                return;
                            }
                            stage(value, side, "accepted");
                            postDelayed(
                                    () -> {
                                        if (serial == gestureSerial && !host.closed)
                                            stage(value, side, avatar.motion.result(cue));
                                    },
                                    cue.duration);
                            return;
                        }
                        avatar.perform(
                                value,
                                side,
                                phrase,
                                state -> {
                                    if (!host.closed
                                            && thread.equals(host.api.thread)
                                            && serial == gestureSerial) stage(value, side, state);
                                });
                    }
                };
        pending.run();
    }

    private final Runnable reportLook = this::observe;

    void lookChanged() {
        removeCallbacks(reportLook);
        postDelayed(reportLook, 60);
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
            if (show && camera == null && avatar.hasJoints) {
                body.put("jointMotion", true);
                if (lastGesture != null) body.put("performance", lastGesture);
            }
            if (show && camera == null && avatar.hasDressing) {
                JSONObject look = a.wardrobe(avatar);
                if (look != null) body.put("wardrobe", look).put("canDress", true);
            }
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
        if (kind.equals("gesture") && pilot(v)) {
            if (camera != null || !avatar.hasJoints) {
                ack(id, "unavailable");
                return;
            }
            String origin = host.api.thread;
            long serial = retireGesture();
            avatar.perform(
                    v,
                    "auto",
                    false,
                    status -> {
                        if (host.closed || !origin.equals(host.api.thread)) return;
                        if (serial == gestureSerial) stage(v, "auto", status);
                        if (!status.equals("accepted") && !status.equals("started"))
                            ack(id, status);
                    });
            return;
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
        taps.cancel();
        stopDrag();
        avatar.motion.interrupt();
        retireGesture();
        avatar.interruptGesture(true);
        if (camera == null) {
            camera =
                    new ArScene(
                            a,
                            avatar.motion,
                            this::observe,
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
