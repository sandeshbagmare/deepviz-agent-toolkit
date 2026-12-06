# DeepViz 1.0.0 testing handoff (master plan)

Owner of this plan: Q2 (release QA). Status: **baseline QA recorded; release-candidate acceptance is still pending.** The [76fda119 baseline report](release-1.0.0-76fda119.md) records completed, partial and unrun gates. Last documentation check: `main` 89201b26d48fc1a8501d1068dfdc905b897929c4 (2026-12-01); both workflows are green on that SHA. Focused post-merge evidence and remaining exact-SHA gaps are tracked on [issue #4](https://github.com/sandeshbagmare/deepviz-agent-toolkit/issues/4); green CI is not an independent local rerun or full release sign-off.
During delivery the owner asked for speed, so each push ran only `ruff`, `mypy` and focused
tests for the files touched. Everything below must run against one exact `main` SHA before
the `v1.0.0` tag. Record that SHA in every report. A result from an older SHA does not count.

## 1. Per-area handoffs

Read these first. They list what landed, known xfails/skips and suspected gaps per area.

| Area | Handoff | Owner agent |
| --- | --- | --- |
| Renderers (Matplotlib, Plotly, Vega-Lite, ECharts, G2), browser/gallery harnesses | [handoff-renderers.md](handoff-renderers.md) | r1-render |
| Tools, MCP, CLI, public API, schema, security | [handoff-agents-mcp.md](handoff-agents-mcp.md) | r2-agents |
| TypeScript package `packages/deepviz` | [handoff-typescript.md](handoff-typescript.md) | r4-branches |
| CI, packaging, docs, examples, scale scripts, release tests | this file and [r3-release.md](r3-release.md) | r3-release |

## 2. Environment

```powershell
git worktree add $env:TEMP\dv-qa origin/main     # or a clean clone; never test a dirty tree
cd $env:TEMP\dv-qa
git rev-parse HEAD                               # record this SHA
python -m venv .venv-qa
.\.venv-qa\Scripts\python -m pip install -e ".[dev,agents,mcp,columnar]"
npm ci; npm run build                            # needed by the cross-language parity tests
$env:MPLBACKEND = "Agg"
```

Use a fresh venv. A shared venv with an older installed `deepviz-agent-toolkit` reports a
stale `__version__` (see r3-release.md).

## 3. Full-suite commands

Run each and record pass/fail/skip/xfail totals plus elapsed time.

| Step | Command | Expectation |
| --- | --- | --- |
| Lint | `python -m ruff check .` | clean |
| Types | `python -m mypy` | clean |
| Schema drift | `python scripts/export_schema.py --check` | no drift |
| Python suite | `python -m pytest -p no:cacheprovider -q --strict-markers -m "not scale"` | 0 failed; every skip has a reason that is legitimately environmental |
| Examples | `python -m pytest -p no:cacheprovider -q examples/test_examples.py` | 2 passed (needs `agents` and `mcp`) |
| Scale-marked tests | `python -m pytest -p no:cacheprovider -q -m scale` | 0 failed; slow (minutes) |
| npm | `npm run typecheck; npm test; npm run package:check` | 0 failed |
| npm browser | `npx playwright install chromium; npm run test:browser` | 0 failed, no console errors |

Review every skip and xfail. In particular:

- `tests/test_cross_language_contract.py`, `tests/test_n12_*.py` skip only if `packages/deepviz` is
  absent. With the package present and unbuilt they fail by design; build first.
- `tests/test_packaging_regressions.py` and `tests/test_portability.py` contain `xfail(strict=True)`
  markers tied to #60. #60 is fixed, so these must now run and pass (the condition is false).
- `python/deepviz/tests/test_browser_acceptance.py` skips unless `DEEPVIZ_BROWSER_TESTS=1` (section 6).
- The CI Python matrix leaves the browser opt-in unset: its suite skips the 23 acceptance
  cases and the 3 `test_render.py::test_browser_executes_all_native_kinds` cases. The
  `release-evidence` job runs the acceptance file, but not those 3 `test_render.py` cases.
  Run both files with browsers enabled locally; matrix success does not close that gap.

Never count a skipped test or an uninstalled optional dependency as a pass.

## 4. Scale runs (10, 1K, 100K, 1M, 10M)

Two harnesses, both feed a generator (never a prebuilt list) through the real streaming
normalizer in a fresh worker process per count.

```powershell
$sha = git rev-parse HEAD
$norm = (Get-FileHash python/deepviz/src/deepviz/normalize.py -Algorithm SHA256).Hash.ToLower()
python scripts/verify_python_scale.py --source-root . --expected-source-commit $sha `
  --expected-normalizer-sha256 $norm --counts 10 1000 100000 1000000 10000000 `
  --cases sample sum mean --max-points 2000 --timeout 900 --output $env:TEMP\python-scale.json
foreach ($n in 10,1000,100000,1000000,10000000) {
  python scripts/verify_scale.py --count $n --max-memory-mib 512 --output $env:TEMP\scale-$n.json
}
python scripts/performance_suite.py --source-root . --counts 10 1000 100000 1000000 10000000 `
  --output $env:TEMP\performance.json
```

`verify_python_scale.py` refuses a dirty checkout or a mismatched commit/normalizer hash; write
its output outside the worktree. For each count report: input count, consumed count, output
(`records`) count, elapsed wall time, and memory.

Do not edit, commit, rebase or switch HEAD in the tested checkout while a scale or
`performance_suite.py` run is active. Keep a detached source checkout fixed for the entire
run. If source identity changes, retain the failure and any isolated rerun as separate results.

**Memory method.** `verify_python_scale.py` reports an inclusive process high-water mark:
`GetProcessMemoryInfo.PeakWorkingSetSize` on Windows and `ru_maxrss` on supported Unix
systems. `verify_scale.py` separately reports `tracemalloc` peak during normalization
(Python allocations only, excluding native NumPy/Arrow buffers) and Linux lifetime
`ru_maxrss`; its `process_peak_rss_mib` is `null` on Windows, not a measured zero or an RSS
pass. Report the harness and method with every memory number; do not compare methods.
Pass criteria: input = consumed = requested
count, source exhausted, `output_count <= max_points`, and peak within the stated ceiling.
Also render the 1M and 10M reduced results with each engine once and inspect the output.

## 5. Clean-install matrix

Build once, then install each artifact into a new venv **outside** the checkout, with
`PYTHONPATH` unset.

```bash
python -m build && python -m twine check --strict dist/*
```

| Artifact | Extras | Checks |
| --- | --- | --- |
| wheel, sdist | base | `import deepviz`; `deepviz.__version__ == "1.0.0"`; `read_prompt("system")`; packaged `resources/chart-spec.schema.json`; `py.typed`; render a Matplotlib PNG; Arrow input fails with an error naming `columnar`; `deepviz --help`, `deepviz-mcp --help`; `pip check` |
| wheel, sdist | `columnar` | Arrow table and Parquet file normalize; installed `test_normalize.py`/`test_n19_formats.py -k "arrow or columnar or parquet"` run with zero skips |
| wheel, sdist | `mcp` | `create_server` works; installed `tests/test_mcp_cli.py` against the installed package |
| wheel | `agents` | `create_tools` returns 7 tools; `python/deepviz/tests/test_tools_api.py` with zero skips |
| npm tarball | - | `npm pack`, install the `.tgz` into an empty project, import ESM, load `chart-spec.schema.json`, compile a TS consumer against the declarations |

Run on Python 3.11, 3.12, 3.13 and 3.14, and on Windows plus Linux at least once (paths with
spaces/Unicode, `tests/test_portability.py`). The `python-release.yml` jobs automate the Linux
part; Windows is manual.

## 6. Browser acceptance

Opening HTML is the real test for Plotly, ECharts, G2 and the Vega HTML wrapper. A file on
disk is not a rendering pass.

```powershell
pip install playwright==1.65.2; python -m playwright install chromium
# local copies of the pinned scripts: echarts 6.1.0 (the reviewed patched pin; CI checks its SHA-256) and @antv/g2 5.4.8 under node_modules/
$env:DEEPVIZ_BROWSER_TESTS = "1"; $env:DEEPVIZ_BROWSER_DEPS = "<dir containing node_modules>"
python -m pytest -q python/deepviz/tests/test_browser_acceptance.py --basetemp $env:TEMP\browser-results
node --test tests/browser/qa.test.mjs
```

The CI `release-evidence` job shows the exact download and SHA-256 pins. For every engine x
kind (18 kinds incl. dashboard) x theme (light, dark): wait for real renderer completion,
treat any console error or failed request as a failure, screenshot, and inspect the image
for correct marks, labels, axes, legend, title escaping and theme contrast. Check the
documented fallbacks (Vega radar/sunburst/gauge, ECharts/G2 violin) are labeled in warnings.
Run the hostile-title cases (`</script>`, `<img onerror>`, U+2028) and confirm nothing executes.
Use `tests/gallery/generate-gallery.py` for a contact sheet of all outputs.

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

Runs on `main` are no longer cancelled by newer pushes (only superseded PR runs are), but a burst of pushes still queues many runs. Judge by the run for your exact SHA, or start one with `gh workflow run python-release.yml --ref main`. Check with `gh run list --branch main --workflow python-release.yml` and `gh run view <id>`.
Download the artifacts and inspect them; a green badge without the uploaded evidence is not
enough. Rerun after every fix on the new SHA.

## 8. Release checklist

- [ ] One `main` SHA chosen; every report below names it.
- [ ] Section 3 suites: 0 failures; every skip/xfail reviewed and justified in a report.
- [ ] Section 4 scale results for all five counts, with the memory method stated.
- [ ] Section 5 clean installs pass for every artifact x extra; Windows checked once.
- [ ] Section 6 browser acceptance with inspected screenshots, no console errors.
- [ ] Section 7 CI green on that SHA, artifacts downloaded and checked.
- [ ] Bugs found are filed as `[v1.0.0][<area>] ...` issues; release blockers fixed and retested on a new SHA (restart the checklist on it).
- [ ] README and CHANGELOG match what actually shipped; CHANGELOG `Unreleased` replaced with the release date.
- [ ] Version is `1.0.0` in `pyproject.toml` and `packages/deepviz/package.json`.
- [ ] Only then: `git tag -a v1.0.0 <sha> -m "DeepViz 1.0.0"` and push the tag. Publishing to PyPI/npm is a separate, explicit owner decision.
## 9. Issue tracking and regression history
Do not use an old open-issue snapshot as the release ledger. Check the live `v1.0.0`
milestone and [issue #4](https://github.com/sandeshbagmare/deepviz-agent-toolkit/issues/4)
against the exact candidate SHA; the baseline report is historical evidence, not acceptance
for later merges. #73 (MCP 2.x) remains post-1.0. #75 (finite +/-1e308 bars/ticks) is closed
and remains a regression target. Only LEAD closes issues after independent exact-main-SHA
evidence; a closed issue or a green PR run does not prove the current candidate passed.
Recently fixed and worth re-testing: ECharts 6.1.0 pin and browser runtime (#57, #74), AntV subnormal heat legends (#67), Python 3.13 SVG comment oracle (#72), `recommend_chart` handle caching, Plotly TS literal text (#36), denied-CDN readiness (#35), TypeScript README and `npm-foundation.yml` CI, schema resource sync and `__version__` (#64), Plotly 7 support.
Do not tag `v1.0.0`; the owner decides after section 8.
