package fr.goldaj.jade;

import android.app.Activity;
import android.app.Instrumentation;
import android.content.Intent;
import android.graphics.Bitmap;
import android.os.Bundle;
import android.os.SystemClock;
import android.widget.FrameLayout;

import java.io.File;
import java.io.FileOutputStream;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.TimeUnit;

/** Test-only. Runs the actual TextureView and GLES renderer without pairing or microphone. */
public final class GestureRecette extends Instrumentation {
    private Avatar avatar;
    private JadeActivity activity;
    private String current;
    private final LinkedBlockingQueue<String> stages = new LinkedBlockingQueue<>();
    private final List<String> report = new ArrayList<>();
    private long submitted;
    private File directory;

    @Override
    public void onCreate(Bundle args) {
        super.onCreate(args);
        start();
    }

    private void waitFor(String expected) throws Exception {
        String actual = stages.poll(9, TimeUnit.SECONDS);
        if (!expected.equals(actual))
            throw new AssertionError(current + " expected " + expected + ", got " + actual);
        report.add(current + ":" + actual + "+" + (SystemClock.uptimeMillis() - submitted));
    }

    // A stage is emitted by the player before the GPU presents its output. On a
    // software renderer the previous pose can stay on the TextureView for several frames.
    private volatile CountDownLatch presentation;

    private void awaitTexture(int frames) throws Exception {
        CountDownLatch ready = new CountDownLatch(frames);
        presentation = ready;
        try {
            if (!ready.await(4, TimeUnit.SECONDS))
                throw new AssertionError("Texture stalled during " + current);
        } finally {
            presentation = null;
        }
    }

    private void capture(String label) throws Exception {
        final Bitmap[] bitmap = new Bitmap[1];
        runOnMainSync(
                () ->
                        bitmap[0] =
                                avatar.getBitmap(
                                        540,
                                        Math.round(540f * avatar.getHeight() / avatar.getWidth())));
        if (bitmap[0] == null) throw new AssertionError("Missing surface");
        try (FileOutputStream stream = new FileOutputStream(new File(directory, label + ".png"))) {
            int opaque = 0;
            for (int x = 0; x < 540; x += 5)
                for (int y = 0; y < bitmap[0].getHeight(); y += 5)
                    if ((bitmap[0].getPixel(x, y) >>> 24) > 160) opaque++;
            if (opaque < 500) throw new AssertionError("Empty frame at " + label);
            if (!bitmap[0].compress(Bitmap.CompressFormat.PNG, 100, stream))
                throw new AssertionError("Unable to capture " + label);
        } finally {
            bitmap[0].recycle();
        }
    }

    // Read the same GL view that the device draws. This code exists only in
    // the separate, unpaired instrumentation APK.
    private Object member(Object parent, String name) throws ReflectiveOperationException {
        java.lang.reflect.Field field = parent.getClass().getDeclaredField(name);
        field.setAccessible(true);
        return field.get(parent);
    }

    private double rearTravel;

    private void checkHair(boolean bob) throws Exception {
        android.os.Handler gl = (android.os.Handler) member(avatar, "gl");
        java.util.concurrent.FutureTask<Boolean> test =
                new java.util.concurrent.FutureTask<>(
                        () -> {
                            Object joints = member(member(avatar, "rig"), "joints");
                            org.vtubephysicslab.hair.StrandRig solver =
                                    (org.vtubephysicslab.hair.StrandRig) member(joints, "strands");
                            if (solver == null || solver.active() != bob) return false;
                            boolean back = false;
                            for (org.vtubephysicslab.hair.StrandRig.Panel p : solver.panels) {
                                if (p.name.endsWith("_BOB_BACK")) {
                                    back = true;
                                    if (p.uv.length / 2 <= p.count) return false;
                                    if (bob) {
                                        // Only the original surface, never the new loose ends.
                                        float[] base = (float[]) member(p, "base");
                                        float[] out = (float[]) member(p, "out");
                                        for (int i = 0; i < p.count * 2; i += 2)
                                            rearTravel =
                                                    Math.max(
                                                            rearTravel,
                                                            Math.abs(out[i] - base[i])
                                                                    / solver.unit);
                                    }
                                } else if (!p.name.contains("BOB_LOCK_")) continue;
                                int index =
                                        (int)
                                                joints.getClass()
                                                        .getMethod("index", String.class)
                                                        .invoke(joints, p.name);
                                int count =
                                        (int)
                                                joints.getClass()
                                                        .getMethod(
                                                                "getDrawableVertexCount", int.class)
                                                        .invoke(joints, index);
                                if (count != (bob ? p.uv.length / 2 : p.count)) return false;
                            }
                            return back;
                        });
        gl.post(test);
        if (!test.get(4, TimeUnit.SECONDS)) throw new AssertionError("Wrong strand layout");
    }

