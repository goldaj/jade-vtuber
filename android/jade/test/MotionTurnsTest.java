package fr.goldaj.jade;

public final class MotionTurnsTest {
    private static void check(boolean ok) {
        if (!ok) throw new AssertionError("incorrect Live motion arbitration");
    }

    public static void main(String[] args) {
        MotionTurns turns = new MotionTurns();
        check(!turns.accept("face-8", false));
        check(!turns.accept("face-6", true));
        check(!turns.accept("face-broken", true));
        check(turns.accept("face-8", true));
        check(!turns.accept("face-8", true));
        check(!turns.accept("face-7", true));
        check(!turns.accept("", true));
        check(turns.accept("face-12", true));
        check(turns.accept("opaque", true));
        check(!turns.accept("new", false));
        check(!turns.accept("opaque", true));
        check(turns.accept("new", true));
        turns.clear();
        check(turns.accept("face-1", true));
    }
}
