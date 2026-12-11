import argparse
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import binary_propagation


parser = argparse.ArgumentParser(description="Isoler le buste droit de la planche Jade trois-quarts.")
parser.add_argument("board", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()
board = Image.open(args.board).convert("RGB")
frame = np.asarray(board.crop((board.width // 2, 0, board.width, board.height)))
bg_color = np.median(frame[:12], axis=(0, 1))
distance = np.max(np.abs(frame - bg_color), axis=2)
beige = distance <= 24
# The cream flower reaches the shirt's cropped lower edge on this board.
# It is part of the drawing even where its color matches the surround.
height, width = beige.shape
beige[round(0.885 * height):round(0.989 * height), round(0.37 * width):round(0.59 * width)] = False
border = np.zeros_like(beige)
border[[0, -1]] = True
border[:, [0, -1]] = True
background = binary_propagation(border & beige, mask=beige)
alpha = np.where(background, 0, 255).astype(np.uint8)
Image.fromarray(np.dstack((frame, alpha))).save(args.output)
