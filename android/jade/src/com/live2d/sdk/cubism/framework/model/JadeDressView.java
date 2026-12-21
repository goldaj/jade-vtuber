package com.live2d.sdk.cubism.framework.model;

import com.live2d.sdk.cubism.framework.CubismFramework;
import java.util.Arrays;

/**
 * Jade's draw-only view of the existing Core model. The Framework constructor
 * is package-private. Only the original model owns the MOC, motion and physics.
 * Keep these panel rules aligned with mobile_web/dressing.js.
 */
public final class JadeDressView extends CubismModel {
    private final int[] legs, tights, pants, feet, flats, boots, slippers, drops;
    private final int brooch;
    private final float units;
    private final byte[] mask;
    private final int[] order;
    private final float[][] trim, points;
    private String previous, footwear, jewelry;
    private boolean ankle, cuff, pin, low;
    public final boolean compatible;

    public JadeDressView(CubismModel source) {
        super(source.getModel());
        initialize();
        units = getCanvasWidth() / 3840;
        legs = pair("BARE_LEG");
        tights = pair("NOIR_TIGHTS");
        pants = pair("HIVER_FLANELLE");
        feet = pair("BARE_FOOT");
        flats = pair("GREEN_SHOE");
        boots = pair("NOIR_BOOT");
        slippers = pair("HIVER_CHAUSSON");
        drops = pair("NOIR_DROP");
        brooch = index("NOIR_BROOCH");
        mask = new byte[getDrawableCount()];
        Arrays.fill(mask, (byte) -1);
        order = new int[mask.length];
        trim = new float[mask.length][];
        points = new float[mask.length][];
        compatible = present(legs, tights, pants, feet, flats, boots, slippers, drops)
                && brooch >= 0 && units > 0;
        if (!compatible) return;
        // A ruby from the earring panel avoids bringing dark lace onto light tops.
        float[] gem = bounds(super.getDrawableVertexUvs(drops[0]));
        for (int i : new int[]{slippers[0], slippers[1], feet[0], feet[1], brooch}) {
            float[] uv = super.getDrawableVertexUvs(i).clone();
            points[i] = new float[uv.length];
            if (i == feet[0] || i == feet[1]) continue;
            float[] box = bounds(uv);
            for (int k = 0; k < uv.length; k += 2) {
                float x = (uv[k] - box[0]) / (box[1] - box[0]);
                float y = (box[3] - uv[k+1]) / (box[3] - box[2]);
                if (i == brooch) {
                    uv[k] = gem[0] + (gem[1] - gem[0]) * Math.max(0, Math.min(1, .5f + (x - .5f) * 2.1f));
                    uv[k+1] = gem[3] - (gem[3] - gem[2]) * y;
                } else {
                    // Without flannel the cuff printed on the slippers has to go.
                    uv[k+1] = box[3] - (box[3] - box[2]) * (.265f + .735f * y);
                }
            }
            trim[i] = uv;
        }
    }

    private int index(String name) {
        return getDrawableIndex(CubismFramework.getIdManager().getId("JAD_R21_" + name));
    }

    private int[] pair(String name) {
        return new int[]{index(name + "_L"), index(name + "_R")};
    }

    private static boolean present(int[]... pairs) {
        for (int[] pair : pairs) if (pair[0] < 0 || pair[1] < 0) return false;
        return true;
    }

    private static float[] bounds(float[] uv) {
        float[] b = {1, 0, 1, 0};
        for (int k = 0; k < uv.length; k += 2) {
            b[0] = Math.min(b[0], uv[k]);
            b[1] = Math.max(b[1], uv[k]);
            b[2] = Math.min(b[2], uv[k+1]);
            b[3] = Math.max(b[3], uv[k+1]);
        }
        return b;
    }

    private void show(int[] pair, boolean visible) {
        mask[pair[0]] = mask[pair[1]] = (byte) (visible ? 1 : 0);
    }

    public void select(String dress, String shoe, String jewel) {
        if (!compatible || (dress.equals(previous) && shoe.equals(footwear) && jewel.equals(jewelry))) return;
        previous = dress;
        footwear = shoe;
        jewelry = jewel;
        ankle = shoe.equals("winter") && !dress.equals("winter");
        cuff = dress.equals("winter") && !shoe.equals("auto") && !shoe.equals("winter");
        pin = !dress.equals("gothic") && (jewel.equals("brooch") || jewel.equals("set"));
        low = pin && dress.equals("base");
        Arrays.fill(mask, (byte) -1);
        if (!shoe.equals("auto") && !shoe.equals(dress)) {
            show(legs, !dress.equals("winter"));
            show(tights, false);
            show(feet, shoe.equals("base") || ankle);
            show(slippers, shoe.equals("winter"));
            show(flats, shoe.equals("green"));
            show(boots, shoe.equals("gothic"));
        }
        if (!jewel.equals("auto")) {
            show(drops, jewel.equals("drops") || jewel.equals("set"));
            mask[brooch] = (byte) (jewel.equals("brooch") || jewel.equals("set") ? 1 : 0);
        }
    }

    @Override public boolean getDrawableDynamicFlagIsVisible(int i) {
        return mask[i] < 0 ? super.getDrawableDynamicFlagIsVisible(i) : mask[i] == 1;
    }

    @Override public float getDrawableOpacity(int i) {
        return mask[i] < 0 ? super.getDrawableOpacity(i) : mask[i];
    }

    @Override public int[] getRenderOrders() {
        int[] source = super.getRenderOrders();
        if ((!ankle && !cuff) || source.length != order.length) return source;
        System.arraycopy(source, 0, order, 0, source.length);
        int[] back = ankle || footwear.equals("base") ? feet : footwear.equals("green") ? flats : boots;
        for (int front : ankle ? slippers : pants) {
            for (int under : back) {
                if (order[front] >= order[under]) continue;
                int saved = order[under];
                order[under] = order[front];
                order[front] = saved;
            }
        }
        return order;
    }

    @Override public float[] getDrawableVertexUvs(int i) {
        return (pin && i == brooch) || (ankle && (i == slippers[0] || i == slippers[1]))
                ? trim[i] : super.getDrawableVertexUvs(i);
    }

    @Override public float[] getDrawableVertices(int i) {
        float[] v = super.getDrawableVertices(i);
        if (!(low && i == brooch) && !(ankle && i != brooch && points[i] != null)) return v;
        float[] out = points[i];
        boolean foot = i == feet[0] || i == feet[1];
        float center = i == slippers[0] ? 1725 : 2085;
        for (int k = 0; k < v.length; k += 2) {
            out[k] = v[k];
            if (i == brooch) out[k+1] = v[k+1] - 190 * units;
            else if (foot) out[k+1] = Math.max(v[k+1], (2500 - 4580) * units);
            else {
                float side = (1920 + v[k] / units - center) / 151;
                float weight = Math.max(0, (2306 + v[k+1] / units) / 415);
                out[k+1] = v[k+1] - (98 + 60 * side * side) * weight * units;
            }
        }
        return out;
    }
}
