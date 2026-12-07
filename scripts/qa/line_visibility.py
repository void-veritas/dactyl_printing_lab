#!/usr/bin/env python3
"""Line-visibility metrics for raking-light photos of FDM surfaces.

Quantifies how visible periodic layer lines / stair-steps / top-skin lines are in a
region of interest (ROI) of a photo. Designed for phone photos of black ABS-GF.

Pipeline (per ROI):
  1. grayscale (or one channel), float, optional linearisation of sRGB gamma
  2. illumination flattening -> Weber-contrast map  C = (I - blur(I)) / blur(I)
  3. FFT band-pass restricted to the expected line period range  [pmin, pmax]
  4. metrics:
       band_rms_pct   RMS of band-passed contrast, %       <- PRIMARY SCORE (lower = better)
       periodic_rms_pct  band_rms_pct * sqrt(periodicity): RMS of the dominant periodic
                      component only (suppresses random fibre texture; good for straight
                      top-skin lines, underestimates curved/chirped contour rings)
       periodicity    share of band energy in the dominant spectral peak (0..1):
                      ~0 = random texture (glass fibre speckle), high = regular lines
       peak_period    dominant period (px, and mm if --px-per-mm given)
       line_angle_deg orientation of the dominant lines in the image (0 = horizontal)
       coherence      structure-tensor anisotropy of the band image (0..1)
       grad_energy    mean |Sobel| of the contrast map (broadband roughness)
       rms_contrast_pct  broadband RMS contrast (all spatial frequencies above blur)
  5. optional reference ROI (--ref) -> score_ratio = band_rms(ROI) / band_rms(ref)
     (normalises session-to-session lighting/exposure differences)

Usage:
  python line_visibility.py IMG --roi x y w h [--ref x y w h] [--px-per-mm 20]
         [--period-mm 0.15 2.0 | --period-px 3 60] [--channel g] [--linear]
         [--label run-012] [--csv scores.csv] [--debug out.png] [--json]
  python line_visibility.py --selftest

Requires: numpy, opencv-python-headless (pip install numpy opencv-python-headless)
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import sys

import cv2
import numpy as np


# ----------------------------------------------------------------------------
# core
# ----------------------------------------------------------------------------

def load_gray(path: str, channel: str = "gray", linear: bool = False) -> np.ndarray:
    img = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if img is None:
        raise FileNotFoundError(path)
    img = img.astype(np.float64)
    img /= 65535.0 if img.max() > 255 else 255.0
    if img.ndim == 3:
        img = img[:, :, :3]
        b, g, r = img[:, :, 0], img[:, :, 1], img[:, :, 2]
        img = {"gray": 0.114 * b + 0.587 * g + 0.299 * r, "r": r, "g": g, "b": b,
               "max": img.max(axis=2)}[channel]
    if linear:  # sRGB -> linear light
        img = np.where(img <= 0.04045, img / 12.92, ((img + 0.055) / 1.055) ** 2.4)
    return img


def crop(img, roi):
    x, y, w, h = [int(v) for v in roi]
    H, W = img.shape
    if x < 0 or y < 0 or x + w > W or y + h > H or w < 16 or h < 16:
        raise ValueError(f"ROI {roi} outside image {W}x{H} or too small")
    return img[y:y + h, x:x + w]


def analyse(roi_img: np.ndarray, pmin_px: float, pmax_px: float) -> dict:
    I = roi_img.astype(np.float64)
    h, w = I.shape
    # 1) illumination flattening; blur scale well above the longest period of interest
    sigma = max(3.0 * pmax_px, 8.0)
    bg = cv2.GaussianBlur(I, (0, 0), sigma, borderType=cv2.BORDER_REFLECT)
    eps = max(1e-4, 0.02 * float(np.median(bg)))
    C = (I - bg) / (bg + eps)
    C = np.clip(C, -1.0, 1.0)
    rms_contrast = float(np.sqrt(np.mean(C ** 2)))

    # 2) windowed FFT, band mask
    win = np.outer(np.hanning(h), np.hanning(w))
    win_norm = np.sqrt(np.mean(win ** 2))
    F = np.fft.fft2((C - C.mean()) * win)
    fy = np.fft.fftfreq(h)[:, None]
    fx = np.fft.fftfreq(w)[None, :]
    fr = np.sqrt(fx ** 2 + fy ** 2)
    band = (fr >= 1.0 / pmax_px) & (fr <= 1.0 / pmin_px)
    P = np.abs(F) ** 2
    Pb = np.where(band, P, 0.0)
    band_total = float(Pb.sum())

    # band-limited contrast image and its RMS (window-compensated)
    B = np.real(np.fft.ifft2(F * band)) / win_norm
    band_rms = float(np.sqrt(np.mean(B ** 2)))

    # 3) dominant peak + periodicity (peak neighbourhood energy / band energy)
    if band_total > 0:
        iy, ix = np.unravel_index(int(np.argmax(Pb)), Pb.shape)
        pfx, pfy = fx[0, ix], fy[iy, 0]
        df = 2.5 * max(1.0 / w, 1.0 / h)
        near = (((fx - pfx) ** 2 + (fy - pfy) ** 2) <= df ** 2) | \
               (((fx + pfx) ** 2 + (fy + pfy) ** 2) <= df ** 2)
        periodicity = float(Pb[near].sum() / band_total)
        fpk = math.hypot(pfx, pfy)
        peak_period = 1.0 / fpk if fpk > 0 else float("nan")
        # image y axis points down -> use -pfy for a math-convention angle
        k_angle = math.degrees(math.atan2(-pfy, pfx))
        line_angle = (k_angle + 90.0) % 180.0
    else:
        periodicity, peak_period, line_angle = 0.0, float("nan"), float("nan")

    # 4) structure-tensor coherence of band image
    gx = cv2.Sobel(B, cv2.CV_64F, 1, 0, ksize=3)
    gy = cv2.Sobel(B, cv2.CV_64F, 0, 1, ksize=3)
    s = max(pmax_px, 4.0)
    Jxx = cv2.GaussianBlur(gx * gx, (0, 0), s)
    Jyy = cv2.GaussianBlur(gy * gy, (0, 0), s)
    Jxy = cv2.GaussianBlur(gx * gy, (0, 0), s)
    tr = Jxx + Jyy
    disc = np.sqrt((Jxx - Jyy) ** 2 + 4 * Jxy ** 2)
    coherence = float(np.sum(disc) / (np.sum(tr) + 1e-12))

    # 5) broadband gradient energy of the contrast map (light pre-smoothing vs sensor noise)
    Cs = cv2.GaussianBlur(C, (0, 0), 0.8)
    g = np.hypot(cv2.Sobel(Cs, cv2.CV_64F, 1, 0, ksize=3), cv2.Sobel(Cs, cv2.CV_64F, 0, 1, ksize=3))
    grad_energy = float(np.mean(g))

    return {
        "band_rms_pct": 100.0 * band_rms,
        "periodic_rms_pct": 100.0 * band_rms * math.sqrt(periodicity),
        "periodicity": periodicity,
        "peak_period_px": peak_period,
        "line_angle_deg": line_angle,
        "coherence": coherence,
        "grad_energy": grad_energy,
        "rms_contrast_pct": 100.0 * rms_contrast,
        "mean_level": float(I.mean()),
        "_C": C, "_B": B, "_P": np.fft.fftshift(np.log1p(P)),
    }


def public(d: dict) -> dict:
    return {k: (round(v, 5) if isinstance(v, float) else v) for k, v in d.items() if not k.startswith("_")}


def save_debug(path, roi_img, res):
    def norm(a):
        a = a - np.percentile(a, 1)
        a = a / (np.percentile(a, 99) + 1e-12)
        return (np.clip(a, 0, 1) * 255).astype(np.uint8)
    tiles = [norm(roi_img), norm(res["_C"]), norm(res["_B"]), norm(res["_P"])]
    h = max(t.shape[0] for t in tiles)
    tiles = [cv2.copyMakeBorder(t, 0, h - t.shape[0], 0, 4, cv2.BORDER_CONSTANT, value=128) for t in tiles]
    cv2.imwrite(path, np.hstack(tiles))


# ----------------------------------------------------------------------------
# self-test on synthetic images
# ----------------------------------------------------------------------------

def synth(amp, period=12.0, angle_deg=30.0, size=400, noise=0.03, seed=0, jpeg=True):
    """Dark (black plastic-like) surface with illumination gradient, fibre speckle and lines."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:size, 0:size].astype(np.float64)
    base = 0.12 + 0.06 * x / size + 0.03 * y / size          # raking-light falloff
    a = math.radians(angle_deg)
    # coordinate across the lines (lines run at angle_deg, y axis down -> use -y)
    u = -x * math.sin(a) - y * math.cos(a)
    saw = 2 * ((u / period) % 1.0) - 1.0                     # stair-step-like sawtooth
    speck = cv2.GaussianBlur(rng.normal(0, 1, (size, size)), (0, 0), 1.2)
    speck /= speck.std()
    img = base * (1 + amp * saw + noise * speck) + rng.normal(0, 0.004, (size, size))
    img = np.clip(img, 0, 1)
    u8 = (img * 255).round().astype(np.uint8)
    if jpeg:
        ok, enc = cv2.imencode(".jpg", u8, [cv2.IMWRITE_JPEG_QUALITY, 90])
        u8 = cv2.imdecode(enc, cv2.IMREAD_GRAYSCALE)
    return u8.astype(np.float64) / 255.0


