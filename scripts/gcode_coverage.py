#!/usr/bin/env python3
"""
gcode_coverage.py - which parts of the model's layer sections the slicer
actually fills with plastic.  Per layer: deposited region = union of every
extrusion segment buffered by half its line width; missing = model section
minus deposited.  Reports missing area per layer and the depth of missing
material along the outer contour ("how much of the edge is eaten").

This answers "does the slicer print this edge at all?" without a print.  It
does NOT model squish, flow, sag or cooling: a deposited line can still look
bad.  Validated by: scripts/validate_gcode_coverage.py (box ~0 missing, wedge
tips with a known width threshold).

  python3 -I scripts/gcode_coverage.py --gcode part.gcode --mesh part.stl \
      --offset dx,dy [--roi xmin,xmax,ymin,ymax,zmin,zmax] --out out/cov.json

--offset: translation added to MESH xy to land on G-code xy.  Prefer slicing
with the mesh already placed on the bed and arrange/centre switched off
(PrusaSlicer --dont-arrange): its --center does NOT use the mesh bbox centre.
Only the outer --band (default 1.0 mm, inside the wall loops) of each section is evaluated.
Works with PrusaSlicer (;TYPE: / ;WIDTH:) and Orca/Bambu (; FEATURE: / ; LINE_WIDTH:).
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys

import numpy as np
import trimesh
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union


def parse_gcode(path):
    """-> dict z -> list of (x0,y0,x1,y1,width,type)."""
    layers = {}
    x = y = z = 0.0
    e_rel = False
    e_last = 0.0
    width = 0.45
    typ = "?"
    rx = re.compile(r"([XYZEF])(-?\d*\.?\d+)")
    with open(path, errors="ignore") as fh:
        for line in fh:
            if line.startswith(";"):
                l = line[1:].strip()
                if l.startswith("TYPE:"):
                    typ = l[5:].strip()
                elif l.startswith("FEATURE:"):
                    typ = l[8:].strip()
                elif l.startswith("WIDTH:"):
                    width = float(l[6:])
                elif l.startswith("LINE_WIDTH:"):
                    width = float(l[11:])
                continue
            c = line.split(";", 1)[0].strip()
            if not c:
                continue
            if c.startswith("M83"):
                e_rel = True; continue
            if c.startswith("M82"):
                e_rel = False; continue
            if c.startswith("G92"):
                m = re.search(r"E(-?\d*\.?\d+)", c)
                if m:
                    e_last = float(m.group(1))
                continue
            if not (c.startswith("G1") or c.startswith("G0")):
                continue
            d = dict((k, float(v)) for k, v in rx.findall(c))
            nx, ny, nz = d.get("X", x), d.get("Y", y), d.get("Z", z)
            extr = False
            if "E" in d:
                de = d["E"] if e_rel else d["E"] - e_last
                if not e_rel:
                    e_last = d["E"]
                extr = de > 1e-6 and (nx != x or ny != y)
            if extr:
                layers.setdefault(round(nz, 3), []).append((x, y, nx, ny, width, typ))
            x, y, z = nx, ny, nz
    return layers


def deposited(segs, types=None):
    geoms = []
    for x0, y0, x1, y1, w, t in segs:
        if types and t not in types:
            continue
        geoms.append(LineString([(x0, y0), (x1, y1)]).buffer(w / 2, cap_style=1, quad_segs=4))
    return unary_union(geoms) if geoms else Polygon()


def section(mesh, z):
    s = mesh.section_multiplane([0, 0, 0], [0, 0, 1], [z])[0]
    if s is None:
        return Polygon()
    polys = [p if p.is_valid else p.buffer(0) for p in s.polygons_full if p is not None]
    return unary_union(polys) if polys else Polygon()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--gcode", required=True)
    ap.add_argument("--mesh", required=True)
    ap.add_argument("--offset", default="0,0")
    ap.add_argument("--roi", default=None, help="xmin,xmax,ymin,ymax,zmin,zmax in G-code coordinates")
    ap.add_argument("--zmin", type=float, default=0.0)
    ap.add_argument("--band", type=float, default=1.0,
                    help="evaluate only the outer band of each section this wide (mm); sparse infill is not a defect")
    ap.add_argument("--piece-area", type=float, default=0.02, help="list missing pieces at least this big (mm2)")
    ap.add_argument("--every", type=int, default=1, help="analyse every N-th layer")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)

    mesh = trimesh.load(a.mesh, force="mesh")
    dx, dy = (float(v) for v in a.offset.split(","))
    mesh.apply_translation([dx, dy, 0])
    L = parse_gcode(a.gcode)
    zs = sorted(L)
    # layers where the slicer deposited NOTHING still count: extend the layer grid
    # up to the model top with the last layer pitch
    if len(zs) >= 2:
        hz = zs[-1] - zs[-2]
        z = zs[-1] + hz
        while z < mesh.bounds[1][2] - 1e-6:
            L[round(z, 3)] = []
            zs.append(round(z, 3))
            z += hz
    zall = list(zs)
    prev_of = {z: (zall[i - 1] if i else 0.0) for i, z in enumerate(zall)}
    zs = [z for z in zs if z >= a.zmin]
    roi = [float(v) for v in a.roi.split(",")] if a.roi else None
    rows = []
    prev = 0.0
    for i, z in enumerate(zs):
        h = z - prev_of[z]
        if i % a.every:
            continue
        if roi and not (roi[4] <= z <= roi[5]):
            continue
        S = section(mesh, z - h / 2)
        if S.is_empty:
            continue
        D = deposited(L[z])
        bd = S.boundary                      # true surface of the part (outer + holes)
        if a.band > 0:
            S = S.difference(S.buffer(-a.band))
        if roi:
            box = Polygon([(roi[0], roi[2]), (roi[1], roi[2]), (roi[1], roi[3]), (roi[0], roi[3])])
            S = S.intersection(box)
            D = D.intersection(box)
            if S.is_empty:
                continue
        miss = S.difference(D)
        # depth of the missing rim: largest inscribed half-width of missing pieces
        # touching the outer contour, estimated as max distance from contour
        depth = 0.0
        for g in getattr(miss, "geoms", [miss]):
            if g.is_empty or g.area < 1e-4:
                continue
            pts = np.array(g.exterior.coords) if hasattr(g, "exterior") else np.zeros((0, 2))
            if len(pts):
                depth = max(depth, max(bd.distance(type(g.centroid)(p)) for p in pts))
        pieces = [[round(g.representative_point().x, 2), round(g.representative_point().y, 2), round(g.area, 4)]
                  for g in getattr(miss, "geoms", [miss]) if not g.is_empty and g.area >= a.piece_area]
        rows.append({"pieces": pieces, "z": z, "model_area": round(S.area, 3), "deposited_in_model": round(S.intersection(D).area, 3),
                     "missing_area": round(miss.area, 3), "missing_depth_mm": round(depth, 3)})
    tot_m = sum(r["model_area"] for r in rows) or 1.0
    res = {"layers": len(rows), "missing_area_total": round(sum(r["missing_area"] for r in rows), 2),
           "missing_frac": round(sum(r["missing_area"] for r in rows) / tot_m, 4),
           "max_missing_depth_mm": max((r["missing_depth_mm"] for r in rows), default=0),
           "rows": rows}
    if a.out:
        json.dump(res, open(a.out, "w"), indent=1)
    print(json.dumps({k: v for k, v in res.items() if k != "rows"}))
    return res


if __name__ == "__main__":
    main()
