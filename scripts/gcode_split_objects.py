#!/usr/bin/env python3
"""Keep the extrusions of ONE labelled object in a multi-object Orca/Bambu G-code.
Extrusions inside other objects' '; start printing object, unique label id: N' blocks lose their E
(positions are kept, so Z/XY tracking stays right). Extrusions outside any object block (brim, skirt,
wipe tower, purge) are dropped too unless --keep-shared.
  python3 -I gcode_split_objects.py plate_1.gcode --label 88 --out diag45.gcode
  python3 -I gcode_split_objects.py plate_1.gcode --list
"""
import argparse, re
ap = argparse.ArgumentParser(); ap.add_argument("gcode"); ap.add_argument("--label"); ap.add_argument("--out")
ap.add_argument("--list", action="store_true"); ap.add_argument("--keep-shared", action="store_true")
a = ap.parse_args()
start = re.compile(r"; start printing object, unique label id: (\d+)")
stop = re.compile(r"; stop printing object, unique label id: (\d+)")
names = {}
if a.list:
    cur = None
    for line in open(a.gcode, errors="ignore"):
        m = re.match(r"; printing object (.+?) id:", line)
        if m: cur = m.group(1)
        m = start.match(line)
        if m and cur: names[m.group(1)] = cur
    for k, v in names.items(): print(k, v)
    raise SystemExit
eword = re.compile(r"\sE-?\d*\.?\d+")
cur = None
with open(a.out, "w") as out:
    for line in open(a.gcode, errors="ignore"):
        m = start.match(line)
        if m: cur = m.group(1)
        elif stop.match(line): cur = None
        mine = cur == a.label or (cur is None and a.keep_shared)
        if not mine and line.startswith(("G1 ", "G2", "G3")):
            line = eword.sub("", line.split(";")[0]).rstrip() + "\n"
        out.write(line)
