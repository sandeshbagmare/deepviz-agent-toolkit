# Remote branch audit vs `main`

Agent: r4-branches. Audited against `origin/main` at `895cb66e31f04b968f00baf63262945b87f19a24`. Branches audited: 87 remote branches (excluding `main`).

Counts: EVIDENCE-DOCS-ONLY 10, FULLY-ON-MAIN 12, HAS-UNPORTED-CODE 19, SUPERSEDED 46.

## Method

Product paths: `python/`, `packages/`, `tests/`, `scripts/`, `schemas/`, `examples/`, `.github/`, plus root `package.json`, `package-lock.json`, `pyproject.toml`, `tsconfig*.json`.

1. `git rev-list --count origin/main..<branch>` gives commits not on main (`ahead`).
2. Product files the branch changed since its merge base with main that still differ from main (`git diff --name-only origin/main <branch>`).
3. For each such file, added lines (`git diff -U0 <merge-base> <branch>`) that do not appear anywhere in main's copy of the file are counted as "unported lines". This is a heuristic; it separates stale copies of code main already has from code main lacks.
4. Most `agents/r10-*`, `agents/r11-*`, `fix/r*` branches descend from `release/candidate` (RC). For those, only product files changed beyond RC were judged (`git diff <merge-base RC> <branch>`), because RC itself is tracked as one HAS-UNPORTED branch.
5. Manual judgement on top: early Nov-26 branches whose files exist in a later form on RC are SUPERSEDED (RC carries them). `tests/rNN_probes/roleNN/**` files are per-session agent QA probes from the coordination rounds, not product tests; branches whose only extra content is probes are SUPERSEDED and archived as tags so nothing is lost.

Classes: FULLY-ON-MAIN (nothing product-relevant missing from main), SUPERSEDED (main or another kept branch carries a newer/identical version), HAS-UNPORTED-CODE (keep until ported; owner listed), EVIDENCE-DOCS-ONLY (no product-path changes).

Owners: r1-render (Python engines/render/normalize, renderer tests), r2-agents (tools/MCP/CLI/models/security), r3-release (packaging/CI/docs/examples/scale scripts), r4-branches (TypeScript `packages/**`, npm root).

## Port issues opened

- #61 release/candidate: renderer/normalizer deltas and Python acceptance tests (r1)
- #62 release/candidate: tools/MCP/CLI/models deltas and tests (r2)
- #63 release/candidate: CI workflows, examples, verification scripts (r3)
- #64 feat/r34-python-data-foundation: packaged resources and tests (r1/r2/r3)
- #65 fix/r41-callback-admission: MCP/tool JSON budget + callback admission (r2)
- #66 agents/r11-10-strict-mcp-boundaries: strict MCP tests (r2)
- #67 fix/r45-17-antv-subnormal: AntV heatmap color scale (r1)
- #68 fix/r27-plotly-literal-text: Plotly literal text (r1)
- #69 agents/r52-06-tiles-fix-...: treemap tiles test (r1)

## Branch table


### HAS-UNPORTED-CODE (19)

| branch | tip | ahead of main | last commit | owner | notes |
|---|---|---|---|---|---|
| `agents/r10-09-helper-null-fix` | `c19606daec` | 98 | 2026-11-28 | r4 | TypeScript SDK (r4); see TypeScript section |
| `agents/r11-10-strict-mcp-boundaries` | `45781e3ff0` | 98 | 2026-11-28 | r2 | r11 MCP budget/duplicate-JSON tests. #66 |
| `agents/r11-12-svg-tick-margin` | `fb5ca38ac2` | 92 | 2026-11-27 | r4 | TypeScript SDK (r4); see TypeScript section |
| `agents/r45-04-private-numeric-accounting` | `96b819aee5` | 96 | 2026-11-27 | r4 | Python part already on main; TS normalize.ts part pending (r4) |
| `agents/r52-06-tiles-fix-ses_de56782fbffdVfBNQu0BxwziM4` | `1edef001b1` | 97 | 2026-11-28 | r1 | treemap tiles test. #69 |
| `agents/r52-15-svg-density` | `0bea913326` | 4 | 2026-11-28 | r4 | TypeScript SDK (r4); see TypeScript section |
| `dependabot/pip/mcp-gte-1.12-and-lt-3` | `80c08efbe5` | 1 | 2026-11-30 | r3 | Dependabot PR #58: pyproject mcp range bump |
| `dependabot/pip/plotly-gte-6-and-lt-8` | `a90e2c3096` | 1 | 2026-11-30 | r3 | Dependabot PR #59: pyproject plotly range bump |
| `feat/r34-python-data-foundation` | `7211db986f` | 7 | 2026-11-27 | r1,r2,r3 | packaged schema/prompt resources, r34 tests, workflow. #64 |
| `feat/r40-npm-foundation` | `ddd6ad527a` | 4 | 2026-11-28 | r4 | TypeScript SDK (r4); see TypeScript section |
| `feat/typescript` | `dea1e6eaf0` | 4 | 2026-11-27 | r4 | TypeScript SDK (r4); see TypeScript section |
| `fix/r14-helper-null` | `59a30a55f2` | 91 | 2026-11-27 | r4 | TypeScript SDK (r4); see TypeScript section |
| `fix/r17-normalizer-boundaries` | `bbd8bf3ae1` | 96 | 2026-11-27 | r4 | Python part already on main; TS normalize.ts part pending (r4) |
| `fix/r23-svg-finite-density` | `d01742dd28` | 93 | 2026-11-27 | r4 | TypeScript SDK (r4); see TypeScript section |
| `fix/r27-plotly-literal-text` | `fb0d22e13b` | 94 | 2026-11-27 | r1 | Plotly literal text repair. #68 |
| `fix/r34-12-svg-density-compatible` | `00c3e631d8` | 92 | 2026-11-27 | r4 | TypeScript SDK (r4); see TypeScript section |
| `fix/r41-callback-admission` | `a8afac4bf7` | 97 | 2026-11-28 | r2 | MCP/tool JSON budget + callback admission. #65 (contains fix/r14-mcp-json-budget) |
| `fix/r45-17-antv-subnormal` | `4429f05216` | 92 | 2026-11-27 | r1 | AntV finite/subnormal heatmap color scale. #67 |
| `release/candidate` | `62344d85f5` | 96 | 2026-11-27 | r1,r2,r3,r4 | Integration branch holding most unported code. #61 (r1), #62 (r2), #63 (r3); packages/** + npm root = r4 |

