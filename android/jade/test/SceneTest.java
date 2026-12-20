package fr.goldaj.jade;

import java.util.Random;

public final class SceneTest {
    public static void main(String[] args) {
        BodyMotion motion = new BodyMotion();
        BodyMotion.Sample pose = new BodyMotion.Sample();
        BodyMotion.Cue gaze = motion.begin("gaze", "left", 0, -1, -4);
        BodyMotion.Cue nod = motion.begin("gesture", "nod", 0, 0, 0);
        pose.at(motion, 0);
        pose.at(motion, 315);
        if (pose.yaw >= 0 || pose.pitch >= -8 || pose.eye >= 0)
            throw new AssertionError("independent tracks");
        motion.begin("gaze", "right", 400, 1, 0);
        if (!"interrupted".equals(motion.result(gaze)) || !"confirmed".equals(motion.result(nod)))
            throw new AssertionError("independent receipts");
        BodyMotion.Cue hidden = motion.begin("posture", "rest", 0, 0, 0);
        pose.at(motion, 4000);
        if (pose.lean != 0
                || pose.pitch != 0
                || pose.yaw != 0
                || !"unknown".equals(motion.result(hidden)))
            throw new AssertionError("no invented completion");
        FloorTrack tracker = new FloorTrack();
        // Looking straight down at 1.25 m. At these intrinsics a 5 px leftward
        // motion of the textured floor corresponds to 5 cm camera travel east.
        int width = 150, height = 100;
        float[] basis = {1, 0, 0, 0, 1, 0, 0, 0, 1};
        byte[] room = new byte[width * height], shifted = room.clone();
        new Random(20).nextBytes(room);
        System.arraycopy(room, 5, shifted, 0, room.length - 5);
        tracker.advance(new FloorTrack.Frame(room, width, height, basis, .6f, .4f, 1.25f));
        int matches =
                tracker.advance(
                        new FloorTrack.Frame(shifted, width, height, basis, .6f, .4f, 1.25f));
        if (matches < 7 || Math.abs(tracker.east - .05f) > .002 || Math.abs(tracker.north) > .002)
            throw new AssertionError("floor displacement");
        if (tracker.advance(
                                new FloorTrack.Frame(
                                        new byte[room.length],
                                        width,
                                        height,
                                        basis,
                                        .6f,
                                        .4f,
                                        1.25f))
                        != 0
                || Math.abs(tracker.east - .05f) > .002)
            throw new AssertionError("low contrast drift");
        tracker.clear();
        if (tracker.east != 0 || tracker.north != 0) throw new AssertionError("old floor");
        System.out.println("Jade scene OK");
    }
}
