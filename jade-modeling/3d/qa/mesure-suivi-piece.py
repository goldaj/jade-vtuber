"""Replay a local Freiburg 1 archive against the salon worker. See RECETTE.md.

No sockets, depth images or extracted datasets. The scoring harness alone sees
the reference centres. The worker receives a starting camera height, camera
axes, timestamps, calibrated greyscale pictures and optional accelerations.
"""
import argparse
import base64
import io
import json
from pathlib import Path
import re
import subprocess
import tarfile

import numpy as np
from PIL import Image


# Output is a 160 x 120 pinhole image with f = 144 pixels. Map its pixels
# back to the distorted RGB image using the published Freiburg 1 intrinsics.
y, x = np.mgrid[0:120, 0:160].astype(float)
x, y = (x + .5 - 80) / 144, (y + .5 - 60) / 144
r = x*x + y*y
factor = 1 + .2624*r - .9531*r*r + 1.1633*r*r*r
u = 517.3*(x*factor - .0108*x*y + .0026*(r + 2*x*x)) + 318.6
v = 516.5*(y*factor + .0052*x*y - .0054*(r + 2*y*y)) + 255.3
jj, ii = u.astype(int), v.astype(int)
dx, dy = u-jj, v-ii


def rectify(image):
    if image.size != (640, 480):
        raise ValueError("Expected Freiburg 1 RGB resolution")
    plane = np.asarray(image.convert("L"), dtype=np.float32)
    integral = np.pad(np.cumsum(np.cumsum(plane, 0), 1), ((1, 0), (1, 0)))

    def box(i, j):
        return (integral[i+2, j+2] - integral[i-1, j+2]
                - integral[i+2, j-1] + integral[i-1, j-1]) / 9

    upper = box(ii, jj)*(1-dx) + box(ii, jj+1)*dx
    lower = box(ii+1, jj)*(1-dx) + box(ii+1, jj+1)*dx
    return np.clip(np.round(upper*(1-dy) + lower*dy), 0, 255).astype("u1").tobytes()


def reference(poses, time):
    k = np.searchsorted(poses[:, 0], time, side="right")
    if k < 1 or k >= len(poses):
        return None
    a, b = poses[k-1], poses[k].copy()
    if min(b[0]-time, time-a[0]) > .015:
        return None
    if np.dot(a[4:], b[4:]) < 0:
        b[4:] *= -1
    row = a + (b-a)*((time-a[0])/(b[0]-a[0]))
    i, j, k, w = row[4:] / np.linalg.norm(row[4:])
    rotation = np.array([
        [1-2*(j*j+k*k), 2*(i*j-k*w), 2*(i*k+j*w)],
        [2*(i*j+k*w), 1-2*(i*i+k*k), 2*(j*k-i*w)],
        [2*(i*k-j*w), 2*(j*k+i*w), 1-2*(i*i+j*j)],
    ])
    # TUM's Z is up and its optical camera looks down +Z, unlike Three.js.
    axes = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]])
    basis = axes @ rotation
    return {"centre": (axes @ row[1:4]).tolist(),
            "basis": {"right": basis[:, 0].tolist(), "up": (-basis[:, 1]).tolist(),
                      "back": (-basis[:, 2]).tolist()}}


def replay(archive, stride, imu_dir):
    pictures = {}
    poses = None
    with tarfile.open(archive, "r|gz", bufsize=2**20) as tar:
        for member in tar:
            if not member.isreg() or member.size > 4_000_000:
                continue
            if member.name.endswith("/groundtruth.txt"):
                poses = np.loadtxt(io.BytesIO(tar.extractfile(member).read()))
            match = re.search(r"/rgb/([0-9]+\.[0-9]+)\.png$", member.name)
            if match:
                with Image.open(io.BytesIO(tar.extractfile(member).read())) as image:
                    pictures[float(match[1])] = rectify(image)
    if poses is None or not pictures:
        raise ValueError("Missing Freiburg 1 images or ground truth")
    name = archive.name.removeprefix("rgbd_dataset_").split(".")[0]
    origin = min(pictures)
    imu = None
    if imu_dir:
        # The optional AR Pet benchmark stores nanoseconds from first RGB
        # minus one second, and world-space acceleration including gravity.
        imu = np.fromfile(imu_dir / (name + ".imu"), dtype=[("time", ">i8"), ("a", ">f8", 3)])
        times = imu["time"] * 1e-6 - 1000
        acceleration = imu["a"] - np.array([0, 9.80665, 0])
    runner = Path(__file__).with_name("suivi-piece.cjs")
    count = 0
    with subprocess.Popen(["node", str(runner), name], stdin=subprocess.PIPE, text=True, encoding="utf-8") as node:
        for t in sorted(pictures):
            row = reference(poses, t)
            if row is None:
                continue
            count += 1
            if (count-1) % stride:
                continue
            time = (t-origin)*1000
            row.update(time=time, pixels=base64.b64encode(pictures[t]).decode("ascii"))
            if imu is not None:
                first, last = np.searchsorted(times, (time-500, time), side="right")
                row["motion"] = [{"time": times[i], "a": acceleration[i].tolist()} for i in range(first, last)]
            node.stdin.write(json.dumps(row, allow_nan=False) + "\n")
    if node.returncode:
        raise SystemExit(node.returncode)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", nargs="+", type=Path)
    parser.add_argument("--stride", type=int, default=3)
    parser.add_argument("--imu-dir", type=Path, help="Optional calibrated AR Pet benchmark .imu samples")
    args = parser.parse_args()
    if args.stride < 1:
        parser.error("--stride must be positive")
    for source in args.archive:
        replay(source, args.stride, args.imu_dir)