    private void hair() throws Exception {
        runOnMainSync(
                () -> {
                    avatar.hair(true);
                    avatar.outfit(Garments.preset("green"));
                    avatar.position(0, .04f, 1.17f);
                    avatar.intent("neutral");
                });
        awaitTexture(4);
        checkHair(true);
        capture("bob-rest");
        for (int side : new int[] {-1, 1}) {
            for (int i = 0; i < 10; i++) {
                runOnMainSync(
                        () -> avatar.dragBy(.068f * side, -.012f, 32, SystemClock.uptimeMillis()));
                SystemClock.sleep(32);
            }
            awaitTexture(1);
            checkHair(true);
            capture(side < 0 ? "bob-left" : "bob-right");
        }
        runOnMainSync(
                () ->
                        avatar.impulse =
                                new PhoneShake.Impulse(-.96f, .43f, 1, SystemClock.uptimeMillis()));
        awaitTexture(2);
        checkHair(true);
        capture("bob-shake");
        if (!(rearTravel > 1)) throw new AssertionError("Static rear hair during manipulation");
        report.add("rear hair motion (model px): " + Math.round(rearTravel));
        SystemClock.sleep(1150);
        runOnMainSync(
                () -> {
                    avatar.hair(false);
                    avatar.clearDrag();
                });
        awaitTexture(3);
        checkHair(false);
        capture("classic-after-bob");
        report.add("bob drag, shake and classic reset");
    }

    private void pose(
            String name, String outfit, String side, String intent, int time, boolean tight)
            throws Exception {
        pose(name, name, Garments.preset(outfit), side, intent, time, tight);
    }

    private void pose(
            String label,
            String name,
            Garments outfit,
            String side,
            String intent,
            int time,
            boolean tight)
            throws Exception {
        current = label;
        boolean held = name.equals("hand_to_heart") || name.equals("offer_palm");
        submitted = SystemClock.uptimeMillis();
        runOnMainSync(
                () -> {
                    avatar.hair(tight);
                    avatar.position(0, tight ? -.02f : -.035f, tight ? 1f : .76f);
                    avatar.outfit(outfit);
                    avatar.intent(intent);
                    avatar.voice(held);
                    avatar.perform(name, side, held, stages::add);
                });
        waitFor("accepted");
        waitFor("started");
        SystemClock.sleep(time);
        awaitTexture(held ? 2 : 1);
        capture(label);
        if (held) {
            SystemClock.sleep(1050);
            if (!stages.isEmpty()) throw new AssertionError("hold ended early");
            if (name.equals("hand_to_heart")) {
                runOnMainSync(() -> avatar.outfit(Garments.preset("winter")));
                SystemClock.sleep(480);
                awaitTexture(2);
                capture("held_change");
            }
            runOnMainSync(() -> avatar.voice(false));
        }
        waitFor("confirmed");
    }

    // Only the offline test package injects events. There is no network, microphone,
    // pairing or hook exposed by the app. Keep the Activity's real NativeScene pipeline.
    private void receive(String session, String event, String id, String gesture) {
        try {
            NativeLive live = activity.session.live;
            java.lang.reflect.Method receive =
                    NativeLive.class.getDeclaredMethod("receive", org.json.JSONObject.class);
            receive.setAccessible(true);
            org.json.JSONObject message =
                    Ui.data(
                            "session_id",
                            session,
                            "type",
                            event,
                            "turn_id",
                            id,
                            "intent",
                            "tender",
                            "gesture",
                            Ui.data("value", gesture, "side", "right"));
            receive.invoke(live, message);
        } catch (Exception e) {
            throw new AssertionError(e);
        }
    }

    private org.json.JSONObject receipt() {
        final org.json.JSONObject[] value = new org.json.JSONObject[1];
        runOnMainSync(
                () -> {
                    try {
                        java.lang.reflect.Field field =
                                NativeScene.class.getDeclaredField("lastGesture");
                        field.setAccessible(true);
                        value[0] = (org.json.JSONObject) field.get(activity.session.scene);
                    } catch (Exception e) {
                        throw new AssertionError(e);
                    }
                });
        return value[0];
    }

    private void liveStage(String value, String state) {
        long until = SystemClock.uptimeMillis() + 3700;
        org.json.JSONObject last;
        do {
            last = receipt();
            if (last != null
                    && last.optString("value").equals(value)
                    && last.optString("status").equals(state)) {
                report.add(
                        "live."
                                + value
                                + ":"
                                + state
                                + "+"
                                + (SystemClock.uptimeMillis() - submitted));
                return;
            }
            SystemClock.sleep(16);
        } while (SystemClock.uptimeMillis() < until);
        throw new AssertionError(value + " " + state + " missing, last " + last);
    }

