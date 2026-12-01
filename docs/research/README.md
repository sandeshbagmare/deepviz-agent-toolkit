# DeepViz research dossier

**First accessed 2026-11-26. Every indexed URL and pinned file was fetched again on 2026-12-01.** These notes are design input. They do not claim that every recommendation is implemented or benchmarked. Statements about DeepViz itself were checked against `main` at `76fda1193439706278723637dc13dfccf06f10d9`; the [capability contract](../capabilities.md) is the product's own description of what ships.

## Read first

- [Library comparison and design lessons](libraries.md): 15 visualization repositories, including the upstream projects of DeepViz's five renderers, with the source files behind each comparison.
- [Public agent capabilities](agent-pipelines.md): documented chart and artifact features of ChatGPT, Claude, Gemini, Microsoft 365 Copilot and OpenCode, kept apart from labeled design inference.
- [Scaling and measurement](scaling-and-benchmarks.md): chart-specific reductions, memory accounting and a test blueprint. It contains no measured results.
- [Implementation audit](implementation-audit.md): what `main` does against these notes on 2026-12-01, with the first audit (2026-11-27) kept as history.
- [Machine-readable source index](source-index.json): exact URLs, pinned repository revisions and the 2026-12-01 recheck results.
- [Architecture](../architecture.md) and [capability contract](../capabilities.md).
- Benchmark gap analysis against AntV and Grafana: `docs/research/benchmark/gap-analysis.md`, maintained separately from this dossier.

## Method and scope

The index holds **95 distinct source URLs: 53 pinned repository files and 42 official documentation, registry or API pages**. It covers **15 distinct upstream repositories, all visualization projects**: the 14 of the first survey plus Matplotlib, added on 2026-12-01 because DeepViz ships a Matplotlib renderer. Each repository has a README, a license file and at least one runtime, compiler, schema or entry-point file in the index. A source entry point that re-exports modules is not a review of every module it imports. AVA's two branches count as **one** repository. OpenCode is a documentation review, not a source-code audit, and does not add to the repository count. These counts describe the selected evidence, not every HTTP request made.

Repository inspection means targeted static reading, not a complete dependency audit, build, penetration test or reproduction of upstream benchmarks. Development-branch HEADs were resolved and recorded before files were fetched; they are evidence snapshots, **not recommended dependency versions**. Bokeh's inspected `branch-4.0` source and its published 3.10.2 documentation, for example, are intentionally different. Pin released packages and run adapter tests before adopting anything.

Only first-party vendor docs, official project docs, upstream source files and publisher package metadata support factual claims. Search snippets, forks, badges, stars, uninspected linked projects and inherited dependency lists do not add to the count. A failed G2 source path and a rate-limited Observable hostname from the first survey were not counted; the working upstream paths are indexed.

## 2026-12-01 recheck

- Every indexed URL was fetched again and finally answered HTTP 200. Two github.com pages answered 503 to the first scripted request and 200 on retry. The DuckDB Parquet page (P26) now redirects from its `.html` address to an extensionless one; the index records the new URL.
- For each repository, the GitHub API supplied the default branch, the license it detects, the archived flag, the latest release and the current HEAD of the inspected branch. Each pinned file was then fetched at that HEAD and compared byte for byte. Of the 50 files pinned on 2026-11-26, 46 are identical. Four changed, and none of the changes affects a statement here: AVA's `ai`-branch README, the plotly.js README (version 4.3.0 to 4.3.1), deck.gl `modules/core/src/lib/layer.ts` (a loader change) and uPlot `src/uPlot.js` (log-axis code). uPlot's pinned commit is no longer an ancestor of `master` but is still fetchable. No license changed and no repository is archived.
- The load-bearing statements of the documentation pages were re-read and still appear. The one recorded inconsistency remains: the Claude file-creation article (P34) still gives conflicting defaults for Team plan network access.
- Pinned commits remain the evidence snapshot. Each record in `source-index.json` carries a `recheck` object with the date, the HTTP status and the HEAD comparison.

The first survey's OpenCode and oh-my-openagent (OmO) coordination note (`coordination.md`, records R15 and P29 to P32) is not part of this dossier. It described the multi-agent setup used to build DeepViz, not anything a DeepViz user needs. Those IDs are not reused.

## Evidence labels

- **Documented**: a public vendor or project page describes the behavior.
- **Source-observed**: the named public revision contains the implementation described; this is not a promise about every release or deployment.
- **Recommendation/inference**: our design judgment, not an assertion about a proprietary service's architecture.
- **Unverified**: needs a runtime experiment or implementation test. No unrun benchmark becomes a result.

References such as `R03` and `P18` identify records in `source-index.json`. Repository records list every counted file, including the exact license text inspected. Counts exclude failed fetches, duplicate requests and metadata-only repositories. This work does **not** support a "100+ repositories reviewed" claim, universal chart parity, 10M independent browser marks, or reverse-engineering of ChatGPT, Claude or Gemini internals.

## Decisions that shape DeepViz

1. Five engines behind one contract. On `main`, Python ships `matplotlib`, `plotly`, `vega` (Vega-Lite compiled to SVG by `vl-convert-python`), `echarts` (ECharts 6.1.0) and `antv` (**G2 5.4.8**, that is AntV G2 v5, not G2Plot). The npm package has an `svg` engine instead of `matplotlib`.
2. Normalize, validate and reduce once, then give every adapter the same bounded result. Rendering speed cannot repair a wrong aggregation.
3. Treat AVA's current AI workflow and its legacy rule-based Advisor separately. Borrow inspectable recommendation principles, not an unbounded raw-data-to-LLM path.
4. Make provenance, approximation, byte and row budgets, and unsupported capabilities visible. Raster density and viewport-query systems stay an explicit extension.
5. Keep chart specs execution-free. Upstream serializable options can still carry unsafe URLs, HTML, regexes or expressions.
