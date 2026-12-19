#!/usr/bin/env python3
"""Check, on real G-code, how a mesh zone's down-facing faces are printed and supported.

For each sample point on zone faces that overhang >= --alpha deg from vertical (in print frame):
  * supported: a support-family extrusion (Support / Support interface / Support transition)
    lies within --r mm in XY, in a layer between z-(--dz) and z-0.01 below the point;
  * model line type printed at that point (nearest model extrusion in the layer containing z).
Mesh -> G-code translation: XY from outer-wall bbox (+w/2), refined by matching outer-wall points
to mesh sections; Z offset 0 (Orca places the object's lowest point at the bed).
Usage: zone_support_check.py --gcode g.gz --mesh print.stl --faces zone.npy [--alpha 59 45] --out res.json
"""
import argparse, gzip, json, re, sys
import numpy as np, trimesh
from scipy.spatial import cKDTree

SUP = {"Support", "Support interface", "Support transition"}
PRUSA = {"Support material": "Support", "Support material interface": "Support interface",
         "External perimeter": "Outer wall", "Perimeter": "Inner wall", "Overhang perimeter": "Overhang wall"}

def parse(path):
    op = gzip.open if path.endswith(".gz") else open
    rx = re.compile(r"([XYZE])(-?\d*\.?\d+)")
    x = y = z = 0.0; typ = "?"; w = 0.42; out = []; rel = True; elast = 0.0
    with op(path, "rt", errors="ignore") as fh:
        for line in fh:
            if line[0] == ";":
                if line.startswith("; FEATURE:"): typ = line[10:].strip()
                elif line.startswith(";TYPE:"): typ = PRUSA.get(line[6:].strip(), line[6:].strip())
                elif line.startswith(";WIDTH:"): w = float(line[7:])
                elif line.startswith("; LINE_WIDTH:"): w = float(line[13:])
                continue
            if line.startswith("M82"): rel = False; continue
            if line.startswith("M83"): rel = True; continue
            if line.startswith("G92"):
                mm = re.search(r"E(-?\d*\.?\d+)", line); elast = float(mm.group(1)) if mm else elast; continue
            if not line.startswith(("G1", "G0", "G2", "G3")): continue
            d = dict((k, float(v)) for k, v in rx.findall(line.split(";")[0]))
            nx, ny, nz = d.get("X", x), d.get("Y", y), d.get("Z", z)
            de = 0.0
            if "E" in d:
                de = d["E"] if rel else d["E"] - elast
                if not rel: elast = d["E"]
            if de > 1e-6 and (nx != x or ny != y):
                out.append((x, y, nx, ny, nz, w, typ))
            x, y, z = nx, ny, nz
    return out

