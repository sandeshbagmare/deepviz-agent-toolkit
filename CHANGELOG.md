# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [1.0.0] - Unreleased

First stable release. The tag `v1.0.0` is created only after the QA plan in
[docs/qa/TESTING-HANDOFF.md](docs/qa/TESTING-HANDOFF.md) passes on the release commit.

### Added

- **Contract.** Strict, versioned `ChartSpec` (schema version 1) with 18 chart kinds,
  dashboards of up to 24 children, `NormalizedData` and `Artifact` envelopes. The
  generated `schemas/chart-spec.schema.json` is checked for drift against the models
  (`scripts/export_schema.py`).
- **Normalization.** One-pass streaming normalization of records, column dicts, nested
  JSON with `data_path`, GraphQL `nodes`/`edges` and page lists, iterators, CSV/TSV,
  JSON/JSONL, and Arrow/Parquet through the optional `columnar` extra. Deterministic
  sampling and `sum`/`mean`/`count`/`min`/`max` reduction to `max_points`, with input
  counts, strategy and warnings for every lossy step. Per-cell, per-record, field,
  depth and retained-byte bounds.
- **Renderers.** Matplotlib (PNG/SVG/HTML), Plotly (self-contained HTML), Vega-Lite
  (SVG via `vl-convert` plus HTML), ECharts and AntV G2 (pinned jsDelivr HTML). Each render
  writes a fresh unique directory with a `manifest.json`; explicit fallback warnings
  where an engine lacks a native layout. Vega fixes for axis/legend titles, discrete
  numeric bars, gauge 0-100 fallback, multiline titles and violin facet width.
- **Recommendation and agent tools.** `recommend_chart`, `normalize_data` and five
  `render_<engine>` LangChain `StructuredTool`s from `create_tools` (the `agents` extra),
  sharing one bounded session with dataset handles; `cleanup_tools`.
- **MCP.** Local stdio server `deepviz-mcp` (the `mcp` extra) exposing the same seven
  tools, PNG previews and MCP resources for created artifacts only. File inputs are
  opt-in under `--data-dir`. Session artifacts are not evicted while their resources
  are issued.
- **CLI.** `deepviz render | normalize | recommend | mcp`, JSON on stdout.
- **Package root API.** `deepviz.normalize`, `deepviz.render`, `deepviz.recommend`,
  `read_prompt`, `create_tools`, `cleanup_tools` and `__version__`, resolved lazily so
  `import deepviz` does not load optional extras. Versioned prompts (`prompts/v1`) and
  the JSON schema ship as package resources; `py.typed` marker.
- **TypeScript.** `@deepviz/agent-toolkit` 1.0.0 under `packages/deepviz`: the same
  ChartSpec contract (schema synced from `schemas/` at build), normalization, streaming
  and browser HTML renderers.
- **Examples.** Seven-tool flow without a model, a real Deep Agents graph with a
  deterministic local model, a live-provider Deep Agent, and an MCP client.
- **Tests and tooling.** Ported regression suites for normalization, renderers, tools,
  MCP transport, security, portability, packaging, performance, the engine x kind x theme x
  source acceptance matrix, and Python/TypeScript parity. Scale harnesses for 10 to
  10,000,000 rows (`scripts/verify_python_scale.py`, `scripts/verify_scale.py`,
  `scripts/performance_suite.py`) and a raster visual check (`scripts/verify_visual.py`).
- **CI.** `python-release.yml`: Python 3.11-3.13 lint, types and full suite, TypeScript
  build/typecheck/tests/package check, wheel and sdist build with clean-install checks for
  the base, `columnar`, `mcp` and `agents` extras, smoke/security/browser evidence and
  scale evidence. Issue and PR templates and Dependabot.
- **Docs.** README, [architecture](docs/architecture.md), [capabilities](docs/capabilities.md),
  [SECURITY.md](SECURITY.md) and per-area QA handoffs under `docs/qa/`.

### Changed

- Package metadata for 1.0.0: classifiers, project URLs, `license-files`.
- The pydantic-only `chart-contract.yml` workflow was folded into `python-release.yml`.
- An empty `data_path` is rejected; it must name dot-separated components.
