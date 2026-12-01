# Release QA baseline on `main` 76fda119

This is the baseline run of the PLAYBOOK section 14 test matrix (T1 to T20), taken before any Wave 1 change lands. It is also the template for the release-SHA run.

| Item | Value |
|---|---|
| Source SHA | `76fda1193439706278723637dc13dfccf06f10d9` (`origin/main` at Wave 1 start). Local runs used branch head `09d5c510`, which is `76fda119` plus this file only (`git diff --stat 76fda119 HEAD` lists only this file); the worktree was clean before and after each run. |
| Tester | Q2, release QA. Session `ses_dcfc5de75ffejpc7VD3sfvHUzS` (T18, T1 to T3, T6) and session `ses_dcf7a738fffe3D4tWI97d2vXWs` (T4 onward). No product code changed. |
| Date | 2026-12-01 |
| Status | **In progress.** "queued" and "not run" mean not executed on this machine yet. CI results are listed as CI evidence and never counted as a local pass. |
| Local host | Windows, PowerShell 5.1, 8 logical CPUs, 7.8 GiB RAM, of which 0.7 to 1.1 GiB was available during the runs. Heavy jobs ran one at a time under the team's slot locks. |
| Local toolchain | Python 3.12.16 venv with an editable install of the worktree (`[dev,agents,mcp,columnar]`) plus `playwright==1.65.2`; Node 26.13.1, npm 11.20.0; ruff 0.17.6; mypy 2.4.1; `MPLBACKEND=Agg`, `PYTHONUTF8=1`, `PYTHONPATH` unset |
| CI host | GitHub-hosted Linux (`Linux-7.0.0-1020-azure-x86_64-with-glibc2.43`, 4 CPUs); Python 3.11.18, 3.12.16, 3.13.18; Node 22 and 24; Chromium 159.0.8154.6 |
| CI runs | [Python release 46541597758](https://github.com/sandeshbagmare/deepviz-agent-toolkit/actions/runs/46541597758) and [npm package 46541597899](https://github.com/sandeshbagmare/deepviz-agent-toolkit/actions/runs/46541597899), both `push` runs on `76fda119` |
| Local logs | `C:\Users\bagma\dv-v1\out\Q2\` on the QA laptop (not in the repository); run id `20261201-132039` for T4 onward |

## Gate results

Every row refers to source SHA `76fda119`.

| Gate | Verdict | Where | Command | Exit | Counts | Elapsed |
|---|---|---|---|---|---|---|
| T1 Lint | pass | local | `python -m ruff check .` | 0 | 0 findings | 0.8 s |
| T2 Types | pass | local | `python -m mypy` | 0 | 0 errors in 9 source files | 18.8 s |
| T3 Schema | pass | local | `python scripts/export_schema.py --check`; `npm run schema:check` | 0; 0 | both Python schema copies match; npm schema, kinds, fields and defaults PASS | 1.3 s; 2.3 s with rebuild |
| T4 Python suite | pass | local | `python -m pytest -p no:cacheprovider -q --strict-markers -m "not scale" -rfEs --durations=30 --basetemp <dir> --junitxml <file>` with `DEEPVIZ_BROWSER_TESTS=1` and `DEEPVIZ_BROWSER_DEPS=<worktree>` | 0 | 3,898 cases: 3,896 passed, 0 failed, 0 errors, 2 skipped (symlink privilege, named below), 9 deselected (`scale`); 0 browser skips | 548.7 s |
| T5 Browser acceptance | pass | local | `python/deepviz/tests/test_browser_acceptance.py` inside the T4 run (same environment); `node --test tests/browser/qa.test.mjs` | 0; 0 | 23 passed, 0 skipped; 9 passed | inside T4; 0.8 s |
| T6 Examples | pass | local | `python -m pytest -p no:cacheprovider -q --strict-markers -rfEs examples/test_examples.py --basetemp <dir>` | 0 | 2 passed, 0 skipped | 10.9 s (18.2 s wall) |
| T7 Scale tests | running | local | `python -m pytest -p no:cacheprovider -q --strict-markers -m scale -rfEs --durations=0 --basetemp <dir>` | - | 9 selected | started 13:31 IST |
| T8 Python scale | queued locally; CI evidence | CI | `scripts/verify_python_scale.py` 10 to 10M with `sample sum mean`; `verify_scale.py` per count; `performance_suite.py` | CI 0 | CI 15 of 15 results pass | CI job 231 s |
| T9 npm | pass | local | `npm run typecheck`; `npm test`; `npm run package:check`; `npm pack --workspace @deepviz/agent-toolkit --pack-destination <dir>`; `npm run package:materialized -- <tgz> <dir>`; `npm run test:packed-native -- <dir>`; `npm run test:browser` | 0 (all 7) | `npm test` 446 passed, 0 failed, 0 skipped; `test:browser` 12 passed, 0 failed, 0 skipped; `package:check`, `package:materialized`, `test:packed-native` PASS | 0.8, 8.6, 5.6, 1.7, 1.1, 2.2 and 44.4 s |
| T10 TS scale | queued | local | `node packages/deepviz/scripts/verify-streaming-scale.mjs --output=<dir>`, then `--visual=<dir>`; `node --expose-gc packages/deepviz/scripts/benchmark-stream.mjs` | - | - | - |
| T11 Python clean installs | queued locally; CI evidence | CI | `python -m build`; `twine check --strict`; 7 clean venvs (CI job step) | CI 0 | CI wheel and sdist byte-identical on 3.11 to 3.13 | - |
| T12 npm clean install | queued (materialized check passed in T9) | local, CI | `npm install <tgz>` into an empty project, ESM, schema, prompts, `tsc --noEmit` consumer | - | - | - |
| T13 MCP | queued locally; AGT results cited | AGT | see T13 notes | - | - | - |
| T14 Deep Agents | partial | local, CI | `examples/deep_agent_local.py` through T6 (editable install); installed-wheel `test_tools_api.py` (CI) | 0; CI 0 | local 1 passed; CI 43 passed, 0 skipped | - |
| T15 Security | queued locally (browser); CI evidence | CI | CI safety suites | CI 0 | CI 82 passed | CI 12.5 s |
| T16 Visual | owned elsewhere (Q1) | - | - | - | - | - |
| T17 Agent scenarios | not run (later wave) | - | - | - | - | - |
| T18 CI | pass, with findings | CI | both workflows on `76fda119`; all 8 artifacts downloaded and inspected | 0 | Python release 9 of 9 jobs, npm package 2 of 2 jobs green | 15 min 12 s; 47 s |
| T19 Platforms | partial | local, CI | Windows Python 3.12.16 locally (T1 to T6, T9); Linux 3.11 to 3.13 in CI | 0 | Windows: `tests/test_portability.py` 12 passed; CI 3,871 passed, 0 failed, 27 skipped per version | - |
| T20 Docs | queued | - | README and `examples/README.md` commands from a clean install | - | - | - |

## Gate notes

### T4 and T19: Python suite

Run `20261201-132039`, 13:20:41 to 13:29:53 IST, holding `full-1` and `browser-1` (867 MB RAM available at start). `deepviz` imported from the worktree (`python/deepviz/src/deepviz/__init__.py`, Python 3.12.16). `npm ci` and `npm run build` had been run in the worktree by LEAD's setup.

- Skips (2, both environmental: Windows refuses symlink creation without the privilege, `WinError 1314`; Linux CI runs both):
  - `python/deepviz/tests/test_mcp_transport.py::test_stdio_registered_artifact_symlink_swap_cannot_read_outside_output_root`
  - `python/deepviz/tests/test_n17_boundaries.py::test_n17_symlink_outside_data_directory_is_rejected`
- No browser skips. `test_browser_acceptance.py` 23 passed; `test_render.py::test_browser_executes_all_native_kinds` `[plotly]`, `[echarts]`, `[antv]` passed in 5.5 s, 11.6 s and 22.3 s. CI never runs these three (Q2-10).
- Windows-only coverage: `test_n17_boundaries.py::test_n17_directory_junction_cannot_escape_data_root` passed (skipped on Linux CI); `tests/test_portability.py` 12 passed.
- The two stdio tests reported as flaky under load passed (see the section 4 list).
- 6 warnings, all Matplotlib `UserWarning: Glyph ... missing from font(s) DejaVu Sans` for U+6771 and U+4EAC (CJK) and U+1F4CA (emoji) in `tests/test_mcp_cli.py::test_failed_render_releases_slots_and_removes_only_failed_request_output`. Matplotlib draws those characters as empty boxes (Q2-14).
- Compared with `docs/qa/qa1-main-suite.md` on `1905f8f2` (3,869 passed, 28 skipped, browser tests not run): 27 more tests ran, 26 of them browser tests.

CI evidence (`artifacts/tests.xml` in `python-3.11-1`, `python-3.12-1`, `python-3.13-1`): 3,898 cases, 3,871 passed, 0 failed, 0 errors, 27 skipped, with suite times of 176.4 s, 217.5 s and 164.5 s. CI runs without `DEEPVIZ_BROWSER_TESTS`, so CI alone does not satisfy T4. The same 27 skips appear on every version: 23 in `test_browser_acceptance.py` ("Set DEEPVIZ_BROWSER_TESTS=1 to run local Chromium acceptance"; all 23 run in the separate `release-evidence` job), 3 in `test_render.py::test_browser_executes_all_native_kinds` (run by no CI job), and `test_n17_boundaries.py::test_n17_directory_junction_cannot_escape_data_root` (Windows only). `examples.xml` 2 passed. `columnar.xml` 75 passed, 0 skipped.

Python 3.14, the default `py` interpreter on this machine, was not run. It waits for the LEAD decision on CI and classifiers. Python 3.11 and 3.13 were not run locally (no venvs for them here).

### T5: Browser acceptance

- `test_browser_acceptance.py` ran inside T4 with `DEEPVIZ_BROWSER_TESTS=1` and `DEEPVIZ_BROWSER_DEPS=<worktree>`: 23 passed, 0 skipped. The tests assert empty page errors, console errors and unexpected requests (except the expected `ERR_BLOCKED_BY_CLIENT` errors in the `denied` cases). Screenshots are kept under `out\Q2\pt-t4-20261201-132039\`; they were not opened in this session (visual scoring is Q1's T16).
- `node --test tests/browser/qa.test.mjs`: exit 0, 9 passed, 0.8 s. These tests check the harness (manifest validation, CDN pinning, raster analysis), not product output.
- CI `release-evidence`: `browser.xml` 23 passed. The observations record `@antv/g2@5.4.8` (sha256 `7e7d346cab68c002a889dc6145bfc1f9ae1391be82ce8d514fb106ef3a6e6412`) and Chromium 159.0.8154.6.

### T7: Scale-marked tests

The first session's run (12:26) was killed when that session ended and left no result. Rerun started 13:31 IST in `full-1`, alone.

### T8: Python scale

Local run queued (`verify_python_scale.py` with `--expected-source-commit <head> --expected-normalizer-sha256 d781d73b81f1161db98e6588584f69fdb89bdfbf47b2bfbde2d51183c7dc36de`, then `verify_scale.py --max-memory-mib 512` per count and `performance_suite.py`). The local normalizer hash equals CI's.

CI `python-scale-evidence-1/python-scale.json` (status `passed`, source `76fda119`, no dirty paths, normalizer sha256 `d781d73b...`) used `verify_python_scale.py --counts 10 1000 100000 1000000 10000000 --cases sample sum mean --max-points 2000 --timeout 900`. Every one of the 15 results meets the pass criteria: input = consumed = requested count, source exhausted, output at most 2,000.

| Count | Output sample / sum / mean | Elapsed s sample / sum / mean | Peak RSS MiB (baseline) |
|---|---|---|---|
| 10 | 10 / 7 / 7 | 0.00 / 0.00 / 0.00 | 34.6 to 34.9 (34.6 to 34.9) |
| 1,000 | 1,000 / 7 / 7 | 0.01 / 0.01 / 0.01 | 34.6 to 34.9 (34.6) |
| 100,000 | 2,000 / 7 / 7 | 0.43 / 0.60 / 0.79 | 34.7 to 35.3 (34.6 to 34.7) |
| 1,000,000 | 2,000 / 7 / 7 | 4.23 / 5.94 / 7.47 | 34.8 to 35.6 (34.5 to 34.6) |
| 10,000,000 | 2,000 / 7 / 7 | 41.72 / 59.44 / 75.87 | 34.5 to 35.9 (34.4 to 34.6) |

The CI memory method is `resource.getrusage(RUSAGE_SELF).ru_maxrss`, an inclusive process high-water mark of a fresh worker that includes the interpreter and imports. The JSON records no memory ceiling. Sample cases from 100K rows up warn "Deterministic reservoir sample: 2000 of N rows". The JSON also reports `renderer_checks: not_run`, `columnar_checks: not_run` and `integration_status: not_integrated` (Q2-11). CI does not run `scripts/verify_scale.py` or `scripts/performance_suite.py`.

### T9: npm

Run `20261201-132039`, 13:29:55 to 13:31:00 IST, holding `build-1` and `browser-1`, Node 26.13.1 (CI uses 22 and 24). Every step exited 0 and the worktree stayed clean.

- `npm test`: 446 passed, 0 failed, 0 skipped, 0 cancelled.
- `package:check`: "Packed consumer passed: ESM, JSON schema, runtime, and TypeScript declarations (25 packed files, 49290 bytes)."
- `npm pack`: `deepviz-agent-toolkit-1.0.0.tgz`, 49,290 B, sha256 `5a92d4e03bdffc2753784b220e273779c3f82e5479320850ea0fd94f7d5179e1`, byte-identical to both CI tarballs.
- `package:materialized`: "PASS: manually materialized tarball; 25-file allowlist, public ESM/schema/prompts/runtime/types. NOT a clean install." It compiles a consumer `types.mts` with `tsc --noEmit --strict --module NodeNext`.
- `test:packed-native`: "PASS: two native pages; literal values/geometry/table text, zero console/page errors or external requests."
- `test:browser` (`browser.browser.mjs`, `test_n17_boundaries.browser.mjs`): 12 passed, 0 failed, 0 skipped. Neither CI workflow runs it (Q2-10).

CI: the npm workflow passed on Node 22 (44 s) and Node 24 (40 s) with `npm ci`, Playwright Chromium install, build, `typecheck`, `schema:check`, `npm test`, `package:check`, `npm pack`, `package:materialized` and `test:packed-native`.

### T10: TS scale (arguments read)

`packages/deepviz/scripts/verify-streaming-scale.mjs` accepts `--entry=<dist/index.js>` (default: this worktree's build), `--output=<new dir>` (default `artifacts/local/N21/<timestamp>`) and `--visual=<scale output dir>`, which checks the 10M `sum` SVG in Chromium. Each tier from 10 to 10M runs in both `sum` and `sample` modes, each in a fresh Node child with `--expose-gc --max-old-space-size=384`. The caps are 256 MiB heap, 768 MiB RSS and 180 s per case, with a 200 s child timeout. Memory is `process.memoryUsage()` sampled every 8,192 records. `npm run benchmark:stream` builds the package, then runs one process with `sample` only from an async generator; the local run calls the script directly on the existing build.

### T11 and T12: Clean installs

Local runs queued: wheel with base, `columnar`, `mcp`, `agents`; sdist with base, `columnar`, `mcp`; each in a new venv outside the checkout with `PYTHONPATH` unset, mirroring the CI clean-install step and TESTING-HANDOFF section 5. T12 installs the T9 tarball with `npm install <tgz>` into an empty project and reruns the consumer checks there.

CI built the wheel and sdist in each Python job, byte-identical across 3.11, 3.12 and 3.13: wheel `deepviz_agent_toolkit-1.0.0-py3-none-any.whl`, 58,362 B, sha256 `c24a0b1c267dbc0ffaef91d6282a98af2d70e74aa04bcf5a7f432865940760d1`; sdist 54,618 B, sha256 `f70c497f1d39096e5dcaf5b0c48b000303d714970c8a1d10a286a33cae57a82e`. The CI clean-install step (base, `columnar`, `mcp` from both wheel and sdist) passed.

### T13: MCP

AGT ran these T13 items in its own worktree (`v1/agt/wave1`, tests only) and venv at `76fda119` (Python 3.12.16, mcp 1.30.0), editable install, not an installed wheel. Source: AGT Wave 1 findings, sections 3 to 5.

- 8 concurrent stdio calls (5 engines, a second ECharts, normalize, recommend): all succeeded, each manifest holds its own rows and title, 15 unique resource URIs, 2.4 s. FastMCP runs the sync tools on the event-loop thread, so one long render blocks all other requests (AGT-7, P3).
- 128-resource lifetime cap: at 124 of 128 resources, 8 concurrent renders gave exactly 2 accepted and 6 rejected with a "capacity" error under 2 KiB, no files from rejected calls, the earliest resource still readable.
- Windows junctions: a file reference through a junction inside `data_dir` is rejected, a junction used as `data_dir` itself works, and an artifact directory swapped for a junction is denied without leaking content (3 passed).

Not yet run by Q2: the installed-wheel `deepviz-mcp` harness (`out\Q2\tools\t13_mcp_stdio.py`: all 7 tools, closed input schemas, both handle forms, every resource read, file-reference escapes, inline data over 1 MB and at 20 MB, stdout purity).

### T14: Deep Agents

Locally, `examples/test_examples.py::test_local_deep_agent_executes_the_three_tool_chain` passed in T6 against the editable install. CI `agents-consumer` installed the wheel with `[agents]` in a clean venv and ran `test_tools_api.py`: 43 passed, 0 skipped. Known defect found by AGT: a DeepViz input error raised inside a Deep Agents run aborts the run instead of returning an error tool message ([#79](https://github.com/sandeshbagmare/deepviz-agent-toolkit/issues/79), P1). The installed-wheel run on Windows is queued.

### T15: Security

Local browser harness queued: `out\Q2\tools\t15_hostile_browser.py` (Python engines) and `t15_ts_cases.mjs` (TS engines; 35 cases generated, 0 rejected by `render`) put hostile markup, U+2028/U+2029 and script-URL text into titles, category values, field names, descriptions, dashboard children and the dark theme, then open the pages offline in Chromium with hover sweeps. CI evidence: `safety.xml` 82 passed (`test_tools_api.py` 43, `tests/test_mcp_cli.py` 16, `tests/test_release_security.py` 23). The CI screenshots of `test_antv_hover_keeps_series_markup_literal` show the series label markup as literal text in the legend and the data table.

### T18: CI artifact inspection

Both workflows ran on push of `76fda119` and finished `success`. Python release ran from 00:00:52Z to 00:16:04Z, with job times of 4 s (inputs), 7 s (readiness gate), 43 s (Node 24), 38 s (agents consumer), 96 s (release evidence), 231 s (scale evidence), 400 s (3.11), 452 s (3.12) and 361 s (3.13). npm package ran from 00:00:52Z to 00:01:39Z. All 8 artifacts were downloaded with `gh run download` (exit 0 each). The Python artifacts expire on 2026-12-15 and the npm artifacts on 2027-03-01.

| Artifact | Contents | What it shows |
|---|---|---|
| `python-3.11-1`, `python-3.12-1`, `python-3.13-1` | `tests.xml`, `examples.xml`, `columnar.xml`, `python-version.txt`, `source-sha.txt` (`76fda119`), `local/N13/source-identity.json` (not opened), `dist/` | Python 3.11.18, 3.12.16 and 3.13.18; results under T4 and T11 |
| `python-agents-consumer-1` | `agents-tools.xml` | installed `[agents]` wheel: `test_tools_api.py` 43 passed, 0 skipped |
| `python-release-evidence-1` | `browser.xml`, `safety.xml`, `source-sha.txt`, `browser-artifacts/` (23 test directories plus 6 `*current` copies), `tool-flow/` (5 engines) | browser 23 passed; safety 82 passed; screenshots below |
| `python-scale-evidence-1` | `python-scale.json` | see T8 |
| `npm-package-node-22`, `npm-package-node-24` | `deepviz-agent-toolkit-1.0.0.tgz` | see T9 and T12 |

I opened every unique screenshot at full size: 24 PNGs. The 6 `*current` directories are byte-identical copies of the last parametrization, and `test_runtime_failure_rejects_r2` and `r3` are byte-identical. The two 1200 x 5031 dashboards were cut into 1000 px tiles. Light theme only; no dark-theme output exists in the CI evidence.

- `tool-flow/matplotlib-*/chart.png` (900 x 520): "Monthly revenue" with bars Jan 12, Feb 18, Mar 15 in source order and axis titles `month` and `revenue`. The values are correct; the styling is plain.
- `test_local_runtime_renders_nat0` (ECharts bar) and `nat1` (G2): bars 7, 19 and 31 match the data table. "Regional observations" appears three times (V1). The y-axis title is "value".
- `nat2` (ECharts count) and `nat3` (G2 count): bars 2, 1 and 3 match the table. ECharts shows no y-axis title (Q2-7) and G2 shows "Value" (V2). Both use 0.5 tick steps on integer counts (Q2-9).
- `eve0` (ECharts dashboard) and `eve1` (G2 dashboard): counts 2, 1, 3 and sums 1,998, 999, 2,997 match the tables. ECharts ticks read "3,000" and G2 ticks read "2500" (Q2-8). Every panel repeats the summary paragraph and the jsDelivr bullet (V11).
- `test_antv_finite_heatmap_paint0` to `paint5` (G2 heatmap): cells are in value order on a pale yellow, grey, navy ramp (V15). The legend title is the internal field `_heat` (Q2-1). Legend endpoints print at full precision and wrap mid-number at 240 px ("1.79769313486" / "23157e+308") (Q2-2). `paint5`, with two equal maxima, paints both cells the same navy with a padded domain, which is correct.
- `test_echarts_heatmap_paints_di0` to `di2` (ECharts heatmap): a single-hue blue ramp in the correct order, with min and max labels on the visual map. The default title "Visualization" appears three times (V1). At +/-1.797e308 the visual-map labels overlap the right edge of the plot (Q2-3).
- `test_antv_hover_keeps_series_m0` (dashboard) and `m1` (single chart): the hostile series label appears as literal text. The dashboard table headers break mid-word ("positio n", "valu e") (V10).
- `test_runtime_failure_rejects_r0` to `r3`: the chart area stays blank at full height and the data table remains. The alert "Chart rendering failed. Use the chart data table below." followed by the raw error appears under the table (Q2-4). The raw errors are "ReferenceError: echarts is not defined", "TypeError: Cannot read properties of undefined (reading 'Chart')" and "Error: Controlled initialization failure".
- `test_every_declared_kind_execu0` (ECharts, 17 kinds): values match the 7/19/31 fixture.
  - Pie labels have no percentages.
  - Histogram bins read "7-19" and "19-31" with axes "value" and "count".
  - Box and violin are bare lines because the fixture has one value per category (V9); the violin fallback is disclosed.
  - Radar is readable; treemap and sunburst are labeled.
  - Sunburst colors differ from pie, treemap and funnel (Q2-5).
  - The funnel is inverted (V12).
  - The gauge shows 7 on a 0-100 dial with the clamp disclosure.
  - Geo has Longitude/Latitude axes on -180 to 180 and -90 to 90.
  - The table panel leaves empty space (V13).
- `test_every_declared_kind_execu1` (G2, 17 kinds):
  - Pie, treemap and sunburst are unlabeled and use G2's own palette (V6, Q2-6).
  - Histogram x title is "category" with ticks 13 and 25 (V5).
  - Scatter markers are small (V8).
  - The bubble size legend `_size` is cramped at the top (V7, Q2-1).
  - Radar is a thin sliver with rotated labels (V4).
  - The funnel is inverted and single-colored (V12).
  - The gauge has a "Value / Remaining" legend and no value text (V3).
  - Geo axes read "position" and "value" (V16).
  - Table rows are spread over the full panel height.

Not looked at in the CI evidence: Plotly HTML (`tool-flow/plotly-*/chart.html`, 4.8 MB), Vega SVG and HTML, and `local/N13/source-identity.json`.

### T20: Docs

Queued: every README and `examples/README.md` command with an installed `wheel[agents,mcp]`, run in a copy of `examples/` and `prompts/` outside the checkout so that relative paths resolve and no output lands in the worktree. `examples/deep_agent.py` needs a provider package, an API key and network, so it is out of scope for an offline run.

## PLAYBOOK section 4 "Not done yet" items

| Item | Result on 76fda119 |
|---|---|
| Local browser acceptance, every engine x kind x theme, inspected | Tests pass locally with browser tests on: T4/T5 (23 acceptance tests plus the 3 native-kind tests) and T9 `test:browser` (12). Screenshots kept, not inspected here; CI screenshots inspected for ECharts and G2, light theme only (T18). Full engine x kind x theme scoring is Q1's T16. |
| Local Python 3.11 to 3.13 | Not run; only the 3.12.16 venv exists here. CI Linux passed on all three. |
| A Linux run outside CI | Not run (no Linux host). |
| `scripts/performance_suite.py` | Queued (T8). Not in CI. |
| `pytest -m scale` | Running (T7). |
| Columnar scale | Not run. The CI scale JSON says `columnar_checks: not_run`. |
| `npm run test:browser` | Pass locally: 12 passed, 0 skipped, 44.4 s (T9). Not in either CI workflow (Q2-10). |
| TS scale 10 to 10M | Queued (T10). |
| TS declaration consumer compile | Pass (T9): `package:check` checks the declarations and `package:materialized` compiles `types.mts` with `tsc --noEmit --strict`, NodeNext. That consumer is materialized by hand, not installed; the `npm install <tgz>` run is T12 (queued). |
| MCP concurrency and the 128-resource limit | Verified by AGT at `76fda119` (T13 notes): 8 concurrent calls all succeed; at the cap, 2 of 8 accepted and 6 rejected cleanly. |
| Installed-package test runs | CI: installed `test_tools_api.py` 43 passed in `agents-consumer`, and the clean-install step passed. Local: queued (T11). |
| Vega gauge clamp, violin facet width, ECharts `rawValue` tooltip in a browser | Not run. No CI screenshot covers Vega, and no CI test hovers an ECharts chart. Left to Q1's T16 gallery. |
| Two stdio tests flaky under load (`test_mcp_transport.py::test_stdio_unicode_roundtrip_protocol_only_stdout_and_graceful_exit`, `test_n13_transport_acceptance.py::test_n13_one_stdio_session_five_engine_chain_and_retrieved_semantics`) | Both passed in T4 (full suite, no extra load) and in every CI job. AGT found the cause: the mcp 1.30.0 client terminates the server with exit code 1 when shutdown takes over 2.0 s, and these are the only stdio tests that assert exit code 0 ([#81](https://github.com/sandeshbagmare/deepviz-agent-toolkit/issues/81), filed by AGT). |
| `recommend_chart` handle behavior, bare string and dict | Code at `76fda119`: `ToolSession.recommend_chart`, the MCP `call_tool` override and the LangChain `_admit` all pass `data` through `_inline_data`, which parses a JSON string into a dict, so both forms take the same path. AGT verified this at runtime (LangChain dict, encoded string and bare JSON; MCP dict and encoded string): the id is reused while the file is unchanged, and after a file edit every form re-normalizes and returns a new `dataset_id`. A dict that mixes `dataset_id` with other keys is silently profiled as one record (AGT-4). `docs/qa/handoff-agents-mcp.md` still describes the old inconsistency (Q2-12). |

## Defects and findings

No test failed in any local or CI result recorded above. The findings below come from inspecting the CI artifacts and the local warnings. None is P0 or P1. Issues are not filed yet; each needs a search first. V1 to V17 are the PLAYBOOK section 6 findings. Every one of them except V14 was confirmed in the CI screenshots where its engine appears. V14 (light grey ticks) was seen but not measured.

| ID | Severity | Finding | Evidence | Suspected owner |
|---|---|---|---|---|
| Q2-1 | P2 | G2 legends show internal synthetic field names: `_heat` on the heatmap color legend and `_size` on the bubble size legend, instead of the user's field | `test_antv_finite_heatmap_paint*`, G2 every-kind heatmap and bubble | R3 `_antv` |
| Q2-2 | P2 | G2 heatmap legend endpoints print full float precision ("-1.7976931348623157e+308") and wrap mid-number at 240 px. The acceptance test passes because it checks bounds, overlap and drawn text, not number format. | `paint3`, `paint4`, `paint5` and their observations | R3 `_antv` |
| Q2-3 | P3 | ECharts heatmap visual-map labels for 17-digit extremes overlap the right edge of the plot | `test_echarts_heatmap_paints_di2` | R2 `_echarts` |
| Q2-4 | P3 | Render-failure state: a blank full-height chart area remains; the alert says the table is "below" but is appended after it; the alert shows raw JS error text | `test_runtime_failure_rejects_r0` to `r3` | DASH `browser_html` |
| Q2-5 | P2 | ECharts sunburst assigns category colors in a different order from pie, treemap and funnel on the same page (North green and East blue, against North blue and East green). Rubric 8. | ECharts every-kind dashboard | R2 `_echarts` (or CORE `_tiles` order) |
| Q2-6 | P2 | G2 pie, treemap and sunburst use G2's default categorical palette, not the DeepViz palette that ECharts and the G2 bar and line marks use. Rubric 8. | G2 every-kind dashboard | R3 `_antv` |
| Q2-7 | P2 | ECharts count bars have no y-axis title at all; G2 says "Value" (extends V2; D-008 fixes the wording) | `nat2`, `eve0` | R2 `_echarts`, CORE labels |
| Q2-8 | P3 | Tick number format differs by engine for the same data: ECharts "3,000", G2 "2500". Rubric 4. | `eve0`, `eve1` | R3 `_antv`, DASH tokens |
| Q2-9 | P3 | Integer count axes get fractional ticks (0.5 steps) in ECharts and G2 | `nat2`, `nat3`, `eve0`, `eve1` | R2, R3 |
| Q2-10 | test gap | No CI job runs `test_render.py::test_browser_executes_all_native_kinds` (Plotly, ECharts, G2, every kind), and neither workflow runs `npm run test:browser`. Both pass locally (T4, T9). The Windows junction probe can only run locally. | CI `tests.xml` skips; workflow files | DOC `.github/workflows` (LEAD decision) |
| Q2-11 | test gap | Scale evidence covers generated Python iterators only: `renderer_checks` and `columnar_checks` not run, `integration_status: not_integrated`; `verify_scale.py` and `performance_suite.py` are not in CI | `python-scale.json` | LEAD, DOC |
| Q2-12 | doc | `docs/qa/handoff-agents-mcp.md` says the two `recommend_chart` handle forms behave differently; code, docstring and AGT's runtime check at `76fda119` say they are identical | `tools.py` `recommend_chart`, `_inline_data` | DOC |
| Q2-13 | doc | `examples/README.md` links `../docs/research/implementation-audit.md`, but `docs/research/` is not on `main`. Re-check after the research port. | `examples/README.md` line 65 | DOC |
| Q2-14 | P2 | Matplotlib draws CJK and emoji characters as empty boxes: the default font DejaVu Sans has no glyph for U+6771, U+4EAC or U+1F4CA and no fallback font is configured | T4 warnings in `tests/test_mcp_cli.py::test_failed_render_releases_slots_and_removes_only_failed_request_output` | R1 Matplotlib engine |

Defects found by AGT at the same SHA and already filed: [#79](https://github.com/sandeshbagmare/deepviz-agent-toolkit/issues/79) (P1, Deep Agents run aborts on a DeepViz `ValueError`), [#80](https://github.com/sandeshbagmare/deepviz-agent-toolkit/issues/80) (P2, CLI traceback on `TypeError`), [#81](https://github.com/sandeshbagmare/deepviz-agent-toolkit/issues/81) (P2, the two stdio tests).

## Not done yet

T7, T8, T10, T11, T12, T13 (installed-wheel harness), T14 (installed run), T15 (browser), T20, issue filing for Q2-1 to Q2-9 and Q2-14, and evidence images on `evidence/q2`. This file is updated in place as each gate finishes.

End of report.
