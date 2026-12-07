"""Narrow author evidence; reuses the existing offline scorecard observer."""
from __future__ import annotations

import hashlib
import importlib.metadata
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import deepviz
import vl_convert as vlc
from deepviz.render import render
from playwright.sync_api import sync_playwright

root = Path.cwd()
out = Path(os.environ["OUT"])
source = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
assert source == os.environ["SOURCE_SHA"]
assert Path(deepviz.__file__).resolve().is_relative_to(root)
assert not subprocess.check_output(["git", "status", "--porcelain"], text=True).strip()
test_path = root / "python/deepviz/tests/test_v1_r1_line_legend.py"
loader = importlib.util.spec_from_file_location("legend_cases", test_path)
cases = importlib.util.module_from_spec(loader)
loader.loader.exec_module(cases)
sys.path.insert(0, str(root / "tests/gallery"))
import scorecard


def save(path, value):
    path.write_text(json.dumps(value, indent=2), encoding="utf-8")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


save(out / "fixtures.json", {"single": cases.SINGLE, "multi": cases.MULTI,
                             "single_styles": cases.SINGLE_STYLES, "multi_styles": cases.MULTI_STYLES})
meta = {"source_sha": source, "workflow_sha": os.environ["WORKFLOW_SHA"], "python": sys.version,
        "import": deepviz.__file__, "phase": os.environ["PHASE"],
        "versions": {p: importlib.metadata.version(p) for p in ("deepviz-agent-toolkit", "vl-convert-python", "playwright")},
        "hashes": {str(p.relative_to(root)): digest(p) for p in (
            test_path, root / "python/deepviz/src/deepviz/engines.py",
            root / "python/deepviz/src/deepviz/render.py", root / "tests/gallery/scorecard.py")},
        "items": []}
shots = out / "shots"
shots.mkdir()
with sync_playwright() as playwright:
    browser = playwright.chromium.launch(headless=True)
    meta["chromium"] = browser.version
    for fixture, rows in (("single", cases.SINGLE), ("multi", cases.MULTI)):
        for theme in ("light", "dark"):
            for width in (900, 240):
                started = time.perf_counter()
                name = f"vega-line-{fixture}-{theme}-{width}"
                destination = out / name
                svg, manifest = cases._render(destination, rows, theme, width)
                folder = next(destination.iterdir())
                (folder / "chart.png").write_bytes(vlc.svg_to_png((folder / "chart.svg").read_text()))
                item = {"id": name, "engine": "vega", "kind": "line", "theme": theme, "width": width,
                        "dir": folder.relative_to(out).as_posix(), "records": manifest["charts"][0]["records"],
                        "native_values": manifest["native_specs"][0]["data"]["values"],
                        "input_count": len(rows), "output_count": len(rows),
                        "legend_count": len(cases._role(svg, "legend")),
                        "legend_labels": [text.text for group in cases._role(svg, "legend-label")
                                          for text in group.iter(cases.SVG + "text")],
                        "glyphs": [dict(p.attrib) for group in cases._role(svg, "legend-symbol")
                                   for p in group.iter(cases.SVG + "path")],
                        "lines": [dict(p.attrib) for group in cases._role(svg, "mark")
                                  if "mark-line" in group.get("class", "").split()
                                  for p in group.iter(cases.SVG + "path")],
                        "points": [dict(p.attrib) for group in cases._role(svg, "mark")
                                   if "mark-symbol" in group.get("class", "").split()
                                   for p in group.iter(cases.SVG + "path")]}
                capture = scorecard._capture(browser, out, item, width + 40, 900,
                                             scorecard._observe_script(), {}, shots)
                item["capture"] = capture
                item["elapsed_ms"] = round((time.perf_counter() - started) * 1000)
                assert capture["status"] == "ok", capture
                assert capture["overflow_x"] == 0, capture
                item["sha256"] = {p.name: digest(p) for p in folder.iterdir() if p.is_file()}
                meta["items"].append(item)
                save(out / "evidence.json", meta)
    # Frozen original #175 data and panel mappings; direct mapping avoids unrelated replay changes.
    original_row = {"label": "Alpha", "amount": 12, "other": 7, "series": "Replay"}
    for theme in ("light", "dark"):
        name = f"vega-dashboard-original-{theme}"
        artifact = render(original_row, {"kind": "dashboard", "title": "Single JSON object-root replay",
                          "x": "label", "color": "series", "aggregation": "none", "theme": theme,
                          "width": 1240, "height": 900, "columns": 2,
                          "charts": [{"kind": "bar", "y": "amount", "title": "Amount: Alpha = 12"},
                                     {"kind": "line", "y": "other", "title": "Other: Alpha = 7"}]},
                          engine="vega", output_dir=out / name)
        folder = Path(artifact.paths[0]).parent
        manifest = json.loads((folder / "manifest.json").read_text())
        assert [c["records"] for c in manifest["charts"]] == [[original_row], [original_row]]
        assert (artifact.input_count, artifact.output_count) == (1, 2)
        svg = ET.parse(folder / "chart.svg").getroot()
        (folder / "chart.png").write_bytes(vlc.svg_to_png((folder / "chart.svg").read_text()))
        item = {"id": name, "engine": "vega", "kind": "dashboard", "theme": theme,
                "dir": folder.relative_to(out).as_posix(), "records": original_row,
                "input_count": 1, "output_count": 2, "legend_count": len(cases._role(svg, "legend")),
                "glyphs": [dict(p.attrib) for group in cases._role(svg, "legend-symbol")
                           for p in group.iter(cases.SVG + "path")]}
        item["capture"] = scorecard._capture(browser, out, item, 1280, 800,
                                              scorecard._observe_script(), {}, shots)
        assert item["capture"]["status"] == "ok", item
        item["sha256"] = {p.name: digest(p) for p in folder.iterdir() if p.is_file()}
        meta["items"].append(item)
        save(out / "evidence.json", meta)
    browser.close()
assert len(meta["items"]) == 10
published = out / "published"
published.mkdir()
from PIL import Image
images = {}
for path in out.rglob("*.png"):
    if published in path.parents:
        continue
    with Image.open(path) as image:
        assert image.width <= 1600 and path.stat().st_size <= 300000
        dimensions = image.size
    relative = path.relative_to(out)
    target = published / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(path, target)
    images[relative.as_posix()] = {"sha256": digest(path), "dimensions": dimensions,
                                  "bytes": path.stat().st_size, "resized": False, "reencoded": False}
for item in meta["items"]:
    folder = out / item["dir"]
    for name in ("chart.svg", "chart.html", "manifest.json"):
        shutil.copyfile(folder / name, published / item["dir"] / name)
for name in ("evidence.json", "fixtures.json", "source-sha.txt", "tests.xml", "tests.log",
             "ruff.log", "mypy.log", "exit-codes.txt"):
    shutil.copyfile(out / name, published / name)
save(published / "image-provenance.json", images)
print(json.dumps({"source": source, "captures": len(meta["items"]), "images": len(images), "resizes": 0}))
