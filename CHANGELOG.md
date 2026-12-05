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
- **CI.** `python-release.yml` and `npm-foundation.yml` (Node 22/24 build, typecheck, schema, tests, pack, materialized and native consumers). `python-release.yml`: Python 3.11-3.14 lint, types and full suite, TypeScript
  build/typecheck/tests/package check, wheel and sdist build with clean-install checks for
  the base, `columnar`, `mcp` and `agents` extras, smoke/security/browser evidence and
  scale evidence. Issue and PR templates and Dependabot.
- **Docs.** README, [architecture](docs/architecture.md), [capabilities](docs/capabilities.md),
  [SECURITY.md](SECURITY.md) and per-area QA handoffs under `docs/qa/`. The source-backed
  research dossier in [`docs/research/`](docs/research/README.md), rechecked on 2026-12-01
  against upstream sources and `main` (#19, #82), and the 1.0.0 benchmark gap analysis
  against AntV agent charts and Grafana dashboards in
  [`docs/research/benchmark/gap-analysis.md`](docs/research/benchmark/gap-analysis.md) (#19, #85).

### Changed

- Package metadata for 1.0.0: classifiers (Python 3.11 to 3.14), project URLs, `license-files`.
- The pydantic-only `chart-contract.yml` workflow was folded into `python-release.yml`.
- An empty `data_path` is rejected; it must name dot-separated components.
- The PR template's evidence table follows review policy D-001: one independent reviewer per PR, plus a visual QA sign-off for PRs that change rendered output (#26, #83).
### Fixed
- ECharts is pinned to the reviewed patched 6.1.0 in `engines.py`; CI serves the SHA-256-verified 6.1.0 file to the real-Chromium acceptance (#57, #74).
- AntV legend labels are compact and outward-rounded for ill-conditioned or subnormal heat domains (#67).
- Python 3.13 `itertext()` skips SVG comments; the N09/acceptance oracles now collect comment text explicitly (#72).
- `recommend_chart` re-reads registered sources for bare handles and uses the cached profile for `dataset_id` unless the file changed.
- TypeScript Plotly text uses numeric quote entities so labels and legend stay literal (#36); browser readiness rejection and `renderError` for a denied CDN runtime are covered by a real-Chromium test (#35).
- Plotly dependency range widened to `>=6,<8` (tests pass on 7.2.0).
- A source-tree copy of the schema resource is kept in sync by `export_schema.py`; `__version__` prefers the checkout's `pyproject.toml` (#64).
- `python-release.yml` lets `main` runs finish; only superseded PR runs are cancelled.
- Matplotlib and Vega draw the bars and finite ticks for +/-1e308 y ranges (#75, 1905f8f2).
- Docs: the README installs from the GitHub Release assets or the `v1.0.0` git tag instead of unpublished package names (D-020), and its Deep Agents snippet creates the `data_dir` it passes (#99). README, `docs/capabilities.md`, SECURITY.md and `docs/research/` now match `main` on string data, heatmaps, Vega-Lite category order, dashboard `input_count`, duplicate-key checks, offline engines and the Matplotlib SVG backend.

### Known open items at this checkpoint
- #73 (post-1.0): MCP 2.x support.
- Renderer ports (#61, #67, #71) are closed. Old branches are preserved as `archive/*` tags (including `archive/release-candidate`); superseded PR #31 and the four stale remote branches are gone.
- Independent QA reports on `1905f8f2` are in [docs/qa/qa1-main-suite.md](docs/qa/qa1-main-suite.md) and [docs/qa/qa2-install-scale.md](docs/qa/qa2-install-scale.md); release QA runs the plan in [docs/qa/TESTING-HANDOFF.md](docs/qa/TESTING-HANDOFF.md) on the release commit.
