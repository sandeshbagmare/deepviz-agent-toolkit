# r4-branches notes: findings in files r4 does not own

- #70 (r3-release, `.github/**`): main has no npm CI workflow. `packages/deepviz/test/test_r40_foundation.test.mjs` skips its CI check until `.github/workflows/npm-foundation.yml` exists. Source: `git show tags/archive/agents/r52-15-svg-density:.github/workflows/npm-foundation.yml`.
- #67 (r1-render, `engines.py`): AntV legend length line from `fix/r45-17-antv-subnormal` is not on main; `test_r45_antv_subnormal_heatmap.py` xfails `constant-subnormal` for the matching symptom.
- #71 (r1-render, `tests/browser/`): `tests/browser/r34-svg-density-compatible.mjs` from `fix/r34-12-svg-density-compatible` is not on main.
- #61, #62, #63, #64: remaining unported code on `release/candidate` and `feat/r34-python-data-foundation`, split by owner.

Branch audit and cleanup log: `docs/branch-audit/README.md`. TypeScript handoff: `docs/qa/handoff-typescript.md`.
