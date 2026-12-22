package fr.goldaj.jade;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.List;

/** Immutable selection passed to the GL thread. The last preset only supplies
 * automatic shoes and earrings. Replacing a single piece never changes it. */
public final class Garments {
    public final String outfit, top, bottom;
    public final List<String> layers;
    private static final List<String> EXTRAS = Arrays.asList("cardigan", "belt", "tights");
    private static final List<String> GEMS = Arrays.asList("drops", "brooch");
    private static final List<String> AUTO = Collections.singletonList("auto");

    private Garments(String outfit, String top, String bottom, List<String> layers) {
        this.outfit = outfit;
        this.top = top;
        this.bottom = bottom;
        this.layers = Collections.unmodifiableList(layers);
    }

    static Garments preset(String id) {
        return new Garments(id, id, id, id.equals("winter") ? Collections.singletonList("cardigan")
                : id.equals("gothic") ? Arrays.asList("belt", "tights") : Collections.emptyList());
    }

    String matched() {
        if (!top.equals(bottom)) return "";
        List<String> expected = preset(top).layers;
        return expected.size() == layers.size() && expected.containsAll(layers) ? top : "";
    }

    boolean local() { return top.equals("local") || bottom.equals("local"); }

    // The phone and the PC compare the pieces, not the order in which the user put them on.
    String fitKey() {
        List<String> sorted = new ArrayList<>(layers);
        Collections.sort(sorted);
        return outfit + "/" + top + "/" + bottom + "/" + String.join(",", sorted);
    }

    String fitKey(String shoes, List<String> jewels) {
        List<String> sorted = new ArrayList<>(jewels);
        Collections.sort(sorted);
        return fitKey() + "/" + shoes + "/" + String.join(",", sorted);
    }

    /** One complete selection, including temporary panels. Never saved as a command. */
    static final class Fitting {
        final Garments fit;
        final String shoes;
        final List<String> jewels;

        private Fitting(Garments fit, String shoes, List<String> jewels) {
            this.fit = fit;
            this.shoes = shoes;
            this.jewels = jewels;
        }

        static Fitting read(String key, boolean localAvailable) {
            String[] p = key.split("/", -1);
            if (p.length != 6) return null;
            for (int i = 0; i < 3; i++)
                if (R21Outfits.index(p[i]) < 0 && !(localAvailable && p[i].equals("local"))) return null;
            if (!p[4].equals("auto") && R21Outfits.index(p[4]) < 0) return null;
            List<String> layers = ids(p[3], EXTRAS);
            List<String> gems = p[5].equals("auto") ? AUTO : ids(p[5], GEMS);
            if (layers == null || gems == null) return null;
            Garments fit = new Garments(p[0], p[1], p[2], layers);
            if (fit.outfit.equals("local") && !fit.local()) return null;
            return new Fitting(fit, p[4], gems);
        }
    }

    private static List<String> ids(String saved, List<String> catalog) {
        List<String> result = saved.isEmpty() ? Collections.emptyList() : Arrays.asList(saved.split(",", -1));
        if (result.size() > catalog.size() || !catalog.containsAll(result)) return null;
        for (String id : result) if (Collections.frequency(result, id) > 1) return null;
        return Collections.unmodifiableList(result);
    }

    static Garments restored(String outfit, String saved) {
        String[] parts = saved.split("/", -1);
        if (parts.length == 4 && outfit.equals(parts[0]) && R21Outfits.index(parts[1]) >= 0
                && R21Outfits.index(parts[2]) >= 0) {
            List<String> layers = ids(parts[3], EXTRAS);
            if (layers != null) return new Garments(outfit, parts[1], parts[2], layers);
        }
        return preset(outfit);
    }

    String saved() {
        if (local()) throw new IllegalStateException("Local is temporary");
        return outfit + "/" + top + "/" + bottom + "/" + String.join(",", layers);
    }

    static List<String> jewelry(String saved) {
        if (saved.equals("set")) return GEMS; // 2.5
        if (saved.equals("none")) return Collections.emptyList();
        List<String> gems = ids(saved, GEMS);
        return gems == null ? AUTO : gems;
    }

    public List<String> worn(List<String> gems) {
        return !gems.equals(AUTO) ? gems : outfit.equals("gothic") ? GEMS : Collections.emptyList();
    }

    private static List<String> toggle(List<String> worn, String id) {
        List<String> result = new ArrayList<>(worn);
        if (!result.remove(id)) result.add(id);
        return Collections.unmodifiableList(result);
    }

    List<String> toggleJewel(List<String> saved, String id) {
        return GEMS.contains(id) ? toggle(worn(saved), id) : saved;
    }

    Garments choose(String slot, String id) {
        if (slot.equals("layers"))
            return EXTRAS.contains(id) ? new Garments(outfit, top, bottom, toggle(layers, id)) : this;
        if (!id.equals("local") && R21Outfits.index(id) < 0) return this;
        if (slot.equals("outfit")) return preset(id);
        String upper = slot.equals("top") ? id : top, lower = slot.equals("bottom") ? id : bottom;
        String anchor = outfit.equals("local") && !upper.equals("local") && !lower.equals("local") ? "base" : outfit;
        return new Garments(anchor, upper, lower, layers);
    }
}