def selftest() -> int:
    print("amp   band_rms%  periodic%  periodicity  period_px  angle  coherence  grad")
    prev, fails = -1.0, 0
    rows = []
    for amp in [0.0, 0.02, 0.05, 0.10, 0.20]:
        r = analyse(synth(amp), 4, 40)
        rows.append(r)
        print(f"{amp:4.2f}  {r['band_rms_pct']:9.3f}  {r['periodic_rms_pct']:9.3f}  {r['periodicity']:11.3f}  "
              f"{r['peak_period_px']:9.2f}  {r['line_angle_deg']:5.1f}  {r['coherence']:9.3f}  {r['grad_energy']:.4f}")
        if r["band_rms_pct"] <= prev or (rows[:-1] and r["periodic_rms_pct"] <= rows[-2]["periodic_rms_pct"]):
            print("  FAIL: score not monotonic in amplitude"); fails += 1
        prev = r["band_rms_pct"]
    strong = rows[-1]
    if abs(strong["peak_period_px"] - 12.0) > 1.0:
        print("  FAIL: period not recovered"); fails += 1
    if min(abs(strong["line_angle_deg"] - 30.0), 180 - abs(strong["line_angle_deg"] - 30.0)) > 3.0:
        print("  FAIL: angle not recovered"); fails += 1
    if not rows[0]["periodicity"] < 0.2 < strong["periodicity"]:
        print("  FAIL: periodicity does not separate texture from lines"); fails += 1
    # exposure invariance: same surface, 2x brighter -> similar score
    r1 = analyse(synth(0.05) * 1.0, 4, 40)["band_rms_pct"]
    r2 = analyse(np.clip(synth(0.05) * 2.0, 0, 1), 4, 40)["band_rms_pct"]
    print(f"exposure x2: {r1:.3f} -> {r2:.3f}")
    if abs(r2 / r1 - 1) > 0.1:
        print("  FAIL: not exposure invariant"); fails += 1
    print("SELFTEST", "PASSED" if fails == 0 else f"FAILED ({fails})")
    return 0 if fails == 0 else 1


