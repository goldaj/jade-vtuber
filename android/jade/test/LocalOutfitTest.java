package fr.goldaj.jade;

import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.util.Arrays;

public final class LocalOutfitTest {
    private static void check(boolean value) {
        if (!value) throw new AssertionError("Tenue locale");
    }

    private static void rejected(LocalOutfit material, byte[] bytes) {
        try {
            material.read(new ByteArrayInputStream(bytes));
            throw new AssertionError("Fichier invalide accepté");
        } catch (IOException expected) {}
    }

    public static void main(String[] args) throws Exception {
        String[] standard = LocalOutfit.menu(false), all = LocalOutfit.menu(true);
        check(standard.length == R21Outfits.options().length);
        check(!Arrays.asList(standard).contains("dynamic") && R21Outfits.index("dynamic") < 0);
        check("winter".equals(LocalOutfit.restored("green", true)));
        check("winter".equals(LocalOutfit.restored("dynamic", false)));
        check("gothic".equals(LocalOutfit.restored("gothic", false)));
        check("green".equals(LocalOutfit.restored(null, false)));
        for (String saved : new String[]{"A1", "A2", "B"})
            check(saved.equals(LocalOutfit.cozyMotion(saved)));
        check("B".equals(LocalOutfit.cozyMotion(null)) && "B".equals(LocalOutfit.cozyMotion("../bad")));
        check(all.length == standard.length + 2 && "base".equals(all[all.length - 4]));
        check("local".equals(all[all.length - 2]) && "Local".equals(all[all.length - 1]));
        check(Arrays.equals(standard, Arrays.copyOf(all, standard.length)));
        check(R21Outfits.index("local") < 0 && "green".equals(R21Outfits.restored("local")));
        check(R21Outfits.index("winter") == 3 && "winter".equals(R21Outfits.restored("winter")));
        check("Cozy hiver".equals(standard[Arrays.asList(standard).indexOf("winter") + 1]));
        check(Arrays.asList(standard).indexOf("winter") < Arrays.asList(standard).indexOf("gothic"));
        check(Arrays.asList(standard).indexOf("gothic") < Arrays.asList(standard).indexOf("green"));
        String[] future = {"base", "Base", "z", "Zèbre", "e", "Été", "a", "Astral"};
        check(Arrays.equals(LocalOutfit.ordered(future),
                new String[]{"a", "Astral", "e", "Été", "z", "Zèbre", "base", "Base"}));
        byte[] image = new byte[128];
        String sha = LocalOutfit.sha(image), moc = LocalOutfit.sha(new byte[64]);
        LocalOutfit offer = LocalOutfit.renew(null, sha, 128, moc, moc, 100, 200);
        check(offer != null && offer.valid(200) && !offer.valid(100 + LocalOutfit.TTL));
        check(offer == LocalOutfit.renew(offer, sha, 128, moc, moc, 2300, 2450));
        check(offer.valid(100 + LocalOutfit.TTL));
        check(null == LocalOutfit.renew(offer, sha, 128, moc, moc, 100, 100 + LocalOutfit.TTL));
        check(null == LocalOutfit.renew(offer, sha, 128, moc, sha, 2500, 2501));
        check(null == LocalOutfit.renew(offer, sha, Integer.MAX_VALUE, moc, moc, 2500, 2501));
        check(null == LocalOutfit.renew(offer, "bad", 128, moc, moc, 2500, 2501));
        check(offer != LocalOutfit.renew(offer, moc, 128, moc, moc, 2500, 2501));
        check(Arrays.equals(image, offer.read(new ByteArrayInputStream(image))));
        rejected(offer, new byte[127]);
        rejected(offer, new byte[129]);
        image[42] = 9;
        rejected(offer, image);
        System.out.println("Jade local outfit OK");
    }
}
