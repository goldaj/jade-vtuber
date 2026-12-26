package com.live2d.sdk.cubism.framework.model;

import com.live2d.sdk.cubism.framework.CubismFramework;
import fr.goldaj.jade.DressOrder;
import fr.goldaj.jade.Garments;
import fr.goldaj.jade.TorsoInertia;
import java.util.Arrays;
import java.util.List;

/**
 * Jade's draw-only view of the existing Core model. The Framework constructor
 * is package-private. Only the original model owns the MOC, motion and physics.
 * Keep these panel rules aligned with mobile_web/dressing.js.
 */
public final class JadeDressView extends CubismModel {
    private final int[] legs, tights, pants, feet, flats, boots, slippers, drops;
    private final int[] upper, puff, sleeves, cardigan, reserve, waistTie;
    private final int brooch, neck, waist, brief, torso, bodice, belt, skirt, black, shirt, band;
    private final int privateAtlas, camisole, embroidered;
    private final int[] wrap, ribbon, socks, sockBacks, ballerinas;
    private int[] shoePair;
    private boolean sock, openFlats;
    private final float units;
    private final byte[] mask;
    private final boolean[] privatePanel;
    private final int[] order;
    private final float[][] trim, points, shifts;
    public final TorsoInertia torsoMotion = new TorsoInertia();
    private final float[][] moving;
    private static final float[] FIXED = new float[0];
    private float follow;
    private int pivot;
    private float restX, restY;
    private float[] unbelted;
    private int[] tuck;
    private static final float[] HOSIERY = {.31f, .295f, .35f, 1};
    private Garments previous;
    private String footwear, requested;
    private List<String> jewelry;
    private boolean ankle, cuff, pin, low, tunic, coverWaist, tint;
    private int hide;
    public final boolean compatible;

