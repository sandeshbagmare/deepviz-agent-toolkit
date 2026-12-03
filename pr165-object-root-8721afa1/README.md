# Independent Q1: direct single-object-root replay, PR #165

- Product source: `8721afa1d21c137cf4757564c21ac200e0aa9b5f`.
- Workflow review: `8b8829b52b5293a76aa8e5d720ea3bf8afc4816c` to `6546c48cdf89683041ea625536ae8d8f45d2323a`.
- Existing successful remote run: [47189980813](https://github.com/sandeshbagmare/deepviz-agent-toolkit/actions/runs/47189980813), artifact `15765784273`, `q1-pr-165-visual-1`.
- **Workflow spec: PASS. Workflow quality: APPROVE. Scoped visual acceptance: FAIL, 0/20 pass, 20/20 fail (8–15/20).**
- Full-release acceptance: **not granted / NO-GO**. This is neither full product-code approval of PR #165 nor acceptance of final `main`.

The fresh independent reviewer opened all 20 original PNGs individually. The reviewer then opened all five contact sheets below. Scores are independent visual judgments, not generated from telemetry or file existence. The original artifact was not downloaded again or modified; SHA-256 hashes of all 62 original files are in [provenance.json](provenance.json).

## Actual request and data evidence

```json
{"label":"Alpha","amount":12,"other":7,"series":"Replay"}
```

Each public render receives a new JSON `StringIO`, dashboard with two children: bar `label/amount` and line `label/other`, inheriting `color=series` and `aggregation=none`. All 10 manifests retain the expected record in both children, with child input/output counts 1/1 and root counts 1/2. The eight serialized-native renders contain the actual mapped tuples `Alpha/12/Replay` and `Alpha/7/Replay`. The two Matplotlib renders have manifest proof only; they do not emit a serialized native spec.

All 10 path proofs show one execution of `render.py:115`, one stream `_source` call, a newly decoded mapping, and both child normalizers receiving that mapping. The negative control shows why the previous generic dictionary fixture bypasses the Iterator replay guard. It is code-path proof, not a rerun of the pre-fix product.

The actual marks were checked, not just the value-bearing fixture titles: the bar reaches 12 from zero and the line panel has its single point at 7; Alpha and Replay are present. A single observation correctly has no connecting line segment. Data fidelity passes this tiny case; the visual rubric does not.

Original, byte-preserving JSON copies are in [artifact-data/](artifact-data/), including `renders.json`, `captures.json`, `expected-data.json`, `negative-control.json`, all ten branch proofs and all ten native manifests. The original run remains the authority for the full HTML/SVG/native artifact set.

## Visual findings

- **VR-1, P2 — repeated titles, all 20 cases.** Matplotlib/Vega repeat the page title in the figure and repeat panel titles below it; Plotly/ECharts/G2 repeat each panel heading inside its chart. This is a zero on the unchanged “one clear title” criterion. Keep one page title and one panel title at the display boundary; do not weaken the rubric.
- **VR-2, P2 — fixed-width layout, all ten 1920 px captures.** The chart block stays about 1240 px wide at the left, leaving roughly the right third empty. The 1280 px captures have tall singleton plots and earn only 1 for layout; no horizontal overflow was reported. A full-page capture extending below the viewport is not itself clipping.
- **VR-3, P3 — raw axis names, all cases.** `label`, `amount` and `other` identify this fixture but are not polished, consistently capitalized display titles. Score 1, not a missing-axis zero.
- **VR-4, P2 — Vega readability.** Dense, very small half-unit ticks, needlessly vertical Alpha labels, and two Replay legend keys in the line panel. Dark gridlines are overly prominent. Values remain correct; the point is visible on the top boundary.
- **VR-5, P2 — Plotly dark grid.** Gridlines almost disappear into the dark background. Tick text itself is high contrast (15.17:1).
- **VR-6, P2 — insufficient tick/category contrast.** ECharts dark uses `rgb(84,85,90)` on `#171b26`, 2.31:1. G2 uses label opacity 0.45: 2.67:1 light and 4.07:1 dark. All fall below the rubric's 4.5:1 requirement. These six captures score 0 for ticks and theme. Use opaque theme-aware axis-label colors at the relevant engine boundary; these are observed existing product visuals, not changes requested of this workflow.
- **VR-7, P2 — disclosure repeated per panel.** ECharts/G2 repeat the jsDelivr network paragraph beneath both charts rather than one compact page-wide notice. Their disclosure score is 0. The other engines retain verbose per-panel reduction summaries and score 1. ECharts' legend is also tightly packed immediately below its in-chart title (legend score 1).

No wrong-value, missing Replay series, missing Alpha category or unrendered panel was observed. These findings do not waive, replace or reclassify the earlier generic-dashboard results or any open release issue.

## Independent scores

Same repository schema and unchanged rubric: `values`, `title`, `axis titles`, `ticks`, `legend`, `kind essentials`, `theme`, `palette`, `layout`, `disclosure`, each 0/1/2. A pass requires **at least 16/20 and no zero**. [visual-scores.json](visual-scores.json) has one actual viewport case per row, source SHA, original image SHA-256, image path, individual scores, notes and observed contrast samples. Viewport is an explicit extension; this standalone file does not alter shared scorecards.

| Engine | Light 1280 | Light 1920 | Dark 1280 | Dark 1920 | Sheet |
|---|---:|---:|---:|---:|---|
| Matplotlib | 15 F | 14 F | 15 F | 14 F | [all four](sheets/matplotlib-all-four.png) |
| Plotly | 15 F | 14 F | 14 F | 13 F | [all four](sheets/plotly-all-four.png) |
| Vega-Lite | 13 F | 12 F | 12 F | 11 F | [all four](sheets/vega-all-four.png) |
| ECharts | 13 F | 12 F | 9 F | 8 F | [all four](sheets/echarts-all-four.png) |
| G2 / antv | 10 F | 9 F | 10 F | 9 F | [all four](sheets/antv-all-four.png) |

## Image provenance and limits

`shots/` contains bounded copies of all 20 actual original screenshots, not new renders. 1280 px originals retain their dimensions; 1920 px originals are proportionally resized to 1600 px. The sheets use complete screenshots proportionally resized to 790 px, two columns, with a clearly separate source/viewport/score header. Every published image is at most 1600 px wide and 300,000 bytes. No marks, chart labels, backgrounds or defects were retouched; there are no synthetic charts or placeholder images. All original and derivative hashes and sheet sizes are recorded.

Saved run telemetry: 20/20 captures `ok`, 8 static-image and 12 fulfilled readiness results, 40 requests and 40 responses, no recorded console/page/failed-request/capture/render errors, no horizontal overflow. These are **capture/data** results, not visual acceptance.

Not run: new render/browser/pytest/install/build/full-suite/scale/performance jobs, fresh capture dispatch, or product fixture execution. No interactive keyboard/tooltip/screen-reader validation or live expanded-data inspection; the screenshots show data sections collapsed. No TypeScript engines, generic-dashboard rescoring, full PR #165 code review, newer #120 shell, final-main or whole-release acceptance. The shared scorecard and PR #166 were not edited. No issue, severity, release criterion or merge-stop was changed.
