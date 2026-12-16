package fr.goldaj.jade;

import java.net.URI;
import java.util.Locale;
import java.util.regex.Pattern;

/** Only an origin is stored. The fragment is a fixed screen name, never a message. */
public final class Destination {
    private static final String LABEL = "[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?";
    private static final Pattern NAME = Pattern.compile(LABEL + "(?:\\." + LABEL + ")+\\.ts\\.net");

    private Destination() {}

    public static String origin(String input) {
        if (input == null || input.length() > 270) return "";
        String candidate = input.trim().toLowerCase(Locale.ROOT);
        if (!candidate.contains("://")) candidate = "https://" + candidate;
        try {
            URI uri = URI.create(candidate);
            String host = uri.getHost();
            if (!"https".equals(uri.getScheme()) || host == null || host.length() > 253
                    || !NAME.matcher(host).matches() || uri.getRawUserInfo() != null
                    || uri.getRawQuery() != null || uri.getRawFragment() != null
                    || (!uri.getRawPath().isEmpty() && !"/".equals(uri.getRawPath()))) return "";
            int port = uri.getPort();
            if (port == 0 || port > 65535) return "";
            String address = host + (port == -1 ? "" : ":" + port);
            if (!address.equals(uri.getRawAuthority())) return "";
            return "https://" + (port == 443 ? host : address);
        } catch (IllegalArgumentException ex) {
            return "";
        }
    }

    public static boolean trusted(String base, String location) {
        try {
            URI uri = URI.create(location);
            if (uri.getScheme() == null || uri.getRawAuthority() == null) return false;
            String address = origin(uri.getScheme() + "://" + uri.getRawAuthority());
            return !address.isEmpty() && address.equals(base);
        } catch (IllegalArgumentException | NullPointerException ex) {
            return false;
        }
    }

    public static boolean home(String base, String location) {
        if (!trusted(base, location)) return false;
        URI uri = URI.create(location);
        return (uri.getRawPath().isEmpty() || "/".equals(uri.getRawPath())) && uri.getRawQuery() == null;
    }

    public static String url(String base, String screen) {
        String address = origin(base);
        if (address.isEmpty()) return "";
        if ("chat".equals(screen) || "reminders".equals(screen)
                || "profile".equals(screen) || "paste".equals(screen)) {
            return address + "/#jade-" + screen;
        }
        return address + "/";
    }
}