    private void live() throws Exception {
        current = "live";
        final String session = "offline-test";
        java.lang.reflect.Field field = NativeLive.class.getDeclaredField("session");
        field.setAccessible(true);
        runOnMainSync(
                () -> {
                    try {
                        field.set(activity.session.live, session);
                    } catch (Exception e) {
                        throw new AssertionError(e);
                    }
                    avatar.position(0, -.035f, .76f);
                    avatar.outfit(Garments.preset("winter"));
                    receive(session, "intent_pending", "face-12", "wave");
                    receive("retired", "intent", "face-14", "victory");
                    receive(session, "intent", "face-11", "victory");
                });
        SystemClock.sleep(160);
        if (receipt() != null) throw new AssertionError("stale Live gesture");
        submitted = SystemClock.uptimeMillis();
        runOnMainSync(() -> receive(session, "intent", "face-12", "hand_to_heart"));
        liveStage("hand_to_heart", "started");
        runOnMainSync(
                () -> {
                    receive(session, "intent", "face-12", "shrug");
                    receive(session, "intent", "face-10", "wave");
                    avatar.voice(true);
                });
        long lead = SystemClock.uptimeMillis() - submitted;
        // Hold across synthetic speaking frames and brief pauses after the authored clip ends.
        for (int frame = 0; frame < 32; frame++) {
            final float lip = frame % 4 == 0 ? 0f : frame % 2 == 0 ? .72f : .3f;
            runOnMainSync(() -> activity.session.scene.mouth(lip));
            SystemClock.sleep(85);
        }
        liveStage("hand_to_heart", "started");
        capture("live-held");
        runOnMainSync(
                () -> {
                    activity.session.scene.mouth(0);
                    avatar.voice(false);
                    receive(session, "intent_pending", "face-13", "shrug");
                    receive(session, "intent", "face-13", "victory");
                });
        liveStage("victory", "started");
        SystemClock.sleep(490);
        runOnMainSync(() -> activity.session.scene.play(false));
        liveStage("victory", "interrupted");
        runOnMainSync(
                () -> {
                    activity.session.scene.play(true);
                    receive(session, "intent", "face-12", "offer_palm");
                    receive(session, "intent", "face-13", "wave");
                    try {
                        field.set(activity.session.live, "");
                    } catch (Exception e) {
                        throw new AssertionError(e);
                    }
                });
        SystemClock.sleep(210);
        liveStage("victory", "interrupted");
        report.add("Live first gesture update before synthetic audio +" + lead + "ms");
    }

    private final List<Long> intervals = new ArrayList<>();
    private long previousFrame;

    // Same view, same clothes, same expression, no captures during either window.
    // These are texture deliveries on a virtual GPU. They are not handset FPS.
    private void measure(boolean held, Bundle outcome) throws Exception {
        current = held ? "held" : "rest-window";
        submitted = SystemClock.uptimeMillis();
        runOnMainSync(
                () -> {
                    avatar.position(0, -.035f, .76f);
                    avatar.hair(false);
                    avatar.outfit(Garments.preset("winter"));
                    avatar.intent("neutral");
                    if (held) {
                        avatar.voice(true);
                        avatar.perform("hand_to_heart", "right", true, stages::add);
                    }
                });
        if (held) {
            waitFor("accepted");
            waitFor("started");
        }
        SystemClock.sleep(1600);
        runOnMainSync(
                () -> {
                    intervals.clear();
                    previousFrame = 0;
                });
        SystemClock.sleep(6500);
        final List<Long> sample = new ArrayList<>();
        runOnMainSync(
                () -> {
                    sample.addAll(intervals);
                    intervals.clear();
                    previousFrame = 0;
                    avatar.voice(false);
                });
        if (sample.size() < 5) throw new AssertionError("Too few surface updates in " + current);
        java.util.Collections.sort(sample);
        outcome.putString(
                current,
                sample.size()
                        + " updates p50="
                        + sample.get(sample.size() / 2)
                        + "ms p95="
                        + sample.get(95 * sample.size() / 100)
                        + "ms");
        if (held) waitFor("confirmed");
    }

