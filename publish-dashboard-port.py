"""Publish bounded copies of existing exact-head TS dashboard captures."""
from __future__ import annotations

import hashlib
import json
import shutil
import struct
from pathlib import Path

ROOT = Path("C:/Users/bagma/dv-v1/out/LEAD/release-dispatch-20261206/ts-dashboard-evidence")
OUTPUT = Path(__file__).parent / "ts-dashboard-release-port-20261207"

OUTPUT.mkdir()
entries = []
for stage, dirname in (
    ("before", ROOT / "valid-red-node24/ts-dashboard-release"),
    ("after", ROOT / "final-node24/ts-dashboard-release"),
):
    observations = json.loads((dirname / "observations.json").read_text(encoding="utf-8"))
    assert len(observations) == 18
    for row in observations:
        target = OUTPUT / f"{stage}-{row['id']}.png"
        shutil.copyfile(dirname / f"pub-{row['id']}.png", target)
        image = target.read_bytes()
        assert image[:8] == b"\x89PNG\r\n\x1a\n"
        width, height = struct.unpack(">II", image[16:24])
        assert width <= 1600 and len(image) <= 300_000
        assert len(image) == row["publication"]["bytes"]
        assert hashlib.sha256(image).hexdigest() == row["publication"]["sha256"]
        entries.append({
            "stage": stage,
            "id": row["id"],
            "file": target.name,
            "published_sha256": row["publication"]["sha256"],
            "published_dimensions": [width, height],
            "published_bytes": len(image),
            "original_sha256": row["png"]["sha256"],
            "original_dimensions": [row["viewport"]["width"], row["viewport"]["height"]],
            "source": row["identity"]["source"],
            "renderer": row["renderer"]["engine"],
            "theme": row["spec"]["theme"],
            "bar_values": row["metrics"]["values"],
            "input_count": row["counts"]["input"],
            "output_count": row["counts"]["output"],
            "main_box": row["metrics"]["main"],
            "child_boxes": [panel["box"] for panel in row["metrics"]["panels"]],
            "document_overflow": row["metrics"]["overflow"],
            "page_console_request_errors": row["errors"] + row["failed"] + row["external"],
            "browser": row["identity"]["node"],
            "chromium": row["identity"]["chromium"],
            "transform": row["publication"]["transform"],
        })

assert len(entries) == 36
(OUTPUT / "capture-metadata.json").write_text(json.dumps({
    "baseline": "fde04480c687089e90586816e9896fb53146a555",
    "source": "f8efa0234802a5198ef3aeaf91a666e7f44195c9",
    "npm_run": "47745230620",
    "python_run": "47745230597",
    "records": entries,
}, indent=2), encoding="utf-8")
(OUTPUT / "README.md").write_text("""# TS dashboard release port — browser evidence

Before/after captures for the exact source commits in `capture-metadata.json`, generated in Node 24.22.3 / Chromium 159.0.8154.6 with pinned ECharts and Plotly bundle hashes recorded in the report. Each published PNG is a proportional browser-canvas copy no wider than 1,600 px and no larger than 300 KB. Original full-size PNGs and per-render observations remain in the linked exact-head Actions artifacts.

The 1280 and 1920 outputs show the intended max aggregation, per-child mapping/theme inheritance and capped grid sizing. At 320 viewport / 240px chart content, the ECharts pie still truncates outside labels (`No...`, `S`, `...`). This material readability issue is intentionally disclosed for Q1/lead review. These are author captures, not an independent visual sign-off or scorecard.
""", encoding="utf-8")
print(f"published-evidence-files={len(entries) + 2}; screenshot-files={len(entries)}; path={OUTPUT}")
