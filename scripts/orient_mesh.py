#!/usr/bin/env python3
"""Write a mesh rotated so that build direction b (given in the user/desk frame) points to +Z,
placed on the bed. Also stores the rotation so G-code can be mapped back to the desk frame.
  python3 -I orient_mesh.py case.stl --up y --build 0.54,0.45,0.71 --out diag45.stl
"""
import argparse, json, os, sys
import numpy as np, trimesh
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from orientation_analysis import parse_vec, to_user_frame  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("mesh"); ap.add_argument("--up", default="z"); ap.add_argument("--build", default="0,0,1")
ap.add_argument("--out", required=True)
a = ap.parse_args()
m = to_user_frame(trimesh.load(a.mesh, force="mesh"), parse_vec(a.up))
b = parse_vec(a.build)
R = trimesh.geometry.align_vectors(b, [0, 0, 1])
m.apply_transform(R)
off = -m.bounds[0]
m.apply_translation(off)
m.export(a.out)
json.dump({"R": R.tolist(), "offset": off.tolist()}, open(a.out + ".json", "w"))
print(a.out, "extent", np.round(m.extents, 1))
