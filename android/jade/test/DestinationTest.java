package fr.goldaj.jade;

/** Pure Java contract, also executable without an Android device. */
public final class DestinationTest {
    private static void expect(String expected, String actual) {
        if (!expected.equals(actual)) throw new AssertionError("Unexpected destination");
    }

    public static void main(String[] args) {
        String base = "https://jade.example.ts.net";
        expect(base, Destination.origin("  JADE.example.ts.net/ "));
        expect(base, Destination.origin(base + ":443"));
        expect(base + ":8443", Destination.origin("jade.example.ts.net:8443"));
        for (String invalid : new String[]{null, "", "http://jade.example.ts.net",
                "https://jade.example.ts.net.evil.example", "jade.ts.net", "https://other.example",
                base + "/control", base + "?value=1", base + "#chat", "https://user@jade.example.ts.net",
                base + ":65536", base + ":0", "https://ja de.example.ts.net"}) {
            expect("", Destination.url(invalid, "home"));
        }
        for (String screen : new String[]{"chat", "paste", "profile", "reminders"}) {
            expect(base + "/#jade-" + screen, Destination.url(base, screen));
        }
        expect(base + "/", Destination.url(base, "a message"));
        if (!Destination.home(base, base + "/#jade-profile") || !Destination.trusted(base, base + "/assets/a.js"))
            throw new AssertionError("Trusted destination missing");
        for (String invalid : new String[]{null, "", base + "/control", base + "/?token=value",
                base + ".evil.example/", base + "@example.org", "file:///local", "javascript:void(0)",
                "https://other.example.ts.net", base + ":8443", "http://jade.example.ts.net"})
            if (Destination.home(base, invalid)) throw new AssertionError("Unexpected private view");
        System.out.println("Jade Android destinations OK");
    }
}
