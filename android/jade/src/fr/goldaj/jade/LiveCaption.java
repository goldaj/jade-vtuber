package fr.goldaj.jade;

/** One rolling caption, independent of the full chat history carried by each snapshot. */
final class LiveCaption {
    static final long HOLD_MS = 1500;
    private String session = "", segment = "", text = "";
    private long revision = -1, until;

    void keep(long now) {
        until = now + HOLD_MS;
    }

    long remaining(long now) {
        return Math.max(0, until - now);
    }

    boolean accept(String id, long number) {
        if (!session.equals(id)) {
            session = id;
            segment = text = "";
            revision = -1;
        }
        if (number < 0) return true;
        if (number <= revision) return false;
        revision = number;
        return true;
    }

    // null leaves the current audio-driven expiry alone. An empty string clears
    // it. Playback reports also resend the transcript with a fresh revision.
    String change(String key, String role, String status, String body) {
        if (role.equals("user") || status.equals("interrupted") || status.equals("cancelled")) {
            segment = text = "";
            return "";
        }
        if (!role.equals("assistant")
                || status.equals("complete")
                || status.equals("delivery_unknown")) return null;
        if (segment.equals(key) && text.equals(body)) return null;
        segment = key;
        text = body;
        return body;
    }
}
