# Implementation audit against the research

**Re-baselined 2026-12-01 on `main` at `76fda1193439706278723637dc13dfccf06f10d9`.** This audit compares what the product source does with the research notes and the [capability contract](../capabilities.md). It is not release QA: per-kind browser checks, visual scoring and scale runs belong to the QA reports under [`docs/qa/`](../qa/TESTING-HANDOFF.md). The first audit (2026-11-27, product source `b6abc8d9`) is summarized under [History](#history-the-2026-11-27-audit).

## Evidence categories

| Category | What supports it | What it does not establish |
|---|---|---|
| Public documented API | LangChain and MCP pages P43–P45, re-fetched 2026-12-01 | Private vendor chart internals, host UI support, or every historical package version |
| Local source inspection | Named modules at `76fda119` | A runtime, browser or clean-install pass |
| CI on `76fda119` | Job logs and artifacts of [run 46541597758](https://github.com/sandeshbagmare/deepviz-agent-toolkit/actions/runs/46541597758) (GitHub keeps them for a limited time) | Live-provider behavior, every kind and encoding, scale tiers, visual acceptance |
| Design recommendation | [Architecture](../architecture.md), [scaling](scaling-and-benchmarks.md) | Implementation of the proposed sandbox, budgets or provenance fields |

The [source index](source-index.json) is a separate inventory: 15 repositories, 53 pinned repository files and 42 pages (95 URLs), all fetched again on 2026-12-01 (see the [dossier README](README.md#2026-12-01-recheck)). Reachability is not a full content, behavior or security review.

## Official contracts versus DeepViz choices

1. **Documented:** Deep Agents accepts custom tools, a model string or model instance, and `system_prompt` through `create_deep_agent` ([customization guide](https://docs.langchain.com/oss/python/deepagents/customization), P43).
   **Source-observed on `main`:** `create_tools` returns seven `StructuredTool`s: the five renderers plus `normalize_data` and `recommend_chart`. [`deep_agent_local.py`](../../examples/deep_agent_local.py) drives the real graph with a deterministic local model. Choosing a sample-aware chart and correct units remains the caller's responsibility, not something the upstream constructor guarantees.
2. **Documented:** MCP SDK v1 FastMCP exposes tools and resources, binary resource content and client `read_resource`; tool errors are marked with `isError` ([v1 server guide](https://github.com/modelcontextprotocol/python-sdk/blob/v1.x/docs/server.md), P44).
   **Source-observed on `main`:** `mcp_server.py` returns PNG `ImageContent` previews plus `ResourceLink`s with `deepviz://artifacts/<directory>/<file>` URIs, and issues at most 128 artifact resources per server lifetime. Client rendering of HTML is host behavior that MCP resource delivery does not promise.
3. **Source-observed upstream:** the SDK's stdio client builds a filtered inherited environment, and `PYTHONPATH` is not in its default list ([v1 stdio client source](https://github.com/modelcontextprotocol/python-sdk/blob/v1.x/src/mcp/client/stdio/__init__.py), P45).
   **Local decision:** [`mcp_client.py`](../../examples/mcp_client.py) forwards only a supplied `PYTHONPATH`, not the whole host environment. Without it, a client in a source checkout can launch a different installed copy of DeepViz. Installed-package users should leave it unset and check which interpreter the server runs.

These upstream URLs are mutable documentation and branch references, read on 2026-12-01. The CI run on `76fda119` installed deepagents 0.7.43, langchain-core 1.8.5 and mcp 1.30.0. That records the CI environment; it is not a new pin, a compatibility range or a claim about the latest releases.

## Capability findings C1–C8 on `76fda119`

The 2026-11-27 audit raised findings C1 to C8. Their status on `main` today:

| Finding | 2026-11-27 observation | Status on `76fda119` |
|---|---|---|
| C1 invalid Python measures | Invalid numeric values could become zero without a warning; npm rejects invalid numeric mappings. | **Changed.** `normalize.py` replaces non-finite numbers and missing mapped values with null and excludes non-numeric measures from reductions, each with a counted warning. The shared geometry step `_geometry` in `engines.py`, used by all five engines, then keeps null y values as gaps for line, area and radar and omits those records for other kinds, again with a warning. Whether each engine visibly draws the gap is not verified here. npm still rejects invalid numeric mappings instead. |
| C2 Vega gauge | Ordinary bars; the warning overstated the fallback. | **Changed.** Vega gauge is a bar fallback on a fixed 0–100 domain with an explicit fallback warning. Visual QA should confirm the rendered domain. |
| C3 Plotly heatmap | Fixed-size colored-square scatter, `rendered_kind="heatmap"`, no warning; npm emits a native z-matrix heatmap. | **Open.** Unchanged: 22 px colored squares and no fallback warning. |
| C4 kinds and counts | 18 model kinds including `dashboard`, 17 without it; Python fallbacks differ from npm rejections. | **Holds.** `ChartKind` lists 18 kinds. `_fallback` in `engines.py` warns for Vega radar, sunburst and gauge and for ECharts and G2 violin; npm's `renderers.ts` allowlist rejects unsupported kinds instead. |
| C5 assets | Python ECharts 5.6.0 and G2 5.4.8 from jsDelivr; Plotly JS embedded; Vega SVG via `vl-convert-python`. | **Changed.** Python now loads ECharts **6.1.0** and G2 5.4.8 from jsDelivr; Plotly JS is still embedded and Vega-Lite (v5 schema) is still compiled to SVG locally. npm defaults to jsDelivr for Vega 6.4.0, Vega-Lite 6.5.0, vega-embed 7.4.0, ECharts 6.1.0, G2 5.4.8 and plotly.js 4.3.0 (`render.ts`). ECharts and G2 HTML need network access when opened. |
| C6 byte and disk limits | Character, row and file limits existed; cell, record, state, spool and byte budgets did not. | **Changed.** `normalize.py` caps 1,024 fields, nesting depth 64, 64 KiB per cell, 4 KiB per field name, 256 KiB per record, 16 MiB retained and 2 MiB per Arrow batch. `render.py` caps dashboard replay at 64 MiB (1 MiB per row) and serialized output at 32 MiB. `tools.py` caps inline JSON at 1,000,000 bytes and checks the total size of each call's created files against 16 MiB after writing them. There is still no total dashboard work budget. |
| C7 install instructions | Docs used checkout or local-tarball installs because nothing was published. | **Open.** The root README now shows `pip install deepviz-agent-toolkit`, but on 2026-12-01 neither PyPI (`deepviz-agent-toolkit`) nor npm (`@deepviz/agent-toolkit`) has the package. The checkout install works. |
| C8 npm geography | `scattergeo` with no verified topology-free or offline guarantee. | **Holds.** npm Plotly geo still uses `scattergeo` (`renderers.ts`); offline behavior is still unverified. Python geo is Cartesian longitude/latitude without a basemap. |

Duplicate names are now rejected at three input boundaries: `normalize.py` raises on duplicate JSON object keys, duplicate delimited column names and duplicate Arrow schema field names. This audit read those checks but did not run tests against them.

Category order changed after the first audit. Since commit `76fda119` (#76), the Vega-Lite adapter keeps source order on nominal and ordinal axes (`sort: null` in `engines.py`), so the example bar chart reads Jan, Feb, Mar. The mapping caveats in `docs/capabilities.md` still describe the older alphabetical order (Feb/Jan/Mar) and need the same update.

## Prompt packaging

The first audit found that `deepviz.read_prompt("system")` raised `FileNotFoundError` from a source checkout because the prompts were not packaged. On `main`, `pyproject.toml` maps `prompts/v1` into the wheel as `deepviz/resources/prompts/v1`, and `read_prompt` reads that packaged copy or, in a source checkout, falls back to the repository's `prompts/v1/` directory (`__init__.py`). This audit inspected the mapping and the loader; it did not build or install a wheel.

## Executed evidence on `76fda119`

CI run 46541597758 ran on this commit. Its job logs report:

- Python 3.11, 3.12 and 3.13 test jobs: 3871 passed, 27 skipped, 9 deselected each.
- Examples (`examples/test_examples.py`, outside the default pytest `testpaths`): 2 passed.
- Safety tests: 82 passed. Browser tests: 23 passed.
- Installed renderer packages: plotly 7.2.0, matplotlib 3.11.2, vl-convert-python 1.9.0.post1, pyarrow 26.0.1.

One artifact from that run was inspected by eye. The tool-flow Matplotlib `chart.png` is titled "Monthly revenue", shows months Jan, Feb, Mar in source order on x and revenue on y from 0 to 17.5, and its bars of 12, 18 and 15 match the manifest. The Vega SVG from the same flow lists Jan, Feb, Mar in that order, and its native spec carries `sort: null`.

This is not visual acceptance of every engine, kind and theme, a live-provider run, a clean-wheel or npm install, or a scale result.

## History: the 2026-11-27 audit

The first audit ran on product source `b6abc8d9b80a8dd4e3813e5d4ef28f17f1788835` from a local worktree. Seven checkout commands exited 0: the multi-tool flow, the MCP client, the local Deep Agents graph, `deep_agent.py --help`, and the CLI `render`, `normalize` and `recommend` commands on `examples/data/sales.csv`. Each renderer reported 3 inputs, 3 normalized outputs, the sum strategy and values Jan=12, Feb=18, Mar=15. The MCP client discovered seven tools, called two renderers and read six resources. The live-model example was checked only through `--help`; no keys or live model calls were used.

That audit found and fixed one example bug: the MCP client renamed downloaded SVG and HTML files independently, so the HTML still pointed at `chart.svg`. The fix keeps safe basenames in per-renderer directories with exclusive writes, and a transport regression test covers it.

One-shot Playwright Chromium checks of the downloaded static preview and the Plotly, Vega, ECharts and G2 bar examples found no console, page or request errors; ECharts and G2 loaded their pinned CDN scripts. Visual inspection found correct label-to-height mappings and zero baselines, with three differences:

- Vega-Lite sorted the month labels Feb/Jan/Mar. Fixed on `main` by #76, as described above.
- ECharts clipped the right-end `month` x-axis name at the tested layout. Not rechecked here; visual QA has to confirm whether it still happens.
- Missing numeric values were coerced to zero. On `main` they become null with a warning (C1).

The prompt-packaging gap it reported was fixed in `f67afac`. Its local evidence (command results, browser results and screenshots under `artifacts/local/N08/`) stayed in that worktree and is not part of the repository.
