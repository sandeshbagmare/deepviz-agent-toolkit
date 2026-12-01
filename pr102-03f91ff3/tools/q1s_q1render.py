"""Q1's scorecard render step against the Q1S worktree. Usage: q1s_q1render.py <new dir> <engines|all> <kinds|all>"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import scorecard  # noqa: E402

scorecard.ROOT = Path(r"C:\Users\bagma\dv-v1\wt\Q1S")

if __name__ == "__main__":
    out = Path(sys.argv[1]).resolve()
    engines = list(scorecard.fixtures.ENGINES) if sys.argv[2] == "all" else sys.argv[2].split(",")
    kinds = list(scorecard.fixtures.KINDS) if sys.argv[3] == "all" else sys.argv[3].split(",")
    scorecard.render_all(out, engines, kinds)
