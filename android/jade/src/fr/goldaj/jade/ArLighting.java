package fr.goldaj.jade;

import com.google.android.filament.*;
import com.google.android.filament.gltfio.FilamentAsset;

import java.util.ArrayList;

/** Filament resources owned by the render thread. Reuse them for the whole AR session. */
final class ArLighting {
    private final IndirectLight sky;
    private final int key;
    private final LightManager lights;
    private final ArrayList<MaterialInstance> surfaces = new ArrayList<>();
    private final float[] orientation = new float[9];
    private RoomLight last;

    ArLighting(Engine engine, Scene scene, FilamentAsset asset) {
        // Constant irradiance plus a broad lobe. Its rotation is set from the camera.
        // Filament expects preconvolved RGB coefficients in order 1, y, z, x.
        sky =
                new IndirectLight.Builder()
                        .irradiance(2, new float[] {1, 1, 1, .176f, .176f, .176f, 0, 0, 0, 0, 0, 0})
                        .intensity(1)
                        .build(engine);
        scene.setIndirectLight(sky);
        lights = engine.getLightManager();
        key = EntityManager.get().create();
        new LightManager.Builder(LightManager.Type.DIRECTIONAL)
                .castShadows(false)
                .direction(0, -1, 0)
                .intensity(0)
                .build(engine, key);
        scene.addEntity(key);
        for (MaterialInstance instance : asset.getInstance().getMaterialInstances()) {
            if (instance != null
                    && instance.getMaterial().getShading() != Material.Shading.UNLIT
                    && instance.getMaterial().hasParameter("baseColorFactor")) {
                surfaces.add(instance);
            }
        }
        apply(RoomLight.NEUTRAL);
    }

    void apply(RoomLight light) {
        if (last == light) return;
        light.diffuseFrame(orientation);
        sky.setRotation(orientation);
        sky.setIntensity(light.fill());
        int handle = lights.getInstance(key);
        ArSpace.Vec direction = light.source;
        lights.setDirection(
                handle, -(float) direction.x, -(float) direction.y, -(float) direction.z);
        lights.setIntensity(handle, light.key());
        // All lit factors are white in the packaged GLB. Keep authored paint,
        // vertex colours, alpha masks and the small line under the jaw intact.
        if (last == null
                || light.red != last.red
                || light.green != last.green
                || light.blue != last.blue) {
            for (MaterialInstance instance : surfaces)
                instance.setParameter("baseColorFactor", light.red, light.green, light.blue, 1);
        }
        last = light;
    }

    void close(Engine engine, Scene scene) {
        scene.remove(key);
        engine.destroyEntity(key);
        EntityManager.get().destroy(key);
        scene.setIndirectLight(null);
        engine.destroyIndirectLight(sky);
        surfaces.clear();
    }
}
