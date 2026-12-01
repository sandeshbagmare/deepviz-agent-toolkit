"""Pixel checks for PR #94 on Q1S screenshots.

For every capture pair (base, head): pixel diff, palette slots found in the pixels, the surface the
slot pixels sit on, WCAG contrast of each slot against that surface, and the smallest CIEDE2000
distance between the slots found, under normal vision and Machado et al. (2009) protanopia and
deuteranopia at severity 1.0 (matrices applied in linear sRGB; a gamma-space variant is reported too).

Usage: python q1s_pixels.py <base run> <head run> <out dir> [strip ids ...]
"""
from __future__ import annotations

import itertools
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

OLD = ["#386cb0", "#b85c00", "#2a9d73", "#c44964", "#8861a9", "#a67c42"]
NEW = ["#386cb0", "#b85c00", "#2a9d73", "#c67ea3", "#8988f6", "#846048"]
MACHADO = {
    "protan": np.array([[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216],
                        [-0.003882, -0.048116, 1.051998]]),
    "deutan": np.array([[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413],
                        [-0.011820, 0.042940, 0.968881]]),
}
SRGB_TO_XYZ = np.array([[0.4124564, 0.3575761, 0.1804375], [0.2126729, 0.7151522, 0.0721750],
                        [0.0193339, 0.1191920, 0.9503041]])
WHITE = np.array([0.95047, 1.0, 1.08883])
TOL, MIN_PIXELS = 2, 30


def rgb(color: str) -> np.ndarray:
    return np.array([int(color[i:i + 2], 16) for i in (1, 3, 5)], dtype=float)


def linear(values: np.ndarray) -> np.ndarray:
    c = values / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def encode(lin: np.ndarray) -> np.ndarray:
    lin = np.clip(lin, 0, 1)
    return np.round(np.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - 0.055) * 255)


def simulate(pixels: np.ndarray, vision: str | None, gamma_space: bool = False) -> np.ndarray:
    """pixels: (..., 3) sRGB 0-255 floats; returns simulated sRGB 0-255 floats."""
    if vision is None:
        return pixels
    if gamma_space:
        return np.clip(np.round(pixels @ MACHADO[vision].T), 0, 255)
    return encode(linear(pixels) @ MACHADO[vision].T)


def lab(pixel: np.ndarray) -> tuple[float, float, float]:
    t = (SRGB_TO_XYZ @ linear(np.asarray(pixel, dtype=float))) / WHITE
    f = np.where(t > (6 / 29) ** 3, np.cbrt(t), t / (3 * (6 / 29) ** 2) + 4 / 29)
    return float(116 * f[1] - 16), float(500 * (f[0] - f[1])), float(200 * (f[1] - f[2]))


def de2000(first: tuple[float, float, float], second: tuple[float, float, float]) -> float:
    """CIEDE2000 (Sharma, Wu and Dalal 2005)."""
    (l1, a1, b1), (l2, a2, b2) = first, second
    c_bar = (math.hypot(a1, b1) + math.hypot(a2, b2)) / 2
    g = 0.5 * (1 - math.sqrt(c_bar ** 7 / (c_bar ** 7 + 25 ** 7)))
    a1p, a2p = (1 + g) * a1, (1 + g) * a2
    c1p, c2p = math.hypot(a1p, b1), math.hypot(a2p, b2)
    h1p = math.degrees(math.atan2(b1, a1p)) % 360 if (a1p or b1) else 0.0
    h2p = math.degrees(math.atan2(b2, a2p)) % 360 if (a2p or b2) else 0.0
    dlp, dcp = l2 - l1, c2p - c1p
    if c1p * c2p == 0:
        dhp = 0.0
    else:
        dhp = h2p - h1p
        dhp = dhp - 360 if dhp > 180 else dhp + 360 if dhp < -180 else dhp
    big_dh = 2 * math.sqrt(c1p * c2p) * math.sin(math.radians(dhp / 2))
    l_bar, c_barp = (l1 + l2) / 2, (c1p + c2p) / 2
    if c1p * c2p == 0:
        h_bar = h1p + h2p
    elif abs(h1p - h2p) <= 180:
        h_bar = (h1p + h2p) / 2
    else:
        h_bar = (h1p + h2p + 360) / 2 if h1p + h2p < 360 else (h1p + h2p - 360) / 2
    t = (1 - 0.17 * math.cos(math.radians(h_bar - 30)) + 0.24 * math.cos(math.radians(2 * h_bar))
         + 0.32 * math.cos(math.radians(3 * h_bar + 6)) - 0.20 * math.cos(math.radians(4 * h_bar - 63)))
    d_theta = 30 * math.exp(-(((h_bar - 275) / 25) ** 2))
    r_c = 2 * math.sqrt(c_barp ** 7 / (c_barp ** 7 + 25 ** 7))
    s_l = 1 + 0.015 * (l_bar - 50) ** 2 / math.sqrt(20 + (l_bar - 50) ** 2)
    s_c, s_h = 1 + 0.045 * c_barp, 1 + 0.015 * c_barp * t
    r_t = -math.sin(math.radians(2 * d_theta)) * r_c
    return math.sqrt((dlp / s_l) ** 2 + (dcp / s_c) ** 2 + (big_dh / s_h) ** 2 + r_t * (dcp / s_c) * (big_dh / s_h))


