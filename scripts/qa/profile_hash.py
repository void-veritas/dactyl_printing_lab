#!/usr/bin/env python3
"""Fingerprint Bambu Studio / OrcaSlicer settings and list deltas vs a baseline.

Reads Metadata/project_settings.config (JSON) from a .3mf / .gcode.3mf project,
or a plain exported .json preset, canonicalises it (sorted keys, volatile keys
dropped) and prints a short SHA-256 fingerprint for the experiment log.
With --baseline it prints every changed key as  key: baseline -> current
(ready to paste into the "settings delta" field of experiments/log.csv).

Usage:
  python profile_hash.py run012.3mf
  python profile_hash.py run012.3mf --baseline baseline.3mf [--delta-only]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import zipfile

VOLATILE = {"version", "from", "inherits_group", "print_settings_id_time", "upward_compatible_machine",
            "compatible_printers", "compatible_prints", "setting_id", "base_id", "filament_settings_id",
            "print_settings_id", "printer_settings_id", "name", "updated_time", "user_id"}


def load_settings(path: str) -> dict:
    if path.lower().endswith(".3mf"):
        with zipfile.ZipFile(path) as z:
            names = [n for n in z.namelist() if n.lower().endswith("project_settings.config")]
            if not names:
                raise SystemExit(f"{path}: no Metadata/project_settings.config inside")
            return json.loads(z.read(names[0]).decode("utf-8"))
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def canonical(d: dict) -> dict:
    return {k: d[k] for k in sorted(d) if k not in VOLATILE}


def fingerprint(d: dict) -> str:
    blob = json.dumps(canonical(d), sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:12]


def short(v, n=60):
    s = json.dumps(v, ensure_ascii=False) if not isinstance(v, str) else v
    return s if len(s) <= n else s[: n - 3] + "..."


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("--baseline")
    ap.add_argument("--delta-only", action="store_true", help="print only the '; '-joined delta line")
    a = ap.parse_args(argv)
    cur = canonical(load_settings(a.project))
    if not a.delta_only:
        print(f"profile_hash  {fingerprint(cur)}  ({len(cur)} keys)  {a.project}")
    if a.baseline:
        base = canonical(load_settings(a.baseline))
        keys = sorted(set(cur) | set(base))
        deltas = [f"{k}: {short(base.get(k, '<none>'))} -> {short(cur.get(k, '<none>'))}"
                  for k in keys if cur.get(k) != base.get(k)]
        if a.delta_only:
            print("; ".join(deltas))
        else:
            print(f"baseline_hash {fingerprint(base)}  {a.baseline}")
            print(f"{len(deltas)} changed keys:")
            for d in deltas:
                print("  " + d)
    return 0


if __name__ == "__main__":
    sys.exit(main())
