#!/usr/bin/env python3
"""Validate zone_support_check.py on a coupon with a known answer (needs prusa-slicer).
Z1: L-shaped cantilever (20x10 mm underside at 90 deg): no supports -> 0 % supported; supports -> ~100 %.
Z2: line type at the underside: with supports, slab bottom layer must be found (not 'none')."""
import json, subprocess, sys, tempfile, os
import numpy as np, trimesh
from shapely.geometry import Polygon
here = os.path.dirname(os.path.abspath(__file__))
d = tempfile.mkdtemp()
m = trimesh.creation.extrude_polygon(Polygon([(0, 0), (10, 0), (10, 20), (30, 20), (30, 23), (0, 23)]), 10)
m.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0])); m.apply_translation(-m.bounds[0])
stl = f"{d}/cant.stl"; m.export(stl)
np.save(f"{d}/zone.npy", (m.face_normals[:, 2] < -0.99) & (m.triangles_center[:, 2] > 19))
ok = True
for s, lo, hi in [(0, 0, 1), (1, 99, 100.1)]:
    g = f"{d}/s{s}.gcode"
    subprocess.run(["prusa-slicer", "-g", "--dont-arrange", f"--support-material={s}", "--support-material-auto=1",
                    "--dont-support-bridges=0", "--layer-height=0.2", "--first-layer-height=0.2", "-o", g, stl],
                   check=True, capture_output=True)
    r = json.loads(subprocess.run([sys.executable, f"{here}/zone_support_check.py", "--gcode", g, "--mesh", stl,
                                   "--faces", f"{d}/zone.npy", "--alpha", "59"], check=True, capture_output=True, text=True).stdout)
    p = r["a59"]["supported_pct"]; none = r["a59"]["line_types_pct"].get("none<0.6mm", 0)
    good = lo <= p <= hi and none < 10 and r["align_median_mm"] < 0.3
    ok &= good
    print(f"Z1/Z2 supports={s}: supported {p}% (expect {lo}..{hi}), none {none}% (<10), align {r['align_median_mm']} -> {'PASS' if good else 'FAIL'}")
sys.exit(0 if ok else 1)
