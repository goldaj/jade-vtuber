package fr.goldaj.jade;

public final class R21OutfitsTest {
    public static void main(String[] args) {
        String[] items = R21Outfits.options();
        if (items.length < 8 || (items.length % 2) != 0
                || R21Outfits.index("green") != 0 || R21Outfits.index("base") != 1
                || R21Outfits.index("gothic") != 2 || R21Outfits.index("winter") != 3)
            throw new AssertionError("Indices de tenue");
        for (int i = 0; i < items.length; i += 2) {
            if (R21Outfits.index(items[i]) != i / 2 || !items[i].equals(R21Outfits.restored(items[i]))
                    || items[i + 1].isEmpty())
                throw new AssertionError("Restauration");
        }
        items[0] = "changed";
        if (!"green".equals(R21Outfits.restored(null))
                || !"green".equals(R21Outfits.restored("unknown"))
                || R21Outfits.index("unknown") >= 0)
            throw new AssertionError("Repli de tenue");
        System.out.println("Jade R21 outfit choices OK");
    }
}
