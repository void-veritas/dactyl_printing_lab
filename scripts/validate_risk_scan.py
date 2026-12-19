#!/usr/bin/env python3
"""
validate_risk_scan.py - checks dactyl_risk_scan.py against objects whose answer
is known analytically (lab rule G0: no metric is used before it passes this).

  python3 -I scripts/validate_risk_scan.py            # exit code 0 = all pass

V1 wedge tips     residue of a morphological opening of a triangle corner with
                  half-angle a and radius r is exactly r^2/tan(a) - (pi/2-a) r^2.
                  Summed over 3 corners, compared with the scanner per layer.
V2 inclined plate plate of thickness T at angle theta: layer section width
                  W = T/sin(theta); class (DROP/EXPAND/SINGLE/none) is known.
V3 ramps          a ramp of slope theta must land in FILL / INNER / TERRACE /
                  OK_UP by the formula thresholds; an overhang ramp in OH_*.
V4 islands/tips   a block floating above the plate starts as ISLAND at its
                  bottom z; a small free top is a TIP; a cap on a column is not.
V5 round trip     after a tilted orientation, the user-frame position of the
                  wedge-tip flags must land on the tip.
"""
from __future__ import annotations

import math
import os
import sys
import tempfile
from types import SimpleNamespace

import numpy as np
import trimesh

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dactyl_risk_scan as drs  # noqa: E402

FAIL = []


def check(name, ok, detail):
    print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")
    if not ok:
        FAIL.append(name)


def args(**kw):
    a = dict(layer_h=0.16, walls=4, nozzle=0.4, w_ext=0.42, w_in=0.45, support_deg=64.0,
             vis_thr=0.05, min_flag_area=1e-5, corner_deg=60.0, thin3d=0.68, tip_area=4.0, max_layers=0, png=False)
    a.update(kw)
    return SimpleNamespace(**a)


def prism(poly_xy, h):
    from shapely.geometry import Polygon
    return trimesh.creation.extrude_polygon(Polygon(poly_xy), h)


def corner_residue(a_half, r):
    return r * r / math.tan(a_half) - (math.pi / 2 - a_half) * r * r


def run(mesh, a, R=np.eye(4)):
    vis = np.ones(len(mesh.faces))
    return drs.scan(mesh, vis, R, a, "t", None)


# ---------------------------------------------------------------- V1
def v1():
    a = args()
    L = 12.0
    for beta in (20, 30, 45, 60, 90):
        b = math.radians(beta)
        # isosceles triangle, tip angle beta at origin, legs L
        p = [(0, 0), (L * math.cos(b / 2), L * math.sin(b / 2)), (L * math.cos(b / 2), -L * math.sin(b / 2))]
        m = prism(p, 1.0)
        res, rows, layers = run(m, a)
        mid = layers[len(layers) // 2]
        base = (math.pi - b) / 2
        for key, r in (("drop", 0.05), ("expand", 0.17), ("single", 0.34)):
            exp = corner_residue(b / 2, r) + 2 * corner_residue(base / 2, r)
            got = mid[key]
            ok = abs(got - exp) <= 0.08 * exp + 2e-4
            check(f"V1 wedge {beta:2d} deg {key}", ok, f"expected {exp:.4f} got {got:.4f} mm2")


# ---------------------------------------------------------------- V2
def v2():
    a = args()
    cases = [  # (T, theta, expected class of the plate body)
        (0.08, 90, "drop"), (0.30, 90, "expand"), (0.28, 60, "expand"),
        (0.30, 30, "single"), (0.30, 15, "none"), (0.50, 90, "single"), (0.80, 90, "none")]
    for T, th, want in cases:
        W = T / math.sin(math.radians(th))
        m = trimesh.creation.box([T, 30.0, 40.0])        # thin in x
        m.apply_transform(trimesh.transformations.rotation_matrix(math.radians(90 - th), [0, 1, 0]))
        m.apply_translation(-m.bounds[0])
        res, rows, layers = run(m, a)
        L = [l for l in layers if 2.0 < l["z"] < m.bounds[1][2] - 2.0 and l["area"] > 0]
        A = np.mean([l["area"] for l in L])
        fr = {k: np.mean([l[k] for l in L]) / A for k in ("drop", "expand", "single")}
        got = "drop" if fr["drop"] > 0.9 else "expand" if fr["expand"] > 0.9 else \
              "single" if fr["single"] > 0.9 else "none" if fr["single"] < 0.1 else "mixed"
        check(f"V2 plate T={T} theta={th}", got == want,
              f"W={W:.3f} mm expected {want}, got {got} (fractions {fr['drop']:.2f}/{fr['expand']:.2f}/{fr['single']:.2f})")


# ---------------------------------------------------------------- V3
def v3():
    a = args()
    th = drs.face_thresholds(a.layer_h, a.walls, a.w_ext, a.w_in, a.support_deg)
    def cls_of(theta):
        if theta < th["fill_deg"]:
            return "FILL"
        if theta < th["inner_deg"]:
            return "INNER"
        if theta < 30:
            return "TERRACE"
        return "OK_UP"
    for theta in (3, 8, 15, 25, 40):
        t = math.radians(theta)
        # ramp: right-triangle prism, slanted face area known
        Lx = 20.0
        p = [(0, 0), (Lx, 0), (Lx, Lx * math.tan(t))]          # in XZ -> extrude along Y
        m = prism(p, 10.0)
        m.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0]))
        m.apply_translation(-m.bounds[0])
        res, _, _ = run(m, a)
        slanted = 10.0 * Lx / math.cos(t)
        want = cls_of(theta)
        got = res["faces"][want]["area_mm2"]
        check(f"V3 ramp {theta:2d} deg -> {want}", abs(got - slanted) < 0.01 * slanted,
              f"expected {slanted:.1f} mm2 in {want}, got {got}")
    # overhang ramp: same prism upside down -> slanted face looks down
    for theta, want in ((60, "OK_DOWN"), (40, "OH_MILD"), (15, "OH_SUPPORT")):
        t = math.radians(theta)        # alpha from vertical = 90 - theta_from_horizontal
        Lx = 20.0
        p = [(0, 0), (Lx, 0), (Lx, Lx * math.tan(t))]
        m = prism(p, 10.0)
        m.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0]))
        m.apply_transform(trimesh.transformations.rotation_matrix(math.pi, [1, 0, 0]))
        m.apply_translation(-m.bounds[0])
        res, _, _ = run(m, a)
        slanted = 10.0 * Lx / math.cos(t)
        got = res["faces"][want]["area_mm2"]
        check(f"V3 underside slope {theta} deg from horizontal (alpha {90 - theta}) -> {want}",
              abs(got - slanted) < 0.01 * slanted, f"expected {slanted:.1f}, got {got}")


