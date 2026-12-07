#!/usr/bin/env python3
"""Render 'stair-step risk' maps of a case mesh for several print orientations.

Each face is coloured as it would print with build direction b:
  * up-facing shallow faces (slope phi from horizontal, 1..30 deg): terrace width t = h / tan(phi),
    the width of the top-skin strip each layer leaves (wide = visible rings + diagonal hatch);
  * near-flat tops (<1 deg): flat top skin (one clean surface);
  * faces that need support (down-facing beyond overhang limit): purple;
  * everything else (built by walls): grey.
The mesh is always drawn as the user sees it on the desk, so the maps are comparable.

Usage:
  python3 -I render_orientation_maps.py case_top.stl --up y --out out/maps.png \
      --orient upright@0,0,1 --orient diag45@0.54,0.45,0.71 --orient diag55@-0.41,-0.71,0.57
"""
import argparse, os, sys
import numpy as np
import trimesh
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from orientation_analysis import parse_vec, to_user_frame  # noqa: E402


def face_colors(m, b, h, overhang, cmap, norm):
    n = m.face_normals
    c = n @ b
    phi = np.degrees(np.arccos(np.clip(c, -1, 1)))  # 0 = faces straight up in build frame
    light = np.clip(n @ np.array([0.3, 0.6, 0.75]) / np.linalg.norm([0.3, 0.6, 0.75]), 0, 1)
    shade = 0.45 + 0.55 * light
    col = np.tile([0.62, 0.62, 0.62], (len(n), 1))
    flat = phi < 1.0
    shallow = (phi >= 1.0) & (phi < 30.0)
    t = h / np.tan(np.radians(np.clip(phi, 1e-3, 89)))
    col[shallow] = cmap(norm(t[shallow]))[:, :3]
    col[flat] = [0.45, 0.65, 0.85]
    sup = phi > 180.0 - (90.0 - overhang) - 0.0  # down-facing steeper than overhang limit
    sup = phi > (90.0 + (90.0 - overhang))
    col[sup] = [0.6, 0.35, 0.75]
    col = col * shade[:, None]
    area = m.area_faces
    stats = dict(shallow=area[shallow].sum(), flat=area[flat].sum(), sup=area[sup].sum(),
                 wide=area[shallow & (t > 0.6)].sum(), total=area.sum())
    return col, stats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mesh")
    ap.add_argument("--up", default="z")
    ap.add_argument("--orient", action="append", required=True, help="NAME@bx,by,bz build-up dir in user frame")
    ap.add_argument("--layer-h", type=float, default=0.16)
    ap.add_argument("--overhang", type=float, default=45.0)
    ap.add_argument("--elev", type=float, default=38)
    ap.add_argument("--azim", type=float, default=115)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    m = to_user_frame(trimesh.load(a.mesh, force="mesh"), parse_vec(a.up))
    cmap = plt.get_cmap("YlOrRd")
    norm = Normalize(0.2, 1.5)
    k = len(a.orient)
    fig = plt.figure(figsize=(6.2 * k, 6.6), dpi=130)
    for i, spec in enumerate(a.orient):
        name, vec = spec.split("@")
        b = np.array([float(v) for v in vec.split(",")]); b /= np.linalg.norm(b)
        col, st = face_colors(m, b, a.layer_h, a.overhang, cmap, norm)
        ax = fig.add_subplot(1, k, i + 1, projection="3d")
        pc = Poly3DCollection(m.vertices[m.faces], facecolors=col, edgecolors="none", linewidths=0)
        ax.add_collection3d(pc)
        lo, hi = m.bounds
        c = (lo + hi) / 2; r = (hi - lo).max() / 2
        ax.set_xlim(c[0] - r, c[0] + r); ax.set_ylim(c[1] - r, c[1] + r); ax.set_zlim(c[2] - r, c[2] + r)
        ax.set_box_aspect((1, 1, 1)); ax.view_init(a.elev, a.azim); ax.set_axis_off()
        # arrow = build direction
        ax.quiver(*(lo + [0, 0, 0]), *(b * r * 0.6), color="k", linewidth=2, arrow_length_ratio=0.15)
        tot = st["total"]
        ax.set_title(f"{name}\nпологие 1–30°: {100*st['shallow']/tot:.1f}% площади, "
                     f"из них ступенька >0.6 мм: {100*st['wide']/tot:.1f}%\n"
                     f"под поддержки: {st['sup']/100:.0f} см²", fontsize=10)
    sm = plt.cm.ScalarMappable(norm=norm, cmap=cmap)
    cb = fig.colorbar(sm, ax=fig.axes, shrink=0.55, pad=0.02, location="bottom", aspect=40)
    cb.set_label(f"ширина ступеньки top-skin t = h/tan(φ), мм (h = {a.layer_h} мм). "
                 "Голубое = плоский верх, серое = стенки, фиолетовое = на поддержках. Стрелка = направление роста.")
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    fig.savefig(a.out, bbox_inches="tight")
    print("wrote", a.out)


if __name__ == "__main__":
    main()
