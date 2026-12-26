package com.live2d.sdk.cubism.framework.model;

import com.live2d.sdk.cubism.framework.CubismFramework;

import org.json.JSONException;
import org.json.JSONObject;
import org.vtubephysicslab.gesture.MotionRig;
import org.vtubephysicslab.hair.StrandRig;

/**
 * Render view above the selected clothes. Cubism still owns exactly one live model. setupRenderer
 * allocates its vertex caches once. Advertise the larger of the two layouts during that allocation,
 * then return only the active layout on each draw.
 */
public final class JadeJointView extends CubismModel implements MotionRig.Input {
    private final JadeDressView dress;
    public final MotionRig rig;
    private boolean sizing = true;
    public StrandRig strands;
    private StrandRig.Panel[] hair;

    public JadeJointView(JadeDressView dress, JSONObject data, int atlas) throws JSONException {
        super(dress.getModel());
        this.dress = dress;
        initialize();
        rig = new MotionRig(this, data, atlas);
    }

    // Validate the full table before installing any view. All panels use
    // existing drawables and their original atlas, opacity and render order.
    public void bindHair(JSONObject data) throws JSONException {
        StrandRig next = new StrandRig(data);
        StrandRig.Panel[] byIndex = new StrandRig.Panel[count()];
        if (!sizing || data.getDouble("ppu") != getModel().getCanvasInfo().getPixelsPerUnit())
            throw new IllegalArgumentException("Invalid hair scale");
        for (StrandRig.Panel p : next.panels) {
            int i = index(p.name);
            if (i < 0 || i >= count() || byIndex[i] != null || rig.source(i) != i
                    || p.count != dress.getDrawableVertexCount(i)
                    || p.uv.length < p.count*2 || p.indices.length < dress.getDrawableVertexIndexCount(i))
                throw new IllegalArgumentException("Incompatible hair panel");
            byIndex[i] = p;
        }
        hair = byIndex;
        strands = next;
    }

    private StrandRig.Panel panel(int i) {
        return hair != null && (sizing || strands.active()) ? hair[i] : null;
    }

    public void allocated() {
        sizing = false;
    }

    @Override
    public int count() {
        return dress.getDrawableCount();
    }

    @Override
    public int index(String name) {
        return dress.getDrawableIndex(CubismFramework.getIdManager().getId(name));
    }

    @Override
    public float[] vertices(int i) {
        return dress.getDrawableVertices(i);
    }

    @Override
    public float[] uv(int i) {
        return dress.getDrawableVertexUvs(i);
    }

    @Override
    public short[] triangles(int i) {
        return dress.getDrawableVertexIndices(i);
    }

    @Override
    public boolean visible(int i) {
        return dress.getDrawableDynamicFlagIsVisible(i);
    }

    @Override
    public float opacity(int i) {
        return dress.getDrawableOpacity(i);
    }

    @Override
    public int[] order() {
        return dress.getRenderOrders();
    }

    @Override
    public int getDrawableTextureIndex(int i) {
        return rig.palm(i) ? rig.atlas : dress.getDrawableTextureIndex(rig.source(i));
    }

    @Override
    public boolean getDrawableCulling(int i) {
        return !rig.palm(i) && dress.getDrawableCulling(rig.source(i));
    }

    @Override
    public float[] getDrawableMultiplyColor(int i) {
        return dress.getDrawableMultiplyColor(rig.source(i));
    }

    @Override
    public boolean getDrawableDynamicFlagIsVisible(int i) {
        return rig.visible(i);
    }

    @Override
    public float getDrawableOpacity(int i) {
        return rig.opacity(i);
    }

    @Override
    public int[] getRenderOrders() {
        return rig.ranks();
    }

    @Override
    public float[] getDrawableVertices(int i) {
        StrandRig.Panel p = panel(i);
        float[] v = rig.vertices(i, sizing);
        return p == null ? v : p.pose(v);
    }

    @Override
    public float[] getDrawableVertexUvs(int i) {
        StrandRig.Panel p = panel(i);
        return p == null ? rig.uv(i, sizing) : p.uv;
    }

    @Override
    public int getDrawableVertexCount(int i) {
        return getDrawableVertexUvs(i).length / 2;
    }

    @Override
    public short[] getDrawableVertexIndices(int i) {
        StrandRig.Panel p = panel(i);
        return p == null ? rig.triangles(i, sizing) : p.indices;
    }

    @Override
    public int getDrawableVertexIndexCount(int i) {
        return getDrawableVertexIndices(i).length;
    }
}