def _self_test() -> None:
    pairs = [((50, 2.6772, -79.7751), (50, 0, -82.7485), 2.0425), ((50, 0, 0), (50, -1, 2), 2.3669),
             ((50, 2.5, 0), (73, 25, -18), 27.1492), ((60.2574, -34.0099, 36.2677), (60.4626, -34.1751, 39.4387),
                                                      1.2644)]
    for first, second, want in pairs:
        assert abs(de2000(first, second) - want) < 1e-4, (first, second, de2000(first, second), want)


def luminance(pixel: np.ndarray) -> float:
    return float(linear(np.asarray(pixel, dtype=float)) @ np.array([0.2126, 0.7152, 0.0722]))


def ratio(a: np.ndarray, b: np.ndarray) -> float:
    high, low = sorted([luminance(a), luminance(b)], reverse=True)
    return (high + 0.05) / (low + 0.05)


def _dilate(mask: np.ndarray, steps: int = 3) -> np.ndarray:
    out = mask.copy()
    for _ in range(steps):
        grown = out.copy()
        grown[1:, :] |= out[:-1, :]
        grown[:-1, :] |= out[1:, :]
        grown[:, 1:] |= out[:, :-1]
        grown[:, :-1] |= out[:, 1:]
        out = grown
    return out


def analyse(image: np.ndarray, palette: list[str]) -> dict:
    """Slots found in the pixels, their adjacent surface, contrast and CVD distances."""
    found, masks = [], {}
    all_slots = np.zeros(image.shape[:2], dtype=bool)
    for slot, color in enumerate(palette, start=1):
        mask = np.all(np.abs(image - rgb(color)) <= TOL, axis=2)
        all_slots |= mask
        if int(mask.sum()) >= MIN_PIXELS:
            masks[slot] = mask
    for slot, mask in masks.items():
        ring = _dilate(mask) & ~all_slots
        colors, counts = np.unique(image[ring].reshape(-1, 3), axis=0, return_counts=True)
        surface = colors[int(np.argmax(counts))] if len(colors) else np.array([255.0, 255.0, 255.0])
        observed = np.median(image[mask].reshape(-1, 3), axis=0)
        found.append({"slot": slot, "pixels": int(mask.sum()), "observed": "#%02x%02x%02x" % tuple(int(v) for v in observed),
                      "surface": "#%02x%02x%02x" % tuple(int(v) for v in surface),
                      "contrast": round(ratio(observed, surface), 2)})
    distances = {}
    for vision, gamma in ((None, False), ("protan", False), ("deutan", False), ("protan", True), ("deutan", True)):
        name = (vision or "normal") + ("-gamma" if gamma else "")
        means = {slot: lab(np.mean(simulate(image[mask].reshape(-1, 3), vision, gamma), axis=0))
                 for slot, mask in masks.items()}
        pairs = [(round(de2000(means[a], means[b]), 1), a, b) for a, b in itertools.combinations(sorted(means), 2)]
        distances[name] = min(pairs) if pairs else None
    return {"slots": found, "min_de2000": distances}


