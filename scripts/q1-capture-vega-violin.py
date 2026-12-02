from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path.cwd()
OUTPUT = Path(os.environ["Q1_OUTPUT"]).resolve()
sys.path.insert(0, str(ROOT / "tests" / "gallery"))
import scorecard  # noqa: E402
from deepviz.render import render  # noqa: E402

SOURCE_SHA = "3a0aa735f65b6fd8aa1eb903cd134ca54b80ca1b"
assert subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip() == SOURCE_SHA
OUTPUT.mkdir(parents=True, exist_ok=True)
rows = [{"latency_ms": value} for value in range(101)]
observe = scorecard._observe_script()
captures = []
metadata = []

with sync_playwright() as playwright:
    browser = playwright.chromium.launch(headless=True)
    (OUTPUT / "shots").mkdir(exist_ok=True)
    for theme in ("light", "dark"):
        for width, size in ((900, "spec"), (240, "narrow")):
            case_id = f"vega-violin-no-x-{theme}-{width}"
            artifact = render(rows, {
                "kind": "violin", "y": "latency_ms", "aggregation": "none",
                "width": width, "height": 520, "theme": theme,
                "title": "Latency distribution without x",
            }, engine="vega", output_dir=OUTPUT)
            folder = Path(artifact.paths[0]).parent
            manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
            native = manifest["native_specs"][0]
            assert len(native["data"]["values"]) == 101
            assert [row["_y"] for row in native["data"]["values"]] == list(range(101))
            density, = [item for item in native["transform"] if "density" in item]
            assert density == {"density": "_y", "as": ["value", "density"]}
            assert "column" not in native["encoding"]
            assert native["width"] == max(100, width - 100)
            item = {"id": case_id, "engine": "vega", "kind": "violin", "theme": theme,
                    "size": size, "width": width,
                    "dir": folder.relative_to(OUTPUT).as_posix()}
            capture = scorecard._capture(browser, OUTPUT, item, width + 40, 900, observe, {}, OUTPUT / "shots")
            assert capture["status"] == "ok", capture
            assert capture["readiness"] == "static-image", capture
            assert capture["svg_text"], "Vega static image must expose rendered text"
            screenshot_path = OUTPUT / capture["shot"]
            with Image.open(screenshot_path) as image:
                image.verify()
                assert image.width > 0 and image.height > 0
            captures.append(capture)
            metadata.append({"id": case_id, "theme": theme, "chartWidth": width,
                             "inputRows": artifact.input_count, "outputRows": artifact.output_count,
                             "nativeWidth": native["width"], "nativeGrouped": False, "nativeFaceted": False,
                             "screenshot": capture["shot"],
                             "screenshotSha256": hashlib.sha256(screenshot_path.read_bytes()).hexdigest()})
            print(f"{case_id}: readiness=static-image, screenshot={capture['shot']}, browser errors=0")
    browser.close()

(OUTPUT / "captures.json").write_text(json.dumps({"sourceSha": SOURCE_SHA,
    "python": sys.version, "playwright": "1.65.2", "chromium": browser.version,
    "cases": metadata, "browserCaptures": captures}, indent=2) + "\n", encoding="utf-8")
