# DeepViz 1.0.0 testing handoff (master plan)

Owner: Q2 (release QA). Status: **historical baseline recorded; final release acceptance PENDING.**
The [baseline report](release-1.0.0-76fda119.md) names
`76fda1193439706278723637dc13dfccf06f10d9` and preserves its passes, failures, skips and unrun gates.
This handoff was checked by source inspection against `main`
`d95bd95b0ad5c668b9a72b94a37f4a766a45c167`; that is not a final-candidate freeze or a new QA pass.
Focused checks and older CI remain evidence for their own SHAs. Track current acceptance on
[issue #4](https://github.com/sandeshbagmare/deepviz-agent-toolkit/issues/4),
[issue #24](https://github.com/sandeshbagmare/deepviz-agent-toolkit/issues/24) and
[issue #27](https://github.com/sandeshbagmare/deepviz-agent-toolkit/issues/27).
The [release definition and rubric](../release/README.md), [decisions](../release/decisions.md)
and accepted release-acceptance design govern this full matrix; older per-area notes are history.

After all product fixes land, LEAD freezes one full product-source SHA. Generate and inspect the
curated README/gallery from it, merge the final documentation/gallery, then repeat **complete
acceptance on the resulting exact final `main` SHA**. Check the capture-to-final Git diff is
docs/gallery-only and verify source/artifact hashes; a product difference requires regeneration
and inspection. This provenance check does not waive final-SHA testing or authorize old images.

## 1. Per-area handoffs

Read these historical area notes for regression targets; check every claim against current source.

| Area | Handoff | Owner agent |
| --- | --- | --- |
| Renderers (Matplotlib, Plotly, Vega-Lite, ECharts, G2), browser/gallery harnesses | [handoff-renderers.md](handoff-renderers.md) | r1-render |
| Tools, MCP, CLI, public API, schema, security | [handoff-agents-mcp.md](handoff-agents-mcp.md) | r2-agents |
| TypeScript package `packages/deepviz` | [handoff-typescript.md](handoff-typescript.md) | r4-branches |
| CI, packaging, docs, examples, scale scripts, release tests | this file and [r3-release.md](r3-release.md) | r3-release |

## 2. Environment

The release matrix covers **Python 3.11, 3.12, 3.13 and 3.14; Node 22 and 24**. Use a fresh
environment for each applicable cell. The following PowerShell 5.1 setup is a future approved
run example, not evidence that it ran. `finalSha` must be LEAD's full frozen SHA.

```powershell
$finalSha = '<LEAD-approved 40-character main SHA>'
$qaRun = [guid]::NewGuid().ToString('N')
$qaSource = Join-Path $env:TEMP "dv-qa-$qaRun"
$qaEvidence = Join-Path $env:TEMP "dv-qa-evidence-$qaRun"
$qaVenv = Join-Path $env:TEMP "dv-qa-venv-$qaRun"
git worktree add --detach $qaSource $finalSha
if ($LASTEXITCODE -ne 0) { throw 'Worktree creation failed' }
Set-Location $qaSource
if ((git rev-parse HEAD) -ne $finalSha) { throw 'Wrong source SHA' }
if (git status --porcelain --untracked-files=all) { throw 'Dirty source' }
New-Item -ItemType Directory -Path $qaEvidence | Out-Null
$env:PYTHONPATH = $null
$env:MPLBACKEND = "Agg"
$env:PYTHONUTF8 = "1"
py -3.12 -m venv $qaVenv                         # repeat with each required Python version
if ($LASTEXITCODE -ne 0) { throw 'venv failed' }
& (Join-Path $qaVenv 'Scripts/Activate.ps1')
npm ci
if ($LASTEXITCODE -ne 0) { throw 'npm ci failed' }
npm run build                                   # parity tests require the actual TS build
if ($LASTEXITCODE -ne 0) { throw 'npm build failed' }
python -m pip install -e ".[dev,agents,mcp,columnar]"
if ($LASTEXITCODE -ne 0) { throw 'Editable install failed' }
```

Before every heavy local job require **at least 1.5 GiB available RAM** and the assigned slot:
one full suite (Q2), two browsers, one build; serialize scale/install work as appropriate.
The current task's floor is stricter than historical D-003. Refused admission is NOT RUN;
do not lower the floor, loop on memory, kill processes or start an unreserved duplicate.
Use an approved clean remote runner when necessary, recording its real OS/environment/source.

Keep the detached checkout fixed and clean through each run: no commits, rebases or HEAD switches.
Outputs/venvs go outside it. Each pytest invocation needs a **new** `--basetemp`,
`-p no:cacheprovider` and outside-checkout JUnit; replace placeholders below with unique paths.
Stop on every nonzero native exit (`if ($LASTEXITCODE -ne 0) { throw 'Gate failed' }` in PS5.1).
Record full source/harness SHA, OS/tool versions, exact command, exits, actual case names/counts,
skip/xfail reasons, wall time and artifact paths/hashes. Prove same-process test imports resolve
to the chosen editable source (or installed consumer), including normalizer/source hashes before
and after; a separate shell's `git HEAD` or stale package version is insufficient.

## 3. Full-suite commands

Run the full matrix, not only the new regression files. Record pass/fail/error/skip/xfail totals
and elapsed time from actual outputs and JUnit; a missing optional dependency is not a pass.

| Step | Command | Expectation |
| --- | --- | --- |
| Lint | `python -m ruff check .` | clean |
| Types | `python -m mypy` | clean |
| Schema drift | `python scripts/export_schema.py --check` | no drift |
| Python suite | `python -m pytest -p no:cacheprovider -q --strict-markers -m "not scale" --basetemp <unique> --junitxml=<outside>` | 0 failures/errors; enable applicable browser gates in section 6 |
| Examples | `python -m pytest -p no:cacheprovider -q --strict-markers examples/test_examples.py --basetemp <unique> --junitxml=<outside>` | real examples; `agents` and `mcp` installed, zero applicable skips |
| Scale-marked tests | `python -m pytest -p no:cacheprovider -q --strict-markers -m scale --basetemp <unique> --junitxml=<outside>` | 0 failures/errors; keep source frozen |
| npm | `npm run typecheck`, `npm run schema:check`, `npm test`, `npm run package:check` | each exit 0 on Node 22/24 |
| npm browser | `npm exec --no -- playwright install chromium`, then `npm run test:browser` | real Chromium; zero applicable skips/unexpected errors |

Review every skip and xfail. In particular:

- `tests/test_cross_language_contract.py`, `tests/test_n12_*.py` skip only if `packages/deepviz` is
  absent. With the package present and unbuilt they fail by design; build first.
- The conditional #60 xfails in `tests/test_packaging_regressions.py` and
  `tests/test_portability.py` test for the root `read_prompt` definition; current source has it,
  so those conditions are false. These must run and pass; recheck the condition at final source.
- **An unresolved strict xfail remains:**
  `python/deepviz/tests/test_v1_r3_g2_essentials.py::test_radar_polygon_is_zero_based_and_axis_labels_are_horizontal`
  for `radar-narrow` (240 px label clipping). Record its actual result and owner/issue disposition;
  neither xfail nor strict XPASS is a green release gate. Do not remove the case or weaken it.
- Browser opt-in/dependency gaps are listed in section 6. Environmental skips remain named evidence;
  require zero applicable skips, including Arrow/Parquet, agents/MCP and real-browser selections.

Never count a skipped test or an uninstalled optional dependency as a pass.

## 4. Scale runs (10, 1K, 100K, 1M, 10M)

Two harnesses, both feed a generator (never a prebuilt list) through the real streaming
normalizer in a fresh worker process per count.

```powershell
$sha = git rev-parse HEAD
$norm = (Get-FileHash python/deepviz/src/deepviz/normalize.py -Algorithm SHA256).Hash.ToLower()
python scripts/verify_python_scale.py --source-root . --expected-source-commit $sha `
  --expected-normalizer-sha256 $norm --counts 10 1000 100000 1000000 10000000 `
  --cases sample sum mean --max-points 2000 --timeout 900 --output "$qaEvidence\python-scale.json"
if ($LASTEXITCODE -ne 0) { throw 'Python scale failed' }
foreach ($n in 10,1000,100000,1000000,10000000) {
  python scripts/verify_scale.py --count $n --max-memory-mib 512 --output "$qaEvidence\scale-$n.json"
  if ($LASTEXITCODE -ne 0) { throw "Scale count $n failed" }
}
python scripts/performance_suite.py --source-root . --counts 10 1000 100000 1000000 10000000 `
  --render-counts 10 1000 1000000 10000000 --artifact-dir "$qaEvidence\reduced-renders" `
  --output "$qaEvidence\performance.json"
if ($LASTEXITCODE -ne 0) { throw 'Performance/reduced-render gate failed' }
```

`verify_python_scale.py` refuses a dirty checkout or a mismatched commit/normalizer hash; write
its output outside the worktree. Do not overwrite old evidence. For each count report: input count, consumed count, output
(`records`) count, elapsed wall time, and memory.

**Memory method.** `verify_python_scale.py` and `performance_suite.py` report inclusive process
high-water marks: `GetProcessMemoryInfo.PeakWorkingSetSize` on Windows, `ru_maxrss` on supported
Unix. `verify_scale.py` reports `tracemalloc` Python allocations (excluding native NumPy/Arrow)
and Linux lifetime RSS; its Windows `process_peak_rss_mib: null` is not a measured zero/pass.
State the harness/method and actual ceiling for every number; do not compare different methods.
Pass criteria: input = consumed = requested
count, source exhausted, `output_count <= max_points`, and peak within the stated ceiling.
The performance command explicitly retains all five engines' reduced 1M/10M renders (defaults
only render 10/1K). Its XML/PNG/HTML structure checks are not browser/visual approval: open the
original PNG/SVG/HTML, execute HTML with real readiness and inspect marks/data/disclosures.
Preserve any source-change failure and later approved isolated rerun as separate evidence.

Retain TS streaming scale too: `node packages/deepviz/scripts/verify-streaming-scale.mjs --entry=<absolute-dist/index.js> --output=<new-outside-dir>`,
then `node packages/deepviz/scripts/verify-streaming-scale.mjs --visual=<that-dir> --output=<new-visual-dir>`
and `node --expose-gc packages/deepviz/scripts/benchmark-stream.mjs`. These cover all five counts;
the verifier uses fresh workers for sum/sample, 256 MiB heap / 768 MiB sampled RSS / 180 s caps.
Record the actual built/imported entry hashes and inspect the 10M SVG/browser output.

## 5. Clean-install matrix

Build once, then install each artifact into a new venv **outside** the checkout, with
`PYTHONPATH` unset.

```bash
python -m build && python -m twine check --strict dist/*
```

| Artifact | Extras | Checks |
| --- | --- | --- |
| wheel, sdist | base | `import deepviz`; `deepviz.__version__ == "1.0.0"`; `read_prompt("system")`; packaged `resources/chart-spec.schema.json`; `py.typed`; render a Matplotlib PNG; Arrow input fails with an error naming `columnar`; `deepviz --help`, `deepviz-mcp --help`; `pip check` |
| wheel, sdist | `columnar` | Arrow table and Parquet file normalize; installed `python/deepviz/tests/test_normalize.py` and `python/deepviz/tests/test_n19_formats.py` with `-k "arrow or columnar or parquet"` run with zero skips |
| wheel, sdist | `mcp` | `create_server` works; installed `tests/test_mcp_cli.py` against the installed package |
| wheel | `agents` | `create_tools` returns 7 tools; `python/deepviz/tests/test_tools_api.py` with zero skips |
| npm tarball | - | `npm pack`, install the `.tgz` into an empty project, import ESM, load `chart-spec.schema.json`, compile a TS consumer against the declarations |

Run Python 3.11, 3.12, 3.13 and 3.14, Linux and Windows. A clean Windows runner is valid when
local admission blocks work; Linux does not replace actual Windows path/Unicode/installed-package
proof. Include `tests/test_portability.py`, junction/symlink confinement and protocol-only UTF-8
stdio. Record privilege refusals precisely and complete applicable cases on a capable Windows host.

For every consumer prove imports resolve under that venv's `sys.prefix`, not the checkout;
retain artifact digest, Python/OS, command and zero-skip JUnit. Keep the base lazy-import control
`test_tools_api.py -k tools_import_and_local_session_do_not_require_optional_dependencies`.
Columnar uses both files named above with `-k "arrow or columnar or parquet"`.
CI's installed MCP selection uses `-k "not invalid_bare_json"` and `DEEPVIZ_TEST_PYTHONPATH=''`
(PowerShell: `$env:DEEPVIZ_TEST_PYTHONPATH = ''`);
that test-subprocess setting prevents source injection. Preserve this proof and run the full
source MCP/security suites too; the installed selection does not replace omitted cases.

On Node 22/24 pack the **actual** workspace file list, then run
`npm pack --workspace @deepviz/agent-toolkit --pack-destination <outside>`,
`npm run package:materialized -- <absolute-tgz> <new-consumer-dir>` and
`npm run test:packed-native -- <consumer-dir>`. Independently install that tarball into a new
empty ESM project with `npm install <absolute-tgz>` and compile against installed declarations.
Materialized extraction checks exports/schema/prompts/types/native pages but is **not a clean install**.

## 6. Browser acceptance

Opening HTML is the real test for Plotly, ECharts, G2 and the Vega HTML wrapper. A file on
disk is not a rendering pass.

```powershell
python -m pip install playwright==1.65.2
if ($LASTEXITCODE -ne 0) { throw 'Python Playwright install failed' }
python -m playwright install chromium
if ($LASTEXITCODE -ne 0) { throw 'Python Chromium install failed' }
npm exec --no -- playwright install chromium
if ($LASTEXITCODE -ne 0) { throw 'Node Chromium install failed' }
# local copies of the pinned scripts: echarts 6.1.0 (the reviewed patched pin; CI checks its SHA-256) and @antv/g2 5.4.8 under node_modules/
$env:DEEPVIZ_BROWSER_TESTS = "1"
$env:DEEPVIZ_BROWSER_DEPS = $qaSource              # locked node_modules includes Node Playwright
python -m pytest -q --strict-markers -p no:cacheprovider python/deepviz/tests/test_browser_acceptance.py python/deepviz/tests/test_render.py python/deepviz/tests/test_v1_dash_shell.py python/deepviz/tests/test_v1_r3_final_pixels.py python/deepviz/tests/test_v1_r3_g2_essentials.py python/deepviz/tests/test_v1_r3_release_blockers.py --basetemp "$qaEvidence\browser-$([guid]::NewGuid().ToString('N'))" --junitxml="$qaEvidence\browser.xml"
if ($LASTEXITCODE -ne 0) { throw 'Browser gate failed; retain outputs' }
node --test tests/browser/qa.test.mjs
if ($LASTEXITCODE -ne 0) { throw 'Browser harness checks failed' }
```

This explicit selection supplements the full suite, never narrows it. The Python matrix leaves
`DEEPVIZ_BROWSER_TESTS` unset. `release-evidence` enables only `test_browser_acceptance.py`;
it does not close `python/deepviz/tests/test_render.py::test_browser_executes_all_native_kinds`, shell browser or R3
final-pixel gaps. `test_v1_r3_final_pixels.py` reuses the Python browser fixture/opt-in;
R3 essentials/blockers use Node Playwright/G2 discovery via `DEEPVIZ_BROWSER_DEPS` and need the
real local runtime, not only CI's downloaded pair of JS files. Other Node-driven tests in the
full suite also require installed Chromium. npm CI now **does run** `npm run test:browser`.

Current Python/TS models declare **19 kinds** (`stat` and `dashboard` included), **18 non-dashboard**.
For Python use five engines × all 19 kinds × light/dark (190 engine/kind/theme entries), including
warned `stat` table fallbacks and dashboard composition. TS renderers use their actual
[`renderers.ts`](../../packages/deepviz/src/renderers.ts) allowlists: `stat` is unsupported by all
five, despite model acceptance; verify `ValidationError`, never count it as a rendered pass.
For every applicable output wait for real renderer completion,
treat any console error or failed request as a failure, screenshot, and inspect the image
for correct marks, labels, axes, legend, title escaping and theme contrast. Check the
documented fallbacks (Vega radar/sunburst/gauge, ECharts/G2 violin) are labeled in warnings.
Run the hostile-title cases (`</script>`, `<img onerror>`, U+2028) and confirm nothing executes.
Controlled CDN-denied/missing/tampered cases must fail readiness while preserving truthful data;
distinguish their expected errors from unexpected traffic. Retain SRI byte/hash/CORS proofs
where implemented on the selected head; missing required SRI is unresolved, not waived.

Include full table/View data budgets and disclosure, one-shot replay/mapping/cleanup,
hostile literal/tool/file-path controls, final area outline pixels and actual tick contrast.
Use current `test_v1_dash_shell.py`, `test_n05_assets_and_replay.py`, `test_v1_r3_final_pixels.py`,
`test_v1_r3_g2_essentials.py`, `test_acceptance_matrix.py` and security suites as regression targets;
inspect current tests after every product merge. An unresolved issue or xfail blocks its gate.

Q1 scores every entry: ≥16/20 with no zero, 900×520 and 240 px single charts, dashboards at
1280×800 and 1920×1080 plus minimum-width stress. Open original PNG/SVG/HTML and record actual
observations; console/readiness success alone is not visual acceptance. `tests/gallery/scorecard.py`
has `render`, `capture`, `sheets`, `build` steps; its current fixtures cover only 17 single kinds
plus dashboard, so `stat` coverage must be explicitly completed before claiming the full matrix.
`tests/gallery/generate-gallery.py --output <new-dir>` is a separate three-case public-render
smoke producer, not the complete matrix/contact sheet. Keep evidence on orphan branches;
curated release images may enter `docs/gallery/`, source-pinned, ≤1600 px and about 300 KB each.

## 7. CI expectations

Workflow: `.github/workflows/python-release.yml` (push to `main`, PRs, manual dispatch) and `.github/workflows/npm-foundation.yml` (Node 22/24 build, typecheck, schema, tests, pack, consumers; must be green too).

| Job | Must be |
| --- | --- |
| `release-inputs`, `release-readiness` | green; the readiness gate lists any missing planned input file |
| `python` (3.11, 3.12, 3.13, 3.14) | green: ruff, mypy, npm build, suite `-m "not scale"`, examples, Arrow zero-skip check, wheel/sdist build, clean-install base/columnar/mcp |
| `node` | green: build, typecheck, tests, package check |
| `agents-consumer` | green, zero skips |
| `release-evidence` | green: tool flow, MCP/security suite, Chromium browser acceptance; screenshots uploaded |
| `scale-evidence` | green; `python-scale.json` uploaded with all five counts |
| npm workflow `npm-package` (Node 22/24) | green: schema/unit/browser/pack/materialized/declarations/packed-native |

Main runs finish; superseded PR runs can be cancelled. Query the exact SHA's runs/jobs;
do not relabel a prior run or dispatch a moving branch as final evidence. Only an explicitly
approved final-source run may fill a remaining gate; this handoff update dispatches none.
Download the artifacts and inspect them; a green badge without the uploaded evidence is not
enough. Record run/attempt/job/artifact IDs, digests, source files, commands/JUnit and inspect the
original captures. Share one verified download; preserve failures and avoid duplicate downloads.

Also execute README/CLI examples, `python examples/multi_tool_flow.py --output-dir <outside>`,
`python examples/mcp_client.py --output-dir <outside>` (real stdio/resource round trip) and
`python examples/deep_agent_local.py --output-dir <outside>` against installed extras, with actual outputs.
Complete **20 realistic MCP/local Deep Agent scenarios**, checking recommendations, values and
rubric results. The planned `docs/release/agent-scenarios.md` is currently absent: this gate is
PENDING, not implied by example or CI success. No model credentials are needed for the local example.

## 8. Release checklist

- [ ] All product fixes merged; capture source frozen, final DOC/gallery merged, docs/gallery-only difference verified; complete matrix rerun on the resulting exact final `main` SHA.
- [ ] Section 3 suites: 0 failures/errors, zero applicable skips; every other skip/xfail named and resolved for its gate, never counted as pass.
- [ ] Section 4 scale results for all five counts, with the memory method stated.
- [ ] Section 5 clean installs pass for every artifact x extra; Windows checked once.
- [ ] Section 6 browser acceptance with inspected screenshots, no console errors.
- [ ] Section 7 CI green on that SHA, artifacts downloaded and checked.
- [ ] Real installed MCP/Deep Agent examples and all 20 agent scenarios complete on that SHA.
- [ ] Bugs found are filed as `[v1.0.0][<area>] ...` issues; release blockers fixed and retested on a new SHA (restart the checklist on it).
- [ ] README and CHANGELOG match what actually shipped; CHANGELOG `Unreleased` replaced with the release date.
- [ ] Version is `1.0.0` in `pyproject.toml` and `packages/deepviz/package.json`.
- [ ] Only after documented GO: LEAD creates the annotated tag and GitHub Release. Publishing to PyPI/npm remains a separate explicit owner decision.

## 9. Issue tracking and regression history

Use the live v1.0.0 milestone/issue map, not an old open-issue snapshot. Historical baseline
evidence and #152's old-head review are preserved; neither approves this head or later merges.
Only LEAD closes issues after exact-main evidence. Do not waive/reclassify the accepted task's
in-scope P1/P2 defects. An incomplete applicable gate is **NO-GO**, with the next action named.
#73 (MCP 2.x) remains post-1.0; finite +/-1e308 bars/ticks (#75) remain regression targets.
Recently fixed and worth re-testing: ECharts 6.1.0 pin and browser runtime (#57, #74), AntV subnormal heat legends (#67), Python 3.13 SVG comment oracle (#72), `recommend_chart` handle caching, Plotly TS literal text (#36), denied-CDN readiness (#35), TypeScript README and `npm-foundation.yml` CI, schema resource sync and `__version__` (#64), Plotly 7 support.
Do not tag `v1.0.0`; the owner decides after section 8.
