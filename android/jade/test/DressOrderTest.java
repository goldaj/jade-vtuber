package fr.goldaj.jade;

import java.util.Arrays;

public final class DressOrderTest {
    private static final int[] FEET = {0, 1}, SOCKS = {2, 3}, PANTS = {4, 5};
    private static final int[][] PAIRS = {null, {6, 7}, {8, 9}, {10, 11}, {12, 13}};

    private static void ahead(int[] order, int[] front, int[] behind) {
        for (int i : front) for (int j : behind)
            if (order[i] <= order[j]) throw new AssertionError(i + " obscured by " + j);
    }

    public static void main(String[] args) {
        // v60 Core ranks. Winter cuffs start behind both pink flats.
        int[] ranks = {12,25, 26,27, 21,9, 29,30, 11,22, 23,24, 13,7, 4,5, 8,16};
        int[] base = new int[31];
        boolean[] used = new boolean[base.length];
        int n = 0;
        for (int rank : ranks) {
            base[n++] = rank;
            used[rank] = true;
        }
        for (int i=0; i<base.length; i++) if (!used[i]) base[n++] = i;
        int[] back = {14,15}, leg = {16,17};
        for (int[] shoes : PAIRS) for (int[] under : new int[][]{FEET, SOCKS})
            for (int[] pants : new int[][]{PANTS, null}) {
                int[] order = base.clone();
                DressOrder.footwear(order, under, shoes, pants);
                if (shoes != null) ahead(order, shoes, under);
                if (pants != null) ahead(order, pants, shoes == null ? under : shoes);
                ahead(order, leg, back);
                ahead(order, SOCKS, leg);
                int[] again = order.clone();
                DressOrder.footwear(again, under, shoes, pants);
                if (!Arrays.equals(order, again)) throw new AssertionError("Unstable order");
                Arrays.sort(order);
                for (int i=0; i<order.length; i++)
                    if (order[i]!=i) throw new AssertionError("Duplicated or missing rank");
            }
    }
}