    public JadeDressView(CubismModel source, int privateAtlas) {
        super(source.getModel());
        initialize();
        this.privateAtlas = privateAtlas;
        camisole = index("ROSE_CARACO");
        embroidered = index("ROSE_JUPE");
        wrap = new int[]{index("ROSE_CACHECOEUR"), index("ROSE_MANCHE_L"), index("ROSE_MANCHE_R")};
        ribbon = new int[]{index("ROSE_CEINTURE"), index("ROSE_NOEUD"), index("ROSE_LIEN_L"), index("ROSE_LIEN_R")};
        socks = pair("ROSE_SOCQUETTE");
        sockBacks = pair("ROSE_SOCQUETTE_DOS");
        ballerinas = pair("ROSE_BALLERINE");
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
        upper = new int[]{index("BASE_BRA"), index("BASE_STRAP_L"), index("BASE_STRAP_R")};
        neck = index("BASE_NECKLINE");
        waist = index("BASE_WAIST");
        brief = index("BASE_BRIEF");
        torso = index("RESTORED_TORSO");
        bodice = index("NOIR_BODICE");
        belt = index("NOIR_BELT");
        puff = pair("NOIR_PUFF");
        skirt = index("RESTORED_SKIRT");
        black = index("NOIR_SKIRT");
        shirt = index("HIVER_GAUFRE");
        band = index("HIVER_RUBAN");
        sleeves = pair("HIVER_MANCHE");
        cardigan = new int[]{index("HIVER_MAILLE"), sleeves[0], sleeves[1], index("HIVER_REVERS_L"), index("HIVER_REVERS_R")};
        reserve = pair("HIVER_RESERVE");
        waistTie = new int[]{index("HIVER_NOEUD"), index("HIVER_LIEN_L"), index("HIVER_LIEN_R")};
        mask = new byte[getDrawableCount()];
        Arrays.fill(mask, (byte) -1);
        order = new int[mask.length];
        trim = new float[mask.length][];
        points = new float[mask.length][];
        shifts = new float[mask.length][];
        moving = new float[mask.length][];
        privatePanel = new boolean[mask.length];
        compatible = present(legs, tights, pants, feet, flats, boots, slippers, drops, upper, puff, cardigan,
                reserve, waistTie, socks, sockBacks, ballerinas, wrap, ribbon, new int[]{camisole, embroidered, band, neck, waist, brief, torso, bodice, belt, skirt, black, shirt, brooch})
                && units > 0;
        if (!compatible) return;
        // The original torso follows the body even when another top is visible.
        // Bind to its central vertex before the first motion, never the screen.
        float[] rest = super.getDrawableVertices(torso);
        float best = Float.POSITIVE_INFINITY;
        for (int k = 0; k < rest.length; k += 2) {
            float x = rest[k], y = rest[k+1] - 980 * units;
            float distance = x*x + y*y;
            if (distance < best) {
                best = distance;
                pivot = k;
            }
        }
        restX = rest[pivot];
        restY = rest[pivot+1];
        for (int i : new int[]{wrap[0], shirt, camisole, band, pants[0], pants[1]}) tailor(i);
        closeSeam();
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

    // Hide the ruby painted under the detachable brooch by folding its two
    // mesh columns onto the animated centre seam. Match dressing.js exactly.
    private void closeSeam() {
        unbelted = super.getDrawableVertexUvs(bodice).clone();
        points[bodice] = new float[unbelted.length];
        float[] box = bounds(unbelted);
        int[] centre = new int[unbelted.length / 2];
        int n = 0;
        for (int k = 2; k < unbelted.length - 2; k += 2) {
            float x = (unbelted[k] - box[0]) / (box[1] - box[0]);
            float y = (box[3] - unbelted[k+1]) / (box[3] - box[2]);
            if (Math.abs(x-.5f) < .01f && y > .33f && y < .53f
                    && unbelted[k-1] == unbelted[k+1] && unbelted[k+1] == unbelted[k+3]) centre[n++] = k;
        }
        tuck = Arrays.copyOf(centre, n);
        for (int k = 1; k < unbelted.length; k += 2) {
            float y = (box[3] - unbelted[k]) / (box[3] - box[2]);
            if (y > .82f) unbelted[k] = box[3] - (box[3]-box[2])*(.82f + (y-.82f)*.32f);
        }
    }

    private int index(String name) {
        return getDrawableIndex(CubismFramework.getIdManager().getId("JAD_R21_" + name));
    }

    private int[] pair(String name) {
        return new int[]{index(name + "_L"), index(name + "_R")};
    }

    private static boolean present(int[]... pairs) {
        for (int[] pair : pairs) for (int i : pair) if (i < 0) return false;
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

    private static float ramp(float value) { return Math.max(0, Math.min(1, value)); }

    // Only the central columns of these panels were needed under Cozy's cardigan.
    // Compute the seam allowances once, in texture space. Animation stays live.
    private void tailor(int i) {
        float[] uv = super.getDrawableVertexUvs(i), box = bounds(uv);
        float[] delta = shifts[i] = new float[uv.length];
        points[i] = new float[uv.length];
        for (int k = 0; k < uv.length; k += 2) {
            float x = (uv[k] - box[0]) / (box[1] - box[0]);
            float y = (box[3] - uv[k+1]) / (box[3] - box[2]);
            if (i == wrap[0]) {
                // Keep both armholes under the cardigan. Preserve the crossover and waist.
                float dx = x - .5f;
                delta[k] = -units * Math.signum(dx) * 36 * ramp((Math.abs(dx) - .24f) / .16f)
                        * ramp((.6f - y) / .2f);
            } else if (i == camisole) {
                delta[k] = -units * 92 * (x - .5f) * ramp((y - .70f) / .23f);
            } else if (i == shirt) {
                float dx = x - .515f;
                float gain = Math.min(1, y * 5.7f) * (114 + 57 * Math.max(0, 1 - Math.abs(y - .52f) * 3.3f));
                delta[k] = units * Math.signum(dx) * ramp((Math.abs(dx) - .08f) / .23f) * gain;
                delta[k+1] = -units * Math.max(0, (y - .7f) / .3f) * (63 - 116*(x-.5f)*(x-.5f));
            } else if (i == band) {
                float dx = x - .51f;
                // Ease the waistband into the first row of both trouser legs.
                float gain = 12 + 71 * (1 - (float)Math.cos(Math.PI * ramp(y / .85f)));
                delta[k] = units * Math.signum(dx) * gain * ramp((Math.abs(dx) - .07f) / (.30f + .10f*y));
                delta[k+1] = -units * Math.max(0, 32 - y * 150);
            } else {
                boolean left = i == pants[0];
                float flare = Math.max(0, y - .095f);
                float gain = Math.max(0, 149 - 206 * y - flare * (1040 + 6810 * flare));
                delta[k] = units * (left ? -1 : 1) * gain * ramp(((left ? 1-x : x) - .115f) / (.43f+y));
            }
        }
    }

    private void show(int[] pair, boolean visible) {
        for (int i : pair) mask[i] = flag(visible);
    }

    private static byte flag(boolean value) { return (byte)(value ? 1 : 0); }

    public void select(Garments current, String shoe, List<String> gems) {
        if (!compatible || (current == previous && shoe.equals(requested) && gems == jewelry)) return;
        previous = current;
        requested = shoe;
        jewelry = gems;
        footwear = shoe.equals("auto") ? current.outfit.equals("local") ? "base" : current.outfit : shoe;
        String top = current.top, bottom = current.bottom;
        boolean retro = top.equals("gothic"), flannel = bottom.equals("winter"), dark = bottom.equals("gothic");
        boolean bra = top.equals("base") || top.equals("local"), shorts = bottom.equals("base") || bottom.equals("local");
        boolean stockings = current.layers.contains("tights");
        sock = current.layers.contains("socks");
        shoePair = footwear.equals("winter") ? slippers : footwear.equals("green") ? flats
                : footwear.equals("gothic") ? boots : footwear.equals("rose") ? ballerinas : null;
        openFlats = shoePair == flats && (sock || stockings);
        boolean wrapped = current.layers.contains("wrap");
        boolean bow = current.layers.contains("ribbon");
        boolean originalHose = stockings && !sock && dark && footwear.equals("gothic");
        boolean buckle = current.layers.contains("belt"), stone = current.worn(gems).contains("brooch");
        tunic = current.layers.contains("cardigan");
        follow = (tunic || wrapped) ? .84f : bra ? 1 : top.equals("winter") ? .89f : .94f;
        coverWaist = !shorts && (bra || (top.equals("winter") && !flannel));
        ankle = footwear.equals("winter") && !flannel;
        cuff = flannel;
        pin = !retro && stone;
        low = pin && bra;
        tint = stockings && !originalHose;
        hide = (stone ? 0 : 1) | (buckle ? 0 : 2);
        Arrays.fill(mask, (byte) -1);
        mask[neck] = flag(!top.equals("green"));
        mask[waist] = flag(coverWaist || shorts);
        show(upper, bra);
        mask[torso] = flag(top.equals("green"));
        mask[bodice] = flag(retro);
        show(puff, retro && !tunic && !wrapped);
        mask[camisole] = flag(top.equals("rose"));
        mask[embroidered] = flag(bottom.equals("rose"));
        // Match the web dressing. The outer knit encloses both wrap sleeves.
        show(wrap, wrapped && !tunic);
        mask[wrap[0]] = flag(wrapped);
        show(ribbon, bow);
        show(socks, sock);
        show(sockBacks, sock);
        show(ballerinas, shoePair == ballerinas);
        mask[shirt] = flag(top.equals("winter"));
        show(cardigan, tunic);
        mask[brief] = flag(shorts);
        mask[skirt] = flag(bottom.equals("green"));
        mask[black] = flag(dark);
        mask[belt] = flag(buckle);
        show(pants, flannel);
        // The yoke belongs to the pants even when a different belt is worn.
        mask[band] = flag(flannel);
        show(waistTie, flannel && !bow && !buckle);
        show(reserve, flannel && tunic);
        show(legs, !flannel && !originalHose);
        show(tights, originalHose);
        show(feet, !sock && (shoePair == null || ankle || shoePair == ballerinas || openFlats));
        show(slippers, footwear.equals("winter"));
        show(flats, footwear.equals("green"));
        show(boots, footwear.equals("gothic"));
        show(drops, current.worn(gems).contains("drops"));
        mask[brooch] = flag(stone);
        Arrays.fill(privatePanel, false);
        if (top.equals("local")) {
            for (int i : upper) privatePanel[i] = true;
            privatePanel[neck] = true;
        }
        if (bottom.equals("local")) {
            privatePanel[waist] = privatePanel[brief] = true;
            for (int i : legs) privatePanel[i] = true;
        }
    }

    private boolean limb(int i) {
        return i == legs[0] || i == legs[1] || i == feet[0] || i == feet[1];
    }

    @Override public int getDrawableTextureIndex(int i) {
        // Same shoe UVs with painted skin cut away on the sock page.
        if (openFlats && (i == flats[0] || i == flats[1])) return super.getDrawableTextureIndex(socks[0]);
        return privatePanel != null && privatePanel[i] ? privateAtlas : super.getDrawableTextureIndex(i);
    }

    @Override public float[] getDrawableMultiplyColor(int i) {
        return tint && limb(i) ? HOSIERY : super.getDrawableMultiplyColor(i);
    }

    @Override public boolean getDrawableDynamicFlagIsVisible(int i) {
        return mask[i] < 0 ? super.getDrawableDynamicFlagIsVisible(i) : mask[i] == 1;
    }

    @Override public float getDrawableOpacity(int i) {
        return mask[i] < 0 ? super.getDrawableOpacity(i) : mask[i];
    }

    @Override public int[] getRenderOrders() {
        int[] source = super.getRenderOrders();
        if (!compatible || source.length != order.length) return source;
        System.arraycopy(source, 0, order, 0, source.length);
        DressOrder.footwear(order, sock ? socks : feet, shoePair, cuff ? pants : null);
        if (coverWaist) {
            int first = Math.min(order[embroidered], Math.min(order[skirt], order[black]));
            if (order[waist] > first) {
                for (int i = 0; i < order.length; i++)
                    if (i != waist && order[i] >= first && order[i] < order[waist]) order[i]++;
                order[waist] = first;
            }
        }
        if (tunic) DressOrder.above(order, sleeves, order[torso]);
        return order;
    }

    @Override public float[] getDrawableVertexUvs(int i) {
        if (i == bodice && (hide & 2) != 0) return unbelted;
        return (pin && i == brooch) || (ankle && (i == slippers[0] || i == slippers[1]))
                ? trim[i] : super.getDrawableVertexUvs(i);
    }

    @Override public float[] getDrawableVertices(int i) {
        float[] v = fitted(i);
        if (!compatible || follow == 0 || moving[i] == FIXED || (torsoMotion.x == 0 && torsoMotion.y == 0)) return v;
        float[] posed = super.getDrawableVertices(torso);
        float originX = posed[pivot] - restX, originY = posed[pivot+1] - restY;
        // Discover panels relative to the moving torso, including future tops.
        if (moving[i] == null) {
            moving[i] = FIXED;
            String id = getDrawableId(i).getString();
            if (id.contains("HAIR") || id.contains("BOB") || id.contains("ARM") || id.contains("SLEEVE")
                    || id.contains("MANCHE") || id.contains("PUFF") || id.contains("SKIRT") || id.endsWith("_JUPE") || id.endsWith("_BARRETTE")
                    || id.endsWith("_NECK") || id.endsWith("_NECK_SKIN")) return v;
            for (int k = 0; k < v.length; k += 2) {
                if (Math.abs((v[k] - originX) / units) < 400
                        && Math.abs((v[k+1] - originY) / units - 980) < 390) {
                    moving[i] = new float[v.length];
                    break;
                }
            }
            if (moving[i] == FIXED) return v;
        }
        float[] out = moving[i];
        for (int k = 0; k < v.length; k += 2) {
            float w = units * follow * TorsoInertia.influence(
                    (v[k] - originX) / units, 2500 - (v[k+1] - originY) / units);
            out[k] = v[k] + torsoMotion.x * w;
            out[k+1] = v[k+1] + torsoMotion.y * w;
        }
        return out;
    }

    private float[] fitted(int i) {
        float[] v = super.getDrawableVertices(i);
        if (i == bodice && (hide & 1) != 0) {
            float[] out = points[i];
            System.arraycopy(v, 0, out, 0, v.length);
            for (int k : tuck) {
                out[k-2] = out[k+2] = v[k];
                out[k-1] = out[k+3] = v[k+1];
            }
            return out;
        }
        if (shifts[i] != null && (i == wrap[0] ? tunic : !tunic && (i != camisole || cuff))) {
            float[] out = points[i], delta = shifts[i];
            for (int k = 0; k < v.length; k++) out[k] = v[k] + delta[k];
            return out;
        }
        boolean foot = i == feet[0] || i == feet[1];
        if (!(low && i == brooch) && !(ankle && (i == slippers[0] || i == slippers[1]))
                && !((ankle || openFlats) && foot)) return v;
        float[] out = points[i];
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
