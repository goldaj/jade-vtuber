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
        for (String invalid :
                new String[] {
                    null,
                    "",
                    "http://jade.example.ts.net",
                    "https://jade.example.ts.net.evil.example",
                    "jade.ts.net",
                    "https://other.example",
                    base + "/control",
                    base + "?value=1",
                    base + "#chat",
                    "https://user@jade.example.ts.net",
                    base + ":65536",
                    base + ":0",
                    "https://ja de.example.ts.net"
                }) {
            expect("", Destination.origin(invalid));
        }
        System.out.println("Jade Android destinations OK");
    }
}
