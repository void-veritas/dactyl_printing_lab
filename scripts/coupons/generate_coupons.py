#!/usr/bin/env python3
"""Parametric QA test-coupon generator for dactyl-style keyboard case printing.

Produces watertight binary STL files (mm units) for:
  slope_ladder    - strips with planar top ramps at a list of angles (stair-stepping vs angle)
  dome            - convex spherical cap, slopes 0..~40 deg continuous (contour rings)
  dome_coarse     - same dome but meshed with a coarse grid (isolates STL faceting artefacts)
  bowl            - concave spherical dish (key-well-like)
  saddle          - hyperbolic paraboloid, gentle (<~21 deg) slopes in all directions
  thumbwell       - tilted concave trough resembling the thumb-cluster web surface
  skin_flat       - flat top-skin tile (compare top surface patterns / ironing per object)
  skin_slope6     - same tile tilted 6 deg about an axis 30 deg off X
  skin_slope12    - same tile tilted 12 deg
  mx_plate        - 1.5 mm plate, MX cutouts 13.80..14.30 mm (go/no-go fit)
  mx_thick        - 4.0 mm plate (dactyl-like) with 1.5 mm clip lip from underside pocket
  choc_plate      - 1.2 mm plate, Choc v1 cutouts 13.60..14.00 mm
  warp_bar        - 150 x 20 x 3 mm bar (flatness / shrinkage)
  warp_tray       - 80 x 60 x 20 mm open tray, 2.4 mm walls (corner lift)

Every coupon has a 45 deg chamfer on its back-left corner (orientation key).
Index/size markers are tally pits: each long slot = 5, each round-ish pit = 1.

Usage:
  python generate_coupons.py --out out/coupons            # all coupons
  python generate_coupons.py --out out --only dome saddle --res 0.15
  python generate_coupons.py --list
Requires: numpy, trimesh, manifold3d  (pip install numpy trimesh manifold3d)
"""
from __future__ import annotations

import argparse
import math
import os
import sys

import numpy as np
import trimesh
from manifold3d import CrossSection, Manifold, Mesh

# ----------------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------------

def to_manifold(tm: trimesh.Trimesh) -> Manifold:
    m = Manifold(Mesh(vert_properties=np.asarray(tm.vertices, dtype=np.float32),
                      tri_verts=np.asarray(tm.faces, dtype=np.uint32)))
    if m.status().name != "NoError":
        raise RuntimeError(f"manifold conversion failed: {m.status()}")
    return m


def to_trimesh(m: Manifold) -> trimesh.Trimesh:
    mesh = m.to_mesh()
    return trimesh.Trimesh(vertices=np.asarray(mesh.vert_properties)[:, :3],
                           faces=np.asarray(mesh.tri_verts), process=False)


def box(x0, y0, z0, x1, y1, z1) -> Manifold:
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def heightfield_solid(fx, x_len, y_len, res) -> trimesh.Trimesh:
    """Watertight solid: bottom at z=0, top z=fx(X,Y) on a regular grid (x in [0,x_len], y in [0,y_len])."""
    nx = max(2, int(round(x_len / res)) + 1)
    ny = max(2, int(round(y_len / res)) + 1)
    xs = np.linspace(0, x_len, nx)
    ys = np.linspace(0, y_len, ny)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    Z = fx(X, Y)
    if np.any(Z <= 0.2):
        raise ValueError("heightfield must stay above 0.2 mm")
    top = np.stack([X, Y, Z], -1).reshape(-1, 3)
    bot = np.stack([X, Y, np.zeros_like(Z)], -1).reshape(-1, 3)
    verts = np.vstack([top, bot])
    n = nx * ny
    idx = np.arange(n).reshape(nx, ny)
    a = idx[:-1, :-1].ravel(); b = idx[1:, :-1].ravel()
    c = idx[1:, 1:].ravel(); d = idx[:-1, 1:].ravel()
    faces = [np.stack([a, b, c], 1), np.stack([a, c, d], 1),            # top (normal +z)
             np.stack([a + n, c + n, b + n], 1), np.stack([a + n, d + n, c + n], 1)]  # bottom
    # side walls: walk the boundary counter-clockwise seen from +z
    ring = list(idx[:, 0]) + list(idx[-1, 1:]) + list(idx[-2::-1, -1]) + list(idx[0, -2:0:-1])
    ring = np.array(ring)
    r0 = ring; r1 = np.roll(ring, -1)
    faces.append(np.stack([r0, r0 + n, r1], 1))
    faces.append(np.stack([r1, r0 + n, r1 + n], 1))
    tm = trimesh.Trimesh(vertices=verts, faces=np.vstack(faces), process=True)
    trimesh.repair.fix_normals(tm)
    return tm


def orient_chamfer(m: Manifold, size=4.0) -> Manifold:
    """Cut a 45-deg vertical chamfer at the back-left (x=min, y=max) corner."""
    bb = m.bounding_box()
    x0, y1 = bb[0], bb[4]
    z0, z1 = bb[2] - 1, bb[5] + 1
    cutter = (Manifold.cube([size * 1.5, size * 1.5, z1 - z0], center=True)
              .rotate([0, 0, 45]).translate([x0, y1, (z0 + z1) / 2]))
    return m - cutter


