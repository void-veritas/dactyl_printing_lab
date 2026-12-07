#!/usr/bin/env python3
"""Surface-deviation proxy for a sliced part: how far visible upper-surface toolpaths sit from the true mesh.

For every wall/skin extrusion whose midpoint is within --tol of an up-facing surface of the user mesh,
report the distance midpoint -> surface (mean, p95). Smaller = less staircase. Also counts moves whose Z
changes inside a layer (Z anti-aliasing / non-planar). Same frames and args as gcode_surface_view.py.
  python3 -I surface_deviation.py --gcode plate_1.gcode --mesh upright.stl --user-mesh top.stl --up y --center 96.7,127.9
"""
import argparse, json, os, sys
import numpy as np, trimesh
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from orientation_analysis import parse_vec, to_user_frame  # noqa: E402
from gcode_surface_view import parse  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--gcode", required=True); ap.add_argument("--mesh", required=True)
ap.add_argument("--user-mesh", required=True); ap.add_argument("--up", default="z")
ap.add_argument("--center", default="128,128"); ap.add_argument("--tol", type=float, default=0.45)
a = ap.parse_args()
meta = json.load(open(a.mesh + ".json")); R = np.array(meta["R"])[:3, :3]; off = np.array(meta["offset"])
ext = trimesh.load(a.mesh, force="mesh").extents
cx, cy = [float(v) for v in a.center.split(",")]
shift = np.array([cx - ext[0] / 2, cy - ext[1] / 2, 0.0])
S, K = parse(a.gcode)
zmove = np.abs(S[:, 5] - S[:, 2]) > 1e-4
P0 = (S[:, :3] - shift - off) @ R; P1 = (S[:, 3:] - shift - off) @ R
um = to_user_frame(trimesh.load(a.user_mesh, force="mesh"), parse_vec(a.up))
pts, fi = trimesh.sample.sample_surface_even(um, 1_500_000)
up = um.face_normals[fi][:, 2] > 0.25
d, idx = cKDTree(pts).query((P0 + P1) / 2, distance_upper_bound=a.tol)
ok = np.isfinite(d); keep = np.zeros(len(d), bool); keep[ok] = up[idx[ok]]
L = np.linalg.norm(P1 - P0, axis=1)
res = {"segments_with_z_change_pct": round(100 * zmove.mean(), 2)}
for name, k in (("wall", 1), ("skin", 2), ("all", None)):
    m = keep & ((K == k) if k else True)
    w = L[m]; dd = d[m]
    if w.sum() == 0: continue
    order = np.argsort(dd); cw = np.cumsum(w[order]) / w.sum()
    res[name] = {"m": round(w.sum() / 1000, 2), "mean_mm": round(float((dd * w).sum() / w.sum()), 3),
                 "p95_mm": round(float(dd[order][np.searchsorted(cw, 0.95)]), 3),
                 "zchange_pct": round(100 * float(w[zmove[m]].sum() / w.sum()), 1)}
print(json.dumps(res))
