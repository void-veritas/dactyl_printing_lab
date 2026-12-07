#!/usr/bin/env python3
"""Cut a box region (desk/user frame, mm from bbox min) out of a case mesh, capped watertight.
  python3 -I cut_piece.py top.stl --up y --box 0,75,55,133 --out thumb_piece.stl
Output stays in the user frame (desk orientation) so orient_mesh.py --up z can tilt it.
"""
import argparse, os, sys
import numpy as np, trimesh
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from orientation_analysis import parse_vec, to_user_frame  # noqa: E402
ap = argparse.ArgumentParser(); ap.add_argument("mesh"); ap.add_argument("--up", default="z")
ap.add_argument("--box", required=True); ap.add_argument("--out", required=True)
a = ap.parse_args()
m = to_user_frame(trimesh.load(a.mesh, force="mesh"), parse_vec(a.up))
x0, x1, y0, y1 = [float(v) for v in a.box.split(",")]
zmax = m.bounds[1][2] + 5
box = trimesh.creation.box(bounds=[[x0, y0, -5], [x1, y1, zmax]])
m = trimesh.boolean.intersection([m, box], engine="manifold")  # needs manifold3d
parts = m.split(only_watertight=False)
m = max(parts, key=lambda p: p.volume if p.is_volume else p.area)
m.apply_translation(-m.bounds[0])
m.export(a.out)
print(a.out, "extent", np.round(m.extents, 1), "watertight", m.is_watertight, "parts", len(parts))