    private void meter() {
        avatar.setSurfaceTextureListener(
                new android.view.TextureView.SurfaceTextureListener() {
                    @Override
                    public void onSurfaceTextureAvailable(
                            android.graphics.SurfaceTexture t, int w, int h) {
                        avatar.onSurfaceTextureAvailable(t, w, h);
                    }

                    @Override
                    public void onSurfaceTextureSizeChanged(
                            android.graphics.SurfaceTexture t, int w, int h) {
                        avatar.onSurfaceTextureSizeChanged(t, w, h);
                    }

                    @Override
                    public boolean onSurfaceTextureDestroyed(android.graphics.SurfaceTexture t) {
                        return avatar.onSurfaceTextureDestroyed(t);
                    }

                    @Override
                    public void onSurfaceTextureUpdated(android.graphics.SurfaceTexture t) {
                        avatar.onSurfaceTextureUpdated(t);
                        CountDownLatch ready = presentation;
                        if (ready != null) ready.countDown();
                        long now = SystemClock.uptimeMillis();
                        if (previousFrame != 0) intervals.add(now - previousFrame);
                        previousFrame = now;
                    }
                });
    }

    @Override
    public void onStart() {
        Bundle outcome = new Bundle();
        int status = Activity.RESULT_CANCELED;
        try {
            directory = new File(getTargetContext().getExternalFilesDir(null), "gesture-test");
            if (!directory.exists() && !directory.mkdirs())
                throw new AssertionError("Capture directory");
            Intent intent = new Intent(getTargetContext(), JadeActivity.class);
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            activity = (JadeActivity) startActivitySync(intent);
            runOnMainSync(
                    () -> {
                        if (activity.session == null
                                || activity.session.online
                                || !activity.session.api.origin.isEmpty())
                            throw new AssertionError("A fresh, unpaired emulator is required");
                        NativeScene scene = activity.session.scene;
                        avatar = scene.avatar;
                        meter();
                        ((android.view.ViewGroup) scene.getParent()).removeView(scene);
                        FrameLayout root = new FrameLayout(activity);
                        root.setBackgroundColor(0xfffaf3e9);
                        root.addView(scene);
                        activity.setContentView(root);
                        scene.play(true);
                    });
            for (int i = 0; i < 200 && !avatar.hasJoints; i++) SystemClock.sleep(150);
            if (!avatar.hasJoints) throw new AssertionError("No articulation");
            SystemClock.sleep(420);
            hair();
            measure(false, outcome);
            measure(true, outcome);
            pose("wave", "winter", "right", "neutral", 785, false);
            pose("offer_palm", "rose", "left", "playful", 890, true);
            pose("hand_to_heart", "green", "right", "neutral", 900, false);
            pose("shrug", "gothic", "right", "serious", 700, true);
            pose("step_back", "rose", "left", "surprised", 520, false);
            pose("victory", "green", "right", "playful", 605, false);
            // Exercise the same hands in both sleeves, including a different base top.
            Garments rose = Garments.preset("rose");
            pose("rose-wave", "wave", rose, "left", "neutral", 925, true);
            pose("rose-shrug", "shrug", rose, "left", "curious", 840, true);
            pose("rose-victory", "victory", rose, "left", "playful", 795, true);
            pose(
                    "wrap-green",
                    "offer_palm",
                    rose.choose("top", "green"),
                    "right",
                    "neutral",
                    1120,
                    true);
            pose(
                    "cozy-green",
                    "shrug",
                    Garments.preset("winter").choose("top", "green"),
                    "right",
                    "neutral",
                    810,
                    false);
            pose(
                    "flannel",
                    "step_back",
                    Garments.preset("green").choose("top", "rose").choose("bottom", "winter"),
                    "left",
                    "neutral",
                    560,
                    false);
            current = "interrupt";
            submitted = SystemClock.uptimeMillis();
            runOnMainSync(() -> avatar.perform("wave", "left", false, stages::add));
            waitFor("accepted");
            waitFor("started");
            SystemClock.sleep(340);
            runOnMainSync(() -> avatar.interruptGesture(false));
            waitFor("interrupted");
            SystemClock.sleep(400);
            capture("rest");
            live();
            runOnMainSync(
                    () -> {
                        avatar.setSurfaceTextureListener(avatar);
                        if (intervals.size() < 12)
                            throw new AssertionError("No TextureView cadence");
                        java.util.Collections.sort(intervals);
                        outcome.putString(
                                "texture",
                                intervals.size()
                                        + " updates, p50="
                                        + intervals.get(intervals.size() / 2)
                                        + "ms p95="
                                        + intervals.get(95 * intervals.size() / 100)
                                        + "ms");
                    });
            outcome.putString("result", "gestures passed");
            status = Activity.RESULT_OK;
        } catch (Throwable failure) {
            outcome.putString("failure", android.util.Log.getStackTraceString(failure));
        } finally {
            outcome.putString("stages", report.toString());
            runOnMainSync(
                    () -> {
                        if (avatar != null && activity.session != null) activity.session.close();
                        if (activity != null) activity.finish();
                    });
            finish(status, outcome);
        }
    }
}
