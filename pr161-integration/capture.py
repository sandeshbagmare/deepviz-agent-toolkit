"""Use the existing frozen gallery fixture and offline observer; no visual scores."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd() / "tests/gallery"))
import scorecard

out, deps = map(Path, sys.argv[1:])
original = scorecard._case_ids
scorecard._case_ids = lambda engines, kinds: [
    item for item in original(engines, kinds) if item["kind"] != "dashboard"
]
assert scorecard.render_all(out, ["antv"], ["area", "box", "funnel"]) == 0
status = scorecard.capture_all(out, deps, ["antv-area", "antv-box", "antv-funnel"])
captures = json.loads((out / "captures.json").read_text())["captures"]
assert len(captures) == 12
assert all(not item.get(key) for item in captures for key in
           ("console_errors", "page_errors", "failed_requests", "render_error", "capture_error", "overflow_x"))
assert all(item["chart_box"]["width"] in (240, 900) and item["chart_box"]["height"] == 520 for item in captures)
raise SystemExit(status)
