#!/usr/bin/env python3
"""Show which toolpaths form the VISIBLE upper surface of a part, seen from above on the desk.

Takes G-code sliced from a mesh written by orient_mesh.py, maps every extrusion back to the
desk (user) frame, keeps the segments lying on the outer surface whose normal faces up toward the
user, and draws them top-down: external walls in grey, top/solid skin in red. Large red areas with
diagonal hatching = the rings + hatch defect from the Cygnus photo.

  python3 -I gcode_surface_view.py --gcode diag45.gcode --mesh diag45.stl --user-mesh case.stl --up y \
      --out diag45_surface.png [--roi xmin,xmax,ymin,ymax]
Works with PrusaSlicer (;TYPE:) and Bambu/Orca (; FEATURE:) comments.
"""
import argparse, json, os, re, sys
import numpy as np, trimesh
from scipy.spatial import cKDTree
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from orientation_analysis import parse_vec, to_user_frame  # noqa: E402

WALL = ("external perimeter", "overhang perimeter", "outer wall", "overhang wall")
SKIN = ("top solid infill", "solid infill", "top surface", "internal solid infill", "bridge infill", "bridge")


def parse(path):
    segs, kinds = [], []
    x = y = z = 0.0; e_abs = True; typ = ""
    num = re.compile(r"([XYZE])(-?\d*\.?\d+)")
    for line in open(path, errors="ignore"):
        if line.startswith(";TYPE:") or line.startswith("; FEATURE:"):
            typ = line.split(":", 1)[1].strip().lower(); continue
        if line.startswith("M83"): e_abs = False
        if not (line.startswith("G1 ") or line.startswith("G0 ") or line.startswith("G2") or line.startswith("G3")):
            continue
        d = dict((k, float(v)) for k, v in num.findall(line.split(";")[0]))
        nx, ny, nz = d.get("X", x), d.get("Y", y), d.get("Z", z)
        if "E" in d and d["E"] > 0 and (nx != x or ny != y):
            k = 1 if typ in WALL else 2 if typ in SKIN else 0
            if k:
                segs.append((x, y, z, nx, ny, nz)); kinds.append(k)
        x, y, z = nx, ny, nz
    return np.array(segs), np.array(kinds)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gcode", required=True); ap.add_argument("--mesh", required=True, help="oriented STL that was sliced")
    ap.add_argument("--user-mesh", required=True); ap.add_argument("--up", default="z")
    ap.add_argument("--center", default="128,128"); ap.add_argument("--out", required=True)
    ap.add_argument("--roi", default=None); ap.add_argument("--title", default="")
    ap.add_argument("--layer-h", type=float, default=0.16)
    ap.add_argument("--tol", type=float, default=0.45, help="max distance of segment from surface, mm")
    a = ap.parse_args()

    meta = json.load(open(a.mesh + ".json")); R = np.array(meta["R"])[:3, :3]; off = np.array(meta["offset"])
    om = trimesh.load(a.mesh, force="mesh"); ext = om.extents
    cx, cy = [float(v) for v in a.center.split(",")]
    shift = np.array([cx - ext[0] / 2, cy - ext[1] / 2, 0.0])
    S, K = parse(a.gcode)
    L = np.round(S[:, 2] / a.layer_h).astype(int)
    P0 = (S[:, :3] - shift - off) @ R; P1 = (S[:, 3:] - shift - off) @ R  # back to desk frame (R^T applied)
    um = to_user_frame(trimesh.load(a.user_mesh, force="mesh"), parse_vec(a.up))
    pts, fi = trimesh.sample.sample_surface_even(um, 1_500_000)
    up = um.face_normals[fi][:, 2] > 0.25
    tree = cKDTree(pts)
    mid = (P0 + P1) / 2
    d, idx = tree.query(mid, distance_upper_bound=a.tol)
    ok = np.isfinite(d)
    keep = np.zeros(len(mid), bool); keep[ok] = up[idx[ok]]
    P0, P1, K, L = P0[keep], P1[keep], K[keep], L[keep]
    order = np.argsort(P0[:, 2] + P1[:, 2])  # paint lower first
    P0, P1, K, L = P0[order], P1[order], K[order], L[order]

    lo, hi = um.bounds
    xr = (lo[0], hi[0]); yr = (lo[1], hi[1])
    if a.roi:
        x0, x1, y0, y1 = [float(v) for v in a.roi.split(",")]; xr, yr = (x0, x1), (y0, y1)
    w_in = 9.0; mm_per_in = (xr[1] - xr[0]) / w_in
    lw = 0.4 / mm_per_in * 72 * 0.9
    fig, ax = plt.subplots(figsize=(w_in, w_in * (yr[1] - yr[0]) / (xr[1] - xr[0]) + 0.6), dpi=170)
    ax.set_facecolor("#1a1a1a")
    # walls: alternate shade every layer so the spacing of the layer 'rings' is visible
    g = np.where(L % 2 == 0, 0.62, 0.42)
    col = np.where(K[:, None] == 1, np.stack([g, g, g, np.ones_like(g)], 1), [[0.9, 0.2, 0.15, 1]])
    # flip Y so the user's side (+Y, front edge) is at the bottom, like looking at the desk
    lc = LineCollection(np.stack([P0[:, :2], P1[:, :2]], 1) * [1, -1], colors=col, linewidths=lw, capstyle="round")
    ax.add_collection(lc)
    ax.set_xlim(*xr); ax.set_ylim(-yr[1], -yr[0]); ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
    skin_len = np.linalg.norm((P1 - P0)[K == 2], axis=1).sum() / 1000
    wall_len = np.linalg.norm((P1 - P0)[K == 1], axis=1).sum() / 1000
    ax.set_title(f"{a.title}  видимая верхняя поверхность: серое = внешние стенки (полосы = слои), красное = top/solid skin\n"
                 f"skin на лицевой поверхности: {skin_len:.1f} м траекторий, стенки: {wall_len:.1f} м", fontsize=9)
    fig.savefig(a.out, bbox_inches="tight", facecolor="white")
    print(a.out, "skin m", round(skin_len, 2), "wall m", round(wall_len, 2))


if __name__ == "__main__":
    main()
