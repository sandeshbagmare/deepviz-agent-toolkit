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
