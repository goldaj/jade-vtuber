package fr.goldaj.jade;

/** Stable insertions into Cubism's per-drawable render ranks. */
public final class DressOrder {
    private DressOrder() {}

    // A swap with the pants would send the shoes behind the toes. Group both
    // feet since left/right names differ between the winter and bare panels.
    public static void footwear(int[] order, int[] under, int[] shoes, int[] pants) {
        if (shoes != null) {
            above(order, shoes, Math.max(order[under[0]], order[under[1]]));
            under = shoes;
        }
        if (pants != null) above(order, pants, Math.max(order[under[0]], order[under[1]]));
    }

    public static void above(int[] order, int[] pair, int last) {
        for (int front : pair) {
            int from = order[front];
            if (from >= last) continue;
            for (int i = 0; i < order.length; i++)
                if (order[i] > from && order[i] <= last) order[i]--;
            order[front] = last;
        }
    }
}
