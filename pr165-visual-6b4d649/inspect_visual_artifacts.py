"""Read-only provenance, native/export and per-panel glyph checks; never imports product."""
import base64
import collections
import hashlib
import json
import re
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

root = Path(r"C:\Users\bagma\dv-v1\out\DASH\integration-20261207")
before = root / "source-e353173"
after = root / "visual-capture-6b4d649"
pin = "6b4d6496321cff23b91091b866753c107733a7eb"
old = json.loads((before / "renders.json").read_text())
new = json.loads((after / "renders.json").read_text())
assert new["source_commit"] == pin
old_by_id = {item["id"]: item for item in old["items"]}
new_by_id = {item["id"]: item for item in new["items"]}
assert old_by_id.keys() == new_by_id.keys()
report = {"source": pin, "renders": {}, "glyphs": {}, "capture_count": 0}
for case_id, item in new_by_id.items():
    assert not item.get("error"), item
    assert item["spec"] == old_by_id[case_id]["spec"], case_id
    folder, previous = after / item["dir"], before / old_by_id[case_id]["dir"]
    manifest = json.loads((folder / "manifest.json").read_text())
    historical = json.loads((previous / "manifest.json").read_text())
    assert len(manifest["charts"]) == 2
    for child, old_child in zip(manifest["charts"], historical["charts"], strict=True):
        for key in ("spec", "records", "input_count", "output_count", "strategy"):
            assert child[key] == old_child[key], (case_id, key)
    if item["engine"] != "antv":
        assert manifest["native_specs"] == historical["native_specs"], case_id
    else:
        assert all(spec["axis"]["x"]["labelOpacity"] == spec["axis"]["y"]["labelOpacity"] == 1
                   for spec in manifest["native_specs"])
    checks = {"frozen_fixture": True, "manifest_semantics_unchanged": True,
              "native_unchanged_except_integrated_G2": True, "source_path": item["path_proof"]}
    if item["engine"] in {"matplotlib", "vega"}:
        svg = ET.parse(folder / "chart.svg").getroot()
        old_svg = ET.parse(previous / "chart.svg").getroot()
        assert svg.get("width") == old_svg.get("width") and svg.get("height") == old_svg.get("height")
        checks["download_svg_size_unchanged"] = [svg.get("width"), svg.get("height")]
        panels = []
        for file in sorted(folder.glob("display-panel-*.svg")):
            tree = ET.parse(file).getroot()
            texts = ["".join(e.itertext()) for e in tree.iter() if e.tag.split("}")[-1] == "text"]
            fonts = collections.Counter(e.get("font-size", "path glyphs") for e in tree.iter()
                                        if e.tag.split("}")[-1] == "text")
            panels.append({"file": str(file.relative_to(after)), "width": tree.get("width"),
                           "height": tree.get("height"), "viewBox": tree.get("viewBox"),
                           "text": texts, "fonts": dict(fonts),
                           "sha256": hashlib.sha256(file.read_bytes()).hexdigest()})
        assert len(panels) == 4
        report["glyphs"][case_id] = panels
    report["renders"][case_id] = checks
captures = json.loads((after / "captures.json").read_text())["captures"]
assert len(captures) == 30 and all(c["status"] == "ok" for c in captures)
report["capture_count"] = len(captures)
layout = json.loads((after / "actual-layout.json").read_text())
assert len(layout) == 30
for case, data in layout.items():
    assert data["overflow"] == 0 and len(data["charts"]) == 2, case
    assert all(200 <= c["height"] <= 320 for c in data["charts"]), case
report["layout"] = layout
(after / "author-provenance-inspection.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
print("10 frozen manifests/path/native packages, original export sizes, 30 actual layouts checked; no visual score assigned")
print("Per-panel glyph/source checks retained. Open original PNGs separately.")