def tally(n: int, x0: float, y0: float, z_top: float, depth=0.6, pitch=1.6) -> Manifold:
    """Tally pits starting at (x0,y0) going +x: long slot (3.0 mm in y) per 5, short pit per 1."""
    parts = []
    x = x0
    for _ in range(n // 5):
        parts.append(box(x, y0, z_top - depth, x + 0.8, y0 + 3.0, z_top + 1))
        x += pitch
    for _ in range(n % 5):
        parts.append(box(x, y0 + 1.1, z_top - depth, x + 0.8, y0 + 1.9, z_top + 1))
        x += pitch
    return Manifold.batch_boolean(parts, trimesh_optype()) if parts else Manifold()


def trimesh_optype():
    from manifold3d import OpType
    return OpType.Add


def prism_yz(points_yz, x0, width) -> Manifold:
    """Extrude a polygon defined in the (y,z) plane along +x from x0 by width."""
    cs = CrossSection([np.asarray(points_yz, dtype=np.float64)])
    ext = cs.extrude(width)  # coordinates (u=y, v=z, w=x)
    M = np.array([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0]], dtype=np.float64)
    return ext.transform(M)

# ----------------------------------------------------------------------------
# coupons
# ----------------------------------------------------------------------------

DEFAULT_ANGLES = [3, 5, 7.5, 10, 12.5, 15, 20, 25, 30, 40, 50, 60]


def slope_ladder(angles=DEFAULT_ANGLES, strip_w=10.0, gap=1.2, slant_len=24.0,
                 base=1.6, strip_base=3.0, landing=5.0, cap=2.0, **_):
    """Strips side by side along +x. Each ramp rises away from the viewer (+y)."""
    parts, tallies = [], []
    x = 2.0
    max_y = 0.0
    for i, a in enumerate(angles, start=1):
        t = math.radians(a)
        run, rise = slant_len * math.cos(t), slant_len * math.sin(t)
        y_end = landing + run
        pts = [(0, 0), (y_end + cap, 0), (y_end + cap, strip_base + rise),
               (y_end, strip_base + rise), (landing, strip_base), (0, strip_base)]
        parts.append(prism_yz(pts, x, strip_w))
        tallies.append(tally(i, x + 1.0, 0.8, strip_base))
        max_y = max(max_y, y_end + cap)
        x += strip_w + gap
    total_x = x - gap + 2.0
    parts.append(box(0, 0, 0, total_x, max_y + 2.0, base))  # avoid coplanar back faces
    m = Manifold.batch_boolean(parts, trimesh_optype())
    for t_ in tallies:
        m = m - t_
    return orient_chamfer(m)


def dome(res=0.2, size=70.0, cap_r=30.0, edge_slope=40.0, base=2.0, **_):
    R = cap_r / math.sin(math.radians(edge_slope))
    zc = math.sqrt(R ** 2 - cap_r ** 2)
    c = size / 2

    def f(X, Y):
        r2 = (X - c) ** 2 + (Y - c) ** 2
        h = np.sqrt(np.clip(R ** 2 - r2, 0, None)) - zc
        return base + np.clip(h, 0, None)
    return orient_chamfer(to_manifold(heightfield_solid(f, size, size, res)))


def bowl(res=0.2, size=70.0, dish_r=30.0, rim_slope=30.0, depth_floor=2.0, **_):
    R = dish_r / math.sin(math.radians(rim_slope))
    sag = R - math.sqrt(R ** 2 - dish_r ** 2)
    top = depth_floor + sag
    c = size / 2

    def f(X, Y):
        r2 = (X - c) ** 2 + (Y - c) ** 2
        r2c = np.minimum(r2, dish_r ** 2)
        dip = sag - (R - np.sqrt(R ** 2 - r2c))  # 0 at rim, sag at center
        return top - dip
    return orient_chamfer(to_manifold(heightfield_solid(f, size, size, res)))


def saddle(res=0.2, size=60.0, Rs=80.0, base=12.0, **_):
    c = size / 2

    def f(X, Y):
        return base + ((X - c) ** 2 - (Y - c) ** 2) / (2 * Rs)
    return orient_chamfer(to_manifold(heightfield_solid(f, size, size, res)))


def thumbwell(res=0.2, sx=70.0, sy=50.0, trough_R=70.0, axis_deg=30.0, tilt_deg=8.0, base=3.0, **_):
    """Concave cylindrical trough (radius trough_R) with axis rotated axis_deg from X,
    plus a global tilt of tilt_deg perpendicular to the axis -> mixed gentle slopes."""
    a = math.radians(axis_deg)
    nx, ny = -math.sin(a), math.cos(a)      # unit normal to trough axis (in plane)
    cx, cy = sx / 2, sy / 2
    tilt = math.tan(math.radians(tilt_deg))

    def f(X, Y):
        d = (X - cx) * nx + (Y - cy) * ny   # signed distance across trough
        d_c = np.clip(d, -0.9 * trough_R, 0.9 * trough_R)
        trough = trough_R - np.sqrt(trough_R ** 2 - d_c ** 2)
        along = (X - cx) * math.cos(a) + (Y - cy) * math.sin(a)
        return base + trough + tilt * (along + 0.5 * max(sx, sy))
    return orient_chamfer(to_manifold(heightfield_solid(f, sx, sy, res)))