# ---------------------------------------------------------------- V4
def v4():
    a = args()
    col = trimesh.creation.box([5, 5, 5]); col.apply_translation([2.5 + 10, 2.5 + 10, 2.5])
    cap = trimesh.creation.box([20, 20, 1]); cap.apply_translation([5 + 10, 5 + 10, 5.5])
    flo = trimesh.creation.box([1.5, 1.5, 2]); flo.apply_translation([0.75, 0.75, 3 + 1])
    m = trimesh.util.concatenate([trimesh.boolean.union([col, cap], engine="manifold"), flo])
    res, rows, _ = run(m, a)
    isl = [r for r in rows if r["type"] == "ISLAND"]
    tips = [r for r in rows if r["type"] == "TIP"]
    ok = len(isl) == 1 and abs(isl[0]["z_build"] - 3.04) < 0.17 and abs(isl[0]["area_mm2"] - 2.25) < 0.05
    check("V4 floating block -> one ISLAND at z~3", ok, f"{[(r['z_build'], r['area_mm2']) for r in isl]}")
    ok = len(tips) == 1 and abs(tips[0]["z_build"] - 4.96) < 0.17
    check("V4 small free top -> one TIP at z~5, cap is not a TIP", ok,
          f"{[(r['z_build'], r['area_mm2']) for r in tips]}")


# ---------------------------------------------------------------- V6
def v6():
    """A box (only 90 deg corners) and a hexagonal prism (120 deg) must give NO
    thin flags; a 40 deg wedge tip and a 0.3 mm fin must."""
    a = args()
    m = trimesh.creation.box([20, 10, 3]); m.apply_translation(-m.bounds[0])
    t = m.copy(); t.apply_transform(trimesh.transformations.rotation_matrix(0.6, [1, 1, 0]))
    for nm, mm in (("box", m), ("tilted box", t)):
        mm.apply_translation(-mm.bounds[0])
        _, rows, _ = run(mm, a)
        thin = [r for r in rows if r["type"] in ("DROP", "EXPAND", "SINGLE") and r["thin3d"]]
        nib = [r for r in rows if r["type"] in ("DROP", "EXPAND", "SINGLE") and not r["thin3d"]]
        check(f"V6 {nm}: 90 deg edges are not 3D-thin features", len(thin) == 0,
              f"{len(thin)} thin3d flags, {len(nib)} edge-nibble flags (oblique cut of a blunt edge)")
    # a 30 deg wedge prism tilted the same way: its knife edge must stay thin3d
    b = math.radians(30); L = 12.0
    w = prism([(0, 0), (L * math.cos(b / 2), L * math.sin(b / 2)), (L * math.cos(b / 2), -L * math.sin(b / 2))], 10.0)
    w.apply_transform(trimesh.transformations.rotation_matrix(0.6, [1, 1, 0])); w.apply_translation(-w.bounds[0])
    _, rows, _ = run(w, a)
    thin = [r for r in rows if r["type"] == "DROP" and r["thin3d"]]
    check("V6 tilted 30 deg wedge: knife edge stays thin3d", len(thin) > 20, f"{len(thin)} DROP thin3d flags")
    hexa = prism([(math.cos(k * math.pi / 3) * 8, math.sin(k * math.pi / 3) * 8) for k in range(6)], 3.0)
    _, rows, _ = run(hexa, a)
    check("V6 hex prism: no thin flags", not [r for r in rows if r["type"] != "TIP"], f"{len(rows)} flags")
    base = trimesh.creation.box([10, 10, 2]); base.apply_translation([5, 5, 1])
    fn = trimesh.creation.box([0.3, 8, 6]); fn.apply_translation([5, 5, 2 + 3 - 0.01])
    fin = trimesh.boolean.union([base, fn], engine="manifold")
    fin.apply_translation(-fin.bounds[0])
    _, rows, layers = run(fin, a)
    up = [r for r in rows if r["type"] == "EXPAND" and r["z_build"] > 2.2 and r["thin3d"]]
    n_up = len([l for l in layers if l["z"] > 2.2])
    check("V6 0.3 mm fin flagged EXPAND in every fin layer", len({r['z_build'] for r in up}) >= n_up - 1,
          f"{len({r['z_build'] for r in up})} of {n_up} layers")


