#!/usr/bin/env python3
"""Where do supports touch the part, judged on the finished part in the desk orientation?

Support / support-interface extrusions are mapped back to the desk (user) frame. A point is a CONTACT if it
lies within --tol of a model surface that faces DOWN in the print frame (a surface the support holds up).
Each contact is classified by the surface it touches:
  cut      - artificial cut faces of a test piece (planes at the piece bbox x/y limits) - ignore
  bottom   - bottom rim (desk z < 1 mm) - sits on the bottom plate, hidden
  underside- desk normal z < -0.2 - faces the desk, hidden
  pocket   - a ray along the surface normal hits the part again within 40 mm (inside switch sockets,
             under the plate) - hidden by switches/keycaps or inside the case
  interior - no view direction from above (elevation >= 20 deg) reaches it: inside the hollow case
  outer    - visible from above, desk normal z <= 0.25: visible outer side wall
  top      - visible from above, desk normal z > 0.25: visible top surface (saddle, keywell face)
Contacts are grouped into areas (points closer than --link mm).
  python3 -I support_contacts.py --gcode obj.gcode --mesh B55.stl --user-mesh thumb_piece_upright.stl \
      --center 67.7,119.1 --out B55-support.png [--cut-planes x+,y-]
Writes <out>.png (top view), <out>-3d.png (user's-eye views) and prints a JSON summary.
"""
import argparse, json, os, re, sys
import numpy as np, trimesh
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from orientation_analysis import parse_vec, to_user_frame  # noqa: E402

CLASSES = ("top", "outer", "pocket", "interior", "underside", "bottom", "cut")
COLORS = {"top": "#e0102a", "outer": "#ff8c00", "pocket": "#4a7bd0", "underside": "#7fa7e6", "interior": "#5f8fbf", "bottom": "#9a9a9a", "cut": "#c8c8c8"}

ap = argparse.ArgumentParser()
ap.add_argument("--gcode", required=True); ap.add_argument("--mesh", required=True); ap.add_argument("--user-mesh", required=True)
ap.add_argument("--up", default="z"); ap.add_argument("--center", required=True); ap.add_argument("--out", required=True)
ap.add_argument("--tol", type=float, default=0.5); ap.add_argument("--link", type=float, default=1.5)
ap.add_argument("--cut-planes", default="", help="piece bbox planes that are artificial cuts, e.g. 'x+,y-'")
ap.add_argument("--title", default="")
a = ap.parse_args()

pts = []; typ = ""; x = y = z = 0.0
num = re.compile(r"([XYZE])(-?\d*\.?\d+)")
for line in open(a.gcode, errors="ignore"):
    if line.startswith("; FEATURE:") or line.startswith(";TYPE:"):
        typ = line.split(":", 1)[1].strip().lower(); continue
    if not line.startswith(("G1 ", "G0 ")): continue
    d = dict((k, float(v)) for k, v in num.findall(line.split(";")[0]))
    nx, ny, nz = d.get("X", x), d.get("Y", y), d.get("Z", z)
    if "E" in d and d["E"] > 0 and typ.startswith("support") and (nx != x or ny != y):
        n = max(2, int(np.hypot(nx - x, ny - y) / 0.3))
        for t in np.linspace(0, 1, n): pts.append((x + (nx - x) * t, y + (ny - y) * t, nz))
    x, y, z = nx, ny, nz
S = np.array(pts)
meta = json.load(open(a.mesh + ".json")); R = np.array(meta["R"])[:3, :3]; off = np.array(meta["offset"])
ext = trimesh.load(a.mesh, force="mesh").extents; cx, cy = [float(v) for v in a.center.split(",")]
shift = np.array([cx - ext[0] / 2, cy - ext[1] / 2, 0.0])
Q = (S - shift - off) @ R
um = to_user_frame(trimesh.load(a.user_mesh, force="mesh"), parse_vec(a.up))
sp, fi = trimesh.sample.sample_surface_even(um, 1_000_000)
n_desk = um.face_normals[fi]; n_print = n_desk @ R.T
area_per = um.area / len(sp)
tree = cKDTree(sp)
d, idx = tree.query(Q, distance_upper_bound=a.tol)
ok = np.isfinite(d); ok[ok] = n_print[idx[ok], 2] < -0.1
C = Q[ok]; ci = idx[ok]; Pn = n_desk[ci]; Ps = sp[ci]

cls = np.full(len(C), "", dtype=object)
lo, hi = um.bounds
for pl in filter(None, a.cut_planes.split(",")):
    ax_i = "xyz".index(pl[0]); v = hi[ax_i] if pl[1] == "+" else lo[ax_i]
    cls[(np.abs(Ps[:, ax_i] - v) < 0.3) & (np.abs(Pn[:, ax_i]) > 0.95)] = "cut"
