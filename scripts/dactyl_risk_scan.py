#!/usr/bin/env python3
"""
dactyl_risk_scan.py - generic "what will go wrong" scan of ANY case mesh in a
given print orientation, from geometry alone (no slicer).

Physics and thresholds: docs/research/10-deposition-physics.md, playbook:
docs/research/12-playbook.md.  Validated on objects with a known answer:
scripts/validate_risk_scan.py (run it after every change of this file).

Two families of checks:

A. FACE checks (per triangle, build frame, weighted by user visibility)
   up-facing slope theta (from horizontal):
     FILL    theta <  atan(h / B)        top-skin infill reaches the face
                                          (B = w_ext + (walls-1)*w_in)
     INNER   atan(h/B) <= theta < atan(h/w_ext)  inner walls / gap fill on face
     TERRACE atan(h/w_ext) <= theta < 30 deg      outer-wall rings, terrace h/tan
     OK_UP   30 .. 89,  WALL 89 .. 91 (vertical)
   down-facing overhang alpha (from vertical, 0 = wall, 90 = ceiling):
     OH_MILD    45 .. support_deg   overhang perimeters, downskin, droop
     OH_SUPPORT >= support_deg      needs support / bridge: interface scars
   These are rules derived in the physics doc, NOT measured prints.

B. SLICE checks (planar sections at the layer heights, shapely geometry)
   thin regions of each layer section, by local width W (opening test):
     DROP    W < 0.25*d   (Arachne min_feature_size 25% of nozzle d: not printed)
     EXPAND  W < 0.85*d   (min_bead_width: widened -> over-fat / blunt edge)
     SINGLE  W < 1.7*d    (one bead only, ~0.68 mm at d 0.4: weak, gap fill)
   Classic wall generator (BBL system profiles!) differs in detail: it fills
   such regions with gap fill, but the same widths are the risky ones.
   ISLAND  a section component with no overlap with the layer below
           (starts in the air: needs support or prints as a bridge)
   TIP     a component with no overlap with the layer above, small area
           (local top: heat build-up, ooze, last-layer cooling change)
   Each thin flag also gets the 3D material thickness behind it (one inward
   ray).  t3d < --thin3d: a real thin feature (thin wall, knife edge, lip).
   Otherwise NIBBLE: an oblique layer cut of a blunt edge (acute corner only
   inside the layer; the edge gets slightly saw-toothed, not under-printed).
   SHARP EDGES: convex mesh edges with interior angle < --corner-deg (knife
   edges, lips), split into "along layers" (edge within 20 deg of the layer
   plane: printed as the thin tip of a few layers - the worst case) and
   "across layers" (a small tip residue in every layer).
   Every flag is mapped to the nearest mesh face to tell whether the user
   sees it (visibility weight from orientation_analysis.visibility_weights).

Usage
  python3 -I scripts/dactyl_risk_scan.py case.stl --up z --orient upright:0,0,0 \
      --orient side@1,0,0 --out out/scan
  --orient NAME:RX,RY,RZ  Euler deg in the user frame (see orientation_analysis.py)
  --orient NAME@bx,by,bz  the user-frame vector that points up in the printer
Outputs per orientation: NAME.json (summary), NAME_flags.csv, NAME.png (map).
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import sys

import numpy as np
import trimesh
from shapely.geometry import MultiPolygon, Polygon
from shapely.ops import unary_union
from shapely.strtree import STRtree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from orientation_analysis import (parse_vec, rot_build_dir_to_z,  # noqa: E402
                                  rotation_from_spec, to_user_frame,
                                  view_directions, visibility_weights)


# ----------------------------------------------------------------- helpers
def parse_orient(spec: str):
    if "@" in spec:
        name, v = spec.split("@", 1)
        b = np.array([float(t) for t in v.split(",")], float)
        return name, rot_build_dir_to_z(b / np.linalg.norm(b))
    name, v = spec.split(":", 1)
    rx, ry, rz = (float(t) for t in v.split(","))
    return name, rotation_from_spec(rx, ry, rz)


def face_thresholds(h, walls, w_ext, w_in, support_deg):
    B = w_ext + (walls - 1) * w_in
    return {
        "fill_deg": math.degrees(math.atan(h / B)),
        "inner_deg": math.degrees(math.atan(h / w_ext)),
        "terrace_deg": 30.0,
        "oh_mild_deg": 45.0,
        "oh_support_deg": support_deg,
        "wall_band_mm": B,
    }


def face_classes(nz, th):
    """nz: z of unit normals in build frame.  Returns dict class -> bool mask."""
    phi = np.degrees(np.arccos(np.clip(nz, -1, 1)))      # 0 up, 90 wall, 180 down
    up = phi < 90
    theta = phi                                         # slope of up-facing face
    alpha = phi - 90                                    # overhang from vertical
    flat_up = up & (theta < 0.5)                        # truly flat tops: ordinary top skin
    c = {
        "FLAT_TOP": flat_up,
        "FILL": up & ~flat_up & (theta < th["fill_deg"]),
        "INNER": up & (theta >= th["fill_deg"]) & (theta < th["inner_deg"]),
        "TERRACE": up & (theta >= th["inner_deg"]) & (theta < th["terrace_deg"]),
        "OK_UP": up & (theta >= th["terrace_deg"]) & (theta < 89.0),
        "WALL": (phi >= 89.0) & (phi <= 91.0),
        "OK_DOWN": (phi > 91.0) & (alpha < th["oh_mild_deg"]),
        "OH_MILD": ~up & (alpha >= th["oh_mild_deg"]) & (alpha < th["oh_support_deg"]),
        "OH_SUPPORT": ~up & (alpha >= th["oh_support_deg"]),
    }
    return c, phi


def as_polys(geom):
    if geom is None or geom.is_empty:
        return []
    if isinstance(geom, Polygon):
        return [geom]
    if isinstance(geom, MultiPolygon):
        return list(geom.geoms)
    return [g for g in getattr(geom, "geoms", []) if isinstance(g, Polygon)]


def section_polys(path2d, to3d):
    """trimesh Path2D section -> list of shapely polygons in build XY."""
    if path2d is None:
        return None
    polys = []
    for p in path2d.polygons_full:
        if p is None or p.is_empty:
            continue
        # polygons_full live in the plane frame; map exterior/interiors to 3D XY
        def tf(coords):
            c = np.asarray(coords)
            c3 = np.column_stack([c, np.zeros(len(c)), np.ones(len(c))]) @ to3d.T
            return c3[:, :2]
        ext = tf(p.exterior.coords)
        holes = [tf(r.coords) for r in p.interiors]
        q = Polygon(ext, holes)
        if not q.is_valid:
            q = q.buffer(0)
        polys.extend(as_polys(q))
    return polys


def thickness_3d(mesh, P, tri):
    """Material thickness behind each surface point: ray from just inside the
    point along the inward normal of its face to the first exit (the "shape
    diameter" with one ray).  Separates real thin features (thin wall, knife
    edge: small) from oblique layer cuts of a blunt edge (large)."""
    n = mesh.face_normals[tri]
    o = P - n * 1e-3
    T = np.full(len(P), np.inf)
    for s0 in range(0, len(P), 500):            # chunks: rtree ray casting is memory hungry
        sl = slice(s0, s0 + 500)
        loc, idx, _ = mesh.ray.intersects_location(o[sl], -n[sl], multiple_hits=True)
        if len(idx):
            d = np.linalg.norm(loc - o[sl][idx], axis=1)
            ok = d > 2e-3
            np.minimum.at(T, idx[ok] + s0, d[ok])
    return T


def sharp_edges(mesh, max_interior_deg):
    """Convex mesh edges whose interior (material) angle is below max_interior_deg:
    knife edges / lips.  Returns (edge vertex pairs, interior angle deg, length)."""
    ang = np.degrees(mesh.face_adjacency_angles)          # 0 = coplanar
    interior = 180.0 - ang
    convex = mesh.face_adjacency_convex
    # interior < 1 deg = faces folded back onto each other: a mesh defect
    # (typical of OpenSCAD hull exports), not a printable knife edge
    sel = convex & (interior < max_interior_deg) & (interior >= 1.0)
    e = mesh.face_adjacency_edges[sel]
    L = np.linalg.norm(mesh.vertices[e[:, 0]] - mesh.vertices[e[:, 1]], axis=1)
    return e, interior[sel], L, mesh.face_adjacency[sel]


def thin_part(poly_union, r):
    """Region of the section narrower than 2r (morphological opening residue)."""
    if poly_union.is_empty:
        return poly_union
    opened = poly_union.buffer(-r, quad_segs=8).buffer(r, quad_segs=8)
    return poly_union.difference(opened.buffer(1e-4))


# ------------------------------------------------------------------- scan
def scan(m_user, vis, R, a, name, outdir):
    Rm = R[:3, :3]
    mb = m_user.copy()
    mb.apply_transform(R)
    mb.apply_translation([0, 0, -mb.bounds[0][2]])
    th = face_thresholds(a.layer_h, a.walls, a.w_ext, a.w_in, a.support_deg)

    # ---------------- A. faces
    nz = mb.face_normals[:, 2]
    cls, phi = face_classes(nz, th)
    area = mb.area_faces
    fz = mb.triangles_center[:, 2]
    on_bed = (phi > 179) & (fz < 0.05)
    cls["OH_SUPPORT"] &= ~on_bed
    visible = vis >= a.vis_thr
    wvis = area * vis
    faces_out = {}
    for k, msk in cls.items():
        faces_out[k] = {
            "area_mm2": round(float(area[msk].sum()), 1),
            "visible_area_mm2": round(float(area[msk & visible].sum()), 1),
            "vis_weighted_pct": round(100 * float(wvis[msk].sum() / max(wvis.sum(), 1e-9)), 2),
        }

    # ---------------- A2. sharp convex edges (orientation-independent geometry,
    # but the build direction decides how the edge is printed)
    e, inter, L, fadj = sharp_edges(mb, a.corner_deg)
    if len(e):
        d = mb.vertices[e[:, 1]] - mb.vertices[e[:, 0]]
        d /= np.linalg.norm(d, axis=1)[:, None]
        along_layers = np.abs(d[:, 2]) < math.sin(math.radians(20))   # edge ~horizontal in build frame
        ev = np.maximum(vis[fadj[:, 0]], vis[fadj[:, 1]]) >= a.vis_thr
    else:
        along_layers = ev = np.zeros(0, bool)
    ang_all = 180.0 - np.degrees(mb.face_adjacency_angles)
    fold = mb.face_adjacency_convex & (ang_all < 1.0)
    fe = mb.face_adjacency_edges[fold]
    fold_len = float(np.linalg.norm(mb.vertices[fe[:, 0]] - mb.vertices[fe[:, 1]], axis=1).sum()) if len(fe) else 0.0
    edges_out = {
        "mesh_watertight": bool(mb.is_watertight),
        "mesh_winding_consistent": bool(mb.is_winding_consistent),
        "fold_defect_length_mm": round(fold_len, 1),
        "max_interior_deg": a.corner_deg,
        "length_mm": round(float(L.sum()), 1),
        "visible_length_mm": round(float(L[ev].sum()), 1),
        "visible_along_layers_mm": round(float(L[ev & along_layers].sum()), 1),
        "visible_across_layers_mm": round(float(L[ev & ~along_layers].sum()), 1),
    }

    # ---------------- B. slices
    h = a.layer_h
    zmax = mb.bounds[1][2]
    zs = np.arange(h * 0.5, zmax, h)
    if a.max_layers and len(zs) > a.max_layers:
        zs = zs[:: int(math.ceil(len(zs) / a.max_layers))]
    secs = []
    for s0 in range(0, len(zs), 100):           # chunks keep memory bounded on large meshes
        secs += mb.section_multiplane(plane_origin=[0, 0, 0], plane_normal=[0, 0, 1],
                                      heights=list(zs[s0:s0 + 100]))
    d = a.nozzle
    r_drop, r_exp, r_single = 0.125 * d, 0.425 * d, 0.85 * d
    hb = math.radians(a.corner_deg) / 2
    corner_k = 1 / math.tan(hb) - (math.pi / 2 - hb)
    flags = []
    prev = None
    layers = []
    for zi, (z, s) in enumerate(zip(zs, secs)):
        if s is None:
            polys = []
        else:
            polys = section_polys(s, s.metadata.get("to_3D", np.eye(4)) if hasattr(s, "metadata") else np.eye(4))
        U = unary_union(polys) if polys else Polygon()
        comps = as_polys(U)
        A = float(U.area) if not U.is_empty else 0.0
        t_drop = thin_part(U, r_drop)
        t_exp = thin_part(U, r_exp)
        t_single = thin_part(U, r_single)
        rec = {"z": round(float(z), 3), "area": round(A, 2),
               "drop": round(float(t_drop.area), 3), "expand": round(float(t_exp.area), 3),
               "single": round(float(t_single.area), 3)}
        layers.append(rec)
        for lab, g, r in (("DROP", t_drop, r_drop), ("EXPAND", t_exp, r_exp), ("SINGLE", t_single, r_single)):
            # an ordinary convex corner of angle beta leaves an opening residue of
            # r^2 (1/tan(b/2) - (pi/2 - b/2)); only pieces larger than the residue
            # of a --corner-deg corner are thin FEATURES (validated in V1/V6)
            amin = max(a.min_flag_area, corner_k * r * r)
            for p in as_polys(g):
                if p.area < amin:
                    continue
                c = p.representative_point()
                flags.append([lab, z, c.x, c.y, p.area])
        # islands: components with no overlap with the previous layer
        if prev is not None and comps:
            tree = STRtree(prev) if prev else None
            for p in comps:
                hit = False
                if tree is not None:
                    for j in tree.query(p):
                        if prev[j].intersection(p).area > 1e-3:
                            hit = True
                            break
                if not hit and zi > 0:
                    c = p.representative_point()
                    flags.append(["ISLAND", z, c.x, c.y, p.area])
        # tips of the previous layer: components with no overlap with this one
        if prev:
            tree = STRtree(comps) if comps else None
            for p in prev:
                hit = False
                if tree is not None:
                    for j in tree.query(p):
                        if comps[j].intersection(p).area > 1e-3:
                            hit = True
                            break
                if not hit and p.area < a.tip_area:
                    c = p.representative_point()
                    flags.append(["TIP", z - h, c.x, c.y, p.area])
        prev = comps

    # map flags to nearest faces -> visibility, user-frame coordinates
    Rinv = np.linalg.inv(R)
    zoff = -(m_user.copy().apply_transform(R).bounds[0][2])
    rows = []
    if flags:
        P = np.array([[f[2], f[3], f[1]] for f in flags], float)
        _, _, tri = mb.nearest.on_surface(P)
        T3 = thickness_3d(mb, P, tri)
        Pu = (np.column_stack([P[:, 0], P[:, 1], P[:, 2] - zoff, np.ones(len(P))]) @ Rinv.T)[:, :3]
        for f, t, pu, t3 in zip(flags, tri, Pu, T3):
            rows.append({"type": f[0], "z_build": round(float(f[1]), 3),
                         "x_user": round(float(pu[0]), 2), "y_user": round(float(pu[1]), 2),
                         "z_user": round(float(pu[2]), 2), "area_mm2": round(float(f[4]), 4),
                         "t3d_mm": round(float(t3), 3),
                         "thin3d": bool(f[0] in ("ISLAND", "TIP") or t3 < a.thin3d),
                         "vis": round(float(vis[t]), 3)})
    summ = {}
    for typ in ("DROP", "EXPAND", "SINGLE", "NIBBLE", "ISLAND", "TIP"):
        if typ == "NIBBLE":   # in-layer thin, but material behind it: oblique cut of a blunt edge
            sel = [r for r in rows if r["type"] in ("DROP", "EXPAND", "SINGLE") and not r["thin3d"]]
        else:
            sel = [r for r in rows if r["type"] == typ and r["thin3d"]]
        selv = [r for r in sel if r["vis"] >= a.vis_thr]
        summ[typ] = {"count": len(sel), "area_mm2": round(sum(r["area_mm2"] for r in sel), 2),
                     "visible_count": len(selv),
                     "visible_area_mm2": round(sum(r["area_mm2"] for r in selv), 2),
                     "z_layers": len({r["z_build"] for r in sel})}
    res = {
        "name": name,
        "build_dir_in_user_frame": [round(float(x), 3) for x in (Rm.T @ np.array([0, 0, 1.0]))],
        "height_mm": round(float(zmax), 1),
        "layers_scanned": len(zs),
        "params": {k: getattr(a, k) for k in ("layer_h", "walls", "nozzle", "w_ext", "w_in", "support_deg", "vis_thr", "corner_deg", "tip_area", "thin3d")},
        "thresholds": {k: round(v, 2) for k, v in th.items()},
        "faces": faces_out,
        "sharp_edges": edges_out,
        "slices": summ,
    }
    if outdir:
        os.makedirs(outdir, exist_ok=True)
        with open(os.path.join(outdir, f"{name}.json"), "w") as fh:
            json.dump(res, fh, indent=1)
        with open(os.path.join(outdir, f"{name}_flags.csv"), "w", newline="") as fh:
            wr = csv.DictWriter(fh, fieldnames=["type", "z_build", "x_user", "y_user", "z_user", "area_mm2", "t3d_mm", "thin3d", "vis"])
            wr.writeheader()
            wr.writerows(rows)
        with open(os.path.join(outdir, f"{name}_layers.csv"), "w", newline="") as fh:
            wr = csv.DictWriter(fh, fieldnames=list(layers[0].keys()) if layers else ["z"])
            wr.writeheader()
            wr.writerows(layers)
        if a.png:
            plot(m_user, cls, vis, rows, a, os.path.join(outdir, f"{name}.png"), name)
    return res, rows, layers


def plot(m_user, cls, vis, rows, a, path, name):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    col = {"FILL": "#d62728", "INNER": "#ff7f0e", "TERRACE": "#f2c14e",
           "OH_MILD": "#9ecae1", "OH_SUPPORT": "#1f4e9c"}
    fc = m_user.triangles_center
    fig, axs = plt.subplots(1, 2, figsize=(14, 6.5))
    seen = vis >= a.vis_thr
    ax = axs[0]
    ax.scatter(fc[:, 0], fc[:, 1], s=0.3, c="#cccccc")
    for k, c in col.items():
        m = cls[k] & seen
        ax.scatter(fc[m, 0], fc[m, 1], s=0.6, c=c, label=k)
    ax.set_title(f"{name}: visible faces by class (top view, user frame)")
    ax.set_aspect("equal"); ax.legend(markerscale=12, fontsize=8, loc="best")
    ax = axs[1]
    ax.scatter(fc[:, 0], fc[:, 1], s=0.3, c="#dddddd")
    mk = {"DROP": ("x", "#d62728"), "EXPAND": ("o", "#ff7f0e"), "SINGLE": (".", "#bcbd22"),
          "ISLAND": ("^", "#1f77b4"), "TIP": ("v", "#9467bd")}
    for k, (m_, c) in mk.items():
        pts = [(r["x_user"], r["y_user"]) for r in rows if r["type"] == k and r["thin3d"] and r["vis"] >= a.vis_thr]
        if pts:
            p = np.array(pts)
            ax.scatter(p[:, 0], p[:, 1], marker=m_, s=10, c=c, label=f"{k} ({len(pts)})")
    ax.set_title("visible slice flags (top view, user frame)")
    ax.set_aspect("equal"); ax.legend(fontsize=8, loc="best")
    fig.tight_layout(); fig.savefig(path, dpi=110); plt.close(fig)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mesh")
    ap.add_argument("--up", default="z")
    ap.add_argument("--orient", action="append", default=[])
    ap.add_argument("--layer-h", type=float, default=0.16)
    ap.add_argument("--walls", type=int, default=4)
    ap.add_argument("--nozzle", type=float, default=0.4)
    ap.add_argument("--w-ext", type=float, default=0.42)
    ap.add_argument("--w-in", type=float, default=0.45)
    ap.add_argument("--support-deg", type=float, default=64.0,
                    help="overhang from vertical that gets support (tree threshold 25 at h0.16 -> ~64)")
    ap.add_argument("--vis-thr", type=float, default=0.05)
    ap.add_argument("--no-vis", action="store_true", help="treat every face as visible (test objects)")
    ap.add_argument("--min-flag-area", type=float, default=0.002, help="ignore thin slivers below this area, mm2")
    ap.add_argument("--corner-deg", type=float, default=60.0,
                    help="corners blunter than this are NOT thin features (their opening residue is ignored)")
    ap.add_argument("--thin3d", type=float, default=0.68,
                    help="3D material thickness (mm) below which an in-layer thin flag is a real thin feature")
    ap.add_argument("--tip-area", type=float, default=4.0, help="a local top smaller than this is a TIP, mm2")
    ap.add_argument("--max-layers", type=int, default=0, help="subsample layers (0 = all)")
    ap.add_argument("--out", default=None)
    ap.add_argument("--png", action="store_true")
    a = ap.parse_args(argv)

    m = to_user_frame(trimesh.load(a.mesh, force="mesh"), parse_vec(a.up))
    if a.no_vis:
        vis = np.ones(len(m.faces))
    else:
        dirs = view_directions(15.0, 12, [15, 30, 45, 60, 75, 90])
        vis = visibility_weights(m, dirs)
    out = []
    for spec in (a.orient or ["upright:0,0,0"]):
        name, R = parse_orient(spec)
        res, _, _ = scan(m, vis, R, a, name, a.out)
        out.append(res)
        f, s = res["faces"], res["slices"]
        print(f"{name:12s} h={res['height_mm']:6.1f}  vis%: FILL {f['FILL']['vis_weighted_pct']:5.1f} "
              f"INNER {f['INNER']['vis_weighted_pct']:5.1f} TERR {f['TERRACE']['vis_weighted_pct']:5.1f} "
              f"OHm {f['OH_MILD']['vis_weighted_pct']:5.1f} OHs {f['OH_SUPPORT']['vis_weighted_pct']:5.1f} | "
              f"vis flags DROP {s['DROP']['visible_count']} EXP {s['EXPAND']['visible_count']} "
              f"SINGLE {s['SINGLE']['visible_count']} NIB {s['NIBBLE']['visible_count']} ISL {s['ISLAND']['visible_count']} TIP {s['TIP']['visible_count']}")
    return out


if __name__ == "__main__":
    main()
