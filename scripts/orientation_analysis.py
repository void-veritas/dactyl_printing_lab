#!/usr/bin/env python3
"""
orientation_analysis.py - "visible surface quality map" for planar FDM.

For a mesh (e.g. a dactyl / Cygnus top case) and a set of candidate print
orientations, compute the area distribution of surface slope relative to the
build direction, weighted by how visible each face is to the user when the
keyboard sits on the desk.  Also estimates support-needing area (total and on
visible faces) and checks the build volume.

Physics recap (see docs/research/04-geometry-orientation.md):
  phi   = angle between the face normal and build +Z (0 = flat up-facing top,
          90 = vertical wall, 180 = flat down-facing ceiling).
  slope = surface inclination from horizontal = phi (up-facing) or 180-phi.
  cusp height  c = h * |cos(phi)|          (stair-step deviation, normal to surface)
  tread width  t = h / tan(slope)         (width of one exposed layer terrace)
  Up-facing surfaces with slope < ~30 deg are the "critical" ones: wide
  terraces, contour rings and exposed top-skin infill lines.
  Down-facing surfaces steeper than the overhang threshold need support.

Usage examples (run with -I; keep downloaded meshes in their own directory):
  python3 -I orientation_analysis.py case.stl --up y
  python3 -I orientation_analysis.py case.stl --up y \
      --orient upright:0,0,0 --orient flipped:180,0,0 --orient tiltX60:60,0,0
  python3 -I orientation_analysis.py case.stl --up y --search 600 --top 10
  python3 -I orientation_analysis.py case.stl --up y --export-ply out.ply \
      --orient tiltX60:60,0,0
  python3 -I orientation_analysis.py bottom.stl --up y --occluder top.stl   # assembly-aware visibility
  python3 -I orientation_analysis.py top.stl --up y --roi 0,75,60,135       # only the thumb-cluster area

Orientation spec  NAME:RX,RY,RZ  (degrees).  The mesh is first brought to the
"user frame" (desk = XY plane, user-up = +Z, via --up).  Then it is rotated
about the fixed X, then Y, then Z axes by RX, RY, RZ.  After rotation +Z is the
printer's build direction.  So "upright:0,0,0" prints the part the way it sits
on the desk, "flipped:180,0,0" prints it upside down, "x60:60,0,0" tilts it 60
degrees about X.
Alternative spec  NAME@BX,BY,BZ : the vector (in the user frame) that should
point up in the printer, e.g. "diag45@0.54,0.45,0.71".  --search prints
tilt/azimuth of this vector: tilt = angle from user-up, azimuth from +X.

Requires: numpy, trimesh (embreex optional but strongly recommended for speed).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

import numpy as np
import trimesh
from trimesh.transformations import euler_matrix

AXES = {
    "x": [1, 0, 0], "-x": [-1, 0, 0],
    "y": [0, 1, 0], "-y": [0, -1, 0],
    "z": [0, 0, 1], "-z": [0, 0, -1],
}

# printer build volume (Bambu Lab X2D, single-nozzle / union), mm
DEFAULT_VOLUME = (256.0, 256.0, 260.0)


def parse_vec(s: str) -> np.ndarray:
    s = s.strip().lower()
    if s in AXES:
        v = np.array(AXES[s], float)
    else:
        v = np.array([float(t) for t in s.split(",")], float)
    return v / np.linalg.norm(v)


def to_user_frame(mesh: trimesh.Trimesh, up: np.ndarray, others=()):
    """Rotate so user-up -> +Z and move bbox min to origin.  'others' (occluder
    meshes in the same source coordinates) get the identical transform."""
    m = mesh.copy()
    T = trimesh.geometry.align_vectors(up, [0, 0, 1])
    m.apply_transform(T)
    off = -m.bounds[0]
    m.apply_translation(off)
    outs = []
    for o in others:
        o = o.copy(); o.apply_transform(T); o.apply_translation(off); outs.append(o)
    return (m, outs) if others else m


def view_directions(min_elev: float, n_az: int, elevs: list[float]) -> np.ndarray:
    dirs = []
    for e in elevs:
        if e < min_elev:
            continue
        er = math.radians(e)
        k = n_az if e < 89.0 else 1
        for i in range(k):
            a = 2 * math.pi * i / k
            dirs.append([math.cos(er) * math.cos(a), math.cos(er) * math.sin(a), math.sin(er)])
    return np.array(dirs, float)


def visibility_weights(m: trimesh.Trimesh, dirs: np.ndarray, eps: float = 0.02,
                       scene: trimesh.Trimesh | None = None) -> np.ndarray:
    """Fraction of user view directions (upper hemisphere) from which each
    face is front-facing and unoccluded.  0 = never seen, 1 = always seen."""
    n = m.face_normals
    c = m.triangles_center + n * eps
    F = len(c)
    vis = np.zeros(F)
    for d in dirs:
        facing = n @ d > 0.05
        idx = np.nonzero(facing)[0]
        if len(idx) == 0:
            continue
        tgt = scene if scene is not None else m
        for s0 in range(0, len(idx), 2000):     # chunks: rtree ray casting is memory hungry
            ii = idx[s0:s0 + 2000]
            hit = tgt.ray.intersects_any(c[ii], np.repeat(d[None, :], len(ii), axis=0))
            vis[ii[~hit]] += 1.0
    return vis / len(dirs)


def rotation_from_spec(rx: float, ry: float, rz: float) -> np.ndarray:
    return euler_matrix(math.radians(rx), math.radians(ry), math.radians(rz), "sxyz")


BINS = [  # (label, lo, hi) in phi degrees
    ("flat_up 0-3", 0, 3),
    ("up 3-15", 3, 15),
    ("up 15-30", 15, 30),
    ("up 30-45", 30, 45),
    ("up 45-60", 45, 60),
    ("wall 60-120", 60, 120),
    ("down 120-135", 120, 135),
    ("down 135-177 (support)", 135, 177),
    ("flat_down 177-180", 177, 180.01),
]


def evaluate(m_user: trimesh.Trimesh, vis: np.ndarray, R: np.ndarray, layer_h: float,
             overhang_deg: float, vis_thr: float, volume=DEFAULT_VOLUME) -> dict:
    """Metrics for one orientation.  R is a 4x4 rotation applied in user frame."""
    Rm = R[:3, :3]
    n = m_user.face_normals @ Rm.T
    nz = np.clip(n[:, 2], -1, 1)
    phi = np.degrees(np.arccos(nz))
    area = m_user.area_faces
    v = (m_user.vertices @ Rm.T)
    z = v[:, 2] - v[:, 2].min()
    ext = v.max(0) - v.min(0)
    fz = z[m_user.faces].mean(1)

    on_bed = (phi > 177) & (fz < 0.3)
    sup_lim = 90.0 + overhang_deg             # down-facing, inclined > overhang_deg from vertical -> support
    needs_sup = (phi > sup_lim) & ~on_bed

    wvis = area * vis                          # visibility-weighted area
    visible = vis >= vis_thr                   # binary "seen" mask
    A_vis_w = wvis.sum()

    hist = {}
    for lab, lo, hi in BINS:
        sel = (phi >= lo) & (phi < hi)
        hist[lab] = round(100 * wvis[sel].sum() / A_vis_w, 2)

    up = phi < 90
    slope = np.where(up, phi, 180 - phi)
    shallow_up = up & (phi >= 3) & (phi < 30)   # curved, near-horizontal, up-facing
    flat_up = phi < 3

    cusp = layer_h * np.abs(np.cos(np.radians(phi)))
    res = {
        "build_dir_in_user_frame": [round(float(x), 3) for x in (Rm.T @ np.array([0, 0, 1.0]))],
        "extent_mm": [round(float(x), 1) for x in ext],
        "fits_volume": bool(np.all(np.sort(ext[:2]) <= np.sort(volume[:2])) and ext[2] <= volume[2]),
        "vis_shallow_up_pct": round(100 * wvis[shallow_up].sum() / A_vis_w, 2),
        "vis_flat_up_pct": round(100 * wvis[flat_up].sum() / A_vis_w, 2),
        "vis_slope_lt45_pct": round(100 * wvis[slope < 45].sum() / A_vis_w, 2),
        "vis_wall_60_120_pct": round(100 * wvis[(phi >= 60) & (phi < 120)].sum() / A_vis_w, 2),
        "vis_support_pct": round(100 * wvis[needs_sup].sum() / A_vis_w, 2),
        "vis_support_area_mm2_bin": round(float(area[needs_sup & visible].sum()), 0),
        "total_support_area_mm2": round(float(area[needs_sup].sum()), 0),
        "vis_mean_cusp_um": round(1000 * float((wvis * cusp).sum() / A_vis_w), 1),
        "histogram_vis_weighted_pct": hist,
    }
    return res, phi, needs_sup


def score(r: dict, w_shallow: float, w_sup_vis: float, w_sup_tot: float, total_area: float) -> float:
    return (w_shallow * r["vis_shallow_up_pct"]
            + w_sup_vis * r["vis_support_pct"]
            + w_sup_tot * 100 * r["total_support_area_mm2"] / total_area)


def fibonacci_sphere(n: int) -> np.ndarray:
    i = np.arange(n) + 0.5
    phi = np.arccos(1 - 2 * i / n)
    th = math.pi * (1 + 5 ** 0.5) * i
    return np.stack([np.cos(th) * np.sin(phi), np.sin(th) * np.sin(phi), np.cos(phi)], 1)


def rot_build_dir_to_z(b: np.ndarray) -> np.ndarray:
    return trimesh.geometry.align_vectors(b, [0, 0, 1])


def export_colored(m_user, phi, needs_sup, vis, R, path, vis_thr):
    m = m_user.copy()
    m.apply_transform(R)
    col = np.zeros((len(m.faces), 4), np.uint8)
    col[:] = [150, 150, 150, 255]                      # wall-ish: grey
    col[phi < 30] = [230, 60, 40, 255]                  # shallow up: red
    col[phi < 3] = [240, 200, 40, 255]                  # flat up: yellow
    col[(phi >= 30) & (phi < 60)] = [240, 140, 40, 255] # medium: orange
    col[needs_sup] = [60, 90, 230, 255]                 # needs support: blue
    col[vis < vis_thr, :3] = (col[vis < vis_thr, :3] * 0.35).astype(np.uint8)  # hidden: dark
    m.visual.face_colors = col
    m.export(path)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mesh")
    ap.add_argument("--up", default="z", help="user-up axis of the mesh as it sits on the desk: x,y,z,-y or 'a,b,c' (Fusion exports often use y)")
    ap.add_argument("--orient", action="append", default=[], help="NAME:RX,RY,RZ (deg Euler, fixed axes) or NAME@bx,by,bz (build-up direction in user frame); repeatable")
    ap.add_argument("--layer-h", type=float, default=0.16)
    ap.add_argument("--overhang", type=float, default=45.0, help="max unsupported overhang, deg from vertical")
    ap.add_argument("--min-elev", type=float, default=15.0, help="lowest user view elevation, deg")
    ap.add_argument("--n-az", type=int, default=12, help="view azimuth samples per elevation ring")
    ap.add_argument("--vis-thr", type=float, default=0.05, help="face counts as visible if vis weight >= this")
    ap.add_argument("--search", type=int, default=0, help="test N build directions on a sphere")
    ap.add_argument("--top", type=int, default=8)
    ap.add_argument("--w-shallow", type=float, default=1.0)
    ap.add_argument("--w-sup-vis", type=float, default=2.0)
    ap.add_argument("--w-sup-tot", type=float, default=0.2)
    ap.add_argument("--volume", default="256,256,260")
    ap.add_argument("--cache", default=None, help="npz file to cache visibility weights")
    ap.add_argument("--export-ply", default=None, help="write colored PLY for the FIRST --orient")
    ap.add_argument("--json", default=None, help="write all results as JSON")
    ap.add_argument("--occluder", action="append", default=[], help="other mesh(es) of the assembly in the SAME coordinates (e.g. the bottom case) that can hide faces; repeatable")
    ap.add_argument("--roi", default=None, help="restrict visible weighting to a user-frame box xmin,xmax,ymin,ymax (mm, after --up alignment, origin at bbox min), e.g. the thumb-cluster area")
    a = ap.parse_args()

    mesh = trimesh.load(a.mesh, force="mesh")
    occ = [trimesh.load(p, force="mesh") for p in a.occluder]
    if occ:
        m, occ_u = to_user_frame(mesh, parse_vec(a.up), occ)
        scene = trimesh.util.concatenate([m] + occ_u)
    else:
        m, scene = to_user_frame(mesh, parse_vec(a.up)), None
    vol = tuple(float(x) for x in a.volume.split(","))

    vis = None
    if a.cache and os.path.exists(a.cache):
        d = np.load(a.cache)
        if d["vis"].shape[0] == len(m.faces):
            vis = d["vis"]
    if vis is None:
        dirs = view_directions(a.min_elev, a.n_az, [15, 30, 45, 60, 75, 90])
        print(f"[vis] casting rays: {len(m.faces)} faces x {len(dirs)} view dirs ...", file=sys.stderr)
        vis = visibility_weights(m, dirs, scene=scene)
        if a.cache:
            np.savez_compressed(a.cache, vis=vis)

    if a.roi:
        x0, x1, y0, y1 = (float(t) for t in a.roi.split(","))
        cc = m.triangles_center
        vis = vis * ((cc[:, 0] >= x0) & (cc[:, 0] <= x1) & (cc[:, 1] >= y0) & (cc[:, 1] <= y1))
        print(f"[roi] visible weighting restricted to x[{x0},{x1}] y[{y0},{y1}]", file=sys.stderr)

    A = m.area_faces
    print(f"mesh: {a.mesh}")
    print(f"faces={len(m.faces)} area={A.sum():.0f} mm2  user-frame extent={np.round(m.extents,1).tolist()} mm")
    print(f"visible area (vis>={a.vis_thr}) = {A[vis >= a.vis_thr].sum():.0f} mm2 "
          f"({100*A[vis >= a.vis_thr].sum()/A.sum():.1f}% of total); vis-weighted = {(A*vis).sum():.0f} mm2")
    print(f"layer_h={a.layer_h}  overhang_limit={a.overhang} deg from vertical\n")

    results = {}
    specs = a.orient or ["upright:0,0,0", "flipped:180,0,0"]
    hdr = f"{'orientation':<16}{'build_dir(user)':<24}{'shallow<30':>11}{'flat':>7}{'slope<45':>9}{'wall':>7}{'supVis%':>8}{'supTot mm2':>11}{'cusp um':>8}  extent"
    print(hdr)
    first = None
    for s in specs:
        if "@" in s:   # NAME@bx,by,bz : build direction given in user frame
            name, bd = s.split("@")
            R = rot_build_dir_to_z(parse_vec(bd))
        else:
            name, ang = s.split(":")
            rx, ry, rz = (float(t) for t in ang.split(","))
            R = rotation_from_spec(rx, ry, rz)
        r, phi, ns = evaluate(m, vis, R, a.layer_h, a.overhang, a.vis_thr, vol)
        r["score"] = round(score(r, a.w_shallow, a.w_sup_vis, a.w_sup_tot, A.sum()), 2)
        results[name] = r
        if first is None:
            first = (phi, ns, R)
        print(f"{name:<16}{str(r['build_dir_in_user_frame']):<24}{r['vis_shallow_up_pct']:>11}{r['vis_flat_up_pct']:>7}"
              f"{r['vis_slope_lt45_pct']:>9}{r['vis_wall_60_120_pct']:>7}{r['vis_support_pct']:>8}"
              f"{r['total_support_area_mm2']:>11.0f}{r['vis_mean_cusp_um']:>8}  {r['extent_mm']}{'' if r['fits_volume'] else ' !FIT'}")
    print("\nvisibility-weighted slope histogram (% of visible area), phi = normal vs build +Z:")
    for name, r in results.items():
        print(f"  {name}: " + ", ".join(f"{k}={v}" for k, v in r["histogram_vis_weighted_pct"].items()))

    if a.search:
        rows = []
        for b in fibonacci_sphere(a.search):
            R = rot_build_dir_to_z(b)
            r, _, _ = evaluate(m, vis, R, a.layer_h, a.overhang, a.vis_thr, vol)
            r["score"] = score(r, a.w_shallow, a.w_sup_vis, a.w_sup_tot, A.sum())
            # elevation of build dir relative to user-up, and its azimuth
            r["tilt_from_upright_deg"] = round(math.degrees(math.acos(np.clip(b[2], -1, 1))), 1)
            r["azimuth_deg"] = round(math.degrees(math.atan2(b[1], b[0])), 1)
            rows.append(r)
        rows.sort(key=lambda r: r["score"])
        print(f"\nsearch over {a.search} build directions; best {a.top} by score "
              f"(= {a.w_shallow}*shallow + {a.w_sup_vis}*supVis + {a.w_sup_tot}*supTot%):")
        print(f"{'tilt':>6}{'azim':>7}{'shallow<30':>11}{'slope<45':>9}{'supVis%':>8}{'supTot mm2':>11}{'score':>8}  extent")
        for r in rows[: a.top]:
            print(f"{r['tilt_from_upright_deg']:>6}{r['azimuth_deg']:>7}{r['vis_shallow_up_pct']:>11}{r['vis_slope_lt45_pct']:>9}"
                  f"{r['vis_support_pct']:>8}{r['total_support_area_mm2']:>11.0f}{r['score']:>8.1f}  {r['extent_mm']}{'' if r['fits_volume'] else ' !FIT'}")
        results["_search_top"] = rows[: a.top]

    if a.export_ply and first is not None:
        export_colored(m, first[0], first[1], vis, first[2], a.export_ply, a.vis_thr)
        print(f"\ncolored mesh written: {a.export_ply}  (red=shallow<30, yellow=flat, orange=30-60, grey=wall, blue=needs support, dark=hidden)")
    if a.json:
        with open(a.json, "w") as f:
            json.dump(results, f, indent=1)


if __name__ == "__main__":
    main()