cls[(cls == "") & (Ps[:, 2] < lo[2] + 1.0)] = "bottom"
cls[(cls == "") & (Pn[:, 2] < -0.2)] = "underside"
rest = np.where(cls == "")[0]
if len(rest):
    # one ray per 0.5 mm voxel of surface points, result spread back to all points in the voxel
    key = np.floor(Ps[rest] / 0.5).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    o = Ps[rest][first] + Pn[rest][first] * 0.05; dirs = Pn[rest][first]
    hit = np.zeros(len(first), bool)
    loc, ray_i, _ = um.ray.intersects_location(o, dirs, multiple_hits=False)
    if len(ray_i):
        dist = np.linalg.norm(loc - o[ray_i], axis=1)
        hit[ray_i[dist < 40]] = True
    hit = hit[inv.ravel()]
    cls[rest[hit]] = "pocket"
    esc = rest[~hit]
    # visible to a user looking from above: some view direction with elevation >= 20 deg that faces the
    # surface escapes the part; otherwise the point is inside the hollow case (seen only from below)
    if len(esc):
        key = np.floor(Ps[esc] / 0.5).astype(np.int64)
        _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
        Pf, Nf = Ps[esc][first], Pn[esc][first]
        seen = np.zeros(len(first), bool)
        views = [np.array([np.cos(az) * np.cos(el), np.sin(az) * np.cos(el), np.sin(el)])
                 for el in np.radians([20, 45, 70, 90]) for az in np.radians(np.arange(0, 360, 45))]
        for v in views:
            todo = np.where(~seen & (Nf @ v > 0.05))[0]
            if not len(todo): continue
            o = Pf[todo] + Nf[todo] * 0.05
            hits = um.ray.intersects_any(o, np.tile(v, (len(todo), 1)))
            seen[todo[~hits]] = True
        seen = seen[inv.ravel()]
        cls[esc[~seen]] = "interior"
        vis = esc[seen]
        cls[vis] = np.where(Pn[vis, 2] > 0.25, "top", "outer")

res = {"support_points": int(len(S)), "contact_points": int(len(C))}
for name in CLASSES:
    P = C[cls == name]
    if len(P) == 0: res[name] = {"areas": 0, "area_mm2": 0.0}; continue
    pairs = cKDTree(P).query_pairs(a.link, output_type="ndarray")
    g = coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(len(P), len(P)))
    nc, lab = connected_components(g, directed=False)
    sizes = [len(np.unique(np.concatenate(tree.query_ball_point(P[lab == k], 0.4)))) * area_per for k in range(nc)]
    touched = np.unique(np.concatenate(tree.query_ball_point(P, 0.4)))
    res[name] = {"areas": int(nc), "area_mm2": round(float(len(touched) * area_per), 1),
                 "largest_mm2": round(float(max(sizes)), 1), "areas_over_2mm2": int(sum(s > 2 for s in sizes))}
print(json.dumps(res))


def legend_label(n):
    return f"{n}: {res[n]['areas']} areas, {res[n]['area_mm2']} mm²"


fig, ax = plt.subplots(figsize=(7, 8), dpi=160)
upm = n_desk[:, 2] > 0.25
sel = np.random.default_rng(0).choice(len(sp), 200_000, replace=False); sel = sel[upm[sel]]
ax.scatter(sp[sel, 0], -sp[sel, 1], s=0.2, c=sp[sel, 2], cmap="Greys_r", vmin=lo[2] - 10)
for n in reversed(CLASSES):
    m = cls == n
    if m.any(): ax.scatter(C[m, 0], -C[m, 1], s=4 if n in ("top", "outer") else 0.6, color=COLORS[n], label=legend_label(n))
ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([]); ax.legend(fontsize=7, loc="lower left", markerscale=4)
ax.set_title(f"{a.title} support contacts, desk view from above (user side at bottom)\nred = visible top, orange = visible outer wall, blue/grey = hidden", fontsize=8)
fig.savefig(a.out, bbox_inches="tight", facecolor="white")

from mpl_toolkits.mplot3d.art3d import Poly3DCollection  # noqa: E402
fig = plt.figure(figsize=(15, 6), dpi=150)
light = np.array([0.3, 0.5, 0.8]); light /= np.linalg.norm(light)
shade = np.clip(um.face_normals @ light, 0, 1) * 0.55 + 0.4
for i, (el, az) in enumerate(((30, -90), (30, -30), (30, -150))):
    ax = fig.add_subplot(1, 3, i + 1, projection="3d")
    ax.add_collection3d(Poly3DCollection(um.triangles, facecolors=np.stack([shade] * 3 + [np.ones_like(shade)], 1), linewidths=0))
    for n in ("top", "outer"):
        m = cls == n
        if m.any():
            P = C[m] + Pn[m] * 0.4
            ax.scatter(P[:, 0], P[:, 1], P[:, 2], s=5, color=COLORS[n], label=legend_label(n), depthshade=False)
    ax.set_xlim(lo[0], hi[0]); ax.set_ylim(lo[1], hi[1]); ax.set_zlim(0, hi[2])
    ax.set_box_aspect(np.array(um.extents, dtype=float).copy()); ax.view_init(elev=el, azim=az); ax.set_axis_off()
    if i == 0: ax.legend(fontsize=7, loc="upper left")
fig.suptitle(f"{a.title}: visible support contacts only (desk orientation, user's eye). Hidden contacts not drawn.", fontsize=9)
fig.tight_layout(); fig.savefig(os.path.splitext(a.out)[0] + "-3d.png", facecolor="white")
print(a.out)
