# Renderer handoff for v1.0.0 testers (agent r1-render)

Scope: `python/deepviz/src/deepviz/engines.py`, `render.py`, renderer tests under
`python/deepviz/tests/`, `tests/browser/**`, `tests/gallery/**`.
Owner priority was "get functionality onto main fast", so most of this was checked only with
`ruff`, `mypy`, an import smoke and the focused test files. Treat everything below as
**landed but not QA'd**.

## Commits on `main`

| SHA | What |
| --- | --- |
| `1c6b04ad` | Matplotlib salvage (cancelled agent, previously unchecked): wrapped table layout, x-tick rotation fitting, heatmap as `PolyCollection` unit cells with axis labels. |
| `2643f5fe` | Vega: user-facing axis/legend titles, numeric-x bars are `ordinal` (no hairline bars), gauge fallback clamps the first value to a fixed 0-100 scale, multiline titles become line arrays, violin facet width divided across columns. |
| `a174c110` | Vega tests: `test_backend_vega.py`, `test_n09_vega_area_regression.py`. |
| `8dd4b033` | Plotly salvage: violin `hoveron`, raw (unescaped) native table/title/axis text, left-aligned table cells, legend shown only for named series/pie, `hoverlabel.namelength=-1`, axis `automargin`. Adds `test_backend_plotly.py`. |
| `9855fee0` | ECharts salvage: `_echarts_weights` (pie/treemap/sunburst painted weights are rescaled when the raw sum overflows; exact value kept in `rawValue` + tooltip), readable treemap label colours, treemap animation off, visible heatmap `visualMap`, overflow-safe heat normalisation, histogram axis names, `axisLine.onZero=False` for value/time x axes. |
| `f192f691` | Removed a truncated fragment (undefined `LINK/BREAK/TITLE/FIELD/source`) and unused imports from the salvaged plotly test. |
| `949666ba`, `fd4124a4` | Ported `test_backend_antv.py`, `test_r20_antv_color_scale.py`, `test_r45_antv_subnormal_heatmap.py`, `test_r52_tiles.py`, `test_aggregation_semantics.py`; G2 probes `tests/browser/r45-antv-native.cjs`, `tests/browser/r20-antv-color-scale.cjs`. |
| `6e314817` | Ported `test_n09_static_semantics.py` and `test_r27_plotly_literal.py` (+ `tests/browser/r27_plotly_literal.mjs`). |
| `2916452f` | Ported `tests/browser/**` (QA harness `qa.mjs`, selftest, fixtures, N10 inspectors/generators) and `tests/gallery/**` from release/candidate, plus r11/r23 SVG `.mjs` probes. |
| `f748a90d` | Ported `test_n09_oracle_controls.py`; it skips until `tests/test_acceptance_matrix.py` lands on main. |

## Per-branch port status

| Branch | Status |
| --- | --- |
| `release/candidate` | Renderer src: main is already a superset (tiles overflow, count channel, AntV heatmap domain, ECharts weights, table budget). Missing renderer tests ported (see above). |
| `fix/r20-antv-color-scale`, `agents/r38-18-antv-source-review` | Src identical; AntV categorical fill/heatmap domain already on main. Test + G2 probe ported. |
| `fix/r45-17-antv-subnormal` | AntV src already on main. Its `normalize.py` subnormal-sum delta belongs to the normalize owner (not ported here). Test ported; probe moved to `tests/browser/r45-antv-native.cjs`. |
| `test/backend-antv` | Ancestor of release/candidate; test ported. |
| `fix/r27-plotly-literal-text` | **Policy conflict, not ported as code.** r27 HTML-escapes strings inside the native Plotly payload. Main keeps the native payload (API/manifest) raw, and the HTML bootstrap's `display()` encodes `& < >` once before `Plotly.newPlot`. The native-payload tests were rewritten to the raw contract; the real-browser DOM checks run unchanged and passed. |
| `agents/r52-06-tiles-fix-...` | `_tiles` fix already on main. Test ported; ECharts expectation adapted to the `rawValue` contract. |
| `fix/r23-count-channel` | Already on main (`test_r23_count_channel.py` too). |
| `agents/r10-20-*`, `r10-17-*`, `r10-03-*`, `fix/r14-helper-null`, `agents/r10-09-*`, `agents/r11-12-*`, `fix/r23-svg-finite-density` | All carry the same, older Python src (release/candidate minus the table budget), so there is no unique Python renderer fix to port. Their fixes are TypeScript-side (npm helpers, TS SVG). The r11/r23 `.mjs` browser probes were copied into `tests/browser/`. |
| `fix/r02-dashboard-theme` | Does not exist on origin. `test_r02_chart_background.py` and `test_n09_dashboard_theme_regression.py` are already on main. |

## How to test

