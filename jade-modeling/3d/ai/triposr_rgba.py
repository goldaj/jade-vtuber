"""Run TripoSR locally on an existing RGBA crop and export a colored GLB."""
import argparse
import os
from pathlib import Path
import sys
import time
from types import ModuleType

import numpy as np
from omegaconf import OmegaConf
from PIL import Image
from skimage.measure import marching_cubes
import torch
from trimesh.exchange.gltf import export_glb


def cpu_marching_cubes(volume, threshold):
    vertices, faces, _, _ = marching_cubes(volume.cpu().numpy(), level=threshold)
    # The upstream helper expects torchmcubes' reversed grid axes.
    return torch.from_numpy(vertices[:, ::-1].copy()), torch.from_numpy(faces.copy())


def prepare_image(source):
    rgba = Image.open(source).convert("RGBA")
    bounds = rgba.getchannel("A").getbbox()
    if bounds is None:
        raise ValueError("The PNG has no visible pixels.")
    crop = rgba.crop(bounds)
    size = int(np.ceil(max(crop.size) / 0.85))
    crop = crop.resize(tuple(round(d * 512 / size) for d in crop.size), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (512, 512), (128, 128, 128, 255))
    canvas.alpha_composite(crop, ((512 - crop.width) // 2, (512 - crop.height) // 2))
    return canvas.convert("RGB")


def export_colored_mesh(mesh, destination):
    colors = mesh.visual.vertex_colors.astype(np.float32) / 255.0
    srgb = colors[:, :3]
    colors[:, :3] = np.where(srgb <= 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4)
    mesh.visual.vertex_colors = np.rint(colors * 255).astype(np.uint8)

    def set_material(tree):
        tree["materials"] = [{"name": "Jade vertex colors", "pbrMetallicRoughness": {
            "metallicFactor": 0.0, "roughnessFactor": 0.85,
        }}]
        for primitive in tree["meshes"][0]["primitives"]:
            primitive["material"] = 0

    destination.write_bytes(export_glb(mesh, include_normals=True, tree_postprocessor=set_material))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--source", type=Path, required=True, help="Official TripoSR checkout or archive")
    parser.add_argument("--weights", type=Path, required=True, help="Folder holding config.yaml, model.ckpt and dino-config.json")
    parser.add_argument("--device", choices=["cuda", "cpu"], default="cuda")
    parser.add_argument("--resolution", type=int, default=128)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    for name in ("config.yaml", "model.ckpt", "dino-config.json"):
        if not (args.weights / name).is_file():
            raise FileNotFoundError(args.weights / name)
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    os.environ["TORCH_FORCE_WEIGHTS_ONLY_LOAD"] = "1"
    sys.path.insert(0, str(args.source.resolve()))
    # These imports are required by the upstream module even for an RGBA input.
    sys.modules["rembg"] = ModuleType("rembg")
    cpu_extension = ModuleType("torchmcubes")
    cpu_extension.marching_cubes = cpu_marching_cubes
    sys.modules["torchmcubes"] = cpu_extension
    from tsr.models.tokenizers import image as tokenizer
    from tsr.system import TSR
    from tsr.utils import to_gradio_3d_orientation

    def dino_config(repo_id, filename):
        if (repo_id, filename) != ("facebook/dino-vitb16", "config.json"):
            raise ValueError(f"Unexpected tokenizer config {repo_id}/{filename}")
        return str((args.weights / "dino-config.json").resolve())

    tokenizer.hf_hub_download = dino_config
    torch.set_num_threads(min(6, os.cpu_count() or 1))
    image = prepare_image(args.input)
    image.save(args.output / "input.png")
    print(f"Loading official weights on {args.device}", flush=True)
    config = OmegaConf.load(args.weights / "config.yaml")
    OmegaConf.resolve(config)
    model = TSR(config)
    state = torch.load(args.weights / "model.ckpt", map_location="cpu", mmap=True, weights_only=True)
    model.load_state_dict(state, assign=True)
    del state
    model.eval().to(args.device)
    model.renderer.set_chunk_size(8192)
    print("Starting local inference", flush=True)
    started = time.monotonic()
    with torch.inference_mode():
        scene_codes = model([image], device=args.device)
        if args.device == "cuda":
            torch.cuda.synchronize()
        print(f"Scene code ready in {time.monotonic() - started:.1f} s. Extracting surface.", flush=True)
        mesh, = model.extract_mesh(scene_codes, True, resolution=args.resolution)
    if not len(mesh.faces) or not np.isfinite(mesh.vertices).all():
        raise ValueError("TripoSR produced no valid surface.")
    if mesh.volume < 0:
        mesh.invert()
    # Use the same orientation as TripoSR's own interactive GLB preview.
    mesh = to_gradio_3d_orientation(mesh)
    export_colored_mesh(mesh, args.output / "jade-triposr.glb")
    print(f"{len(mesh.vertices):,} vertices and {len(mesh.faces):,} triangles in {time.monotonic() - started:.1f} s.", flush=True)
    if args.device == "cuda":
        peak_mib = torch.cuda.max_memory_allocated() / (1024 * 1024)
        print(f"Peak allocated CUDA memory: {peak_mib:.1f} MiB", flush=True)


if __name__ == "__main__":
    main()
