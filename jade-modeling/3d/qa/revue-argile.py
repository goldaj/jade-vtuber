"""Render fixed raking-light clay views without changing the saved Blender model."""
import argparse
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector


VIEWS = {"face": 0, "trois-quarts-gauche": -35, "trois-quarts-droit": 35,
         "profil-gauche": -90, "profil-droit": 90, "dos": 180}
CENTER = Vector((0, .018, 1.087))
SPAN = .50


def clay_materials():
    """Replace the opaque lobe and keep the original alpha cutout shader."""
    count = 0
    for material in bpy.data.materials:
        if not material.use_nodes:
            continue
        tree = material.node_tree
        output = next((node for node in tree.nodes if node.type == "OUTPUT_MATERIAL" and
                       node.is_active_output), None)
        if not output or not output.inputs["Surface"].links:
            continue
        root = output.inputs["Surface"].links[0].from_node
        target = output.inputs["Surface"]
        # The inverted hull draws an outline. Treat its screen ink like
        # paint: a lit surface there would cast a false shadow on the face.
        if any(node.type == "NEW_GEOMETRY" and node.outputs["Backfacing"].is_linked
               for node in tree.nodes):
            transparent = tree.nodes.new("ShaderNodeBsdfTransparent")
            tree.links.new(transparent.outputs["BSDF"], target)
            continue
        if root.type == "MIX_SHADER":
            transparent = [i for i in (1, 2) if root.inputs[i].links and
                           root.inputs[i].links[0].from_node.type == "BSDF_TRANSPARENT"]
            if len(transparent) != 1:
                raise ValueError(f"Unknown transparency topology on {material.name}")
            target = root.inputs[3 - transparent[0]]
            count += 1
        clay = tree.nodes.new("ShaderNodeBsdfPrincipled")
        clay.inputs["Base Color"].default_value = (.48, .39, .33, 1)
        clay.inputs["Roughness"].default_value = .79
        tree.links.new(clay.outputs["BSDF"], target)
    if not count:
        raise ValueError("The scene contains no recognized alpha cutouts.")
    return count


def aim(obj, point):
    obj.rotation_euler = (point - obj.location).to_track_quat("-Z", "Y").to_euler()


def light(scene, name, energy, size):
    data = bpy.data.lights.new(name, "AREA")
    data.energy, data.shape, data.size = energy, "DISK", size
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    return obj


def render(folder, resolution):
    scene = bpy.context.scene
    preserved = clay_materials()
    print(f"Argile: {preserved} matériaux avec masque alpha conservé.", flush=True)
    for obj in tuple(scene.objects):
        if obj.type == "LIGHT":
            obj.hide_render = True
    key = light(scene, "Éclairage rasant", 17, .24)
    fill = light(scene, "Retour diffus", 4.5, .38)
    camera_data = bpy.data.cameras.new("Contrôle argile")
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = SPAN
    camera = bpy.data.objects.new("Contrôle argile", camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 12
    scene.cycles.use_denoising = True
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 4
    scene.render.resolution_x = resolution
    scene.render.resolution_y = resolution
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "AgX"
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes.get("Background")
    background.inputs["Color"].default_value = (.24, .24, .24, 1)
    background.inputs["Strength"].default_value = .35
    for name, degrees in VIEWS.items():
        radians = math.radians(degrees)
        view = Vector((math.sin(radians), -math.cos(radians), 0))
        right = Vector((math.cos(radians), math.sin(radians), 0))
        camera.location = CENTER + view * 2.2
        aim(camera, CENTER)
        key.location = CENTER + view * .22 - right * .49 + Vector((0, 0, .44))
        fill.location = CENTER + view * .45 + right * .34 + Vector((0, 0, .08))
        aim(key, CENTER)
        aim(fill, CENTER)
        scene.render.filepath = str(folder / (name + ".png"))
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--resolution", type=int, default=540)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    args.out.mkdir(parents=True, exist_ok=True)
    render(args.out.resolve(), args.resolution)
