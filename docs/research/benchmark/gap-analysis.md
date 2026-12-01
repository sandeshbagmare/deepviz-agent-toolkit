# Benchmark gap analysis: DeepViz against AntV agent charts and Grafana dashboards

Issue #19. Written by Q1B (session `ses_dcfc5de7affejxiJheicuvDlDh`). DeepViz source: `main` at `76fda1193439706278723637dc13dfccf06f10d9`. Every benchmark source was accessed on 2026-12-01. The tags below are proposals until the lead records them in `docs/release/decisions.md`.

## Scope and method

- Benchmarks: AntV's agent chart tools (`@antv/mcp-server-chart`, GPT-Vis, `chart-visualization-skills` and the G2 5.4.8 examples) for single charts, and Grafana (the `latest` docs, which show v12 and v13 screenshots) for dashboards.
- Evidence comes from primary sources only: READMEs and source files pinned to a commit, official docs, and the example images those pages publish. Third-party images are not stored in this repository (decision D-002). Copies with their source URLs are on the never-merged branch `evidence/q1b` at commit `040272de` ([image index][B0]).
- DeepViz evidence: the CI screenshots of run 46541597758 on `76fda119` (artifact `python-release-evidence-1`), [`docs/capabilities.md`](../../capabilities.md), and `models.py` and [`engines.py`][ENG] at that SHA. Crops of the CI screenshots are under `deepviz-76fda119/` on the evidence branch.
- Not done: live screenshots of play.grafana.org (the shared browser slot stayed busy during this study; the docs images show the same panel types); running `npx @antv/mcp-server-chart` (it posts the data to a remote service, and the README and source answered every question); DeepViz dark-theme output (nobody has looked at it yet; Q1's baseline scorecard covers it).
- Tag rules (PLAYBOOK, Wave 1): `add-for-1.0` only when the capability closes a P1 gap for agent use, works in all five Python engines (or has an honest labeled fallback) and in TypeScript where TypeScript supports the kind, and can be tested and screenshotted in Wave 3. Items on the PLAYBOOK default list stay `post-1.0`.

## Sources

| ID | Source | What it establishes | Version | Accessed |
|---|---|---|---|---|
| S1 | [mcp-server-chart README][S1] | 26+ `generate_*` tools; environment variables `VIS_REQUEST_SERVER` (default `https://antv-studio.alipay.com/api/gpt-vis`), `SERVICE_ID`, `DISABLED_TOOLS`; stdio, SSE and streamable HTTP transports; map tools use AMap and cover China only | commit `e2a8fb7c`, package 0.9.11 (npm latest 0.9.10) | 2026-12-01 |
| S2 | [`src/charts/base.ts`][S2] | Shared tool fields: `theme` (default, academy, dark), `width` 600, `height` 400, `title`, `axisXTitle`, `axisYTitle`, `style.palette`, `style.texture` ("rough") | `e2a8fb7c` | 2026-12-01 |
| S3 | [`src/utils/generate.ts`][S3], [`src/utils/env.ts`][S3b] | Every chart call POSTs `{type, ...options}`, including the full inline data, to `VIS_REQUEST_SERVER` and returns a remote image URL | `e2a8fb7c` | 2026-12-01 |
| S4 | [`src/utils/callTool.ts`][S4] | 27 tool names (the README lists 26; `generate_waterfall_chart` is the extra one); the result is the image URL plus `_meta.spec` | `e2a8fb7c` | 2026-12-01 |
| S5 | [GPT-Vis README][S5] | 26 chart types, JSON or streaming text syntax, 13 built-in themes, 28 annotation types (mean, thresholds, top N, outliers) | commit `452530db` (branch `ai`) | 2026-12-01 |
| S6 | [chart-visualization skill][S6] | Chart-selection guide by data shape for agents; the skill also posts to the remote AntV endpoint | commit `a105fa12` | 2026-12-01 |
| S7 | [G2 examples][S7] | Gallery for G2 5.4.8, the version DeepViz pins: gauge, mini charts, dual axes, labeled pie, treemap, sunburst, funnel | site 5.4.8 | 2026-12-01 |
| S8 | [Grafana visualizations][S8] | Panel list: time series, state timeline, status history, bar chart, histogram, heatmap, pie, candlestick, gauge, trend, XY, stat, bar gauge, table, logs, node graph, traces, flame graph, canvas, geomap, text and widgets | latest | 2026-12-01 |
| S9 | [Stat][S9] | Large value with optional sparkline, color from thresholds, percent change, text mode | latest | 2026-12-01 |
| S10 | [Gauge][S10] | Value inside an arc between min and max, threshold band, text mode, optional sparkline | latest | 2026-12-01 |
| S11 | [Time series][S11] | Tooltip modes Single, All and Hidden; legend as list or table with calculations; axis label; soft min and max; extra y-axes through overrides | latest | 2026-12-01 |
| S12 | [Pie chart][S12] | Labels for name, percent and value; slices sorted in descending order by default | latest | 2026-12-01 |
| S13 | [Table][S13] | Automatic column width, header text wrapping, footer calculations, sparkline and gauge cells | latest | 2026-12-01 |
| S14 | [Bar gauge][S14], [Heatmap][S14b] | Bar gauge display modes; heatmap color scale with a legend | latest | 2026-12-01 |
| S15 | [Configure a legend][S15] | Visibility, list or table mode, bottom or right placement, values (calculations) | latest | 2026-12-01 |
| S16 | [Standard options][S16] | Units (prefix, suffix, currency, SI), decimals, min and max, "No value" text, color schemes, automatic K and M scaling | latest | 2026-12-01 |
| S17 | [Dashboard JSON model][S17] | `gridPos` on a 24-column grid with 30 px rows; `graphTooltip` 0, 1 or 2 for a shared crosshair and tooltip | latest | 2026-12-01 |
| S18 | [Create dashboards][S18] | Custom and auto grid layouts, rows and tabs, panel resizing | latest | 2026-12-01 |
| S19 | [Organization preferences][S19] | The default UI theme is dark | latest | 2026-12-01 |
| S20 | [Grafana Play][S20] | 269 public demo dashboards (from its search API), for example "Stats" at `/d/Zb3f4veGk` | live site | 2026-12-01 |

## Decisions on the Wave 1 `add-for-1.0` candidates

| Candidate | Verdict | Reason |
|---|---|---|
| `stat` (KPI) kind with optional sparkline | **Yes** (C1) | P1 for agent use: single numbers ("revenue this month", "error rate now") are the most common dashboard request, and the only single-value kind today is a gauge fixed to 0 to 100. All five engines have the primitives (text plus a small line: Matplotlib, Plotly `indicator`, Vega text and line marks, ECharts graphic text and line, G2 text and line), so no fallback is needed. TypeScript adds it to its five browser engines. Targets: Grafana stat [B13], G2 mini line [B5]. |
| Per-child panel `span` in dashboards | **Yes** (C2) | Closes most of V17: with equal cells, a KPI row and a wide time series cannot share a page. Additive field (`span` 1 to 6, default 1, capped at `columns`); the shared HTML shell handles Plotly, ECharts and G2, Matplotlib uses gridspec, Vega uses concat widths. Model: Grafana `gridPos.w` [S17]. |
| Axis titles, units and number format | **Yes** (C3) | P1: V2 shows a count labeled "Value", which is the PLAYBOOK's own example of a P1 (mislabeled measure). Proposed optional fields: `x_title`, `y_title`, `unit` (plain text shown in titles and tooltips) and an enumerated `number_format` (`auto`, `integer`, `decimal`, `percent`, `compact`, `currency`), never a format string or callback (PLAYBOOK 19). Defaults come from the field and the aggregation ("Count", "Sum of revenue"). AntV has `axisXTitle` and `axisYTitle` [S2]; Grafana has units and decimals [S16]. |
| Opt-in self-contained HTML for ECharts and G2 | **Yes** (C4) | P1 for local-first agent use: HTML from two of the five engines is blank without network access, which contradicts the main differentiator. Inline the pinned files (`echarts.min.js` 6.1.0, 1,121,883 bytes, Apache-2.0; `g2.min.js` 5.4.8, 1,083,414 bytes, MIT), check their SHA-256 and embed the license text, as Python Plotly already does. A render option outside `ChartSpec`, off by default. The other three engines are already offline; TypeScript already accepts local assets through `RenderOptions.assets`. |
| Dual-axes combo chart | **No**, post-1.0 (C5) | Not P1: two aligned panels (possible once `span` lands) answer "sales and margin over time" without a second scale, which readers often misread. It needs a second y field and a per-series mark type in the contract, plus native checks in five engines. AntV has it [S4], [B6]; Grafana does it through overrides [S11]. |

## Capability gaps

Owners are the roles in PLAYBOOK 8.2; the first owner leads. Sizes: S is under a day, M is one to three days, L is more. `[ENG]` is `engines.py` at `76fda119`; `[K*]` are DeepViz CI crops and `[B*]` benchmark images, both on the evidence branch.

| ID | Gap | Benchmark evidence | DeepViz evidence | User impact | Tag: reason | Size | Owner |
|---|---|---|---|---|---|---|---|
| C1 | No single-value KPI or stat kind | Grafana stat [S9], [B13]; G2 mini charts [B5] | No stat in `ChartKind` (`models.py`); the gauge clamps to 0 to 100 [K5] | Agents cannot show a total or a current value at a glance | `add-for-1.0`: see the candidate table | M | CORE, R1, R2, R3, DASH, TS |
| C2 | No per-panel size in dashboards | Grafana `gridPos` [S17], layouts [S18] | Only `columns`; the shell uses `repeat(columns, minmax(0,1fr))` (`browser_html` in [ENG]) | Every panel has the same size: wide charts are cramped, KPIs oversized | `add-for-1.0`: see the candidate table | M | CORE, DASH, R1 |
| C3 | No axis title, unit or number format fields | AntV `axisXTitle`, `axisYTitle` [S2], [B1]; Grafana units and decimals [S16] | Titles are `spec.x or "Category"` and `spec.y or "Value"` (Matplotlib, Plotly, Vega, G2) or `spec.x or ""` (ECharts) in [ENG] | Mislabeled measures (V2) and no units | `add-for-1.0`: see the candidate table | M | CORE, R1, R2, R3, TS |
| C4 | ECharts and G2 HTML need jsDelivr | AntV renders remotely, so it has no offline mode either [S3] | `ECHARTS_URL` and `ANTV_URL` script tags; capabilities.md says network is required | Blank charts offline or behind a firewall | `add-for-1.0`: see the candidate table | M | DASH, R2, R3, AGT, DOC |
| C5 | No dual-axes combo | `generate_dual_axes_chart` [S4], G2 dual examples [B6]; Grafana extra y-axes [S11] | One `y` field per chart | Two measures with different units need two panels | `post-1.0`: not P1; see the candidate table | M | CORE |
| C6 | AntV-only kinds: waterfall, sankey, word cloud, venn, liquid, network, flow, mind map, org chart, fishbone, pivot table | [S1], [S4], [B1] | 17 kinds plus dashboard (`models.py`) | Flows and text frequency cannot be charted | `post-1.0`: PLAYBOOK default list; each needs a new data shape | L | CORE |
| C7 | Grafana-only panels: bar gauge, state timeline, status history, candlestick, node graph, text, logs, traces | [S8], [B15] | Not in `ChartKind` | Monitoring-specific views are missing | `post-1.0`: state timeline and candlestick are on the default list; the rest need new shapes, and `stat` covers the main need | L | CORE, DASH |
| C8 | Gauge has a fixed 0 to 100 domain, with no min, max or thresholds | Grafana gauge [S10], [B14]; G2 gauge on 0 to 400 [B4] | `_fallback` warns "fixed 0–100 scale; displayed fill is clamped" ([ENG]) | A value of 250 shows as a full gauge | `post-1.0`: disclosed today, `stat` covers unbounded values, thresholds need a color-rule contract | M | CORE, R1, R2, R3 |
| C9 | Legends have no calculations (min, max, mean, last) | Grafana legend values [S15], [S11] | Legends list series names only | Readers read values off the axis | `post-1.0`: a monitoring feature outside the rubric | M | R1, R2, R3 |
| C10 | No shared crosshair or tooltip, variables, time picker, live refresh or cross-filtering | Grafana `graphTooltip` [S17], dashboard controls [S18] | Static artifacts; capabilities.md: no crossfilter | Dashboards are reports, not live apps | `post-1.0`: PLAYBOOK default list | L | DASH |
| C11 | No basemaps or choropleths | AntV district, path and pin maps (AMap, China only) [S1]; Grafana geomap [S8] | Geo is a longitude and latitude scatter without a basemap (capabilities.md) | No map context | `post-1.0`: default list; AntV's maps are remote and China-only | L | CORE, R2 |
| C12 | No annotations (mean line, target, threshold, top N, outlier) | GPT-Vis annotations [S5], [B2]; Grafana thresholds [S11] | No annotation fields | Agents cannot mark a target or an average | `post-1.0`: needs a new declarative contract; not needed for the rubric | M | CORE, R1, R2, R3 |
| C13 | Two themes only | 13 GPT-Vis themes [S5], [B3]; AntV `academy` and "rough" texture [S2] | `theme` is light or dark | Little brand fit | `post-1.0`: light and dark at benchmark quality come first | M | DASH |
| C14 | One-level hierarchy for treemap and sunburst | AntV treemap up to 3 levels [S6]; G2 nested sunburst [B12] and treemap [B8] | "Flat-record hierarchy" warning (`_fallback` in [ENG]) | Nested part-to-whole data is flattened | `post-1.0`: needs a parent field and new layouts | M | CORE |
| C15 | MCP over stdio only, no tool filtering | SSE and streamable transports, `DISABLED_TOOLS` [S1] | `deepviz-mcp` speaks stdio | Remote MCP clients cannot connect | `post-1.0`: a network transport adds attack surface; local stdio is the 1.0 scope (MCP 2.x is #73) | M | AGT |
| C16 | The prompt has no chart-selection guide and no rules for titles and units | AntV skill guide by data shape [S6] | `prompts/v1/system.md` covers workflow and integrity; `recommend_chart` picks kinds | Agents pick weaker kinds and keep default titles | `fix-for-1.0`: cheap, and agents need it to use C1 to C3 | S | AGT |
| C17 | Python Plotly heatmap is a colored-square scatter without a warning | Native heatmaps in G2 [S7] and Grafana [S14b] | capabilities.md: "colored-square scatter surrogate"; `_plotly` heatmap branch ([ENG]) | Gaps between cells and an undisclosed approximation | `fix-for-1.0`: PLAYBOOK 7.2 asks for native or disclosed, and a native trace is small | S | R2 |
| C18 | Vega draws radar, sunburst and gauge as line, pie and bar fallbacks | Native radar [B10], sunburst [B12], gauge [B4] | `_fallback` mapping for `vega` ([ENG]) | A different chart than requested, with a warning | `post-1.0`: labeled fallbacks are allowed by the contract; Q5 still requires the gauge value text | M | R1 |

## Quality gaps

Each row maps to the chart rubric (criteria 1 to 10) or the dashboard checklist in `docs/release/README.md`. V-numbers are the PLAYBOOK section 6 findings, re-seen in the crops listed. Q1B-1 is new.

| ID | Gap | Benchmark evidence | DeepViz evidence | User impact | Tag: reason | Size | Owner |
|---|---|---|---|---|---|---|---|
| Q1 | The title appears two or three times (V1) | One title per panel in Grafana [B14], [B16] and per card in GPT-Vis [B3] | Page heading, panel heading and in-chart title all read "bar" [K1] | Wasted space; the page looks machine-made | `fix-for-1.0`: rubric 2 | M | DASH, R2, R3 |
| Q2 | Axis titles ignore the aggregation and capitalization varies (V2); G2 geo axes are generic (V16) | AntV axis titles [B1]; G2 histogram "depth" and "count" [B9] | "Value" on a count and "value" on a sum [K8]; geo y title "value" [K5] | Misleading measure (P1) | `fix-for-1.0`: rubric 3; aggregation-aware defaults are needed even before C3 | S | CORE, R1, R2, R3 |
| Q3 | No thousands separators, compact K and M, percent or units | Grafana stat "3.9%" [B13], pie legend "184 K" [B17], units [S16] | Ticks "2500" [K8] and "17.5" [K9] | Large numbers are hard to read | `fix-for-1.0`: rubric 4; lands with C3 | M | R1, R2, R3, DASH |
| Q4 | G2 pie, sunburst and treemap have a legend but no labels (V6); ECharts labels names but not values or shares | Grafana pie percent labels [B17]; G2 labels with values [B7]; labeled treemap [B8] | G2 [K2], [K4], [K5]; ECharts [K6] | Readers match colors to a legend to read shares | `fix-for-1.0`: rubric 6 | S | R3, R2 |
| Q5 | G2 gauge shows no value and no scale, only a "Value / Remaining" legend (V3) | G2 gauge with ticks, needle and value [B4]; Grafana gauge value and name [B14] | G2 [K5]; ECharts dial shows 7 on 0 to 100 [K6] | The one number a gauge exists for is missing (P1) | `fix-for-1.0`: rubric 6; G2 5.4.8 ships a gauge mark [S7] | S | R3, R1 (Vega fallback value text) |
| Q6 | Funnels show no stage values, and input order sets the shape, so ascending data draws an inverted pyramid (V12) | AntV funnel labels each stage with its value, widest first [B11], [B1] | Smallest stage on top for the ascending fixture: G2 [K5], ECharts [K6] | Stage sizes must be read off an axis | `fix-for-1.0`: add value labels, keep input order as the stage order and document it, and give the fixture descending stages | S | R2, R3, DOC, Q1 |
| Q7 | G2 histogram bins read as single numbers on an axis titled "category" (V5) | G2 histogram with range ticks and a "count" axis [B9]; ECharts already shows "7–19" (V5) | G2 [K3] | Bins look like categories | `fix-for-1.0`: rubric 6 | S | R3 |
| Q8 | G2 radar is a thin sliver with rotated, overlapping labels (V4) | G2 radar with full polygons, rings and axis labels [B10] | G2 [K4] | Unreadable chart (P1 on the severity scale) | `fix-for-1.0`: rubric 6 | S | R3 |
| Q9 | G2 scatter markers are barely visible (V8) and the bubble size legend is cramped at the top (V7) | AntV scatter [B1] | G2 [K1], [K3] | Points are missed | `fix-for-1.0`: rubric 6 | S | R3 |
| Q10 | G2 heatmap ramp runs pale yellow to navy through grey (V15); G2 legends show internal channel names `_heat` and `_size` (Q1B-1) | Grafana heatmap color scale with legend [S14b] | [K2], [K3]; ramp `#ffffd9` to `#081d58` in `_antv` ([ENG]) | Middle values look missing; internal names leak | `fix-for-1.0`: rubric 6 and 3 | S | R3 |
| Q11 | Legends where they add nothing: the gauge's "Value / Remaining", legends instead of slice labels | Grafana legend visibility and placement [S15]; labeled pies [B17] | [K2], [K5] | Clutter | `fix-for-1.0`: rubric 5 | S | R3 |
| Q12 | No dark-theme output has been checked on any engine | Grafana's default theme is dark [S19]; dark panels [B13], [B14], [B16]; GPT-Vis Midnight [B3] | No dark screenshot exists yet (PLAYBOOK section 6) | Unknown, and dashboard users expect dark first | `fix-for-1.0`: rubric 7 and the checklist's "dark mode is first-class" | M | DASH, R1, R2, R3, Q1 |
| Q13 | G2 part-to-whole kinds use G2's own palette, so one category changes color between engines | One palette across all chart types (GPT-Vis ThemeSpec) [S5], [B3] | G2 pie: North blue, South teal, East orange [K2]; ECharts sunburst: East blue [K6]; `_antv` sets a color range only when `spec.color` is set ([ENG]) | The same series has a different color per engine | `fix-for-1.0`: rubric 8 | S | R3, DASH |
| Q14 | Tick labels are light grey on white (V14) | Grafana tick text [B16] | [K1], [K8] | Contrast may be below 4.5:1 (to be measured) | `fix-for-1.0`: rubric 4 | S | DASH, R2, R3 |
| Q15 | The dashboard is a fixed two-column page: equal cells, no panel frame, no KPI row, much whitespace (V17) | Grafana panels on a 24-column grid with title bars [S17], [B14], [B16] | `max-width:{parent.width}px` and equal columns in `browser_html` ([ENG]); [K8] | It does not read as a dashboard | `fix-for-1.0`: dashboard checklist; uses C1 and C2 | L | DASH |
| Q16 | Every panel repeats a provenance paragraph and the jsDelivr note (V11) | Grafana panel description behind an info icon [S9] | [K1], [K8] | Noise under every chart | `fix-for-1.0`: rubric 10 and "page-wide notes appear once" | S | DASH |
| Q17 | View-data table headers break mid-word in narrow panels (V10) | Grafana tables size columns automatically and wrap whole words [S13], [B18] | `overflow-wrap:anywhere` on `td,th` in `browser_html` ([ENG]) | Headers read "positio n" | `fix-for-1.0`: dashboard checklist | S | DASH |
| Q18 | The table kind is drawn as chart text: ECharts graphic text with a large empty area (V13), G2 and Vega text marks | Grafana table panel with headers, alignment, units and cell bars [B18] | ECharts [K7] | Tables are hard to scan and waste space | `fix-for-1.0`: rubric 9; render a real HTML table in the shell | M | DASH, R2, R3 |
| Q19 | Box and violin cannot be judged because the fixture has one value per category (V9) | Box and violin examples use real distributions [S7] | Bare lines [K3] | A QA blind spot | `fix-for-1.0`: fixture change only | S | Q1 |
| Q20 | Matplotlib output is plain: boxed axes, raw field names as titles, default decimals | AntV charts with light gridlines and no box [B1] | "Monthly revenue": axis titles "month" and "revenue", ticks 12.5 and 17.5 [K9] | Static reports look dated next to the HTML engines | `fix-for-1.0`: rubric 3 and 4 | M | R1 |
| Q21 | G2 tooltips are switched off, and no time axis has been checked in a browser | Grafana tooltip modes [S11]; time axis [B16] | `"tooltip": False` and `"interaction": {"tooltip": False}` in `_antv` ([ENG]); escaping test `test_antv_hover_keeps_series_markup_literal` | No hover values on G2 | `fix-for-1.0`: checklist "real time axes, gridlines and tooltips"; needs a text-only tooltip that keeps the escaping test green | M | R3, Q1 |

## Tag counts

39 gaps: 23 `fix-for-1.0` (C16, C17, Q1 to Q21), 4 `add-for-1.0` (C1 to C4), 12 `post-1.0` (C5 to C15, C18).

## Differentiators to keep

1. **Local-first rendering.** AntV posts the full chart input to `antv-studio.alipay.com` by default and returns a remote image URL [S3], [S4]; its skill does the same [S6], and its maps depend on AMap [S1]. DeepViz renders on the user's machine; Matplotlib, Plotly and Vega output works offline (capabilities.md), and C4 extends that to ECharts and G2. Never add a remote rendering default.
2. **Raw data stays out of the model context.** AntV tools take every row inline in the tool call [S2], [S4], so the data passes through the model and on to the remote service. DeepViz `normalize_data` returns a bounded profile and a `dataset_id` handle (capabilities.md, `prompts/v1/system.md`).
3. **Bounded streaming with honest counts.** qa2 sampled 10,000,000 rows in 129 s at about 33 MiB peak working set ([`docs/qa/qa2-install-scale.md`](../../qa/qa2-install-scale.md)), and every artifact reports `input_count`, `output_count`, `strategy` and `warnings`. AntV has no reduction layer; Grafana leaves reduction to its data sources.
4. **Strict, execution-free spec with escaped output.** `ChartSpec` forbids extra fields, and no formatter strings, callbacks or expressions are accepted. A hostile series label renders as literal text in G2 (`test_antv_hover_keeps_series_markup_literal`, CI run 46541597758). Grafana accepts moment-style date formats and display-name expressions [S16]; DeepViz should reach the same result with enumerated options (C3), not by accepting strings.
5. **Five engines behind one contract**, with fallbacks disclosed in `warnings` (`_fallback` in [ENG]).
6. **Accessible data and provenance.** Every HTML panel has a "View chart data" table, and `manifest.json` lists source records and counts; AntV returns an image URL plus the echoed spec [S4].
7. **One contract across the Python API, CLI, Deep Agents tools, MCP and npm.**

## Ten changes that close most of the visual gap (ranked)

1. Dashboard shell: panel frames on a responsive grid, one title per panel, provenance behind an info control, page notes once, whole-word table headers, dark-first tokens (Q1, Q15, Q16, Q17). DASH, L.
2. Aggregation-aware axis titles now, then `x_title`, `y_title`, `unit` and `number_format` (Q2, Q3, C3). CORE, then R1, R2, R3.
3. `stat` kind with optional sparkline (C1). CORE, then the engine owners and DASH.
4. G2 part-to-whole: labels with values or percent, no redundant legends, the shared palette (Q4, Q11, Q13). R3.
5. Gauge value and scale in G2, value text in the Vega fallback (Q5). R3, R1.
6. Per-child `span` (C2). CORE, DASH.
7. G2 kind fixes: radar, histogram ranges, visible markers, perceptual heatmap ramp, real legend titles (Q7 to Q10). R3.
8. Dark-theme pass on all five engines with measured tick contrast (Q12, Q14). DASH tokens, then R1, R2, R3; Q1 scores.
9. The table kind as a real HTML table (Q18). DASH.
10. Funnel stage values with documented stage order, and safe G2 tooltips (Q6, Q21). R2, R3.

## Open points for the lead

- D-002 in PR #78 names `evidence/q1` for these images; this study used its own branch `evidence/q1b`. Update D-002 or ask Q1 to mirror the folder.
- Q1B-1 (G2 legend titles `_heat` and `_size`) is not filed as an issue yet; it can ride with the V15 and V7 fixes.
- Live play.grafana.org screenshots in light and dark were not taken; the docs images cover the same panels.

[B0]: https://github.com/sandeshbagmare/deepviz-agent-toolkit/blob/040272deeda91de51c7fa535a57bf6f2b11bba5b/benchmark-2026-12-01/README.md
[B1]: https://raw.githubusercontent.com/sandeshbagmare/deepviz-agent-toolkit/040272deeda91de51c7fa535a57bf6f2b11bba5b/benchmark-2026-12-01/antv-mcp-server-chart-preview.jpg
[B2]: https://raw.githubusercontent.com/sandeshbagmare/deepviz-agent-toolkit/040272deeda91de51c7fa535a57bf6f2b11bba5b/benchmark-2026-12-01/antv-gpt-vis-annotations.png
[B3]: https://raw.githubusercontent.com/sandeshbagmare/deepviz-agent-toolkit/040272deeda91de51c7fa535a57bf6f2b11bba5b/benchmark-2026-12-01/antv-gpt-vis-themes.png
[B4]: https://raw.githubusercontent.com/sandeshbagmare/deepviz-agent-toolkit/040272deeda91de51c7fa535a57bf6f2b11bba5b/benchmark-2026-12-01/g2-thumb-gauge-default.png
[B5]: https://raw.githubusercontent.com/sandeshbagmare/deepviz-agent-toolkit/040272deeda91de51c7fa535a57bf6f2b11bba5b/benchmark-2026-12-01/g2-thumb-mini-line.png
[B6]: https://raw.githubusercontent.com/sandeshbagmare/deepviz-agent-toolkit/040272deeda91de51c7fa535a57bf6f2b11bba5b/benchmark-2026-12-01/g2-thumb-dual-line-bar.png
[B7]: https://raw.githubusercontent.com/sandeshbagmare/deepviz-agent-toolkit/040272deeda91de51c7fa535a57bf6f2b11bba5b/benchmark-2026-12-01/g2-thumb-pie-spider-label.png
[B8]: https://raw.githubusercontent.com/sandeshbagmare/deepviz-agent-toolkit/040272deeda91de51c7fa535a57bf6f2b11bba5b/benchmark-2026-12-01/g2-thumb-treemap.png
[B9]: https://raw.githubusercontent.com/sandeshbagmare/deepviz-agent-toolkit/040272deeda91de51c7fa535a57bf6f2b11bba5b/benchmark-2026-12-01/g2-thumb-histogram-range.png
[B10]: https://raw.githubusercontent.com/sandeshbagmare/deepviz-agent-toolkit/040272deeda91de51c7fa535a57bf6f2b11bba5b/benchmark-2026-12-01/g2-thumb-radar.png
[B11]: https://raw.githubusercontent.com/sandeshbagmare/deepviz-agent-toolkit/040272deeda91de51c7fa535a57bf6f2b11bba5b/benchmark-2026-12-01/g2-thumb-funnel.png
[B12]: https://raw.githubusercontent.com/sandeshbagmare/deepviz-agent-toolkit/040272deeda91de51c7fa535a57bf6f2b11bba5b/benchmark-2026-12-01/g2-thumb-sunburst-label.png
[B13]: https://raw.githubusercontent.com/sandeshbagmare/deepviz-agent-toolkit/040272deeda91de51c7fa535a57bf6f2b11bba5b/benchmark-2026-12-01/grafana-stat-dark.png
[B14]: https://raw.githubusercontent.com/sandeshbagmare/deepviz-agent-toolkit/040272deeda91de51c7fa535a57bf6f2b11bba5b/benchmark-2026-12-01/grafana-gauge-v13.png
[B15]: https://raw.githubusercontent.com/sandeshbagmare/deepviz-agent-toolkit/040272deeda91de51c7fa535a57bf6f2b11bba5b/benchmark-2026-12-01/grafana-bar-gauge-lcd.png
[B16]: https://raw.githubusercontent.com/sandeshbagmare/deepviz-agent-toolkit/040272deeda91de51c7fa535a57bf6f2b11bba5b/benchmark-2026-12-01/grafana-time-series-v12.png
[B17]: https://raw.githubusercontent.com/sandeshbagmare/deepviz-agent-toolkit/040272deeda91de51c7fa535a57bf6f2b11bba5b/benchmark-2026-12-01/grafana-pie-chart-example.png
[B18]: https://raw.githubusercontent.com/sandeshbagmare/deepviz-agent-toolkit/040272deeda91de51c7fa535a57bf6f2b11bba5b/benchmark-2026-12-01/grafana-table.png
[K1]: https://raw.githubusercontent.com/sandeshbagmare/deepviz-agent-toolkit/040272deeda91de51c7fa535a57bf6f2b11bba5b/benchmark-2026-12-01/deepviz-76fda119/g2-bar-line.png
[K2]: https://raw.githubusercontent.com/sandeshbagmare/deepviz-agent-toolkit/040272deeda91de51c7fa535a57bf6f2b11bba5b/benchmark-2026-12-01/deepviz-76fda119/g2-pie-heatmap.png
[K3]: https://raw.githubusercontent.com/sandeshbagmare/deepviz-agent-toolkit/040272deeda91de51c7fa535a57bf6f2b11bba5b/benchmark-2026-12-01/deepviz-76fda119/g2-histogram-box-bubble.png
[K4]: https://raw.githubusercontent.com/sandeshbagmare/deepviz-agent-toolkit/040272deeda91de51c7fa535a57bf6f2b11bba5b/benchmark-2026-12-01/deepviz-76fda119/g2-radar-treemap.png
[K5]: https://raw.githubusercontent.com/sandeshbagmare/deepviz-agent-toolkit/040272deeda91de51c7fa535a57bf6f2b11bba5b/benchmark-2026-12-01/deepviz-76fda119/g2-sunburst-funnel-gauge.png
[K6]: https://raw.githubusercontent.com/sandeshbagmare/deepviz-agent-toolkit/040272deeda91de51c7fa535a57bf6f2b11bba5b/benchmark-2026-12-01/deepviz-76fda119/echarts-sunburst-funnel-gauge.png
[K7]: https://raw.githubusercontent.com/sandeshbagmare/deepviz-agent-toolkit/040272deeda91de51c7fa535a57bf6f2b11bba5b/benchmark-2026-12-01/deepviz-76fda119/echarts-gauge-geo-table.png
[K8]: https://raw.githubusercontent.com/sandeshbagmare/deepviz-agent-toolkit/040272deeda91de51c7fa535a57bf6f2b11bba5b/benchmark-2026-12-01/deepviz-76fda119/g2-dashboard-counts-totals.png
[K9]: https://raw.githubusercontent.com/sandeshbagmare/deepviz-agent-toolkit/040272deeda91de51c7fa535a57bf6f2b11bba5b/benchmark-2026-12-01/deepviz-76fda119/matplotlib-monthly-revenue.png
[ENG]: https://github.com/sandeshbagmare/deepviz-agent-toolkit/blob/76fda1193439706278723637dc13dfccf06f10d9/python/deepviz/src/deepviz/engines.py
[S1]: https://github.com/antvis/mcp-server-chart/blob/e2a8fb7c185e17c75c067817ff1a2acfddf49aa1/README.md
[S2]: https://github.com/antvis/mcp-server-chart/blob/e2a8fb7c185e17c75c067817ff1a2acfddf49aa1/src/charts/base.ts
[S3]: https://github.com/antvis/mcp-server-chart/blob/e2a8fb7c185e17c75c067817ff1a2acfddf49aa1/src/utils/generate.ts
[S3b]: https://github.com/antvis/mcp-server-chart/blob/e2a8fb7c185e17c75c067817ff1a2acfddf49aa1/src/utils/env.ts
[S4]: https://github.com/antvis/mcp-server-chart/blob/e2a8fb7c185e17c75c067817ff1a2acfddf49aa1/src/utils/callTool.ts
[S5]: https://github.com/antvis/GPT-Vis/blob/452530db297eb0f766572634f2f2d7e86f503b20/README.md
[S6]: https://github.com/antvis/chart-visualization-skills/blob/a105fa12a9fa41fccccc2eba7f4b34973628f5d3/skills/chart-visualization/SKILL.md
[S7]: https://g2.antv.antgroup.com/en/examples
[S8]: https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/
[S9]: https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/stat/
[S10]: https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/gauge/
[S11]: https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/time-series/
[S12]: https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/pie-chart/
[S13]: https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/table/
[S14]: https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/bar-gauge/
[S14b]: https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/heatmap/
[S15]: https://grafana.com/docs/grafana/latest/panels-visualizations/configure-legend/
[S16]: https://grafana.com/docs/grafana/latest/panels-visualizations/configure-standard-options/
[S17]: https://grafana.com/docs/grafana/latest/dashboards/build-dashboards/view-dashboard-json-model/
[S18]: https://grafana.com/docs/grafana/latest/dashboards/build-dashboards/create-dashboard/
[S19]: https://grafana.com/docs/grafana/latest/administration/organization-preferences/
[S20]: https://play.grafana.org