# ---------------------------------------------------------------- V7
def v7():
    """Sharp-edge length: a 30 deg wedge prism of height H has exactly one
    knife edge of length H (the 75 deg base corners and 90 deg caps are blunt
    at the 60 deg limit). Upright it runs across layers, lying down along them."""
    a = args()
    b = math.radians(30); L = 12.0; H = 7.0
    w = prism([(0, 0), (L * math.cos(b / 2), L * math.sin(b / 2)), (L * math.cos(b / 2), -L * math.sin(b / 2))], H)
    w.apply_translation(-w.bounds[0])
    res, _, _ = run(w, a)
    e = res["sharp_edges"]
    check("V7 wedge upright: knife edge length H, across layers",
          abs(e["length_mm"] - H) < 0.05 and abs(e["visible_across_layers_mm"] - H) < 0.05,
          f"{e}")
    _, R = drs.parse_orient("lying:90,0,0")
    res, _, _ = drs.scan(w, np.ones(len(w.faces)), R, a, "lying", None)
    e = res["sharp_edges"]
    check("V7 wedge lying: knife edge along layers", abs(e["visible_along_layers_mm"] - H) < 0.05, f"{e}")


# ---------------------------------------------------------------- V5
def v5():
    a = args()
    b = math.radians(20)
    L = 12.0
    p = [(0, 0), (L * math.cos(b / 2), L * math.sin(b / 2)), (L * math.cos(b / 2), -L * math.sin(b / 2))]
    m = prism(p, 30.0)
    m.apply_translation(-m.bounds[0])           # user frame, tip line x=0, y=L sin(b/2)
    tip = np.array([0.0, L * math.sin(b / 2)])
    name, R = drs.parse_orient("tilt@0.5,0.3,0.8")
    res, rows, _ = drs.scan(m, np.ones(len(m.faces)), R, a, name, None)
    P = np.array([[r["x_user"], r["y_user"], r["z_user"]] for r in rows])
    _, dist, _ = m.nearest.on_surface(P)
    check("V5 every flag maps back onto the user-frame surface", np.percentile(dist, 99) < 0.4,
          f"99th pct distance to surface {np.percentile(dist, 99):.3f} mm over {len(rows)} flags")
    # the 20 deg knife edge must be flagged DROP near the tip in (almost) every mid layer
    mid = [r for r in rows if r["type"] == "DROP" and 8 < r["z_user"] < 22]
    near = [r for r in mid if math.hypot(r["x_user"] - tip[0], r["y_user"] - tip[1]) < 1.0]
    zoff = -m.copy().apply_transform(R).bounds[0][2]
    zb = [float(R[2, :3] @ np.array([tip[0], tip[1], zu]) + zoff) for zu in (8.0, 22.0)]
    n_exp = abs(zb[1] - zb[0]) / a.layer_h
    zn = {r["z_build"] for r in near}
    frac = len(zn) / n_exp
    check("V5 knife edge found at its true user-frame position", frac > 0.9,
          f"DROP within 1 mm of tip line in {len(zn)} of ~{n_exp:.0f} layers crossed by the tip line ({frac * 100:.0f}%)")


if __name__ == "__main__":
    v1(); v2(); v3(); v4(); v5(); v6(); v7()
    print("\nFAILED:" if FAIL else "\nALL PASS", ", ".join(FAIL))
    sys.exit(1 if FAIL else 0)
