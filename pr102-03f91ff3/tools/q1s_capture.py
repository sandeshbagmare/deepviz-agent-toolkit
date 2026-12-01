"""Run Q1's scorecard capture step (copied, uncommitted) against a Q1S render folder.

Usage: python q1s_capture.py <render dir> <deps dir with node_modules> [case id prefix ...]
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import scorecard  # noqa: E402

scorecard.ROOT = Path(r"C:\Users\bagma\dv-v1\wt\Q1S")


def _observe_script() -> str:
    """Read _OBSERVE from the acceptance test without importing it (the Q1S venv has no pytest)."""
    path = scorecard.ROOT / "python/deepviz/tests/test_browser_acceptance.py"
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "_OBSERVE" for t in node.targets):
            return str(ast.literal_eval(node.value))
    raise SystemExit("_OBSERVE not found")


scorecard._observe_script = _observe_script

if __name__ == "__main__":
    raise SystemExit(scorecard.capture_all(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), sys.argv[3:]))
