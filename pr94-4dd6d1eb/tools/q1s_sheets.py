"""Before/after contact sheets for the Q1S PR #94 runs.

Usage: python q1s_sheets.py <base run> <head run> <out dir>
Chart sheets: one per engine and theme; rows are cases, columns are base spec, head spec, base 240, head 240
(chart element crop). Dashboard sheets: one per engine and viewport; rows light, dark; columns base, head.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import q1s_cases as cases  # noqa: E402

GAP = 8


def _captures(run: Path) -> dict[str, dict]:
    return {Path(c["shot"]).stem: c for c in json.loads((run / "captures.json").read_text(encoding="utf-8"))["captures"]}


def _tile(run: Path, capture: dict | None, label: str, chart_only: bool) -> Image.Image:
    if capture is None or not (run / capture["shot"]).exists():
        tile = Image.new("RGB", (240, 60), (200, 0, 0))
        ImageDraw.Draw(tile).text((4, 20), f"MISSING {label}", fill=(255, 255, 255))
        return tile
    with Image.open(run / capture["shot"]) as image:
        image = image.convert("RGB")
        box = capture.get("chart_box") if chart_only else None
        if box and box.get("width", 0) > 0 and box.get("height", 0) > 0:
            crop = image.crop((max(0, int(box["x"]) - 4), max(0, int(box["y"]) - 4),
                               min(image.width, int(box["x"] + box["width"]) + 4),
                               min(image.height, int(box["y"] + box["height"]) + 4)))
        else:
            bottom = min(image.height, int(capture.get("crop_bottom") or image.height))
            crop = image.crop((0, 0, image.width, max(40, bottom)))
    status = capture.get("status")
    tile = Image.new("RGB", (crop.width, crop.height + 16), (40, 40, 40) if status == "ok" else (160, 0, 0))
    tile.paste(crop, (0, 16))
    ImageDraw.Draw(tile).text((3, 2), f"{label} [{status}]", fill=(255, 255, 0))
    return tile


def _sheet(rows: list[list[Image.Image]], target: Path, max_width: int = 1600) -> None:
    widths = [sum(t.width for t in row) + GAP * (len(row) + 1) for row in rows]
    height = sum(max(t.height for t in row) for row in rows) + GAP * (len(rows) + 1)
    sheet, y = Image.new("RGB", (max(widths), height), (128, 128, 128)), GAP
    for row in rows:
        x = GAP
        for tile in row:
            sheet.paste(tile, (x, y))
            x += tile.width + GAP
        y += max(t.height for t in row) + GAP
    if sheet.width > max_width:
        sheet = sheet.resize((max_width, round(sheet.height * max_width / sheet.width)), Image.Resampling.LANCZOS)
    sheet.save(target, optimize=True)
    if target.stat().st_size > 300_000:
        sheet.quantize(256, method=Image.Quantize.MEDIANCUT).save(target, optimize=True)


def main(base: Path, head: Path, out: Path) -> int:
    out.mkdir(parents=True, exist_ok=True)
    caps = {base: _captures(base), head: _captures(head)}
    count = 0
    for engine in cases.ENGINES:
        for theme in cases.THEMES:
            rows = []
            for case in cases.BUILDERS:
                row = []
                for size in ("spec", "narrow"):
                    for run, tag in ((base, "base"), (head, "head")):
                        name = f"{engine}-{case}-{theme}-{size}"
                        row.append(_tile(run, caps[run].get(name), f"{tag} {name}", True))
                rows.append(row)
            _sheet(rows, out / f"{engine}-{theme}-charts.png")
            count += 1
        for width in (1280, 1920):
            rows = [[_tile(run, caps[run].get(f"{engine}-dash4-{theme}-{width}"), f"{tag} {engine} {theme} {width}",
                           False) for run, tag in ((base, "base"), (head, "head"))] for theme in cases.THEMES]
            _sheet(rows, out / f"{engine}-dash4-{width}.png")
            count += 1
    print(json.dumps({"sheets": count}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])))
