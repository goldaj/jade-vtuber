package fr.goldaj.jade;

import java.util.Arrays;
import java.util.Collections;
import java.util.List;

public final class GarmentsTest {
    private static void check(boolean value) {
        if (!value) throw new AssertionError("Sélection du dressing");
    }

    public static void main(String[] args) {
        Garments original = Garments.preset("winter");
        Garments mix = original.choose("bottom", "base");
        check(mix.top.equals("winter") && mix.bottom.equals("base") && mix.matched().isEmpty());
        check(original.matched().equals("winter") && mix.layers.contains("cardigan"));
        mix = mix.choose("layers", "cardigan").choose("layers", "belt");
        check(mix.layers.equals(Collections.singletonList("belt")));
        check(Garments.restored("winter", mix.saved()).saved().equals(mix.saved()));
        check(Garments.restored("green", mix.saved()).matched().equals("green"));

        Garments retro = Garments.preset("gothic");
        List<String> auto = Garments.jewelry("auto");
        check(retro.worn(auto).equals(Arrays.asList("drops", "brooch")));
        check(mix.worn(auto).isEmpty());
        List<String> drops = retro.toggleJewel(auto, "brooch");
        check(drops.equals(Garments.jewelry("drops")));
        List<String> both = mix.toggleJewel(drops, "brooch");
        check(both.equals(Garments.jewelry("set")) && both.equals(Garments.jewelry("drops,brooch")));
        check(mix.toggleJewel(both, "brooch").equals(drops));
        check(mix.toggleJewel(drops, "drops").equals(Garments.jewelry("none")));
        check(retro.worn(Garments.jewelry("")).isEmpty());

        Garments fitting = mix.choose("top", "local");
        check(fitting.local() && fitting.bottom.equals("base") && !mix.local());
        try {
            fitting.saved();
            throw new AssertionError("Local persisté");
        } catch (IllegalStateException expected) {}
        check(!fitting.choose("top", "green").local());
        check(fitting.fitKey().equals("winter/local/base/belt"));
        check(fitting.choose("layers", "cardigan").fitKey().equals("winter/local/base/belt,cardigan"));
        Garments changed = Garments.preset("local").choose("top", "base");
        check(changed.fitKey().equals("local/base/local/"));
        check(changed.choose("bottom", "base").fitKey().equals("base/base/base/"));
        String key = "winter/winter/local/belt,cardigan/gothic/brooch,drops";
        Garments.Fitting requested = Garments.Fitting.read(key, true);
        check(requested.fit.fitKey(requested.shoes, requested.jewels).equals(key));
        check(Garments.Fitting.read(key, false) == null);
        check(Garments.Fitting.read("green/green/green//auto/", false).jewels.isEmpty());
        check(Garments.Fitting.read("green/green/green//base/auto", false).jewels.equals(auto));
        check(Garments.Fitting.read("green/green/green//gothic/drops,drops", true) == null);
        check(!Garments.restored("winter", "winter/local/base/").local());
        Garments rose = Garments.preset("rose");
        check(rose.fitKey().equals("rose/rose/rose/ribbon,socks,wrap"));
        check(rose.choose("layers", "cardigan").choose("layers", "belt")
                .fitKey().equals("rose/rose/rose/belt,cardigan,socks"));
        check(rose.hairAccessory("auto") == 2 && rose.hairAccessory("none") == 0);
        check(rose.hairAccessory("daisy") == 1 && mix.hairAccessory("rose") == 2);
        check(Garments.initialDecoration(null, "floral-long-bob").equals("daisy"));
        check(Garments.initialDecoration("none", "floral-long-bob").equals("none"));
        check(Garments.initialDecoration("rose", "classic").equals("rose"));
        check(requested.decoration == null);
        check(Garments.Fitting.read(key + "/rose", true).decoration.equals("rose"));
        check(Garments.Fitting.read(key + "/belt", true) == null);
        check(Garments.Fitting.read("green/green/rose/wrap,cardigan/rose/auto/daisy", false) == null);
        System.out.println("Jade dressing pieces, migration and layers OK");
    }
}