```
$env:PYTHONPATH = "$PWD\python\deepviz\src"
Remove-Item Env:DEEPVIZ_BROWSER_TESTS -ErrorAction SilentlyContinue   # see "Known gaps"
python -m pytest -p no:cacheprovider -m "not scale" python/deepviz/tests tests/gallery -q
```

Focused renderer files: `test_render.py test_renderers_b.py test_backend_{plotly,vega,antv}.py
test_n05_*.py test_n09_*.py test_r02_*.py test_r20_*.py test_r23_*.py test_r27_*.py test_r45_*.py
test_r52_*.py test_aggregation_semantics.py`.

Real-library browser checks need Node plus `node_modules` with playwright/Chromium and `@antv/g2`
(the main clone `C:\Users\bagma\deepviz-agent-toolkit\node_modules` has them):
- R45 G2 heatmap: finds `node_modules` next to the repo or the venv automatically.
- R27 Plotly DOM: `$env:R27_NODE_MODULES = "<path>\node_modules"`.
- `test_render.py::test_browser_executes_all_native_kinds` and `test_browser_acceptance.py`:
  `DEEPVIZ_BROWSER_TESTS=1` and the **Python** `playwright` package (not installed in the shared venv).
- Gallery: `python tests/gallery/generate-gallery.py --output <new dir> --engine matplotlib --case bar-light`
  (cases: `bar-light`, `line-numeric`, `dashboard-mixed`).

Suggested matrix: every kind (bar, line, area, scatter, bubble, pie, histogram, box, violin,
heatmap, treemap, sunburst, funnel, radar, gauge, geo, table, dashboard) x every engine
(matplotlib, plotly, vega, echarts, antv), light and dark. Inspect the real SVG/PNG/browser output.

Nasty-data cases to look at:
- Weights `1e308, 1e308` and `MAX, -MAX` for treemap/pie/sunburst/heatmap (overflowing sums/spans).
- Subnormal heat values (`5e-324`, `-8e-310` constant) on AntV.
- Negative and missing treemap weights (should be zero plus a disclosure, or omitted plus a warning).
- Markup in titles, field names, category labels and table cells (`</script>`, `<a href>`,
  `&lt;b&gt;`, quotes, U+2028/2029). Plotly must show it literally in the DOM, with no anchors or handlers.
- Numeric, zero-padded string ("001") and ISO date x values (types and order must be preserved).
- Long table cells and many long x categories (Matplotlib wrapping and tick rotation).
- Single-sample violin categories (Plotly hover must not show NaN lines).
- Constant-value heatmaps (domain padding).

## Local results (source = the SHA of each commit above)

- Focused ported files: AntV/R20/R45/R52/aggregation 90 passed, 1 xfailed. N09 static 47 passed.
  R27 18 passed, plus 5 real-browser passes with `R27_NODE_MODULES`. Gallery 11 passed.
  N09 oracle: 35 passed with release/candidate's `tests/test_acceptance_matrix.py` temporarily present, otherwise skipped.
- Full `python/deepviz/tests` + `tests/gallery` (not scale) at `2916452f`: 1391 passed. 3 failed and 23 errored
  only because `DEEPVIZ_BROWSER_TESTS=1` leaked into the shell without Python playwright. With it
  cleared, `test_render.py` + `test_browser_acceptance.py` gave 207 passed and 26 skipped.

## xfails

- `test_r45_antv_subnormal_heatmap.py::...[constant-subnormal]`: in real G2, a legend tick label for a
  constant subnormal domain (`-8e-310` x4) is positioned outside the chart bounds. The other 9 cases pass.
  The fix belongs in `_antv` heatmap legend sizing/domain padding in `engines.py`.

## Known gaps

- The package root does not export `render`, `create_tools`, `read_prompt` or `__version__` (issue #60, not my
  file). The gallery and N10 harnesses therefore import `deepviz.render.render`.
- `test_n09_oracle_controls.py` stays skipped until `tests/test_acceptance_matrix.py` (not owned by me) is ported.
- `tests/browser/qa.mjs`, `qa.test.mjs`, `selftest.mjs`, `n10/*.mjs` and the r11/r23 `.mjs` probes were copied, not run.
  The r11/r23 probes target the TypeScript SVG renderer.
- The salvaged Matplotlib/Plotly/ECharts changes were checked only by the existing and ported tests, with no
  visual inspection. The Vega gauge clamp and violin facet width have not been looked at in a browser.
- The ECharts `rawValue` path assumes ECharts ignores the extra item key and that the tooltip formatter string
  is honoured. Verify this in a browser.
- An env-dependent failure: if `DEEPVIZ_BROWSER_TESTS` is set but Python playwright is missing,
  `test_render.py::test_browser_executes_all_native_kinds` fails with ModuleNotFoundError instead of skipping.
