package fr.goldaj.jade;

import java.util.LinkedHashSet;

/** A single direct decision per Live turn. Pending frames do not consume the cue. */
final class MotionTurns {
    private final LinkedHashSet<String> retired = new LinkedHashSet<>();
    private String current = "";
    private long high;
    private boolean delivered;

    void clear() {
        retired.clear();
        high = 0;
        current = "";
        delivered = false;
    }

    boolean accept(String id, boolean decision) {
        if (id.isEmpty()) return current.isEmpty() && decision;
        if (!id.equals(current)) {
            if (retired.contains(id)) return false;
            if (id.startsWith("face-")) {
                try {
                    long next = Long.parseLong(id.substring(5));
                    if (next <= high) return false;
                    high = next;
                } catch (NumberFormatException e) {
                    return false;
                }
            }
            if (!current.isEmpty()) retired.add(current);
            if (retired.size() > 64) retired.remove(retired.iterator().next());
            current = id;
            delivered = false;
        }
        if (!decision || delivered) return false;
        delivered = true;
        return true;
    }
}
