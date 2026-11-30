# Remote branch audit vs `main`

Initial audit: origin/main d32530be (pushed in dc836dc3). Final re-audit below.

Agent: r4-branches. Audited against `origin/main` at `2438db3e12645d2252ff08756be4b37f251d46db`. Branches audited: 87 remote branches (excluding `main`).

Counts: EVIDENCE-DOCS-ONLY 10, FULLY-ON-MAIN 11, HAS-UNPORTED-CODE 6, SUPERSEDED 60.

## Method

Product paths: `python/`, `packages/`, `tests/`, `scripts/`, `schemas/`, `examples/`, `.github/`, plus root `package.json`, `package-lock.json`, `pyproject.toml`, `tsconfig*.json`.

1. `git rev-list --count origin/main..<branch>` gives commits not on main (`ahead`).
2. Product files the branch changed since its merge base with main that still differ from main (`git diff --name-only origin/main <branch>`).
3. For each such file, added lines (`git diff -U0 <merge-base> <branch>`) that do not appear anywhere in main's copy of the file are counted as "unported lines". This is a heuristic; it separates stale copies of code main already has from code main lacks.
4. Most `agents/r10-*`, `agents/r11-*`, `fix/r*` branches descend from `release/candidate` (RC). For those, only product files changed beyond RC were judged (`git diff <merge-base RC> <branch>`), because RC itself is tracked as one HAS-UNPORTED branch.
5. Manual judgement on top: early Nov-26 branches whose files exist in a later form on RC are SUPERSEDED (RC carries them). `tests/rNN_probes/roleNN/**` files are per-session agent QA probes from the coordination rounds, not product tests; branches whose only extra content is probes are SUPERSEDED and archived as tags so nothing is lost.

Classes: FULLY-ON-MAIN (nothing product-relevant missing from main), SUPERSEDED (main or another kept branch carries a newer/identical version), HAS-UNPORTED-CODE (keep until ported; owner listed), EVIDENCE-DOCS-ONLY (no product-path changes).

Owners: r1-render (Python engines/render/normalize, renderer tests), r2-agents (tools/MCP/CLI/models/security), r3-release (packaging/CI/docs/examples/scale scripts), r4-branches (TypeScript `packages/**`, npm root).

## Port issues

Open (code still not on main; branch kept):
- #61 release/candidate: renderer/normalizer deltas and Python acceptance/parity/portability tests (r1)
- #62 release/candidate: tools/MCP/CLI deltas, schema-parity fixture (r2)
- #63 release/candidate: CI workflows, examples, verification scripts (r3)
- #64 feat/r34-python-data-foundation: packaged schema/prompt resources and r34 tests (r1/r2/r3)
- #67 fix/r45-17-antv-subnormal: one engines.py AntV legend-length line; matching xfail on main (r1)
- #71 fix/r34-12-svg-density-compatible: tests/browser/r34-svg-density-compatible.mjs (r1)
- #70 main has no npm CI workflow for the TS SDK (r3; bug)

Closed after re-audit, with test evidence in the issue: #65 (fix/r41-callback-admission), #66 (agents/r11-10-strict-mcp-boundaries), #68 (fix/r27-plotly-literal-text), #69 (agents/r52-06-tiles-fix-...).
## Branch table


### HAS-UNPORTED-CODE (6)

