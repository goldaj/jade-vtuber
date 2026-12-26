package fr.goldaj.jade;

public final class LiveCaptionTest {
    private static void check(boolean ok) {
        if (!ok) throw new AssertionError();
    }

    public static void main(String[] args) {
        LiveCaption caption = new LiveCaption();
        check(caption.accept("one", 1));
        check("Bonjour".equals(caption.change("a", "assistant", "received", "Bonjour")));
        check(caption.accept("one", 3));
        check("Bonjour Jade".equals(caption.change("a", "assistant", "received", "Bonjour Jade")));
        check(!caption.accept("one", 2));
        check(!caption.accept("one", 3));
        // A playback receipt, a completed chat entry or an attachment must not
        // restart the caption timer after silence.
        caption.keep(0);
        caption.keep(1400);
        check(caption.remaining(1500) == 1400);
        check(caption.accept("one", 4));
        check(caption.change("a", "assistant", "received", "Bonjour Jade") == null);
        check(caption.change("a", "assistant", "complete", "Bonjour Jade.") == null);
        check(caption.change("a", "assistant", "delivery_unknown", "Bonjour Jade.") == null);
        check(caption.remaining(2900) == 0);
        check(caption.accept("one", -1));
        check(!caption.accept("one", 3));
        check("".equals(caption.change("b", "user", "received", "Question")));
        check("Oui".equals(caption.change("c", "assistant", "received", "Oui")));
        check("".equals(caption.change("c", "assistant", "interrupted", "Oui")));
        check("".equals(caption.change("c", "assistant", "cancelled", "Oui")));
        check("Oui".equals(caption.change("d", "assistant", "received", "Oui")));
        check(caption.accept("two", 1));
        check("Oui".equals(caption.change("d", "assistant", "received", "Oui")));
    }
}
