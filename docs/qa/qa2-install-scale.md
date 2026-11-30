# qa2-install-scale: install, MCP, npm and scale QA

Agent: qa2-install-scale (non-author QA, no product source changed).
Tested SHA: `1905f8f2d83ad6a5c3cf22ed96ec1100897c5da0` (origin/main at test time), worktree `$env:TEMP\dv-qa2-install-scale`.
Host: Windows, Python 3.14.8, Node v26.13.1, npm 11.20.0. Python 3.11-3.13 and Linux were NOT tested.

## 1. Python distributions
| Step | Command | Result |
| --- | --- | --- |
| Build | `python -m build` | wheel `deepviz_agent_toolkit-1.0.0-py3-none-any.whl` (58230 B), sdist `.tar.gz` (54462 B) |
| Metadata | `python -m twine check --strict dist/*` | both PASSED |
| Installs | fresh venvs under `$env:TEMP\qa2`: wheel base, wheel `[mcp]`, wheel `[columnar]`, wheel `[agents]`, sdist base (extras installed with `pip install "deepviz-agent-toolkit[extra] @ file:///...whl"`) | all exit 0; `pip check` clean in all 5 |

Checks run in each of the 5 venvs from a different cwd (`$env:TEMP\qa2\cwd`, no PYTHONPATH):
- `deepviz.__version__` = `1.0.0` in all 5 (module path under the venv's site-packages).
- `resources/chart-spec.schema.json` loads, `py.typed` present, `read_prompt("system")` = 3529 chars, `read_prompt("request")` = 759 chars.
- `deepviz --help` exit 0; console scripts `deepviz` and `deepviz-mcp` registered and `deepviz-mcp.exe` exists in all 5.
- Base install: `import deepviz` loads neither pyarrow nor deepagents; neither, mcp nor langchain_core is installed. Extras installed only their own dependency (mcp 1.30.0, pyarrow 26.0.1, deepagents 0.7.43).
- Base: Parquet path input fails with `ImportError: Arrow/Parquet ingestion requires the columnar extra: pip install 'deepviz-agent-toolkit[columnar]'`.
- `[columnar]`: pyarrow Table (3 rows) and a Parquet file (3 rows) normalize.
- `[agents]`: `create_tools()` returns 7 tools (5 render_* + normalize_data + recommend_chart); `examples/multi_tool_flow.py` ran from this install and printed normalize output.
- Base without agents: `create_tools` raises ImportError with a source-checkout hint (bug #77).

Not run: `deepviz-mcp --help` exit code in each venv (only the entry point's existence), installed-package copies of the test suites (the wheel ships no tests; I did not run `test_mcp_cli.py` / `test_tools_api.py` against the install), `python -m pytest` full suite, Python 3.11-3.13.

End-to-end from the installed base wheel (script `e2e.py`, cwd outside checkout): CSV text (4 rows) normalize -> input 4/records 4, strategy sum; JSON list (2 rows) normalize; `recommend(profile(...), "comparison")` returned a bar spec with engine matplotlib; `render(...)` for all 5 engines wrote files:
matplotlib -> chart.png/svg/html/manifest.json; plotly -> chart.html; vega -> chart.svg/html; echarts -> chart.html; antv -> chart.html (each input 2, output 2, strategy sum). echarts/antv warn that HTML needs network access to jsDelivr.
Inspected: matplotlib `chart.png` (900x520): bar chart "Monthly revenue", bars Jan=12, Feb=18 in that order, y axis 0-17.5, axis titles `month`/`revenue`; correct. Vega `chart.svg`: same two bars with correct values and title, but x order is Feb, Jan (bug #76). HTML outputs were not opened in a browser; echarts/plotly/antv rendering is NOT verified here.

## 2. MCP (stdio client, mcp SDK 1.30.0, installed `deepviz-mcp.exe --output-dir ... --data-dir ...`)
- `list_tools`: render_matplotlib, render_plotly, render_vega, render_echarts, render_antv, normalize_data, recommend_chart.
- Called all 7 successfully (isError false). Matplotlib result carried text, image and resource_link blocks; `read_resource` returned blob (png, svg) and text (html, manifest). `normalize_data` with `{"file":"sales.csv"}` inside data_dir works.
- Rejected (isError true, clear message): `../secret.csv`, `..\secret.csv`, absolute path outside, `C:/Windows/win.ini`, `/etc/passwd`, `file:///` URL, UNC path, `http://` URL, `sales.csv\0.png`, `mcpdata/../../secret.csv`; inline data over 1 MB (60k-row list and 80 MB string); `kind:"exec('1')"` (literal_error); `width: 1e9` (limit 4096); unknown tool name.
- Not tested: symlink/junction escape, concurrent calls, the 128-resource session limit.

## 3. npm
`npm ci` (160 packages, 0 vulnerabilities), `npm run build` exit 0, `npm pack --workspace @deepviz/agent-toolkit` produced `deepviz-agent-toolkit-1.0.0.tgz`. Installed into an empty project (`npm install <tgz>`, 0 vulnerabilities) and ran an ESM script: `validateSpec` (defaults 2000/900/520), unknown key `onclick` rejected with `ValidationError`, `normalize` of CSV text -> `[{West,17},{East,9}]` input 3, strategy sum, `render` for vega/echarts/antv/plotly/svg (input 3, output 2, strategy sum; html 2.7-4.8 KB), `chartSpecSchema`, `chart-spec.schema.json` and `prompts/v1/system.md` subpath exports load, HTML-ish field name rejected.
Not run: `npm test`, `npm run typecheck`, `package:check`, TS declaration consumer compile, browser tests.

## 4. Scale (streaming path, generator inputs, fresh process per count)
Commands (script `scale.ps1`): `python scripts/verify_python_scale.py --source-root . --expected-source-commit <sha> --expected-normalizer-sha256 <sha256> --counts 10 1000 100000 1000000 10000000 --cases sample sum mean --max-points 2000 --timeout 1500 --output python-scale.json`, then `python scripts/verify_scale.py --count N --max-memory-mib 512 --output scale-N.json` per N. Interpreter: main repo venv with `PYTHONPATH` set to the worktree. Both scripts exit 0.

`verify_python_scale.py` (status passed; input = consumed = count, source exhausted in all rows). Memory = Windows `PeakWorkingSetSize` of the worker process (whole process incl. interpreter; baseline before the run in parentheses).
| count | case | output | elapsed s | peak RSS MiB |
| --- | --- | --- | --- | --- |
| 10 | sample / sum / mean | 10 / 7 / 7 | 0.001 / 0.00 / 0.00 | 32 (32) |
| 1,000 | sample / sum / mean | 1000 / 7 / 7 | 0.01 / 0.03 / 0.01 | 32 (32) |
| 100,000 | sample / sum / mean | 2000 / 7 / 7 | 1.05 / 2.99 / 2.03 | 33 / 32 / 32 (32) |
| 1,000,000 | sample / sum / mean | 2000 / 7 / 7 | 10.71 / 14.19 / 29.94 | 33 / 32 / 32 (32) |
| 10,000,000 | sample / sum / mean | 2000 / 7 / 7 | 128.99 / 157.29 / 144.22 | 33 / 32 / 32 (32) |

`verify_scale.py` (sample strategy, max_points 2000; memory = `tracemalloc` peak of Python allocations only, `process_peak_rss_mib` is null on Windows; elapsed includes tracemalloc overhead so it is not comparable with the table above; ceiling 512 MiB):
| count | consumed | output | elapsed s | tracemalloc peak MiB |
| --- | --- | --- | --- | --- |
| 10 | 10 | 10 | 0.002 | 0.02 |
| 1,000 | 1,000 | 1,000 | 0.10 | 0.34 |
| 100,000 | 100,000 | 2,000 | 8.6 | 0.73 |
| 1,000,000 | 1,000,000 | 2,000 | 45.0 | 1.00 |
| 10,000,000 | 10,000,000 | 2,000 | 410.8 | 1.22 |

Render of reduced stream (installed base wheel, `scale_render.py`; line chart x=t, y=v, sample, 5 engines; wall time includes generating and reducing the stream): 1M rows -> 2000 points: matplotlib 10.5 s, plotly 9.9, vega 11.5, echarts 9.8, antv 9.4. 10M rows -> 2000 points: matplotlib 96.1 s, plotly 93.9, vega 94.6, echarts 105.7, antv 121.2. All wrote files with input_count equal to the row count. Inspected the 10M matplotlib PNG (900x520, title "10000000 rows reduced", x axis 0 to 1e7, y 0-1000, dense line with markers across the full range): consistent with a 2000-point sample. The 1M/10M plotly/vega/echarts/antv HTML/SVG files were not opened in a browser.

Not run: `scripts/performance_suite.py`, `scale`-marked pytest tests, columnar (Arrow/Parquet) scale (harness reports `columnar_checks: not_run`), `renderer_checks: not_run` and `integration_status: not_integrated` in the harness JSON. The harness's own `source_commit` in verify_scale JSON is `local-unrecorded`.

## 5. Bugs filed
- #76 [v1.0.0][render] Vega-Lite bar chart sorts categorical x alphabetically (Feb before Jan) while Matplotlib keeps source order.
- #77 [v1.0.0][packaging] create_tools ImportError suggests `pip install -e '.[agents]'` instead of the distribution extra.
No failure found in build, twine, install matrix, MCP boundaries, npm tarball or scale pass criteria.
