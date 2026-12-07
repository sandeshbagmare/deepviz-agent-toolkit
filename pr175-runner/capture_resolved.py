"""Narrow #175 shared-scale composition evidence using the existing offline observer."""
import hashlib
import importlib.metadata
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import deepviz
import vl_convert as vlc
from playwright.sync_api import sync_playwright

root, out = Path.cwd(), Path(os.environ["OUT"])
head = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
assert head == os.environ["SOURCE_SHA"]
assert Path(deepviz.__file__).resolve().is_relative_to(root)
assert not subprocess.check_output(["git", "status", "--porcelain"], text=True).strip()
test_path = (root / "python/deepviz/tests/test_v1_r1_resolved_line_legend.py"
             if os.environ["PHASE"] == "green" else Path(__file__).with_name("test_v1_r1_resolved_line_legend.py"))
loader = importlib.util.spec_from_file_location("resolved_cases", test_path)
cases = importlib.util.module_from_spec(loader)
loader.loader.exec_module(cases)
sys.path.insert(0, str(root / "tests/gallery"))
import scorecard


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False), encoding="utf-8")


selected = [("disjoint", cases.DOMAINS[0], "dark", 900), ("disjoint", cases.DOMAINS[0], "light", 900),
            ("disjoint", cases.DOMAINS[0], "dark", 240), ("overlap", cases.DOMAINS[1], "dark", 900),
            ("reordered", cases.DOMAINS[2], "light", 240), ("literal", cases.LITERAL_DOMAINS, "dark", 900)]
save(out / "fixtures.json", [{"name": name, "data": cases._fixture(domains, theme, width)[0],
                              "spec": cases._fixture(domains, theme, width)[1]}
                             for name, domains, theme, width in selected])
proof = {"source_sha": head, "workflow_sha": os.environ["WORKFLOW_SHA"], "phase": os.environ["PHASE"],
         "python": sys.version, "import": deepviz.__file__,
         "versions": {p: importlib.metadata.version(p) for p in ("deepviz-agent-toolkit", "vl-convert-python", "playwright")},
         "source_hashes": {path: digest(root / path) for path in (
             "python/deepviz/src/deepviz/engines.py", "python/deepviz/src/deepviz/render.py",
             "python/deepviz/tests/test_v1_r1_line_legend.py", "tests/gallery/scorecard.py")},
         "new_test_sha256": digest(test_path), "items": []}
shots = out / "shots"
shots.mkdir()
with sync_playwright() as playwright:
    browser = playwright.chromium.launch(headless=True)
    proof["chromium"] = browser.version
    for name, domains, theme, width in selected:
        started = time.perf_counter()
        identity = f"vega-two-line-{name}-{theme}-{width}"
        folder, svg, manifest = cases._public(out / identity, domains, theme, width)
        (folder / "chart.png").write_bytes(vlc.svg_to_png((folder / "chart.svg").read_text()))
        item = {"id": identity, "engine": "vega", "kind": "dashboard", "theme": theme, "width": width,
                "dir": folder.relative_to(out).as_posix(), "domains": domains,
                "records": [chart["records"] for chart in manifest["charts"]],
                "native_values": [child["data"]["values"] for child in manifest["native_specs"]],
                "counts": [[chart["input_count"], chart["output_count"]] for chart in manifest["charts"]],
                "legend_labels": [text.text for group in cases._role(svg, "legend-label")
                                  for text in group.iter(cases.SVG + "text")],
                "glyphs": [dict(p.attrib) for group in cases._role(svg, "legend-symbol")
                           for p in group.iter(cases.SVG + "path")],
                "lines": [dict(p.attrib) for group in cases._role(svg, "mark")
                          if "mark-line" in group.get("class", "").split() for p in group.iter(cases.SVG + "path")],
                "points": [dict(p.attrib) for group in cases._role(svg, "mark")
                           if "mark-symbol" in group.get("class", "").split() for p in group.iter(cases.SVG + "path")]}
        item["capture"] = scorecard._capture(browser, out, item, width + 40, 800,
                                             scorecard._observe_script(), {}, shots)
        assert item["capture"]["status"] == "ok", item
        try:
            cases._assert_resolved(svg, domains)
            item["glyph_matches_resolved_line"] = True
        except AssertionError as error:
            item["glyph_matches_resolved_line"] = False
            item["mismatch"] = str(error)
        item["elapsed_ms"] = round((time.perf_counter() - started) * 1000)
        item["hashes"] = {path.name: digest(path) for path in folder.iterdir() if path.is_file()}
        proof["items"].append(item)
        save(out / "evidence.json", proof)
    browser.close()
assert len(proof["items"]) == 6
if os.environ["PHASE"] == "green":
    assert all(item["glyph_matches_resolved_line"] for item in proof["items"])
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
for item in proof["items"]:
    for name in ("chart.svg", "chart.html", "manifest.json"):
        shutil.copyfile(out / item["dir"] / name, published / item["dir"] / name)
for name in ("evidence.json", "fixtures.json", "source-sha.txt", "tests.xml", "tests.log", "ruff.log", "mypy.log", "exit-codes.txt"):
    shutil.copyfile(out / name, published / name)
save(published / "image-provenance.json", images)
print(json.dumps({"source": head, "compositions": len(proof["items"]), "images": len(images),
                  "matches": sum(i["glyph_matches_resolved_line"] for i in proof["items"]), "resizes": 0}))
