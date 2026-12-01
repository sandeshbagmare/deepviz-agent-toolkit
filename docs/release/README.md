# Release documents for DeepViz 1.0.0

These files record how 1.0.0 was scoped, built and checked. They are release records, not user documentation; the user-facing docs are the [README](../../README.md), [`docs/capabilities.md`](../capabilities.md) and [`docs/architecture.md`](../architecture.md). Contributor rules are in [`AGENTS.md`](../../AGENTS.md).

| Document | Owner | What it records |
|---|---|---|
| [`decisions.md`](decisions.md) | release lead | The 1.0.0 scope and every release decision: date, decision, reason, and what it costs if wrong. Gaps are tagged `fix-for-1.0`, `add-for-1.0` or `post-1.0`. |
| `branch-reconciliation.md` and `branch-reconciliation.json` | branch audit | Every archived tag, local-only branch, uncommitted worktree and PR ref, with its disposition (ON-MAIN, SUPERSEDED, PORT, REJECT or EVIDENCE-ONLY) and the evidence for it. |
| `issue-map.md` | branch audit | For every open story and epic: acceptance criteria, where the evidence comes from, current gaps, owner. |
| `visual-scorecard.md` and `visual-scorecard.json` | visual QA | One row per engine x kind x theme with rubric scores, screenshot link and source SHA. Scored on the baseline, after each visual change, and on the release SHA. The author of a change never scores it. |
| `agent-scenarios.md` | release QA | About 20 realistic agent tasks run through MCP and a local Deep Agent: the recommended kind, the values checked and the rubric result. |

Related records elsewhere:

- `docs/qa/release-1.0.0-<sha8>.md`: the full test matrix on one exact SHA.
- [`docs/qa/TESTING-HANDOFF.md`](../qa/TESTING-HANDOFF.md): the commands behind each test gate.
- `docs/research/benchmark/gap-analysis.md`: capability and quality gaps against AntV's agent chart tools and Grafana dashboards.
- `docs/gallery/`: curated renders regenerated from the release SHA, each with the spec and data that produced it.

## Definition of done for 1.0.0

Every item holds on one `main` SHA, the release SHA:

1. **Branch reconciliation.** Every unit of unique code in archive tags, local-only branches, uncommitted worktrees and PR refs is on `main` or has a written disposition.
2. **Issues.** No open bug targeted at 1.0.0. Every story and epic is closed with an evidence comment or moved to `post-1.0` with the reason.
3. **Chart quality.** The scorecard meets the bar for every engine x kind x theme, with no open P0 or P1 visual defect, and the gallery is regenerated from the release SHA with every image opened and checked.
4. **Dashboard quality.** The dashboard checklist passes for every engine, light and dark.
5. **Tests.** The full matrix passes on the release SHA, with every skip justified as environmental.
6. **CI.** Both workflows are green on the release SHA and their artifacts were downloaded and inspected.
7. **Docs.** README, CHANGELOG, capabilities, architecture, SECURITY, examples and research match what ships, and the README shows real images rendered by the release SHA.
8. **Release.** An annotated `v1.0.0` tag on the release SHA and a GitHub Release with notes, gallery images, the wheel, the sdist and the npm tarball.

## Chart rubric

Each engine x kind x theme is scored 0 (fails), 1 (acceptable) or 2 (benchmark quality) on ten criteria. The 1.0.0 bar is no 0 on any criterion and a total of at least 16 of 20.

1. **Correct values.** Marks match the data and aggregation exactly, checked against the HTML data table or the manifest.
2. **One clear title.** No duplicates between page, panel and chart.
3. **Axis titles.** Meaningful and aggregation-aware ("count", "sum of revenue", "mean of latency"), with consistent capitalization across engines.
4. **Ticks and numbers.** No overlap or clipping; thousands separators, K/M/B, dates and percentages formatted; text contrast at least 4.5:1 on both themes.
5. **Legend.** Present only when it adds information, and never covering marks.
6. **Kind essentials.** Pie, sunburst and treemap show labels or percentages; a gauge shows its value and range; a funnel shows stage order and values; histogram bins read as ranges; box and violin show a distribution on realistic data; radar polygons and axis labels are readable; scatter and bubble markers are clearly visible; a heatmap has a perceptually ordered color scale with a legend.
7. **Theme.** Light and dark are both correct: background, text, grid and palette, with no transparency or contrast bugs.
8. **Palette.** One consistent, colorblind-safe default across engines; a series keeps its color across panels.
9. **Layout.** Nothing clipped at the 240 px minimum width or at 900 x 520, and no large dead areas.
10. **Disclosure.** Fallbacks, sampling and network needs are disclosed compactly, not as paragraphs under every chart.

## Dashboard checklist

- One page title, one title per panel, and panel details behind an info affordance or a one-line footer.
- A responsive grid with aligned panels and consistent gutters; table panels sized to their content; no horizontal scroll at 1280 x 800 or 1920 x 1080.
- Page-wide notes (for example, that ECharts and G2 load scripts from jsDelivr) appear once per page.
- A consistent theme across all panels, with dark mode treated as first-class.
- Single values can be shown as KPI or stat panels.
- Time-series panels have real time axes, gridlines and tooltips.
- "View data" stays available for accessibility, collapsed by default, and its table never breaks words mid-word.

## Severity

**P0** wrong data, security hole, crash or data loss. **P1** essential information missing or misleading. **P2** readability or layout defect. **P3** cosmetic. P0 and P1 block the release; P2 is fixed or explicitly accepted with a reason; P3 may move to post-1.0.
