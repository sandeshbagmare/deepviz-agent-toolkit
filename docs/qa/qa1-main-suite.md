# qa1-main-suite: full test run on main

- Tested SHA: `1905f8f2d83ad6a5c3cf22ed96ec1100897c5da0` (origin/main, "fix(render): matplotlib/vega bars and finite ticks ... (#75)")
- Host: Windows, Python venv `.venv` of the main clone, PYTHONPATH = worktree `python/deepviz/src` (verified `deepviz.__file__` is in the worktree). No Playwright, no symlink privilege.

## Commands and results
| Command | Result |
|---|---|
| `ruff check .` | All checks passed |
| `mypy` | Success: no issues found in 9 source files |
| `python -m pytest -q -p no:cacheprovider -m "not scale" -rfEs` (run after the TS build) | **3869 passed, 0 failed, 0 errors, 0 xfailed, 28 skipped, 9 deselected** (564 s) |
| `npm ci` | exit 0, 0 vulnerabilities |
| `npm run build` | exit 0 |
| `npm run typecheck` | exit 0 |
| `npm test` | **446 pass, 0 fail, 0 skipped, 0 todo** |

## Skips (not passes)
- 26 skipped: Chromium acceptance tests (`test_browser_acceptance.py` 23, `test_render.py:432` 3). They need `DEEPVIZ_BROWSER_TESTS=1` plus Python Playwright. Playwright is not installed here, so the browser-rendered behaviour was NOT verified in this run.
- 2 skipped: symlink tests (`test_mcp_transport.py:172`, `test_n17_boundaries.py:133`), WinError 1314 (no symlink privilege). Environment; symlink escape behaviour NOT verified on this host.
- 9 deselected: `scale` marker, by request.

## Failures
None on main. Warnings only: matplotlib missing CJK/emoji glyphs in DejaVu Sans (test_mcp_cli failed-render test); cosmetic.

## Test-only environment fix
With `DEEPVIZ_BROWSER_TESTS=1` and no Playwright, the `browser` fixture in `python/deepviz/tests/test_browser_acceptance.py` raised ModuleNotFoundError, giving 23 errors instead of skips (`test_render.py` already skipped in that case). Changed to `pytest.importorskip("playwright.sync_api", ...)`. With the fix: 23 skipped. Test file only, no product source changed. No issue filed (no product bug; no existing issue found).

## Issues filed
None.
