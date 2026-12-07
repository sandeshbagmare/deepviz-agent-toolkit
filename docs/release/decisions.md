# DeepViz 1.0.0 decisions

This file records every release decision, newest last. Each entry gives the date, the decision, the reason and what it costs if it turns out wrong. Scope tags:

- `fix-for-1.0`: a defect fixed before the release.
- `add-for-1.0`: a new capability accepted for 1.0.0.
- `post-1.0`: deferred, with a reason.

Role names are explained in [`AGENTS.md`](../../AGENTS.md).

## Owner decisions (fixed)

- The target is v1.0.0 on `main`, with everything valuable from the archived feature branches brought onto `main`.
- Benchmarks: AntV's agent chart tools for single charts, Grafana for dashboards.
- Full testing, with real images posted to PRs and to the release, and inspected by an agent.
- Tag `v1.0.0` and create the GitHub Release once every definition-of-done item passes.
- Reserved for the owner:
  - publishing to PyPI or npm;
  - repository settings;
  - deleting branches, tags, worktrees or files (except the branch of a merged PR that was created for that PR);
  - contract changes that remove or rename a field, kind or engine;
  - pulling MCP 2.x (#73) into 1.0.0.
- The "900 resolved issues" target is dropped (#28, closed as not planned).

## Wave 0 (2026-12-01)

**D-001 Review policy.**
- Every PR gets one independent reviewer report at its current head, posted as a PR comment by a session that did not write the change.
- PRs that change rendered output also get a visual QA sign-off with scorecard rows.
- For other PRs, the tester role is filled by the reviewer's test rerun plus release QA's check on `main` after the merge. Release QA is the role that runs the test matrix.
- The PR template's evidence table lists the reviews actually done; rows for reviews that were not needed read `n/a (D-001)`.
- The label-gated evidence workflow from the archived branches (`.github/workflows/evidence.yml` and `.github/tests/`) stays off `main` for 1.0.0. `scripts/verify_evidence.py` stays.

Reason: the earlier two-reviewer, two-tester rule (#26) produced reports instead of merges. One independent reviewer plus a QA check on `main` keeps independence without stalling. Cost if wrong: a defect slips past a single reviewer. The QA check on every new `main` SHA and the full matrix on the release candidate reduce that risk.

**D-002 Benchmark screenshots stay off `main`.** Screenshots of AntV and Grafana pages are kept on the never-merged `evidence/q1b` branch. `docs/research/benchmark/` on `main` holds the analysis, with each source URL, the access date and a link to the screenshot. Reason: the shipped tree and the documentation should contain only this project's own material, and the screenshots are review evidence used for comparison. The evidence branch is still public in this repository. Cost if wrong: if a rights holder objects, the owner removes the branch, and the analysis still stands on its source links.

**D-003 Local resource budget.** The development laptop for this run has 8 CPUs and 7.8 GiB RAM, usually with less than 1.1 GiB available. Running several full suites and browsers at once on it caused flaky failures. The rules:
- Each heavy local job holds one of four slots: one full suite (release QA only), two browser runs, and one build. Heavy jobs are the full Python suite, any Chromium run, `npm ci`, `pip install`, builds, and scale runs of 1M rows or more.
- A job starts only while at least 800 MB of RAM is available. Screenshot runs on the second browser slot may start at 400 MB.
- CI runs the full Python suite on 3.11 to 3.13, the browser evidence job and the 10M-row scale job on every PR. Local runs cover focused tests and the checks CI does not run: Windows-only behavior, the browser native-kind tests and `npm run test:browser` (CI skips both), clean installs, MCP sessions against installed packages, and visual inspection. Release QA runs the full matrix locally on the release candidate.

Cost if wrong: slower local feedback.

**D-004 MCP 2.x stays post-1.0.** #73 moves to the `post-1.0` milestone, as the owner decided, and 1.0.0 keeps `mcp>=1.12,<2`. Cost if wrong: clients that require MCP 2.x need a later release. AGT owns #73.

## Wave 1 rulings (2026-12-01)

**D-005 Tool errors go back to the model.**
- The LangChain tools from `create_tools` return DeepViz input errors to the agent as an error tool result instead of raising. Input errors are the `ValueError` and `TypeError` that DeepViz raises because of the call's input, at any stage: validation, normalization, and render limits such as the table cell budget or the byte budgets. The model can then correct the call and retry once, as `prompts/v1` describes.
- Unexpected exceptions still raise.
- MCP returns error results for the same inputs, and the Python API keeps raising.
- The CLI reports every input error without a traceback.

Reason: LangGraph's tool node re-raised the error and aborted the agent run (#79). Cost if wrong: a real bug could reach the model as an input error. Catching only DeepViz input errors limits that.

**D-006 Strings are data; files are explicit.**
- A `str` passed as data is always content, never a path, at every entry point.
- Files are read only when passed explicitly: as a `pathlib.Path` in the Python API, or as the `file` handle confined to `data_dir` in the CLI, tools and MCP.
- An error for a string that looks like a path names the explicit form.

Reason: if DeepViz guessed whether a string is a path, text written by a model could read local files. Cost if wrong: callers who pass a path as a string get an error that tells them how to fix the call.

**D-006a No new input formats in 1.0** (amends D-006). The tools and MCP keep accepting inline JSON text, records or columns, and the Python API and CLI keep the text formats they parse today. A data string that parses to no rows and looks like a file path gets an error that names the explicit form; DeepViz never reads such a string as a path. Reason: a path string containing a comma produced 0 rows with no warning. Cost if wrong: callers who want to send CSV text through the tools convert it to JSON first.

**D-007 Funnel stages keep input order** in every engine, with the first record at the top. Engines never sort stages by value, and test fixtures use realistic, decreasing funnels. Reason: the caller's stage order carries meaning, and sorting would silently reorder a process. Cost if wrong: a caller who passes stages out of order sees an unusual shape, which the stage labels make visible.

**D-008 Axis title wording.** Axis titles show the field name with underscores replaced by spaces and the first letter capitalized. Aggregated measures read "Count", "Sum of <field>", "Mean of <field>", "Min of <field>" and "Max of <field>". Sampling does not change titles, except for histogram counts (D-008a). One shared helper, owned by CORE, produces the text for every Python engine and the TS package. Reason: engines disagreed ("Value", "value", the raw field name) and ignored the aggregation (V2). Cost if wrong: one helper to change.

**D-008a Sampled histogram counts.** A histogram's count axis reads "Count of sampled rows" when its rows may come from a lossy reduction, and "Count" otherwise. The shared helper decides from the rows and the spec it receives (D-024): when the rows reach `max_points` under a strategy that can drop rows, it treats the counts as sampled. A histogram whose input had exactly `max_points` rows can therefore read "Count of sampled rows" although nothing was dropped. A sampled histogram never reads "Count". `warnings` and the manifest always carry the exact strategy and row counts. Passing the applied strategy to the helper is `post-1.0`. Reason: 5,000 input rows produced bins that sum to 2,000 under the title "Count". Cost if wrong: an over-cautious axis title in that one boundary case.

**D-009 TS rejects kinds an engine cannot draw.** For kinds an engine cannot draw natively in 1.0, the TS package keeps its documented `ValidationError` and has no fallbacks. `docs/capabilities.md` lists the support matrix. Reason: an explicit error is honest and testable. Cost if wrong: TS users switch engines for those kinds.

**D-010 PR batching.** Related fixes inside one owner's region may share one PR of up to about 400 changed lines, excluding generated files, as long as each fix has its own red-then-green test and its own before and after image. Unrelated concerns get separate PRs. Reason: one PR per defect would multiply reviews for many small fixes in the same function. Cost if wrong: larger reviews.

**D-011 Native Plotly heatmap.** The Python Plotly heatmap becomes a native `go.Heatmap` over the cells the shared heatmap helper produces; empty cells stay empty. Reason: the current scatter of fixed-size squares leaves gaps at 900 px, smears at 240 px, and is not disclosed. Cost if wrong: the tests that pinned the scatter have to change.

**D-012 View data never fails a chart.** The collapsed "View data" table shows the fields the chart uses. Past the cell budget, it shows the first rows that fit, with a "showing N of M rows" note on the page, and `warnings` records the truncation, because agents read `warnings` rather than the page. The `table` kind keeps its own budget rule. Reason: ordinary charts of 2,000 rows (the default `max_points`) with six fields raised a table-budget error. Cost if wrong: View data is incomplete for large charts, and says so.

**D-013 Palette.** Palette slots 1 to 3 stay. Slots 4 to 6 change for colorblind safety: the worst color distance under simulated color-vision deficiency rises from 1.3 to 12.9 (CIEDE2000). Reason: two of the old colors were indistinguishable under protanopia. Cost if wrong: charts with four or more series change color, and the tests that pinned the old colors change.

**D-014 Line endings.** Each file keeps its existing line endings during the release, because some files are stored with CRLF or mixed endings. New files use LF. There is no normalization during the release; a `.gitattributes` cleanup is a post-1.0 task. Reason: converted lines show as changes in every role's region and cause conflicts. Cost if wrong: mixed endings persist until a 1.0.x release.

**D-015 Table panels on HTML pages.** For every HTML engine, the page shell shows the `table` kind as a real HTML table, open and sized to its content. The panel says so in one line, and `warnings` records it. The engine's native table payload stays in the manifest, and static outputs keep the engine's own drawing. Reason: one accessible table replaces four engine-specific fixes, and it matches Grafana's table panel. Cost if wrong: HTML and static tables look different, and the panel says why.

**D-016 Title ownership.** On HTML pages the shell owns titles: one visible `h1` for a single chart, and for a dashboard one `h1` plus one `h2` per panel. The shell strips in-chart titles from the payloads it embeds, but native specs saved in the manifest keep their titles. Static images keep their in-image title, and their companion HTML has an `h1` that only screen readers see. Reason: titles appeared two or three times (V1). Cost if wrong: titles in native specs and on pages differ.

**D-017 `stat` kind and dashboard `span`** are provisionally `add-for-1.0`. Their fields come from CORE's contract PR, which lands first and alone. Reason: KPI panels and sized panels are the largest gap between DeepViz and Grafana-class dashboards. Cost if wrong: if the contract proposal shows they cannot be tested in time, they move to post-1.0 at the Wave 1 exit.

**D-018 Default theme stays light.** Dark is first-class and is scored on every case. Reason: changing the default would change existing output. Cost if wrong: users who want dark set `theme`.

**D-019 Defect tracking.** Defects found in Wave 1 (V1 to V17, and role-prefixed IDs such as R1-6 or DASH-1) are tracked in the visual scorecard and the role plans. A fix PR links its story issue and lists the defect IDs it fixes. A separate bug issue is filed for a P0 and for a defect that no plan covers. At the Wave 1 exit the lead also files a `v1.0.0` issue for every non-visual P1 that has neither an issue nor an open PR, so that the definition of done covers it; visual defects stay tracked in `docs/release/visual-scorecard.md`. Reason: no filler issues (the 900-issue target was dropped). Cost if wrong: defects are less visible in the issue list, and the scorecard is the record.

**D-020 Install instructions.** Until the owner approves publishing, the README and docs install DeepViz from the GitHub Release assets (wheel, sdist and npm tarball) or from the git tag. They never use PyPI or npm package names that do not resolve. Reason: `pip install` and `npm install` by package name return 404 today. Cost if wrong: longer install commands until the package is published.

**D-021 Python 3.14.** CI adds Python 3.14 to the test matrix, and the package classifiers list it. Reason: every binary dependency ships cp314 wheels, including for Windows, and 3.14 is the default Python on the development machine. Cost if wrong: one more CI job (each of the 3.11 to 3.13 jobs takes 6 to 8 minutes), and a failure on 3.14 alone blocks the release.

**D-022 Updating a branch with `main` keeps its review.** When a PR's branch is updated with `main` without conflicts (`gh pr update-branch`, or a rebase without conflicts), the review of the previous head still counts if `gh pr diff` shows the same changes and CI is green on the new head. Resolving a conflict needs a new review. Reason: merging unrelated changes from `main` does not change what the reviewer checked, and a fresh review for every update would stall each merge after the first. Cost if wrong: an interaction between the PR and new code on `main` is missed; CI on the new head and release QA's check on `main` cover it.

**D-023 Self-contained HTML is post-1.0.** ECharts and G2 pages keep loading their pinned jsDelivr scripts and say so once per page; Matplotlib, Plotly and Vega-Lite cover offline use. Reason: inlining adds about 1.1 MB per page for each of the two engines, puts about 2.2 MB of vendored scripts in the wheel, and needs license and checksum handling. Cost if wrong: users who need offline ECharts or G2 wait for a later release.

**D-024 Contract additions for 1.0.0.** CORE lands two PRs before dependent work:
- PR A: one helper, `axis_titles(records, spec)`, that produces the D-008 and D-008a titles from the rows and the spec the engines already receive. Engines adopt it in their own PRs, and no other region's function signatures change.
- PR B: one additive contract PR, merged alone, adding dashboard child `span` (1 to 12), kind `stat` with an optional sparkline, `x_title` and `y_title` (which override the D-008 titles), `unit`, an enumerated `number_format` (no format strings), and the gauge `y_domain`. Defaults keep every existing spec validating and rendering as before.

Dual-axes charts are `post-1.0`. Reason: these additions close the largest gaps to benchmark-quality charts and Grafana-class dashboards (`docs/research/benchmark/gap-analysis.md`) while staying declarative. Cost if wrong: an addition that cannot be finished and tested in time is left out of PR B.

**D-025 Handle-like data and typed tool schemas.** A dict passed as data whose `dataset_id` or `file` key holds a string, together with other keys, is rejected with an error that shows the handle form (`{"dataset_id": ...}` or `{"file": ...}` alone). A dict of columns (list values) stays data even when a column is named `file` or `dataset_id`. Errors for handle-like or path-like input name the explicit form. The tool and MCP schemas describe `data` as an array of records, an object of columns or a string, and accept everything they accept today. Reason: such dicts were silently charted as one-row data, and untyped `data` gave models no shape to follow. Cost if wrong: a caller who meant a one-row record with a string `file` field gets an error and wraps the record in a list.

**D-026 Contract PR scope.** The contract PR (#118) may update the tests that pin the old contract: the expected dumps in `tests/fixtures/schema-parity.json`, the `validateSpec({})` pin in the npm contract test, and the kind table in `tests/test_acceptance_matrix.py`. It may also edit the two small hooks that draw and record the `stat` fallback in `matplotlib_figure` and `render.py`. These edits happen under claims recorded by the lead. `stat` stays in that PR, and `y_domain` applies only to gauges in 1.0. Reason: any additive field or kind changes those pins, and splitting `stat` out would need the same claims twice. Cost if wrong: one larger review.

The claim also covers other assertions that pin the old kind list, field set, schema defaults or kind count, but only to add the agreed kind or fields. Every changed assertion is listed under "Claimed edits" in the PR body. This is not permission to weaken unrelated behavior or suppress a real regression.

**D-027 Dark diverging scale.** In the dark theme the diverging midpoint is a neutral gray with at least 1.5:1 contrast against the surface, so zero-valued cells stay visible. The two ends keep RdBu's hues, with at least 3:1 contrast against the surface. The light theme keeps RdBu with #f7f7f7 in the middle. Reason: RdBu's near-white midpoint glares on a dark panel, and a midpoint equal to the surface would hide zeros. Cost if wrong: dark heatmaps look different from light ones.

## Execution and recovery rulings (2026-12-01)

**D-028 Post-merge evidence and CI recovery.** Each merged change still needs green CI and an independent focused check on its exact `main` SHA before it counts as delivered, as `AGENTS.md` requires. Resource limits may queue the focused checks; they do not waive them. Pause further merges when `main` is red. For an infrastructure failure, record the workflow, SHA, failed job and cause before a targeted rerun; record its actual result rather than treating the rerun request as a pass. A watcher failing to contact GitHub is not the workflow's verdict. A product failure follows the revert-or-small-fix rule in `AGENTS.md`.

Reason: a provisional local note proposed batching checks, but neither PR CI nor a later batch proves that each merged SHA was independently checked. This entry preserves the delivery rule rather than relaxing it. Cost if wrong: release progress waits for evidence and infrastructure recovery.

**D-029 Order evidence must be able to fail.** A regression test for an ordering rule uses input that the old behavior would reorder. For D-007, use a non-decreasing funnel such as 100, 120, 80, assert the emitted order setting, and inspect stage order in a browser. A decreasing funnel cannot establish this behavior. Representative gallery fixtures may still decrease.

Reason: identical before and after images did not test TS-3's funnel-order fix. Cost if wrong: another adversarial fixture to maintain.

**D-030 Static tables are legible and bounded.** Matplotlib PNG and SVG and Vega SVG draw only the rows that fit legibly, show "Showing N of M rows" on the image when truncated, and record that truncation in `warnings`. HTML pages keep the full HTML table under D-015. A table inside the cell budget must render in under 10 seconds on the development laptop.

Reason: a 2,000-by-3 table used more than 60 seconds of CPU in Matplotlib, and 2,000 rows cannot be read in a 520 px image. Cost if wrong: static previews omit rows, with the omission disclosed; HTML and the manifest retain the data.

**D-031 Dashboard sizing.** Dashboard child charts are at least 280 px tall unless the child sets its own height. A static Matplotlib dashboard keeps the dashboard width and uses the larger of its specified height and the height its rows need. Static Vega dashboards keep their content size because a concatenated view cannot be fitted to a fixed canvas without shrinking its content. Do not scale static text below its specified font size.

Reason: squeezing eight 440-by-200 panels into 900-by-520 drew text at about 7 px. Cost if wrong: taller dashboard images.

**D-032 Lines follow their x axis.** Line and area marks join numeric and date x values in value order, and text x values in first-appearance category order. Ties keep input order; other marks are unchanged. Tests use unsorted x input under D-029. D-035 specifies how missing x values are handled.

Reason: unsorted input drew tangled lines in Matplotlib and Vega (CORE-2, P1). Cost if wrong: callers who intentionally encoded a path through input order need a different representation.

**D-033 Bound the native Plotly heatmap grid** (amends D-011). Use a native heatmap grid when the number of distinct x values times distinct y values is at most 1,000,000 cells. Above that limit, draw markers for non-empty cells and record the grid size and fallback in `warnings`.

Reason: a 2,000-by-2,000 sparse diagonal used 132.6 MB in Chromium as a dense grid; bounding allocation avoids that cost. Cost if wrong: very large sparse heatmaps use a disclosed marker representation rather than native grid cells.

**D-034 Integrity for pinned CDN scripts.** ECharts and G2 script tags carry the pinned file's SHA-384 `integrity` value and `crossorigin="anonymous"` (#112). Test servers intercepting those URLs must return `Access-Control-Allow-Origin: *`, matching the CDN, or Chromium will block the script. A harness failure is not fixed by removing integrity checks.

Reason: pinned versions alone do not verify downloaded bytes, and local interception otherwise fails CORS. Cost if wrong: mismatched scripts fail closed until the pin and hash are deliberately updated together.

**D-035 Missing x values are disclosed** (amends D-032). Do not draw rows with missing x values (`None`, NaN or blank text) in line, area or scatter marks, in any engine. Record the omitted count in `warnings` as "N rows without an x value are not drawn". Remaining line and area points keep D-032 order. A missing x value never decides the axis type. CORE's shared ordering helper (#138) drops and counts these rows; engines use its result.

Reason: a point without x has no place on a value or time axis, and retaining input order whenever one x is missing restored the tangled lines found in #136 and #138. Cost if wrong: rows disappear from marks, but their count is explicit rather than silently misplaced.

**D-036 Multi-series area charts are not stacked.** When `color` creates multiple area series, every engine keeps the normalized values and source-series order unchanged; it must not stack or normalize one series against another. Use a solid outline in the series palette color with a low-opacity fill so overlapping areas remain distinguishable, and retain the same series color in the legend. Reason: stacking changes the meaning of the caller's values, while overlapping translucent fills blend the earlier series into a color that disagrees with its legend. Cost if wrong: low-opacity fill and outlines look different from opaque-area defaults in other chart libraries.

**D-037 Eight-worker limit and outage recovery.** The owner's limit is eight concurrently running subagent sessions, excluding LEAD. This supersedes the earlier local allowance of twelve; port and slot identifiers are not concurrency allowances. Only LEAD starts or resumes workers, after checking current capacity. Record running, paused, blocked, failed and completed states separately. Preserve branches, worktrees, uncommitted work and review evidence during an outage. Do not repeatedly launch replacement sessions or retry account allocation when the service has no available accounts.

Reason: the owner lowered concurrency during recovery, and stale roster entries otherwise cause duplicate work and misleading capacity reports. Cost if wrong: fewer tasks advance in parallel. Ownership, independent review and owner-reserved approvals are unchanged.

The eight-worker entry was numbered D-036 in the unmerged #149 draft. Its delivery uses D-037 because main already assigned D-036 to the area-chart rule. The existing D-036 text and meaning are preserved. This numbering correction changes no scope or acceptance threshold; the conflict resolution requires a fresh independent review.

## Release scope

This is the scope decision for all 39 gaps in [the benchmark analysis](../research/benchmark/gap-analysis.md), not a completion report. `fix`, `add` and `post` below mean `fix-for-1.0`, `add-for-1.0` and `post-1.0`. An issue or PR is a tracking pointer, not evidence that a gap has shipped. Completion still requires the [definition of done](README.md#definition-of-done-for-100) on one release SHA.

Q1B's proposals are retained except C4, deferred by D-023, and the range part of C8, accepted by D-024 and D-026. C8 thresholds remain deferred. The first named role leads delivery; related engine work remains with its owner.

| ID | Gap | Final tag | Owner | Decision and tracking, not completion |
|---|---|---|---|---|
| C1 | Single-value KPI or stat kind | add | CORE; DASH, TS, engine owners | D-017, D-024, D-026; #118 defines the contract. A fallback alone does not deliver the dashboard KPI tile. |
| C2 | Per-panel dashboard sizing | add | CORE; DASH, R1, TS | D-024 `span`, D-031 sizing; #118 plus dashboard layout adoption. |
| C3 | Axis-title, unit and number-format fields | add | CORE; engine owners, TS | D-024; #102 helper and #118 fields. Engine adoption is required. |
| C4 | Self-contained ECharts and G2 HTML | post | DASH; R2, R3, DOC | D-023: defer vendored bundles and their packaging cost; keep pinned CDN loading and disclose it. Integrity remains required by D-034. |
| C5 | Dual-axis combo charts | post | CORE | D-024: defer the new contract and multi-axis rendering work. |
| C6 | Additional AntV-only kinds | post | CORE | Defer new kinds such as waterfall, sankey and word cloud; first make the existing kind set correct. |
| C7 | Additional Grafana-only panels | post | CORE; DASH | Defer bar gauges, state timelines and other new panel contracts; stat and span are the bounded 1.0 additions. |
| C8 | Gauge range and thresholds | add | CORE; R1, R2, R3, TS | D-024 and D-026 accept min/max through gauge-only `y_domain` (#118). Threshold configuration remains post-1.0. |
| C9 | Legend calculations | post | R1; R2, R3, TS | Defer computed legend summaries; readable, accurate existing legends remain required. |
| C10 | Crosshair linking, variables, time picker and refresh | post | DASH | Defer cross-panel application state and controls beyond the static dashboard contract. |
| C11 | Basemaps and choropleths | post | CORE; R2 | Defer new geographic data and asset requirements; correct existing geo charts first. |
| C12 | Mean, target and threshold annotations | post | CORE; engine owners | Defer a new annotation contract rather than adding engine-specific executable options. |
| C13 | More than light and dark themes | post | DASH | D-018: make both existing themes correct before adding themes. |
| C14 | Deeper sunburst and treemap hierarchies | post | CORE | Defer a hierarchy contract expansion; existing one-level values and labels must be correct. |
| C15 | More MCP transports and tool filtering | post | AGT | Defer transport and configuration expansion; keep the current stdio surface. MCP 2.x stays owner-reserved. |
| C16 | Prompt chart-selection, title and unit guidance | fix | AGT | Story #18; #132 covers tool forms and retry rules. Explicit chart-selection guidance still needs verification. |
| C17 | Undisclosed Plotly square-marker heatmap | fix | R2 | D-011 amended by D-033; #111 must implement the bounded grid and disclose the large-grid fallback. |
| C18 | Vega radar, sunburst and gauge fallbacks | post | R1 | Defer native replacements. Fallback disclosure and essential visible values remain 1.0 requirements; #123 covers value labels. |
| Q1 | Repeated chart titles | fix | DASH | D-016; #120 makes the shell own the sole page and panel titles. |
| Q2 | Aggregation-aware axis titles and meaningful geo titles | fix | CORE; engine owners, TS | D-008 and D-008a; #102 helper, then engine adoption and TS-7. |
| Q3 | Number and unit formatting | fix | R1; R2, R3, DASH, TS | D-024 fields in #118; #123 value labels. Axis and tooltip adoption still require evidence. |
| Q4 | Missing part-to-whole and ECharts value labels | fix | R3; R2 | #133 covers G2 labels; small-canvas readability and ECharts values must also be checked. |
| Q5 | G2 gauge lacks value and range | fix | R3 | #143; C8 adds configurable range, not permission to omit a visible value or scale. |
| Q6 | Funnel values and stage order | fix | R1; R2, R3, TS | D-007, D-029; #123, #143 and #147. |
| Q7 | G2 histogram bins appear categorical | fix | R3 | #135; inspect bin edges and interval rendering, not just category labels. |
| Q8 | G2 radar polygon and labels | fix | R3 | #129; the narrow-width label defect remains tracked separately. |
| Q9 | G2 point visibility and bubble-size legend | fix | R3 | #129; marker visibility does not establish that every legend layout passes. |
| Q10 | G2 heatmap ramp and internal legend titles | fix | R3; DASH | #94 tokens and #129 essentials; sequential-ramp adoption and a meaningful measure legend still need checking. |
| Q11 | Redundant legends | fix | R3 | G2 plan, #133 and #143; retain a legend only where it adds information. |
| Q12 | Untested dark theme | fix | DASH; engine owners, Q1 | D-018, D-027; #84 scorecard, #94 tokens and #110 theme fixes. Final scoring still covers every case. |
| Q13 | G2 part-to-whole palette mismatch | fix | R3; DASH | D-013 and #94; adopt the shared palette in every affected G2 kind. |
| Q14 | Low-contrast tick labels | fix | DASH; R2, R3 | #94 tokens, #86 tracking; each engine must adopt and meet the text-contrast bar. |
| Q15 | Fixed two-column dashboard layout | fix | DASH | D-024 span/stat and D-031 sizing; #118 and #120 are prerequisites, not delivery of the responsive grid. |
| Q16 | Repeated provenance | fix | DASH | #120; compact disclosure must retain the information agents and readers need. |
| Q17 | View-data headers break words | fix | DASH | #120; inspect narrow and dashboard layouts. |
| Q18 | Tables drawn as chart text on HTML pages | fix | DASH; R1 for static images | D-015 shell tables (#121); D-030 separately governs static previews. |
| Q19 | Unrealistic box and violin fixtures | fix | Q1 | #84; use distributions, not one observation per category. |
| Q20 | Plain Matplotlib styling | fix | R1 | Adopt the shared design tokens within the existing chart contract; verify light and dark output. |
| Q21 | G2 tooltips and time-axis browser evidence | fix | R3; Q1 | Run real browser checks; a native spec or a page without console errors is not sufficient evidence. |

Counts: **23 fix-for-1.0**, **4 add-for-1.0**, **12 post-1.0**; **39 total**. Scope does not waive P0/P1 blockers or accept any P2 by implication. A P2 still needs an explicit, reasoned lead acceptance under the severity policy.
