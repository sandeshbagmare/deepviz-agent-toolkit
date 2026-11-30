# r4b-release notes

Owner: agent r4b-release (CI, packaging, docs, examples, scripts, release tests, branch/PR management).

## Dependency PRs
- #59 (plotly `<8`): applied on main in b29a64f7. Local check with plotly 7.2.0 against main:
  `pytest -m "not scale" -k plotly` 271 passed, 6 skipped. The PR's own CI also passed the
  3.11/3.12/3.13 test jobs with plotly 7.2.0. PR closed, branch deleted.
- #58 (mcp `<3`): not applied. mcp 2.3.0 removes `mcp.server.fastmcp.FastMCP` and renames
  content-model fields to snake_case; mypy fails in `mcp_server.py` (PR CI run 46485115192).
  PR closed, branch deleted; follow-up issue #73 for the mcp_server owner.

## CI
- fee759a9: `python-release.yml` no longer cancels in-progress runs on `main` pushes (PR runs
  are still cancelled). Before this, most main runs were cancelled by the next push and never
  reached a verdict.
- Run 46501741628 on fee759a9: all 9 jobs green (Python 3.11/3.12/3.13, agents consumer,
  scale evidence through 10M rows, release evidence, npm job, release-input gate).

## #63 / #64 disposition
- #63 closed: every item was already ported by r3-release except the PR evidence gate
  (`evidence.yml`, `.github/tests/test_verification.py`), which is deliberately not ported while
  the owner has suspended PRs.
- #64 (release part): `python-data-foundation.yml` is redundant with `python-release.yml`;
  `tests/test_r34_offline_wheel.py` asserts the old narrow 3-module wheel and conflicts with
  main; its valid checks already exist in `tests/test_release_package.py`. The 7
  `test_r34_packaged_dashboard_contract.py` cases pass on main and are covered by
  `tests/fixtures/schema-parity.json`. Commented on #64; r1/r2 parts remain with their owners.

## Issues
- Commented on #1-#27 and #29 with where each capability lives on main and that QA is pending.
  #28 was already closed (not planned); added the superseded reason.
