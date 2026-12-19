#!/usr/bin/env python3
"""
validate_gcode_coverage.py - checks gcode_coverage.py on objects with a known
answer (needs prusa-slicer on PATH; Orca CLI can be swapped in later).

G1 box 20x20x3:          missing fraction < 2 % (only rounded outer corners).
G2 wedge prism, tip beta: the outer wall is the contour offset inward by
                          w/2, so its apex sits (w/2)/sin(b/2) from the tip and
                          the bead edge leaves (w/2)(1/sin(b/2) - 1) of the tip
                          bare (+-0.12 mm).  Same for Classic and Arachne.
G3 fins 0.30 / 0.60 mm:   0.30: Classic without thin walls leaves the fin bare,
                          Classic with thin walls and Arachne print it; 0.60:
                          all three print it.
"""
import json, math, os, subprocess, sys, tempfile
import numpy as np, trimesh
from shapely.geometry import Polygon
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gcode_coverage as gc  # noqa: E402

FAIL = []
INI = """layer_height = 0.12
first_layer_height = 0.12
perimeters = 3
nozzle_diameter = 0.4
extrusion_width = 0.45
perimeter_extrusion_width = 0.45
external_perimeter_extrusion_width = 0.42
fill_density = 15%
top_solid_layers = 4
bottom_solid_layers = 3
support_material = 0
skirts = 0
bed_shape = 0x0,200x0,200x200,0x200
gcode_comments = 1
"""


def check(n, ok, d):
    print(f"[{'PASS' if ok else 'FAIL'}] {n}: {d}")
    if not ok:
        FAIL.append(n)


def slice_(mesh, gen, tmp, name):
    stl = os.path.join(tmp, name + ".stl"); mesh.export(stl)
    ini = os.path.join(tmp, "b.ini"); open(ini, "w").write(INI)
    g = os.path.join(tmp, name + ".gcode")
    args = ["prusa-slicer", "--export-gcode", "--load", ini, "--dont-arrange", "-o", g, stl]
    if gen == "classic":
        args[4:4] = ["--perimeter-generator", "classic", "--no-thin-walls"]
    elif gen == "thin":
        args[4:4] = ["--perimeter-generator", "classic", "--thin-walls"]
    else:
        args[4:4] = ["--perimeter-generator", "arachne"]
    subprocess.run(args, check=True, capture_output=True)
    return g, (0.0, 0.0)


def tip_depth(rows_mesh, gcode, off, tip_xy, z):
    L = gc.parse_gcode(gcode)
    zz = min(L, key=lambda k: abs(k - z))
    D = gc.deposited(L[zz])
    # distance from the tip to the nearest deposited material
    from shapely.geometry import Point
    return Point(tip_xy[0] + off[0], tip_xy[1] + off[1]).distance(D)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        box = trimesh.creation.box([20, 20, 3]); box.apply_translation(-box.bounds[0] + [50, 50, 0])
        g, off = slice_(box, "classic", tmp, "box")
        r = gc.main(["--gcode", g, "--mesh", os.path.join(tmp, "box.stl")])
        check("G1 box classic: outer band fully deposited", r["missing_frac"] < 0.02, f"missing {r['missing_frac']*100:.2f} %")
        for beta in (20, 30, 45, 60):
            b = math.radians(beta); L = 15.0
            p = [(0, 0), (L * math.cos(b / 2), L * math.sin(b / 2)), (L * math.cos(b / 2), -L * math.sin(b / 2))]
            w = trimesh.creation.extrude_polygon(Polygon(p), 3.0)
            sh = -w.bounds[0] + [50, 50, 0]
            w.apply_translation(sh)
            tip = sh[:2]
            want = 0.21 * (1 / math.sin(b / 2) - 1)
            for gen in ("classic", "arachne"):
                g, off = slice_(w, gen, tmp, f"w{beta}{gen}")
                d = tip_depth(None, g, off, tip, 1.5)
                check(f"G2 wedge {beta} {gen}: bare tip = (w/2)(1/sin(b/2)-1)", abs(d - want) < 0.12,
                      f"measured {d:.2f} mm, formula {want:.2f} mm")
        for T in (0.30, 0.60):
            base = trimesh.creation.box([10, 10, 1.2]); base.apply_translation([55, 55, 0.6])
            fin = trimesh.creation.box([T, 8, 6]); fin.apply_translation([55, 55, 1.2 + 3 - 0.01])
            m = trimesh.boolean.union([base, fin], engine="manifold")
            res = {}
            for gen in ("classic", "thin", "arachne"):
                g, _ = slice_(m, gen, tmp, f"f{T}{gen}")
                r = gc.main(["--gcode", g, "--mesh", os.path.join(tmp, f"f{T}{gen}.stl"), "--zmin", "2.0", "--band", "0"])
                res[gen] = r["missing_frac"]
            if T < 0.4:
                check(f"G3 fin {T} mm: classic w/o thin walls leaves most bare", res["classic"] > 0.5, f"missing {res}")
            else:
                check(f"G3 fin {T} mm: classic prints it (wider than one external line)", res["classic"] < 0.35, f"missing {res}")
            check(f"G3 fin {T} mm: thin walls and arachne print it", res["thin"] < 0.35 and res["arachne"] < 0.35, f"missing {res}")
    print("\nFAILED: " + ", ".join(FAIL) if FAIL else "\nALL PASS")
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    main()