def densify(segs, step=0.25):
    pts = []
    for x0, y0, x1, y1, z, w, t in segs:
        L = np.hypot(x1 - x0, y1 - y0); k = max(1, int(L / step))
        s = np.linspace(0, 1, k + 1)
        pts.append(np.c_[x0 + (x1 - x0) * s, y0 + (y1 - y0) * s, np.full(k + 1, z)])
    return np.vstack(pts) if pts else np.zeros((0, 3))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gcode", required=True); ap.add_argument("--mesh", required=True)
    ap.add_argument("--faces", required=True, help=".npy bool mask or index array of zone faces")
    ap.add_argument("--alpha", type=float, nargs="+", default=[59, 45])
    ap.add_argument("--r", type=float, default=1.0); ap.add_argument("--dz", type=float, default=1.0)
    ap.add_argument("--density", type=float, default=8.0, help="sample points per mm2")
    ap.add_argument("--out")
    a = ap.parse_args()
    m = trimesh.load(a.mesh, process=False)
    F = np.load(a.faces); F = np.flatnonzero(F) if F.dtype == bool else F
    segs = parse(a.gcode)
    S = np.array([s[:5] for s in segs]); W = np.array([s[5] for s in segs]); T = np.array([s[6] for s in segs])
    ow = T == "Outer wall"
    # XY translation: bbox of outer wall vs mesh, then refine on sections
    ox = np.r_[S[ow, 0], S[ow, 2]]; oy = np.r_[S[ow, 1], S[ow, 3]]
    hw = np.median(W[ow]) / 2
    t = np.array([ox.min() - hw - m.bounds[0, 0], oy.min() - hw - m.bounds[0, 1]])
    zs = np.unique(S[ow, 4]); H = m.bounds[1, 2]
    res = []
    for zz in zs[np.linspace(len(zs) * .1, len(zs) * .9, 9).astype(int)]:
        sec = m.section(plane_origin=[0, 0, zz - 0.06], plane_normal=[0, 0, 1])
        if sec is None: continue
        sp = np.vstack([np.vstack([np.linspace(p0, p1, max(2, int(np.linalg.norm(p1 - p0) / 0.1)))
                                   for p0, p1 in zip(e[:-1], e[1:])]) for e in sec.discrete])[:, :2] + t
        gp = densify([tuple(s) + (0, "") for s in S[ow & (S[:, 4] == zz)]])[:, :2]
        if len(gp): res.append(cKDTree(sp).query(gp)[0])
    d = np.concatenate(res)
    resid = float(np.median(d))
    # sample zone points
    sub = m.submesh([F], append=True)
    n_all = m.face_normals[F]
    out = {"gcode": a.gcode, "mesh": a.mesh, "xy_shift": t.round(3).tolist(), "align_median_mm": round(resid, 3),
           "zone_area": round(float(m.area_faces[F].sum()), 1), "top_layer_z": float(S[:, 4].max()), "mesh_h": round(float(H), 3)}
    supm = np.isin(T, list(SUP)); modm = ~supm & ~np.isin(T, ["Brim", "Skirt", "Custom", "Prime tower"])
    sup_pts = densify([tuple(s) + (0, "") for s in S[supm]]); sup_pts[:, :2] -= t
    mod_pts = densify([tuple(s) + (0, "") for s in S[modm]], 0.2); mod_typ = np.repeat(T[modm], [max(1, int(np.hypot(s[2]-s[0], s[3]-s[1]) / 0.2)) + 1 for s in S[modm]])
    mod_pts[:, :2] -= t
    layers = np.unique(S[:, 4])
    for al in a.alpha:
        sel = F[m.face_normals[F][:, 2] < -np.sin(np.radians(al))]
        area = float(m.area_faces[sel].sum())
        if len(sel) == 0:
            out[f"a{al:g}"] = {"area": 0}; continue
        pts, fi = trimesh.sample.sample_surface_even(m.submesh([sel], append=True), max(50, int(area * a.density)))
        sup_ok = np.zeros(len(pts), bool); types = []
        for L in layers:
            near = (pts[:, 2] > L - 0.001) & (pts[:, 2] <= L + a.dz)  # sample above layer L within dz
            if not near.any(): continue
            sp = sup_pts[np.abs(sup_pts[:, 2] - L) < 1e-4]
            if len(sp):
                d, _ = cKDTree(sp[:, :2]).query(pts[near, :2]); sup_ok[np.flatnonzero(near)[d <= a.r]] = True
        # model line type at the layer containing each point
        mlay = np.unique(mod_pts[:, 2])
        li = np.clip(np.searchsorted(mlay, pts[:, 2] + 1e-3, side="right"), 0, len(mlay) - 1)
        tcount = {}
        for L in np.unique(li):
            k = li == L; mp = np.abs(mod_pts[:, 2] - mlay[L]) < 1e-4
            if not mp.any(): continue
            d, j = cKDTree(mod_pts[mp, :2]).query(pts[k, :2])
            tt = np.where(d < 0.6, mod_typ[mp][j], "none<0.6mm")
            for x in tt: tcount[x] = tcount.get(x, 0) + 1
        n = len(pts)
        out[f"a{al:g}"] = {"area": round(area, 1), "supported_pct": round(100 * sup_ok.mean(), 1),
                           "unsupported_mm2": round(area * (1 - sup_ok.mean()), 1),
                           "line_types_pct": {k: round(100 * v / n, 1) for k, v in sorted(tcount.items(), key=lambda kv: -kv[1])}}
    js = json.dumps(out, indent=1, ensure_ascii=False); print(js)
    if a.out: open(a.out, "w").write(js)

if __name__ == "__main__":
    main()