# ----------------------------------------------------------------------------
# CLI
# ----------------------------------------------------------------------------

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("image", nargs="?")
    ap.add_argument("--roi", nargs=4, type=float, metavar=("X", "Y", "W", "H"))
    ap.add_argument("--ref", nargs=4, type=float, metavar=("X", "Y", "W", "H"),
                    help="reference ROI (e.g. best coupon patch or flat ironed area) for ratio")
    ap.add_argument("--px-per-mm", type=float, help="image scale (measure a ruler in the photo)")
    ap.add_argument("--period-mm", nargs=2, type=float, metavar=("MIN", "MAX"),
                    help="expected line period range in mm (needs --px-per-mm); default 0.15 2.5")
    ap.add_argument("--period-px", nargs=2, type=float, metavar=("MIN", "MAX"),
                    help="expected line period range in px (default 3 60 if no scale)")
    ap.add_argument("--channel", default="gray", choices=["gray", "r", "g", "b", "max"])
    ap.add_argument("--linear", action="store_true", help="undo sRGB gamma before analysis")
    ap.add_argument("--label", default="")
    ap.add_argument("--csv", help="append a result row to this CSV")
    ap.add_argument("--debug", help="save ROI | contrast | band | spectrum strip PNG")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)

    if a.selftest:
        return selftest()
    if not a.image or not a.roi:
        ap.error("image and --roi are required (or use --selftest)")

    if a.period_px:
        pmin, pmax = a.period_px
    elif a.px_per_mm:
        lo, hi = a.period_mm or (0.15, 2.5)
        pmin, pmax = lo * a.px_per_mm, hi * a.px_per_mm
    else:
        pmin, pmax = 3.0, 60.0
    pmin = max(pmin, 2.2)  # below ~2 px = Nyquist / demosaic noise

    img = load_gray(a.image, a.channel, a.linear)
    roi_img = crop(img, a.roi)
    res = analyse(roi_img, pmin, pmax)
    out = {"image": os.path.basename(a.image), "label": a.label,
           "roi": " ".join(str(int(v)) for v in a.roi), "pmin_px": round(pmin, 2), "pmax_px": round(pmax, 2)}
    out.update(public(res))
    if a.px_per_mm:
        out["peak_period_mm"] = round(res["peak_period_px"] / a.px_per_mm, 4)
    if a.ref:
        rr = analyse(crop(img, a.ref), pmin, pmax)
        out["ref_band_rms_pct"] = round(rr["band_rms_pct"], 5)
        out["score_ratio"] = round(res["band_rms_pct"] / max(rr["band_rms_pct"], 1e-9), 4)
    if a.debug:
        save_debug(a.debug, roi_img, res)

    if a.json:
        print(json.dumps(out, indent=2))
    else:
        for k, v in out.items():
            print(f"{k:18s} {v}")
    if a.csv:
        new = not os.path.exists(a.csv)
        with open(a.csv, "a", newline="") as fh:
            wr = csv.DictWriter(fh, fieldnames=list(out.keys()))
            if new:
                wr.writeheader()
            wr.writerow(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
