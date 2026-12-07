# Independent review: TS dashboard inheritance, PR #181

**Reviewer:** R3, session `ses_dca34a158ffeRYfnDYMoFoaqfE`
**Author:** TS, session `ses_dca34a100ffe48X2FbUTxPG3Fs`
**Reviewed PR head:** `f8efa0234802a5198ef3aeef91a666e7f44195c9`
**PR base:** `d95bd95b0ad5c668b9a72b94a37f4a766a45c167`
**Current main observed:** `23bcd54f6cef1d6b8bd8ef400f97cc41376fb6db` (docs only, #149)
**PR:** [#181](https://github.com/sandeshbagmare/deepviz-agent-toolkit/pull/181), draft
**Evidence workflow commit:** `78d1008417d77ca04ecd590759794bb0ed733f0d` on `evidence/reviewer-pr181-ts-dashboard-20261207`
**Focused reviewer run:** [47761321063](https://github.com/sandeshbagmare/deepviz-agent-toolkit/actions/runs/47761321063)

## Scope and source review

I read the full assigned brief and TS task packet/report, PR body, current `AGENTS.md`, D-006/D-006a/D-007/D-008/D-009, current-main D-031, the Python `ChartSpec` and child resolver, TS `ChartSpec` validation, all seven PR files, and the connected TS artifact/renderer, package/test and browser paths. The assigned base is an ancestor of the exact PR head. The seven-file diff is within TS ownership and introduces no model/schema/dependency/lock/workflow/Python-adapter change. The PR worktree was clean at the assigned head.

In my words, the intended change distinguishes an omitted child property from a supplied default or null, applies parent chart mappings/reduction/theme/limits only to omitted children, and sizes children from the parent grid. It must preserve explicitly sized children, current single-chart behavior, public artifact data/counts/warnings/budgets and make no unsupported claim that Python's defaults equal release policy.

Reviewed file set:

- `packages/deepviz/README.md`
- `packages/deepviz/src/render.ts`
- `packages/deepviz/src/renderers.ts`
- `packages/deepviz/test/v1-ts-dashboard-release-fixtures.mjs`
- `packages/deepviz/test/v1-ts-dashboard-release-paint.test.mjs`
- `packages/deepviz/test/v1-ts-dashboard-release.test.mjs`
- `tests/test_v1_ts_dashboard_release.py`

### Code and test findings

The central resolver at `render.ts:48-58` uses each raw chart's own keys to decide inheritance, then passes the resolved child spec consistently to normalization, budget accounting, native rendering and metadata. This matches Python's `model_fields_set` treatment for raw objects. A fully validated TypeScript spec has all default keys as own properties, so it preserves those values instead of re-inheriting. The tests cover explicit defaults/nulls, data paths and format, size/color, max-point reduction, path-specific input counts, unequal child count warnings, budget rejection, single charts, public tools, and a materialized current tarball consumer.

The fixture's original 24 input rows produce max values `[44, 46, 51, 59]`, parent `input_count=24`, `output_count=11`, and monthly revenue sums `[11039, 11682, 12247]`. The source-pinned final browser telemetry reports these same native values. Child width 540 and height 310 follow the 1100×700, two-column, three-child fixture and 20px/60px grid spacing. The original line's explicit month/revenue/sum override remains intact. The width cap is based on `min(parent.columns, child_count)`, and explicit child width/height remain unchanged.

The ECharts axis token delta in `renderers.ts:124-127` is bounded to Cartesian axis labels, titles, lines, ticks and split lines, applied to regular, heatmap and histogram Cartesian axes. Its direct option tests cover eight chart kinds in both themes. Unsupported native charts and the other renderers are not broadly rewritten.

### Findings

1. **P1 — ECharts pie category identities truncate at 240px** (`packages/deepviz/src/render.ts:56-57`; output: `echarts-light-320.png`, `echarts-dark-320.png`). The original final full-page captures at a 320px viewport/240px dashboard content show ECharts pie labels as `No...`, `S`, and `...`; three of four categories cannot be identified from the chart. The values, slice geometry, layout readiness, console and request checks pass, but the category labels do not. This is also visible in the baseline family, so the defect predates this head; the after image still fails the minimum-width label requirement. The browser assertion measures bar panel zero and therefore does not establish pie-label readability. **Required disposition:** keep this P1 open and have LEAD sequence a fix with the relevant owner/Q1; do not count the current 240px ECharts output as a visual pass or merge-blocker waiver.

2. **P2 — the new 200px minimum conflicts with current D-031** (`packages/deepviz/src/render.ts:57`, `packages/deepviz/test/v1-ts-dashboard-release.test.mjs:66-70`). For an unsized child, this code returns `max(200, ...)`, and the test pins a 240×200 parent to 240×200 children. Current `origin/main` D-031 says dashboard children are at least 280px tall unless the child explicitly sets its own height. The 200px behavior matches the current Python child resolver, but that parity does not supersede the later release decision. Typical captured children are 310px and satisfy both rules; this boundary still conflicts. **Required disposition:** resolve with LEAD/TS/DASH under D-031 before treating that boundary as accepted; no waiver or severity reclassification is made here.

3. **P2 — current PR description remains the initial checkpoint** (PR body, sections “Summary”, “Rendered output” and “Verification commands and results”). It says product code is unchanged and that current-source captures, RED/GREEN and CI are pending, while the exact head contains the implementation and all twelve automatic checks are green. This is not an accurate handoff for the reviewed head and does not provide the required final images/results. **Required disposition:** update the draft PR body with current-head evidence and keep independent/Q1 rows pending until the reports exist.

The P1 and P2 items are reported as blockers under the release severity rules. The focused code behavior described above passes review within its stated scope, but the change's visual and policy boundaries do not meet the release bar.

## Exact-head CI and focused remote tests

Current PR-head checks were observed on `f8efa0234802a5198ef3aeef91a666e7f44195c9`: Python release run [47745230597](https://github.com/sandeshbagmare/deepviz-agent-toolkit/actions/runs/47745230597) and npm package run [47745230620](https://github.com/sandeshbagmare/deepviz-agent-toolkit/actions/runs/47745230620), 12/12 checks successful. The source and head were checked once; no additional release-matrix dispatch or author-artifact download was made.

The separate reviewer workflow checked out the exact PR SHA in a clean directory, installed/built there, installed Chromium, and ran only the requested focused suites. It used unique `RUNNER_TEMP/review-pr181/pytest-tmp`, `-p no:cacheprovider`, `MPLBACKEND=Agg`, `PYTHONUTF8=1` and `PYTHONPATH` unset. No local package build, install, test, lint, browser or Python import was run: the laptop had 0.534 GiB free, below the 1.5 GiB guard.

Exact commands/results from its one run:

| Suite | Command | Result | Elapsed / exit |
| --- | --- | --- | --- |
| Node package (578) | `time node --test packages/deepviz/test/*.test.mjs` | 578 tests, 577 pass, 1 fail, 0 skipped. All 18 PR-specific ECharts/Plotly/SVG × theme × width paint subtests passed. | Node 15,072.59665 ms; shell `real 0m15.114s`; **exit 1**. |
| Existing browser suite | `time node --test packages/deepviz/test/browser.browser.mjs packages/deepviz/test/test_n17_boundaries.browser.mjs` | 12 pass, 0 fail, 0 skipped. | Node 26,041.577291 ms; shell `real 0m26.078s`; **exit 0**. |
| Python parity and direct dashboard tests | `time python -m pytest -q tests/test_v1_ts_dashboard_release.py tests/test_acceptance_matrix.py python/deepviz/tests/test_backend_antv.py -k 'actual_dashboard_manifest_parity or (echarts and dashboard) or dashboard_duplicate_titles' -p no:cacheprovider --basetemp="$RUNNER_TEMP/review-pr181/pytest-tmp" --junitxml="$RUNNER_TEMP/review-pr181/python-dashboard.xml"` | 20 passed, 1,208 deselected: 9 manifest parity, 10 ECharts dashboard acceptance, 1 Python AntV dashboard case. | pytest 0.62s; shell `real 0m1.247s`; **exit 0**. |

The sole failed Node case is the new `materialized current tarball public consumer retains dashboard inheritance` at `v1-ts-dashboard-release.test.mjs:10-27`. It reads `process.env.npm_execpath`, but the requested direct `node --test` invocation does not set that npm-run variable; the subprocess then tries `node pack ...` and fails with `Cannot find module .../source/undefined` before the tarball is built. This is a test invocation/setup failure, not a failed dashboard assertion. The same PR head's ordinary CI is 12/12 green and its standard npm package/packed-consumer jobs passed. Per the one-observation/no-retry limit, I did not rerun as `npm test`; the direct-run failure remains recorded.

Node 24.22.3's actual import identity was `/home/runner/work/deepviz-agent-toolkit/deepviz-agent-toolkit/source/packages/deepviz/dist/index.js`. Source SHA-256: `render.ts` `0d6d38afc3d7553994e3c62c8846e79201935f7a39746e9841a14181378a46b0`, `renderers.ts` `7e18d47a53f243573a12e9ef32818cb94ae4b92ea1ee157d7881c562cce3e277`; built JS: `render.js` `2cc096d84d6e08ecff2aac7bdcdc456e5087407a22a468d34c9683da99354e2e`, `renderers.js` `5e679069d09364eb2a55d156346eb474b782cc677f83ba10d99f215d688073a5`. Runtime hashes: ECharts `b66b25aeb4df84e33199dc21694014d336d222cbd9deb0e5a7c14bd6aa0d0fd0`, Plotly `aae4d8a38474c54013bdf0050847cf3835de7eccbf4c8779fcd26e250dadb9bb`; Chromium `159.0.8154.6`. Python 3.12.16 tests assert both `deepviz.__file__` and `deepviz.render.render` resolve within the checkout and write the dynamic render import path/hash to `ts-dashboard-parity.json`. That receipt remains in the uploaded remote artifact, which was deliberately not downloaded; the dynamic Python path/hash are therefore **not independently read back** here.

The remote run used `MPLBACKEND=Agg`, `PYTHONUTF8=1`, `PYTHONPATH` unset, and no `DEEPVIZ_BROWSER_TESTS`. Checkout SHA verification, `npm ci`, `npm run build`, editable Python install and Chromium setup passed. The log, source/runtime receipt and JUnit are in remote artifact `review-pr181-f8efa0234802a5198ef3aeef91a666e7f44195c9-1` (104,445 bytes); no artifact download was made.

## Original before/after output opened

I opened all **36 original, full-page PNGs** in the assigned before and after directories, including all ECharts 240px cases:

- Before originals: `C:/Users/bagma/dv-v1/out/LEAD/release-dispatch-20261206/ts-dashboard-evidence/valid-red-node24/ts-dashboard-release/`.
- After originals: `C:/Users/bagma/dv-v1/out/LEAD/release-dispatch-20261206/ts-dashboard-evidence/final-node24/ts-dashboard-release/`.
- Source-specific observations and hash metadata: `C:/Users/bagma/dv-v1/wt/TS-evidence/ts-dashboard-release-port-20261207/capture-metadata.json` and each folder's `observations.json`.

Each family includes `echarts`, `plotly`, and `svg`; `light` and `dark`; and viewport widths 1280, 1920 and 320 (the 320 view uses 240px chart content). On the 1280/1920 images the new charts fit the intended grid. The ECharts bar displays the four maxima in source order and the line shows three rising monthly sums. Plotly and SVG show the same values; their pie identity treatments remain readable at narrow width (Plotly legend and SVG category list). Before captures show the previous summed bar values, oversized child canvases/crops and theme/grid defects. After screenshots have no reported readiness, page/console, failed-request or outbound-asset errors.

The full-resolution after source identity and runtime pins in `observations.json` are PR head `f8efa0234802a5198ef3aeef91a666e7f44195c9`; Node `v24.22.3`; Chromium `159.0.8154.6`; ECharts 6.1.0 SHA-256 `b66b25aeb4df84e33199dc21694014d336d222cbd9deb0e5a7c14bd6aa0d0fd0`; Plotly 4.3.0 SHA-256 `aae4d8a38474c54013bdf0050847cf3835de7eccbf4c8779fcd26e250dadb9bb`. After TS source SHA-256 values: `render.ts` `0d6d38afc3d7553994e3c62c8846e79201935f7a39746e9841a14181378a46b0`; `renderers.ts` `7e18d47a53f243573a12e9ef32818cb94ae4b92ea1ee157d7881c562cce3e277`. Built imports in the original observations resolve to the source checkout's `packages/deepviz/dist/index.js`.

The original PNG bytes were verified against each record's `original_sha256` and its matching `observations.json` `png.sha256` (36/36 match). Evidence metadata has two field-level inaccuracies, which are preserved and called out: `capture-metadata.json`'s top-level `source` is `f8efa0234802a5198ef3aeaf91a666e7f44195c9` (one-character transposition); all 18 after per-case `source` values and observation identities match the assigned PR head. Also, its `original_dimensions` values are the viewport dimensions, not the actual full-page PNG IHDR dimensions (30/36 differ). The actual byte dimensions were read from every PNG. Per-image verification is recorded in `review-pr181-image-verification.json` in the reviewer evidence commit below. Publication resizes were not used as visual evidence.

## Limits and disposition

- I reviewed code and the actual PNGs; the independent scorecard belongs to Q1 and is not assigned here.
- The author's source-pinned screenshots are reviewed, but no reviewer-generated screenshot set was made; the focused workflow does not capture new screenshots.
- No full release matrix, scale run, Windows check, separate clean tarball install, or external CDN/SRI validation was run. The targeted suite includes the package's own materialized-tarball test; the automatic PR checks include the standard packed consumer gates.
- The source pin and assigned-base relationship were checked. Current main is a docs-only later SHA; this verdict remains for the exact assigned base/head and must not be transferred to a different source head without the D-022 conditions.
- This review does not alter the PR, source, branch, issue, merge state, or the separate #176 work.

**Specification verdict:** bounded TS-1 inheritance/grid semantics pass the reviewed source/tests, with an explicit 200px-vs-280px D-031 policy conflict.
**Quality verdict:** REQUEST CHANGES. The minimum-width ECharts pie P1 and D-031 P2 remain unresolved; PR body also needs a current-head update.
**Review comment:** [REQUEST CHANGES on PR #181](https://github.com/sandeshbagmare/deepviz-agent-toolkit/pull/181#issuecomment-7474180594), posted after verifying GitHub identity `sandeshbagmare`, OPEN/DRAFT status and exact head/base against this report. It covers exact head `f8efa0234802a5198ef3aeef91a666e7f44195c9`, the three findings, focused results and limits.
