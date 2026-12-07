#!/usr/bin/env python3
"""Top-down toolpath preview of a whole plate from G-code: model, supports, brim in different colours,
object labels at their bbox centre, printable area outline.
  python3 -I plate_preview.py plate_1.gcode --bed 256 --out plate.png
"""
import argparse, re
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
ap = argparse.ArgumentParser(); ap.add_argument("gcode"); ap.add_argument("--bed", type=float, default=256)
ap.add_argument("--out", required=True); ap.add_argument("--title", default="")
a = ap.parse_args()
num = re.compile(r"([XYZE])(-?\d*\.?\d+)")
segs = {"model": [], "support": [], "brim": []}; obj = {}; cur = None; pending = None; label = {}; typ = ""; x = y = 0.0
for line in open(a.gcode, errors="ignore"):
    if line.startswith("; FEATURE:"): typ = line[10:].strip().lower(); continue
    m = re.match(r"; printing object (.+?) id:", line)
    if m: pending = m.group(1); continue
    m = re.match(r"; start printing object, unique label id: (\d+)", line)
    if m:
        if m.group(1) not in label and pending: label[m.group(1)] = pending
        cur = label.get(m.group(1)); continue
    if line.startswith("; stop printing object, unique label id"): cur = None; continue
    if not line.startswith("G1 "): continue
    d = dict((k, float(v)) for k, v in num.findall(line.split(";")[0]))
    nx, ny = d.get("X", x), d.get("Y", y)
    if d.get("E", 0) > 0 and (nx != x or ny != y):
        k = "support" if typ.startswith("support") else "brim" if typ in ("brim", "skirt") else "model"
        segs[k].append(((x, y), (nx, ny)))
        if cur and k == "model": obj.setdefault(cur, []).extend([(x, y), (nx, ny)])
    x, y = nx, ny
fig, ax = plt.subplots(figsize=(8, 8.3), dpi=170)
ax.add_patch(plt.Rectangle((0, 0), a.bed, a.bed, fill=False, ec="k", lw=0.8))
for k, c, lw in (("brim", "#bbbbbb", 0.4), ("support", "#4a7bd0", 0.25), ("model", "#d9532b", 0.25)):
    if segs[k]: ax.add_collection(LineCollection(segs[k], colors=c, linewidths=lw, alpha=0.5 if k == "model" else 0.6, label=k))
for n, p in obj.items():
    p = np.array(p); c = (p.min(0) + p.max(0)) / 2
    ax.text(c[0], c[1], n, ha="center", va="center", fontsize=14, weight="bold", color="k",
            bbox=dict(fc="white", ec="none", alpha=0.75, pad=1.5))
ax.set_xlim(-5, a.bed + 5); ax.set_ylim(-5, a.bed + 5); ax.set_aspect("equal")
ax.legend(loc="upper right", fontsize=8); ax.set_title(a.title or "plate toolpaths, top view (all layers)", fontsize=9)
fig.savefig(a.out, bbox_inches="tight", facecolor="white"); print(a.out)