def skin_tile(tilt_deg=0.0, axis_deg=30.0, size=40.0, thick=4.0, res=1.0, **_):
    a = math.radians(axis_deg)
    # tilt about an in-plane axis at axis_deg: height grows along the perpendicular direction
    px, py = -math.sin(a), math.cos(a)
    t = math.tan(math.radians(tilt_deg))
    c = size / 2
    span = (abs(px) + abs(py)) * c

    def f(X, Y):
        return thick + t * ((X - c) * px + (Y - c) * py + span)
    m = to_manifold(heightfield_solid(f, size, size, res if tilt_deg else size))
    return orient_chamfer(m)


def switch_plate(cutouts, thick, pitch, lip=None, pocket_extra=1.0, margin=4.0, **_):
    n = len(cutouts)
    W = n * pitch + 2 * margin
    H = pitch + 2 * margin + 4.0  # extra front band for tallies
    m = box(0, 0, 0, W, H, thick)
    cy = margin + 4.0 + pitch / 2
    for i, s in enumerate(cutouts):
        cx = margin + pitch * (i + 0.5)
        m = m - box(cx - s / 2, cy - s / 2, -1, cx + s / 2, cy + s / 2, thick + 1)
        if lip is not None and thick > lip:
            # underside pocket leaves `lip` mm for the MX clips (clips on +-y faces)
            py = s / 2 + pocket_extra
            m = m - box(cx - s / 2, cy - py, -1, cx + s / 2, cy + py, thick - lip)
        m = m - tally(i + 1, cx - 4.0, 1.0, thick, depth=min(0.6, thick * 0.4))
    return orient_chamfer(m)


def mx_plate(**kw):
    return switch_plate([13.80, 13.90, 14.00, 14.10, 14.20, 14.30], thick=1.5, pitch=19.05)


def mx_thick(**kw):
    return switch_plate([13.90, 14.00, 14.10, 14.20, 14.30, 14.40], thick=4.0, pitch=19.05, lip=1.5)


def choc_plate(**kw):
    return switch_plate([13.60, 13.70, 13.80, 13.90, 14.00], thick=1.2, pitch=18.0)


def warp_bar(**_):
    return orient_chamfer(box(0, 0, 0, 150, 20, 3))


def warp_tray(L=80.0, W=60.0, H=20.0, wall=2.4, floor=2.0, **_):
    m = box(0, 0, 0, L, W, H) - box(wall, wall, floor, L - wall, W - wall, H + 1)
    return orient_chamfer(m)


COUPONS = {
    "slope_ladder": lambda res: slope_ladder(),
    "dome": lambda res: dome(res=res),
    "dome_coarse": lambda res: dome(res=2.5),
    "bowl": lambda res: bowl(res=res),
    "saddle": lambda res: saddle(res=res),
    "thumbwell": lambda res: thumbwell(res=res),
    "skin_flat": lambda res: skin_tile(0.0),
    "skin_slope6": lambda res: skin_tile(6.0),
    "skin_slope12": lambda res: skin_tile(12.0),
    "mx_plate": lambda res: mx_plate(),
    "mx_thick": lambda res: mx_thick(),
    "choc_plate": lambda res: choc_plate(),
    "warp_bar": lambda res: warp_bar(),
    "warp_tray": lambda res: warp_tray(),
}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="out/coupons", help="output directory for STL files")
    ap.add_argument("--only", nargs="*", help="subset of coupon names")
    ap.add_argument("--res", type=float, default=0.3, help="heightfield grid step, mm (curved coupons)")
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args(argv)
    if args.list:
        print("\n".join(COUPONS))
        return 0
    names = args.only or list(COUPONS)
    os.makedirs(args.out, exist_ok=True)
    ok = True
    print(f"{'name':14s} {'tris':>8s} {'watertight':>10s} {'volume_cm3':>10s}  bbox_mm")
    for name in names:
        if name not in COUPONS:
            print(f"unknown coupon {name}", file=sys.stderr)
            ok = False
            continue
        tm = to_trimesh(COUPONS[name](args.res))
        wt = tm.is_watertight and tm.is_winding_consistent and tm.volume > 0
        ok &= wt
        ext = tm.bounds[1] - tm.bounds[0]
        print(f"{name:14s} {len(tm.faces):8d} {str(wt):>10s} {tm.volume / 1000:10.2f}  "
              f"{ext[0]:.1f} x {ext[1]:.1f} x {ext[2]:.1f}")
        path = os.path.join(args.out, f"{name}.stl")
        tm.export(path)
        # round-trip check: float32 STL re-load must still be one watertight body
        rt = trimesh.load(path)
        if not (rt.is_watertight and rt.is_volume and len(rt.split(only_watertight=False)) == 1):
            print(f"  !! {name}: STL round-trip check FAILED", file=sys.stderr)
            ok = False
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