| branch | tip | ahead of main | last commit | owner | notes |
|---|---|---|---|---|---|
| `dependabot/pip/mcp-gte-1.12-and-lt-3` | `0822932510` | 1 | 2026-11-30 | r3 | Dependabot PR #58: pyproject mcp range bump |
| `dependabot/pip/plotly-gte-6-and-lt-8` | `0f10f7aa22` | 1 | 2026-11-30 | r3 | Dependabot PR #59: pyproject plotly range bump |
| `feat/r34-python-data-foundation` | `7211db986f` | 7 | 2026-11-27 | r1,r2,r3 | packaged schema/prompt resources, r34 tests, workflow. #64 |
| `fix/r34-12-svg-density-compatible` | `00c3e631d8` | 92 | 2026-11-27 | r1 | TS part on main; tests/browser/r34-svg-density-compatible.mjs not on main (#71) |
| `fix/r45-17-antv-subnormal` | `4429f05216` | 92 | 2026-11-27 | r1 | tests ported; one engines.py legend-length line not on main and matching xfail in test_r45_antv_subnormal_heatmap.py (#67) |
| `release/candidate` | `62344d85f5` | 96 | 2026-11-27 | r1,r2,r3 | still unported: CI workflows/examples/scripts (#63), engines/normalize/render deltas + acceptance/parity/portability tests (#61), tools/mcp/cli deltas + schema-parity fixture (#62). TS part superseded by main |

### SUPERSEDED (60)

| branch | tip | ahead of main | last commit | owner | notes |
|---|---|---|---|---|---|
| `agents/r10-01-correctness-regressions` | `fbaddade87` | 101 | 2026-11-28 |  | release/candidate lineage, behind RC; only agent QA probe scripts (tests/rNN_probes/**) or nothing beyond RC |
| `agents/r10-02-security-boundaries` | `1722bc3d5a` | 96 | 2026-11-27 |  | release/candidate lineage, behind RC; only agent QA probe scripts (tests/rNN_probes/**) or nothing beyond RC |
| `agents/r10-03-echarts-numeric-x` | `a8db90eb4e` | 96 | 2026-11-27 |  | release/candidate lineage, behind RC; only agent QA probe scripts (tests/rNN_probes/**) or nothing beyond RC |
| `agents/r10-04-utf8-field-envelope` | `b45a756990` | 97 | 2026-11-27 |  | release/candidate lineage, behind RC; only agent QA probe scripts (tests/rNN_probes/**) or nothing beyond RC |
| `agents/r10-05-inspector-claim-retest` | `d4e51bebdd` | 104 | 2026-11-28 |  | release/candidate lineage, behind RC; only agent QA probe scripts (tests/rNN_probes/**) or nothing beyond RC |
| `agents/r10-06-native-kind-browser` | `7a400c05dc` | 97 | 2026-11-27 |  | release/candidate lineage, behind RC; only agent QA probe scripts (tests/rNN_probes/**) or nothing beyond RC |
| `agents/r10-07-python-clean-distribution` | `d78eaaf677` | 89 | 2026-11-27 |  | release/candidate lineage, behind RC; only agent QA probe scripts (tests/rNN_probes/**) or nothing beyond RC |
| `agents/r10-08-npm-packed-consumer` | `b0b0a864b4` | 88 | 2026-11-27 |  | release/candidate lineage, behind RC; only agent QA probe scripts (tests/rNN_probes/**) or nothing beyond RC |
| `agents/r10-09-helper-null-fix` | `c19606daec` | 98 | 2026-11-28 |  | TS SDK landed on main in b924108e from agents/r52-15-svg-density; remaining lines are older TS versions; rest is tests/rNN_probes |
| `agents/r10-10-stdio-artifact-lifecycle` | `91d62f4218` | 88 | 2026-11-27 |  | release/candidate lineage, behind RC; only agent QA probe scripts (tests/rNN_probes/**) or nothing beyond RC |
| `agents/r10-11-python-scale-envelope` | `8aadc163d7` | 98 | 2026-11-28 |  | release/candidate lineage, behind RC; only agent QA probe scripts (tests/rNN_probes/**) or nothing beyond RC |
| `agents/r10-12-typescript-scale-envelope` | `a506c1b861` | 88 | 2026-11-27 |  | release/candidate lineage, behind RC; only agent QA probe scripts (tests/rNN_probes/**) or nothing beyond RC |
| `agents/r10-13-ci-negative-controls` | `8a0bd547ba` | 99 | 2026-11-28 |  | release/candidate lineage, behind RC; only agent QA probe scripts (tests/rNN_probes/**) or nothing beyond RC |
| `agents/r10-14-assets-offline-provenance` | `c84d3aa92b` | 102 | 2026-11-28 |  | release/candidate lineage, behind RC; only agent QA probe scripts (tests/rNN_probes/**) or nothing beyond RC |
| `agents/r10-15-owned-input-cleanup` | `8f45bbed14` | 95 | 2026-11-27 |  | release/candidate lineage, behind RC; only agent QA probe scripts (tests/rNN_probes/**) or nothing beyond RC |
| `agents/r10-16-finite-overflow-fix` | `673d5f3b07` | 89 | 2026-11-27 |  | release/candidate lineage, behind RC; only agent QA probe scripts (tests/rNN_probes/**) or nothing beyond RC |
| `agents/r10-17-vega-visible-title` | `a3990921eb` | 96 | 2026-11-27 |  | release/candidate lineage, behind RC; only agent QA probe scripts (tests/rNN_probes/**) or nothing beyond RC |
| `agents/r10-18-docs-prompts-claims` | `72580477b1` | 88 | 2026-11-27 |  | release/candidate lineage, behind RC; only agent QA probe scripts (tests/rNN_probes/**) or nothing beyond RC |
| `agents/r10-19-real-backlog-commits` | `a2ec3eef1b` | 97 | 2026-11-27 |  | release/candidate lineage, behind RC; only agent QA probe scripts (tests/rNN_probes/**) or nothing beyond RC |
| `agents/r10-20-plotly-literal-labels` | `35437d1da7` | 98 | 2026-11-27 |  | release/candidate lineage, behind RC; only agent QA probe scripts (tests/rNN_probes/**) or nothing beyond RC |
| `agents/r10-21-recovery-git-bootstrap` | `0277f5e3f3` | 108 | 2026-11-28 |  | release/candidate lineage, behind RC; only agent QA probe scripts (tests/rNN_probes/**) or nothing beyond RC |
| `agents/r10-root-coordination` | `b4bfaf34d5` | 90 | 2026-11-27 |  | release/candidate lineage, behind RC; only agent QA probe scripts (tests/rNN_probes/**) or nothing beyond RC |
| `agents/r11-08-npm-prompts` | `3ba0c3d9a1` | 92 | 2026-11-27 |  | release/candidate lineage, behind RC; only agent QA probe scripts (tests/rNN_probes/**) or nothing beyond RC |
| `agents/r11-10-strict-mcp-boundaries` | `45781e3ff0` | 98 | 2026-11-28 |  | test_r11_* on main and passing; rest is tests/rNN_probes (#66) |
| `agents/r11-12-svg-tick-margin` | `fb5ca38ac2` | 92 | 2026-11-27 |  | TS SDK landed on main in b924108e from agents/r52-15-svg-density; remaining lines are older TS versions |
| `agents/r22-07-count-readiness` | `fdf5069f83` | 93 | 2026-11-27 |  | release/candidate lineage, behind RC; only agent QA probe scripts (tests/rNN_probes/**) or nothing beyond RC |
| `agents/r25-18-plotly-literal-proposal` | `ab150c6b11` | 92 | 2026-11-27 |  | release/candidate lineage, behind RC; only agent QA probe scripts (tests/rNN_probes/**) or nothing beyond RC |
| `agents/r38-18-antv-source-review` | `fba33f3b22` | 92 | 2026-11-27 |  | same content as fix/r20-antv-color-scale; covered by fix/r45-17-antv-subnormal |
| `agents/r45-04-private-numeric-accounting` | `96b819aee5` | 96 | 2026-11-27 |  | Python and TS (b924108e) parts on main |
| `agents/r52-06-tiles-fix-ses_de56782fbffdVfBNQu0BxwziM4` | `1edef001b1` | 97 | 2026-11-28 |  | test_r52_tiles.py on main and passing (#69) |
| `agents/r52-15-svg-density` | `0bea913326` | 4 | 2026-11-28 |  | TS SDK base; landed on main in b924108e |
| `feat/hardening` | `e44f667ed4` | 4 | 2026-11-26 |  | early Nov-26 branch; every unported file exists in a later form on release/candidate (tracked by #61-#63) |
| `feat/ingestion` | `6c412e0f6b` | 2 | 2026-11-26 |  | early Nov-26 branch; every unported file exists in a later form on release/candidate (tracked by #61-#63) |
| `feat/integrations` | `6731720cfc` | 1 | 2026-11-26 |  | early Nov-26 branch; every unported file exists in a later form on release/candidate (tracked by #61-#63) |
| `feat/r40-npm-foundation` | `ddd6ad527a` | 4 | 2026-11-28 |  | TS SDK landed on main in b924108e from agents/r52-15-svg-density; remaining lines are older TS versions |
| `feat/renderers` | `420a956788` | 2 | 2026-11-27 |  | early Nov-26 branch; every unported file exists in a later form on release/candidate (tracked by #61-#63) |
| `feat/typescript` | `dea1e6eaf0` | 4 | 2026-11-27 |  | TS SDK landed on main in b924108e from agents/r52-15-svg-density; remaining lines are older TS versions |
| `fix/r12-dense-table-budget` | `d5b68c4704` | 90 | 2026-11-27 |  | release/candidate lineage, behind RC; only agent QA probe scripts (tests/rNN_probes/**) or nothing beyond RC |
| `fix/r14-helper-null` | `59a30a55f2` | 91 | 2026-11-27 |  | TS SDK landed on main in b924108e from agents/r52-15-svg-density; remaining lines are older TS versions |
| `fix/r14-mcp-json-budget` | `e47f8701ad` | 93 | 2026-11-27 |  | ancestor of fix/r41-callback-admission (identical files) |
| `fix/r17-normalizer-boundaries` | `bbd8bf3ae1` | 96 | 2026-11-27 |  | Python and TS (b924108e) parts on main |
| `fix/r20-antv-color-scale` | `b45d659099` | 92 | 2026-11-27 |  | files identical in fix/r45-17-antv-subnormal; engines lines already on main |
| `fix/r23-count-channel` | `2f59332d3a` | 94 | 2026-11-27 |  | count-channel engines/test lines already on main (test_r23_count_channel.py) |
| `fix/r23-svg-finite-density` | `d01742dd28` | 93 | 2026-11-27 |  | TS SDK landed on main in b924108e from agents/r52-15-svg-density; remaining lines are older TS versions; 4 dense-label rejection tests conflict with R52 label policy (docs/qa/handoff-typescript.md) |
| `fix/r27-plotly-literal-text` | `fb0d22e13b` | 94 | 2026-11-27 |  | test_r27_plotly_literal.py on main and passing; main implements literal text differently (#68) |
| `fix/r41-callback-admission` | `a8afac4bf7` | 97 | 2026-11-28 |  | callback admission + r14/r41/r50 tests on main (213 passed with r11/r52 tests); residual diffs are comments/refactor (#65) |
| `perf/verification` | `06c0490046` | 3 | 2026-11-26 |  | early Nov-26 branch; every unported file exists in a later form on release/candidate (tracked by #61-#63) |
| `release/v1/w1-python-normalization` | `7296d67210` | 5 | 2026-11-28 |  | PR #40; main's normalize.py is the newer rebased version (28 stale lines) |
| `release/v1/w1-python-normalization-rebased` | `65b6e84ec6` | 12 | 2026-11-28 |  | only diff is an older __init__.py; main's lazy-export __init__.py is newer |
| `release/v1/w1-python-scale` | `49431aced2` | 6 | 2026-11-28 |  | PR #41; main's verify_python_scale.py is stricter (exact sums, -O guard) |
| `review/r35-12-count-source` | `078c5f3bf4` | 93 | 2026-11-27 |  | same as fix/r23-count-channel; on main |
| `test/acceptance` | `e6a8a8c212` | 2 | 2026-11-26 |  | early Nov-26 branch; every unported file exists in a later form on release/candidate (tracked by #61-#63) |
| `test/aggregation-semantics` | `5f7ab4cf0e` | 3 | 2026-11-26 |  | early Nov-26 branch; every unported file exists in a later form on release/candidate (tracked by #61-#63) |
| `test/backend-antv` | `c799dc5e3a` | 3 | 2026-11-26 |  | early Nov-26 branch; every unported file exists in a later form on release/candidate (tracked by #61-#63) |
| `test/backend-plotly` | `e9f49fbb53` | 3 | 2026-11-26 |  | early Nov-26 branch; every unported file exists in a later form on release/candidate (tracked by #61-#63) |
| `test/backend-vega` | `af348c8b29` | 3 | 2026-11-26 |  | early Nov-26 branch; every unported file exists in a later form on release/candidate (tracked by #61-#63) |
| `test/browser` | `89c0207b6f` | 3 | 2026-11-26 |  | early Nov-26 branch; every unported file exists in a later form on release/candidate (tracked by #61-#63) |
| `test/mcp-transport` | `f1e71035b1` | 3 | 2026-11-26 |  | early Nov-26 branch; every unported file exists in a later form on release/candidate (tracked by #61-#63) |
| `test/portability` | `146f027632` | 3 | 2026-11-26 |  | early Nov-26 branch; every unported file exists in a later form on release/candidate (tracked by #61-#63) |
| `test/schema-parity` | `9b315d57ac` | 3 | 2026-11-26 |  | early Nov-26 branch; every unported file exists in a later form on release/candidate (tracked by #61-#63) |

### EVIDENCE-DOCS-ONLY (10)

| branch | tip | ahead of main | last commit | owner | notes |
|---|---|---|---|---|---|
| `docs/process` | `900a9583ea` | 2 | 2026-11-26 |  | no product-path changes (docs/coordination/context/evidence only) |
| `docs/research` | `0aef12464a` | 1 | 2026-11-26 |  | no product-path changes (docs/coordination/context/evidence only) |
| `plan-change/new03a-repair-1100` | `ed0fab7d47` | 1 | 2026-11-29 |  | no product-path changes (docs/coordination/context/evidence only) |
| `plan/release-0.1.0-owner-decisions` | `870c556d9a` | 6 | 2026-11-28 |  | no product-path changes (docs/coordination/context/evidence only) |
| `plan/release-0.1.0-renderer-split` | `17ffae5001` | 5 | 2026-11-28 |  | no product-path changes (docs/coordination/context/evidence only) |
| `prep/resume-new03a-c3-six-finding-cap-main928f88a6` | `4d57015fd5` | 1 | 2026-11-30 |  | no product-path changes (docs/coordination/context/evidence only) |
| `prep/resume-new03a-late-alias-context-main0579` | `77aec1a488` | 1 | 2026-11-30 |  | no product-path changes (docs/coordination/context/evidence only) |
| `prep/resume-new03a-replay-split-31c` | `3cae7ae7fd` | 2 | 2026-11-29 |  | no product-path changes (docs/coordination/context/evidence only) |
| `release/v1/wave1-status-main2c` | `ae9a28dff0` | 2 | 2026-11-29 |  | no product-path changes (docs/coordination/context/evidence only) |
| `status/release-0.1.0-wave1-20eb01b6` | `bdf74bee32` | 17 | 2026-11-29 |  | no product-path changes (docs/coordination/context/evidence only) |

### FULLY-ON-MAIN (11)

| branch | tip | ahead of main | last commit | owner | notes |
|---|---|---|---|---|---|
| `docs/engineering-management` | `48507b76b6` | 3 | 2026-11-26 |  | every product file identical on main |
| `fix/r22-strict-numeric-contract` | `bff9384d1e` | 0 | 2026-11-27 |  | no commits beyond main |
| `fix/r42-dashboard-schema-parity` | `dd1c408009` | 0 | 2026-11-27 |  | no commits beyond main |
| `prep/resume-new02-main7186` | `4f293f2db9` | 1 | 2026-11-29 |  | every product file identical on main |
| `release/v1/w2-python-renderers-a` | `79bbb12a39` | 0 | 2026-11-28 |  | no commits beyond main |
| `release/v1/w2-python-renderers-b` | `4f59c12ad2` | 0 | 2026-11-28 |  | no commits beyond main |
| `release/v1/w3-python-mcp-cli` | `5df41ff5eb` | 0 | 2026-11-28 |  | no commits beyond main |
| `release/v1/w3-python-tools` | `42c71b05ea` | 0 | 2026-11-28 |  | no commits beyond main |
| `release/v1/w5-python-ci` | `0396ad2154` | 0 | 2026-11-28 |  | no commits beyond main |
| `release/v1/w5-python-package` | `8459f93d1b` | 0 | 2026-11-28 |  | no commits beyond main |
| `test/graphql-contract` | `429890b45b` | 3 | 2026-11-26 |  | every product file identical on main |

## TypeScript SDK

`@deepviz/agent-toolkit` 1.0.0 (`packages/deepviz`) landed on main in `b924108e` and `2438db3e`, based on `agents/r52-15-svg-density`, the most complete of the nine candidates. Every other candidate's extra `packages/` lines were older versions of the same code or benchmark evidence. The package schema is synced from main's `schemas/chart-spec.schema.json` at build time. Results: `npm test` 441 tests, 440 pass, 0 fail, 1 skipped (npm CI workflow missing, #70). Full details, including the commands run and the dropped tests: `docs/qa/handoff-typescript.md`.


## Cleanup

Run after re-fetch and re-audit against `origin/main` `129b59986bd2ddc8cc51b10c763e45bc452593d6`. For each deleted branch: tip SHA re-checked against the audit, open PR closed, `git push origin <sha>:refs/tags/archive/<branch>` pushed and read back with `git ls-remote`, then `git push origin --delete <branch>`. Local branches and worktrees were not touched.

Deleted 81 remote branches (all archived). Kept 6 plus `main`. PRs closed: #40 (`release/v1/w1-python-normalization`), #41 (`release/v1/w1-python-scale`).

Restore any branch with `git push origin refs/tags/archive/<branch>:refs/heads/<branch>`.

### Kept

| branch | class | reason |
|---|---|---|
| `dependabot/pip/mcp-gte-1.12-and-lt-3` | HAS-UNPORTED-CODE | Dependabot PR #58: pyproject mcp range bump |
| `dependabot/pip/plotly-gte-6-and-lt-8` | HAS-UNPORTED-CODE | Dependabot PR #59: pyproject plotly range bump |
| `feat/r34-python-data-foundation` | HAS-UNPORTED-CODE | packaged schema/prompt resources, r34 tests, workflow. #64 |
| `fix/r34-12-svg-density-compatible` | HAS-UNPORTED-CODE | TS part on main; tests/browser/r34-svg-density-compatible.mjs not on main (#71) |
| `fix/r45-17-antv-subnormal` | HAS-UNPORTED-CODE | tests ported; one engines.py legend-length line not on main and matching xfail in test_r45_antv_subnormal_heatmap.py (#67) |
| `release/candidate` | HAS-UNPORTED-CODE | still unported: CI workflows/examples/scripts (#63), engines/normalize/render deltas + acceptance/parity/portability tests (#61), tools/mcp/cli deltas + schema-parity fixture (#62). TS part superseded by main |

### Deleted (archived as `tags/archive/<branch>`)

| branch | archived SHA | class |
|---|---|---|
| `agents/r10-01-correctness-regressions` | `fbaddade87` | SUPERSEDED |
| `agents/r10-02-security-boundaries` | `1722bc3d5a` | SUPERSEDED |
| `agents/r10-03-echarts-numeric-x` | `a8db90eb4e` | SUPERSEDED |
| `agents/r10-04-utf8-field-envelope` | `b45a756990` | SUPERSEDED |
| `agents/r10-05-inspector-claim-retest` | `d4e51bebdd` | SUPERSEDED |
| `agents/r10-06-native-kind-browser` | `7a400c05dc` | SUPERSEDED |
| `agents/r10-07-python-clean-distribution` | `d78eaaf677` | SUPERSEDED |
| `agents/r10-08-npm-packed-consumer` | `b0b0a864b4` | SUPERSEDED |
| `agents/r10-09-helper-null-fix` | `c19606daec` | SUPERSEDED |
| `agents/r10-10-stdio-artifact-lifecycle` | `91d62f4218` | SUPERSEDED |
| `agents/r10-11-python-scale-envelope` | `8aadc163d7` | SUPERSEDED |
| `agents/r10-12-typescript-scale-envelope` | `a506c1b861` | SUPERSEDED |
| `agents/r10-13-ci-negative-controls` | `8a0bd547ba` | SUPERSEDED |
| `agents/r10-14-assets-offline-provenance` | `c84d3aa92b` | SUPERSEDED |
| `agents/r10-15-owned-input-cleanup` | `8f45bbed14` | SUPERSEDED |
| `agents/r10-16-finite-overflow-fix` | `673d5f3b07` | SUPERSEDED |
| `agents/r10-17-vega-visible-title` | `a3990921eb` | SUPERSEDED |
| `agents/r10-18-docs-prompts-claims` | `72580477b1` | SUPERSEDED |
| `agents/r10-19-real-backlog-commits` | `a2ec3eef1b` | SUPERSEDED |
| `agents/r10-20-plotly-literal-labels` | `35437d1da7` | SUPERSEDED |
| `agents/r10-21-recovery-git-bootstrap` | `0277f5e3f3` | SUPERSEDED |
| `agents/r10-root-coordination` | `b4bfaf34d5` | SUPERSEDED |
| `agents/r11-08-npm-prompts` | `3ba0c3d9a1` | SUPERSEDED |
| `agents/r11-10-strict-mcp-boundaries` | `45781e3ff0` | SUPERSEDED |
| `agents/r11-12-svg-tick-margin` | `fb5ca38ac2` | SUPERSEDED |
| `agents/r22-07-count-readiness` | `fdf5069f83` | SUPERSEDED |
| `agents/r25-18-plotly-literal-proposal` | `ab150c6b11` | SUPERSEDED |
| `agents/r38-18-antv-source-review` | `fba33f3b22` | SUPERSEDED |
| `agents/r45-04-private-numeric-accounting` | `96b819aee5` | SUPERSEDED |
| `agents/r52-06-tiles-fix-ses_de56782fbffdVfBNQu0BxwziM4` | `1edef001b1` | SUPERSEDED |
| `agents/r52-15-svg-density` | `0bea913326` | SUPERSEDED |
| `docs/engineering-management` | `48507b76b6` | FULLY-ON-MAIN |
| `docs/process` | `900a9583ea` | EVIDENCE-DOCS-ONLY |
| `docs/research` | `0aef12464a` | EVIDENCE-DOCS-ONLY |
| `feat/hardening` | `e44f667ed4` | SUPERSEDED |
| `feat/ingestion` | `6c412e0f6b` | SUPERSEDED |
| `feat/integrations` | `6731720cfc` | SUPERSEDED |
| `feat/r40-npm-foundation` | `ddd6ad527a` | SUPERSEDED |
| `feat/renderers` | `420a956788` | SUPERSEDED |
| `feat/typescript` | `dea1e6eaf0` | SUPERSEDED |
| `fix/r12-dense-table-budget` | `d5b68c4704` | SUPERSEDED |
| `fix/r14-helper-null` | `59a30a55f2` | SUPERSEDED |
| `fix/r14-mcp-json-budget` | `e47f8701ad` | SUPERSEDED |
| `fix/r17-normalizer-boundaries` | `bbd8bf3ae1` | SUPERSEDED |
| `fix/r20-antv-color-scale` | `b45d659099` | SUPERSEDED |
| `fix/r22-strict-numeric-contract` | `bff9384d1e` | FULLY-ON-MAIN |
| `fix/r23-count-channel` | `2f59332d3a` | SUPERSEDED |
| `fix/r23-svg-finite-density` | `d01742dd28` | SUPERSEDED |
| `fix/r27-plotly-literal-text` | `fb0d22e13b` | SUPERSEDED |
| `fix/r41-callback-admission` | `a8afac4bf7` | SUPERSEDED |
| `fix/r42-dashboard-schema-parity` | `dd1c408009` | FULLY-ON-MAIN |
| `perf/verification` | `06c0490046` | SUPERSEDED |
| `plan-change/new03a-repair-1100` | `ed0fab7d47` | EVIDENCE-DOCS-ONLY |
| `plan/release-0.1.0-owner-decisions` | `870c556d9a` | EVIDENCE-DOCS-ONLY |
| `plan/release-0.1.0-renderer-split` | `17ffae5001` | EVIDENCE-DOCS-ONLY |
| `prep/resume-new02-main7186` | `4f293f2db9` | FULLY-ON-MAIN |
| `prep/resume-new03a-c3-six-finding-cap-main928f88a6` | `4d57015fd5` | EVIDENCE-DOCS-ONLY |
| `prep/resume-new03a-late-alias-context-main0579` | `77aec1a488` | EVIDENCE-DOCS-ONLY |
| `prep/resume-new03a-replay-split-31c` | `3cae7ae7fd` | EVIDENCE-DOCS-ONLY |
| `release/v1/w1-python-normalization` | `7296d67210` | SUPERSEDED |
| `release/v1/w1-python-normalization-rebased` | `65b6e84ec6` | SUPERSEDED |
| `release/v1/w1-python-scale` | `49431aced2` | SUPERSEDED |
| `release/v1/w2-python-renderers-a` | `79bbb12a39` | FULLY-ON-MAIN |
| `release/v1/w2-python-renderers-b` | `4f59c12ad2` | FULLY-ON-MAIN |
| `release/v1/w3-python-mcp-cli` | `5df41ff5eb` | FULLY-ON-MAIN |
| `release/v1/w3-python-tools` | `42c71b05ea` | FULLY-ON-MAIN |
| `release/v1/w5-python-ci` | `0396ad2154` | FULLY-ON-MAIN |
| `release/v1/w5-python-package` | `8459f93d1b` | FULLY-ON-MAIN |
| `release/v1/wave1-status-main2c` | `ae9a28dff0` | EVIDENCE-DOCS-ONLY |
| `review/r35-12-count-source` | `078c5f3bf4` | SUPERSEDED |
| `status/release-0.1.0-wave1-20eb01b6` | `bdf74bee32` | EVIDENCE-DOCS-ONLY |
| `test/acceptance` | `e6a8a8c212` | SUPERSEDED |
| `test/aggregation-semantics` | `5f7ab4cf0e` | SUPERSEDED |
| `test/backend-antv` | `c799dc5e3a` | SUPERSEDED |
| `test/backend-plotly` | `e9f49fbb53` | SUPERSEDED |
| `test/backend-vega` | `af348c8b29` | SUPERSEDED |
| `test/browser` | `89c0207b6f` | SUPERSEDED |
| `test/graphql-contract` | `429890b45b` | FULLY-ON-MAIN |
| `test/mcp-transport` | `f1e71035b1` | SUPERSEDED |
| `test/portability` | `146f027632` | SUPERSEDED |
| `test/schema-parity` | `9b315d57ac` | SUPERSEDED |

