#!/usr/bin/env python3
"""Side cross-section of the visible upper surface: true mesh profile vs. the toolpaths that form it.
Shows the layer staircase directly and whether Z anti-aliasing (ZAA) bends paths toward the surface.
  python3 -I section_view.py --run name:plate_1.gcode:upright.stl:96.7,127.9 [--run ...] --user-mesh top.stl --up y \
      --x 30 --yr 60,133 --out section.png
"""
import argparse, json, os, sys
import numpy as np, trimesh
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from orientation_analysis import parse_vec, to_user_frame  # noqa: E402
from gcode_surface_view import parse  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--run", action="append", required=True); ap.add_argument("--user-mesh", required=True)
ap.add_argument("--up", default="z"); ap.add_argument("--x", type=float, default=30.0)
ap.add_argument("--band", type=float, default=0.25); ap.add_argument("--yr", default=None)
ap.add_argument("--zr", default=None); ap.add_argument("--out", required=True)
a = ap.parse_args()
um = to_user_frame(trimesh.load(a.user_mesh, force="mesh"), parse_vec(a.up))
from trimesh.intersections import mesh_plane
sec = mesh_plane(um, plane_normal=[1, 0, 0], plane_origin=[a.x, 0, 0])  # (n, 2, 3) line segments
fig, axes = plt.subplots(len(a.run), 1, figsize=(11, 3.2 * len(a.run)), dpi=150, squeeze=False)
for ax, spec in zip(axes[:, 0], a.run):
    name, g, mesh, c = spec.split(":")
    meta = json.load(open(mesh + ".json")); R = np.array(meta["R"])[:3, :3]; off = np.array(meta["offset"])
    ext = trimesh.load(mesh, force="mesh").extents; cx, cy = [float(v) for v in c.split(",")]
    shift = np.array([cx - ext[0] / 2, cy - ext[1] / 2, 0.0])
    S, K = parse(g)
    P0 = (S[:, :3] - shift - off) @ R; P1 = (S[:, 3:] - shift - off) @ R
    # points where each segment crosses the plane x = a.x (or lies within the band)
    t = np.clip((a.x - P0[:, 0]) / np.where(np.abs(P1[:, 0] - P0[:, 0]) < 1e-9, 1e-9, P1[:, 0] - P0[:, 0]), 0, 1)
    Q = P0 + (P1 - P0) * t[:, None]
    m = np.abs(Q[:, 0] - a.x) < a.band
    from matplotlib.collections import LineCollection
    ax.add_collection(LineCollection(sec[:, :, 1:], colors="k", linewidths=0.8, zorder=1))
    for k, col, lab in ((1, "#4a7bd0", "outer/overhang wall"), (2, "#e0402a", "top/solid skin")):
        mm = m & (K == k)
        ax.scatter(Q[mm, 1], Q[mm, 2], s=4 if not a.zr else 14, color=col, label=lab, zorder=2)
    if a.yr:
        y0, y1 = [float(v) for v in a.yr.split(",")]; ax.set_xlim(y0, y1)
        inr = m & (Q[:, 1] > y0) & (Q[:, 1] < y1)
        if inr.any(): ax.set_ylim(Q[inr, 2].min() - 1, Q[inr, 2].max() + 1)
    if a.zr: ax.set_ylim(*[float(v) for v in a.zr.split(",")])
    ax.set_aspect("equal"); ax.set_title(f"{name}: section x = {a.x} mm (desk frame); black = model surface", fontsize=9)
    ax.legend(fontsize=7, loc="lower right"); ax.set_xlabel("y, mm"); ax.set_ylabel("z, mm")
fig.tight_layout(); fig.savefig(a.out, facecolor="white"); print(a.out)