### SUPERSEDED (46)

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
| `agents/r22-07-count-readiness` | `fdf5069f83` | 93 | 2026-11-27 |  | release/candidate lineage, behind RC; only agent QA probe scripts (tests/rNN_probes/**) or nothing beyond RC |
| `agents/r25-18-plotly-literal-proposal` | `ab150c6b11` | 92 | 2026-11-27 |  | release/candidate lineage, behind RC; only agent QA probe scripts (tests/rNN_probes/**) or nothing beyond RC |
| `agents/r38-18-antv-source-review` | `fba33f3b22` | 92 | 2026-11-27 |  | same content as fix/r20-antv-color-scale; covered by fix/r45-17-antv-subnormal |
| `feat/hardening` | `e44f667ed4` | 4 | 2026-11-26 |  | early Nov-26 branch; every unported file exists in a later form on release/candidate (tracked by #61-#63) |
| `feat/ingestion` | `6c412e0f6b` | 2 | 2026-11-26 |  | early Nov-26 branch; every unported file exists in a later form on release/candidate (tracked by #61-#63) |
| `feat/integrations` | `6731720cfc` | 1 | 2026-11-26 |  | early Nov-26 branch; every unported file exists in a later form on release/candidate (tracked by #61-#63) |
| `feat/renderers` | `420a956788` | 2 | 2026-11-27 |  | early Nov-26 branch; every unported file exists in a later form on release/candidate (tracked by #61-#63) |
| `fix/r12-dense-table-budget` | `d5b68c4704` | 90 | 2026-11-27 |  | release/candidate lineage, behind RC; only agent QA probe scripts (tests/rNN_probes/**) or nothing beyond RC |
| `fix/r14-mcp-json-budget` | `e47f8701ad` | 93 | 2026-11-27 |  | ancestor of fix/r41-callback-admission (identical files) |
| `fix/r20-antv-color-scale` | `b45d659099` | 92 | 2026-11-27 |  | files identical in fix/r45-17-antv-subnormal; engines lines already on main |
| `fix/r23-count-channel` | `2f59332d3a` | 94 | 2026-11-27 |  | count-channel engines/test lines already on main (test_r23_count_channel.py) |
| `perf/verification` | `06c0490046` | 3 | 2026-11-26 |  | early Nov-26 branch; every unported file exists in a later form on release/candidate (tracked by #61-#63) |
| `release/v1/w1-python-normalization` | `7296d67210` | 5 | 2026-11-28 |  | PR #40; main's normalize.py is the newer rebased version (28 stale lines) |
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

### FULLY-ON-MAIN (12)

| branch | tip | ahead of main | last commit | owner | notes |
|---|---|---|---|---|---|
| `docs/engineering-management` | `48507b76b6` | 3 | 2026-11-26 |  | every product file identical on main |
| `fix/r22-strict-numeric-contract` | `bff9384d1e` | 0 | 2026-11-27 |  | no commits beyond main |
| `fix/r42-dashboard-schema-parity` | `dd1c408009` | 0 | 2026-11-27 |  | no commits beyond main |
| `prep/resume-new02-main7186` | `4f293f2db9` | 1 | 2026-11-29 |  | every product file identical on main |
| `release/v1/w1-python-normalization-rebased` | `65b6e84ec6` | 12 | 2026-11-28 |  | every product file identical on main |
| `release/v1/w2-python-renderers-a` | `79bbb12a39` | 0 | 2026-11-28 |  | no commits beyond main |
| `release/v1/w2-python-renderers-b` | `4f59c12ad2` | 0 | 2026-11-28 |  | no commits beyond main |
| `release/v1/w3-python-mcp-cli` | `5df41ff5eb` | 0 | 2026-11-28 |  | no commits beyond main |
| `release/v1/w3-python-tools` | `42c71b05ea` | 0 | 2026-11-28 |  | no commits beyond main |
| `release/v1/w5-python-ci` | `0396ad2154` | 0 | 2026-11-28 |  | no commits beyond main |
| `release/v1/w5-python-package` | `8459f93d1b` | 0 | 2026-11-28 |  | no commits beyond main |
| `test/graphql-contract` | `429890b45b` | 3 | 2026-11-26 |  | every product file identical on main |

## TypeScript SDK

TypeScript port in progress (agent r4-branches); see docs/qa/handoff-typescript.md when it lands.


## Cleanup

Not yet run. Planned: archive each FULLY-ON-MAIN / SUPERSEDED / EVIDENCE-DOCS-ONLY branch as `refs/tags/archive/<branch>` then delete the remote branch; keep HAS-UNPORTED-CODE, `main`, `agent/*`, `v1/integration`.

