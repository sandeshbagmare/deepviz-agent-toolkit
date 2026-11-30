# r3-release notes

Owner: agent r3-release (CI, packaging, docs, examples, scripts, release tests).

## Bugs found in files I do not own

- https://github.com/sandeshbagmare/deepviz-agent-toolkit/issues/60:
  `deepviz/__init__.py` does not export `read_prompt`, `render`, `create_tools` or
  `__version__`. `tests/test_packaging_regressions.py` marks the two dependent tests
  `xfail(strict=True)` only while `def read_prompt` is absent from `__init__.py`, so
  they run normally as soon as the API lands.
  Closed by r2 (6c862aae); the xfail conditions are now false, so those tests run.

## Environment caveat

- In the shared `.venv`, `deepviz.__version__` reports `0.1.0` from a stale installed
  distribution's metadata even with `PYTHONPATH` pointing at a 1.0.0 checkout. A fresh install
  reports `1.0.0`. Not a product bug.

- https://github.com/sandeshbagmare/deepviz-agent-toolkit/issues/72: `python/deepviz/tests/test_n09_static_semantics.py`'s`
  `svg_text()` uses `itertext()`, which skips XML comments on Python 3.13+, so the Matplotlib
  title oracle fails on 3.13 (14 tests, CI run 46496189877). My `tests/test_acceptance_matrix.py`
  had the same oracle bug; fixed in 43e3b2df.

## CI state

- Run 46496189877 on `afda67c9`: every job green except Python 3.13 (204 failures, all the
  comment-text oracle above: 190 in my acceptance matrix, now fixed, and 14 in #72). Scale evidence
  through 10M rows, agents consumer, release evidence (browser) and npm jobs passed.

## Not ported, on purpose

- `.github/workflows/evidence.yml` and `.github/tests/test_verification.py` from release/candidate:
  they enforce the PR evidence policy (reviewer/tester tables), which the owner suspended for direct
  pushes to `main`. `scripts/verify_evidence.py` is ported so the gate can be re-enabled.