def strip(image: Image.Image, label: str) -> Image.Image:
    pixels = np.asarray(image.convert("RGB"), dtype=float)
    panels = [image.convert("RGB")] + [Image.fromarray(simulate(pixels, v).astype(np.uint8)) for v in ("protan", "deutan")]
    names = ["normal", "protanopia (Machado 2009, 1.0)", "deuteranopia (Machado 2009, 1.0)"]
    out = Image.new("RGB", (sum(p.width for p in panels) + 8 * 4, panels[0].height + 26), (90, 90, 90))
    x = 8
    for panel, name in zip(panels, names):
        out.paste(panel, (x, 22))
        ImageDraw.Draw(out).text((x + 2, 5), f"{label} | {name}", fill=(255, 255, 0))
        x += panel.width + 8
    if out.width > 1600:
        out = out.resize((1600, round(out.height * 1600 / out.width)), Image.Resampling.LANCZOS)
    return out


def main(base: Path, head: Path, out: Path, strips: list[str]) -> int:
    _self_test()
    out.mkdir(parents=True, exist_ok=True)
    caps = {run: {c["shot"]: c for c in json.loads((run / "captures.json").read_text(encoding="utf-8"))["captures"]}
            for run in (base, head)}
    rows = []
    for shot, capture in sorted(caps[head].items()):
        theme = "dark" if "-dark" in shot else "light"
        before_path, after_path = base / shot, head / shot
        row = {"shot": shot, "theme": theme, "status": [caps[base].get(shot, {}).get("status"), capture["status"]]}
        if not before_path.exists() or not after_path.exists():
            rows.append({**row, "error": "missing before or after"})
            continue
        with Image.open(before_path) as b, Image.open(after_path) as a:
            before, after = np.asarray(b.convert("RGB"), dtype=float), np.asarray(a.convert("RGB"), dtype=float)
            if any(shot.endswith(s + ".png") for s in strips) or any(s in shot for s in strips):
                for tag, img in (("before", b), ("after", a)):
                    strip(img, f"{tag} {Path(shot).stem}").save(out / f"cvd-{Path(shot).stem}-{tag}.png", optimize=True)
        if before.shape != after.shape:
            row["diff"] = f"size {before.shape[:2]} -> {after.shape[:2]}"
        else:
            changed = np.any(before != after, axis=2)
            ys, xs = np.nonzero(changed)
            row["diff"] = {"pixels": int(changed.sum()),
                           "bbox": [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None}
        row["before"] = {"old": analyse(before, OLD), "new_4_6_pixels": [
            int(np.all(np.abs(before - rgb(c)) <= TOL, axis=2).sum()) for c in NEW[3:]]}
        row["after"] = {"new": analyse(after, NEW), "old_4_6_pixels": [
            int(np.all(np.abs(after - rgb(c)) <= TOL, axis=2).sum()) for c in OLD[3:]]}
        rows.append(row)
    (out / "pixels.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    lines = ["| shot | diff px | slots before -> after | min dE00 normal/protan/deutan before | after | "
             "after contrast slots 4-6 (vs adjacent surface) |", "|---|---|---|---|---|---|"]
    for row in rows:
        if "error" in row:
            lines.append(f"| {row['shot']} | {row['error']} | | | | |")
            continue
        b, a = row["before"]["old"], row["after"]["new"]

        def fmt(d: dict) -> str:
            return "/".join(str(d[k][0]) if d[k] else "-" for k in ("normal", "protan", "deutan"))

        diff = row["diff"]["pixels"] if isinstance(row["diff"], dict) else row["diff"]
        contrast = ", ".join(f"{s['slot']}:{s['contrast']} on {s['surface']}" for s in a["slots"] if s["slot"] >= 4)
        lines.append(f"| {row['shot'].removeprefix('shots/')} | {diff} | {[s['slot'] for s in b['slots']]} -> "
                     f"{[s['slot'] for s in a['slots']]} | {fmt(b['min_de2000'])} | {fmt(a['min_de2000'])} | {contrast} |")
    (out / "pixels.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"rows": len(rows), "errors": sum("error" in r for r in rows)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4:]))
