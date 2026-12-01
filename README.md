# DeepViz Agent Toolkit

Schema-driven, bounded visualization tools for Python, Deep Agents and MCP clients.
An agent (or your code) supplies data plus a strict `ChartSpec`; DeepViz normalizes
the data in one streaming pass, reduces it to at most `max_points` rows, and renders
it with one of five engines: Matplotlib, Plotly, Vega-Lite, ECharts or AntV G2.
Every render returns real files plus an `Artifact` envelope with input/output counts,
the reduction strategy and warnings for any lossy step or fallback.

Version 1.0.0. A TypeScript package with the same contract lives in
[`packages/deepviz`](packages/deepviz) (`@deepviz/agent-toolkit`).

## Install

Python 3.11, 3.12, 3.13 or 3.14.

```bash
pip install deepviz-agent-toolkit                 # core: models, normalize, 5 renderers, CLI
pip install "deepviz-agent-toolkit[agents]"       # Deep Agents / LangChain StructuredTools
pip install "deepviz-agent-toolkit[mcp]"          # stdio MCP server
pip install "deepviz-agent-toolkit[columnar]"     # Arrow and Parquet input (pyarrow)
```

From a checkout: `pip install -e ".[dev,agents,mcp,columnar]"`.

The core install already includes Matplotlib, Plotly and `vl-convert-python`, so
PNG/SVG/HTML output works without a browser. ECharts and G2 HTML load pinned scripts
from jsDelivr when opened (see [Limits](#limits)).

## Quickstart

### Python API

```python
import deepviz
from deepviz import ChartSpec

rows = [{"month": "Jan", "revenue": 12}, {"month": "Feb", "revenue": 18}, {"month": "Mar", "revenue": 15}]
spec = ChartSpec(kind="bar", x="month", y="revenue", title="Monthly revenue", aggregation="sum")

data = deepviz.normalize(rows, spec)          # NormalizedData: records, input_count, strategy, warnings
artifact = deepviz.render(rows, spec, engine="matplotlib", output_dir="out")
print(artifact.paths, artifact.input_count, artifact.output_count, artifact.warnings)
```

`data` may be a list of records, a dict of equal-length columns, nested JSON (select the
table with `data_path`), GraphQL `nodes`/`edges` responses or page lists, an iterator or
generator, CSV/TSV/JSON/JSONL text, a local file path, or Arrow/Parquet (with `[columnar]`).
Each render writes into a fresh uniquely named directory under `output_dir` and never
overwrites existing files.

### CLI

```bash
deepviz render examples/data/sales.csv --spec examples/data/chart.json --engine vega --output-dir out
deepviz normalize examples/data/sales.csv --spec examples/data/chart.json
deepviz recommend examples/data/sales.csv --goal comparison
deepviz mcp --output-dir out          # same as deepviz-mcp
```

All commands print JSON on stdout.

### MCP (stdio)

```json
{"mcpServers": {"deepviz": {"command": "deepviz-mcp", "args": ["--output-dir", "/path/to/out"]}}}
```

The server exposes `normalize_data`, `recommend_chart` and `render_matplotlib`,
`render_plotly`, `render_vega`, `render_echarts`, `render_antv`. Render results contain
metadata, a PNG preview where available, and MCP resource links for each artifact.
File inputs are disabled unless you start the server with `--data-dir DIR`; then only
files inside that directory can be read. See [`examples/mcp_client.py`](examples/mcp_client.py).

### Deep Agents

```python
from deepagents import create_deep_agent
from deepviz import create_tools, read_prompt

agent = create_deep_agent(
    model="provider:model-name",
    tools=create_tools("out", data_dir="data"),   # 7 StructuredTools sharing one session
    system_prompt=read_prompt("system"),
)
```

The tools follow a profile -> recommend -> render flow: `normalize_data` returns a bounded
profile and a `dataset_id` handle instead of raw rows, so large data stays out of the
model context. [`examples/deep_agent_local.py`](examples/deep_agent_local.py) runs the real
graph with a deterministic local model (no API key); [`examples/deep_agent.py`](examples/deep_agent.py)
uses a real provider. More in [`examples/README.md`](examples/README.md).

## Chart kinds and engines

`ChartSpec.kind` accepts 18 kinds. All five engines render all of them; where an engine has
no native layout, DeepViz renders a labeled fallback and says so in `Artifact.warnings`.

| Kind | Matplotlib | Plotly | Vega-Lite | ECharts | G2 |
|---|---|---|---|---|---|
| bar, line, area, scatter, bubble, pie | yes | yes | yes | yes | yes |
| histogram, heatmap, box, table, geo | yes | yes | yes | yes | yes |
| violin | yes | yes | yes | box fallback | box fallback |
| radar | yes | yes | line fallback | yes | yes |
| treemap, funnel | yes | yes | yes | yes | yes |
| sunburst | yes | yes | pie fallback | yes | yes |
| gauge | yes | yes | bar fallback | yes | yes |
| dashboard (up to 24 children, 1-6 columns) | yes | yes | yes | yes | yes |

Outputs per engine:

| Engine | Files (plus `manifest.json`) | Runtime |
|---|---|---|
| `matplotlib` | PNG, SVG, HTML preview | Local, static |
| `plotly` | HTML with embedded Plotly.js | Local, interactive |
| `vega` | SVG (compiled by `vl-convert`), HTML | Local |
| `echarts` | HTML (ECharts 6.1.0) | Loads script from jsDelivr |
| `antv` | HTML (G2 5.4.8) | Loads script from jsDelivr |

Geo plots use longitude=x, latitude=y without a basemap. Treemap and sunburst treat each
`x` value as a first-level child. Details and caveats: [docs/capabilities.md](docs/capabilities.md).

## Scale and reduction

Normalization reads input once as a stream and keeps at most `max_points` rows
(default 2,000, range 10-100,000). Aggregations: `auto`, `none`, `sample`, `sum`, `mean`,
`count`, `min`, `max`. Sampling is deterministic and order-preserving; group overflow merges
the tail into a disclosed "other" bucket. `input_count` always reports the rows actually
read, and every lossy step is described in `strategy` and `warnings`. The scale harness
(`scripts/verify_python_scale.py`, `scripts/verify_scale.py`) exercises 10 to 10,000,000 rows.

## Safety

- `ChartSpec` is strict: unknown fields are rejected and no field accepts code, callbacks,
  expressions, formatter strings or remote URLs.
- DeepViz never uses `eval`, `exec` or a shell on spec content, and never fetches remote data.
- Titles, labels, field names and cell values are escaped in HTML, SVG and script-embedded JSON.
- File input is opt-in and confined to an explicit `data_dir`; MCP exposes only artifacts it
  created, never arbitrary filesystem paths.
- Artifacts go into fresh unique directories; existing files are never overwritten.

See [SECURITY.md](SECURITY.md) for the threat model and reporting.

## Limits

- Inline tool data is capped at 1,000,000 encoded bytes; each artifact at 16 MiB; rendered
  output at 32 MiB; dashboard replay spool at 64 MiB. Normalization caps 1,024 fields,
  nesting depth 64, 64 KiB per cell and 256 KiB per record.
- ECharts and G2 HTML need network access to jsDelivr when opened. Matplotlib, Plotly and
  Vega-Lite output works offline.
- An HTML file is not a native chat widget: MCP hosts decide how to show resources.
- Ten million input rows are summarized into a bounded chart, not ten million marks.
- Distribution charts (histogram, box, violin) are computed from the bounded rows.

## Development

```bash
python -m pytest -m "not scale"      # Python suite
ruff check . && mypy
npm ci && npm run build && npm test  # TypeScript package
```

The release testing plan is [docs/qa/TESTING-HANDOFF.md](docs/qa/TESTING-HANDOFF.md).
Architecture: [docs/architecture.md](docs/architecture.md). Changes: [CHANGELOG.md](CHANGELOG.md).

## License

MIT. See [LICENSE](LICENSE).
