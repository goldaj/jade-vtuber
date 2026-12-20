package fr.goldaj.jade;

import android.opengl.Matrix;

import com.google.android.filament.TransformManager;
import com.google.android.filament.gltfio.FilamentAsset;

/**
 * Secondary movement driven by the existing seven-breath, 36-second Idle. Only these unkeyed joints
 * are offset. Never change the root, hips or soles.
 */
final class ArBreath {
    private static final String[] JOINTS = {
        "spine", "upperArm.L", "upperArm.R", "lowerArm.L", "lowerArm.R", "hand.L", "hand.R", "skirt"
    };
    private final TransformManager transforms;
    private final int[] bones = new int[JOINTS.length];
    private final float[][] rest = new float[JOINTS.length][16];
    private final float[] current = new float[16];

    ArBreath(FilamentAsset asset, TransformManager transforms) {
        this.transforms = transforms;
        for (int i = 0; i < bones.length; i++) {
            int node = asset.getFirstEntityByName(JOINTS[i]);
            // Animation transactions can reorder TransformManager instances.
            // Keep the entity, resolve its component after every animation.
            bones[i] = node;
            if (node != 0) transforms.getTransform(transforms.getInstance(node), rest[i]);
        }
    }

    private void rotate(int i, float pitch, float roll) {
        if (bones[i] == 0) return;
        System.arraycopy(rest[i], 0, current, 0, 16);
        Matrix.rotateM(current, 0, pitch, 1, 0, 0);
        Matrix.rotateM(current, 0, roll, 0, 0, 1);
        transforms.setTransform(transforms.getInstance(bones[i]), current);
    }

    void breathe(float ribs, float shoulders, float arms, float tips) {
        // A small opening under the sleeves, followed by the wrists and the hem.
        // Every offset is absolute, so a long conversation cannot accumulate drift.
        // Up to 10 mm of lift at the upper spine reads at phone size while leaving
        // the pelvis at rest. The garment's three shape keys keep their authored limits.
        if (bones[0] != 0) {
            System.arraycopy(rest[0], 0, current, 0, 16);
            current[13] += .010f * ribs;
            current[14] += .0015f * ribs;
            Matrix.rotateM(current, 0, -.84f * ribs, 1, 0, 0);
            Matrix.rotateM(current, 0, .24f * ribs, 0, 0, 1);
            transforms.setTransform(transforms.getInstance(bones[0]), current);
        }
        for (int side = 0; side < 2; side++) {
            float sign = side == 0 ? 1 : -1;
            rotate(1 + side, -.68f * shoulders, -sign * 1.70f * shoulders);
            rotate(3 + side, 1.04f * arms, sign * .57f * arms);
            rotate(5 + side, -1.6f * tips, sign * .95f * tips);
        }
        rotate(7, .48f * tips, -.27f * tips);
    }
}
