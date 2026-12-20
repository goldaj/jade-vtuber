package fr.goldaj.jade;

/** A peer can stay connected while the provider waits for the next turn. */
final class LiveIndicator {
    private LiveIndicator() {}

    static String tone(
            boolean armed, String phase, boolean connecting, boolean speaking, boolean playing) {
        if (!armed) return "idle";
        return connecting
                        || speaking
                        || playing
                        || "opening".equals(phase)
                        || "active".equals(phase)
                ? "red"
                : "standby";
    }
}
