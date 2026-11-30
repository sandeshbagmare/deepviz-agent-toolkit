# TypeScript SDK handoff (`@deepviz/agent-toolkit` 1.0.0)

Owner: agent r4-branches. Landed on `main` in `b924108e` (feat) plus the schema-sync follow-up commit that adds this file.

## What landed

- `packages/deepviz/**` (ESM + `.d.ts`, Node >= 22, no runtime dependencies), root `package.json` (npm workspace) and `package-lock.json`.
- Source: `origin/agents/r52-15-svg-density` (tip `0bea9133`). It was the most complete of the nine candidates: every other candidate's `packages/` lines were either older versions of the same code or evidence files (`benchmarks/*.json`). It already contains the R17 normalizer boundaries, R07 tool-spec null helper fix, R11/R23 SVG tick/finite-range fixes and the R52 dense-label fix.
- Changes on top of that source:
  - Version `0.1.0` -> `1.0.0` (`packages/deepviz/package.json`, lockfile, README, R40 lock test).
  - Schema: `packages/deepviz/src/chart-spec.schema.json` is main's `schemas/chart-spec.schema.json`. The build now runs `scripts/sync-schema.mjs` first, which copies the canonical root schema into `src/` so the package cannot drift from main. `npm run schema:check` asserts deep equality with the root schema.
  - `validateSpec` enforces main's `data_path` contract (<= 1,024 code points, 1..64 non-empty dot components), matching `python/deepviz/src/deepviz/models.py`. Test: `test/test_v1_data_path_limits.test.mjs`.
  - Ported `test/test_r34_svg_density_compatible.test.mjs` from `fix/r34-12-svg-density-compatible` (passes).
- Not ported, with reason:
  - Four extra density tests in `fix/r23-svg-finite-density` (`R23 ordinary eight 240px labels...`, `...infeasible eight full Unicode labels reject...`, `...fourteen categories...`, `...never abbreviated`). They fail against the R52 code because R52 replaced the "reject infeasible density" policy with separated dense label boxes. R52 is the later integration of both branches, so its policy wins. Revisit in QA if rejection is the desired policy.
  - `.github/workflows/npm-foundation.yml` from the source branch: `.github/**` is owned by r3-release. Issue #70.
  - `packages/deepviz/benchmarks/2026-11-26-node26-windows.json` (old benchmark evidence).

## Commands run (Windows, Node v26.13.1, npm 11.20.0, worktree on main)

| command | result |
|---|---|
| `npm ci` | exit 0, 160 packages, 0 vulnerabilities |
| `npm run build` | exit 0 |
| `npm run typecheck` | exit 0 |
| `npm test` | exit 0: 441 tests, 440 pass, 0 fail, 1 skipped |
| `npm run schema:check` | PASS (package schema deep-equals root schema) |
| `npm pack --dry-run --workspace @deepviz/agent-toolkit` | exit 0, `deepviz-agent-toolkit-1.0.0.tgz`, 25 files, 48.6 kB |
| `npm run package:check` | exit 0, "Packed consumer passed: ESM, JSON schema, runtime, and TypeScript declarations" |

Not run (testing deferred by owner): `npm run test:browser` (Playwright browser suites `*.browser.mjs`), `npm run package:materialized`, `npm run test:packed-native`, `npm run benchmark:stream`, `scripts/verify-streaming-scale.mjs` (10 to 10M rows).

## Known skipped/failing

- Skipped: `test_r40_foundation.test.mjs` "R40: npm-only CI retains full tests, schema and actual public tarball gate". It reads `.github/workflows/npm-foundation.yml`, which is not on main. It un-skips automatically when that file exists. Issue #70 (owner r3-release).
- `packages/deepviz/README.md` still describes itself as "Draft foundation" (a R40 test asserts that phrase). Update the README and the test together for the 1.0.0 release.
- No CI job runs the npm suite yet (#70).

## Next QA steps

1. `npm ci && npm run test:browser` (needs Playwright browsers: `npx playwright install chromium`).
2. `npm run benchmark:stream` and `node packages/deepviz/scripts/verify-streaming-scale.mjs` for 10/1K/100K/1M/10M.
3. Clean-install the packed tarball in a fresh directory and import it from TS (`npm run package:materialized -- <pack-dir>/deepviz-agent-toolkit-1.0.0.tgz <new-dir>`).

## Update by r3b-ts
- README rewritten for 1.0.0 (install, validateSpec, normalize, render HTML/native SVG, prompts); R40 README test now asserts those sections and no "Draft foundation".
- `.github/workflows/npm-foundation.yml` added (Node 22 and 24): npm ci, Playwright Chromium, build, typecheck, schema:check, npm test, package:check, npm pack, package:materialized, test:packed-native. The R40 CI test is no longer skipped (#70).
- `check-materialized-package.mjs` resolved `typescript/bin/tsc` through `import.meta.resolve`, which TypeScript 7's `exports` map rejects; it now resolves via `typescript/package.json`. `package:materialized` and `test:packed-native` pass locally.
- Fixed #36 (TS half): Plotly text escaped `"` as `&quot;`, which Plotly's `convertEntities` does not decode, so quotes showed as `&quot;`. Now `&#34;`.
- `test/test_v1_issue_regressions.test.mjs` covers #32 (8 labels at 240px, browser overlap check), #34 (error-only GraphQL pages in arrays and JSON reject), #35 (missing engine library is caught; `deepvizReady`/`deepvizErrors` still set), #36, #37 (-1e308/+1e308 bars finite and equal). #32/#34/#35/#37 already passed on main e26a45e4; only #36 needed a code change.
- Local (Windows, Node v26.13.1): build/typecheck exit 0; `npm test` 446 tests, 446 pass, 0 fail, 0 skipped.
