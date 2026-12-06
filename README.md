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
# The GitHub Release and the git tag exist once v1.0.0 is released; until then, use a checkout (below).
# Wheel from the release assets (the sdist is deepviz_agent_toolkit-1.0.0.tar.gz)
pip install "deepviz-agent-toolkit[agents,mcp,columnar] @ https://github.com/sandeshbagmare/deepviz-agent-toolkit/releases/download/v1.0.0/deepviz_agent_toolkit-1.0.0-py3-none-any.whl"
# Or build it from the git tag
pip install "deepviz-agent-toolkit[agents,mcp,columnar] @ git+https://github.com/sandeshbagmare/deepviz-agent-toolkit@v1.0.0"
# TypeScript package from the release assets
npm install https://github.com/sandeshbagmare/deepviz-agent-toolkit/releases/download/v1.0.0/deepviz-agent-toolkit-1.0.0.tgz
```

DeepViz is not published on PyPI or npm, so version 1.0.0 installs from the assets of the
[`v1.0.0` GitHub Release](https://github.com/sandeshbagmare/deepviz-agent-toolkit/releases/tag/v1.0.0)
or from the `v1.0.0` git tag, as above.

Choose the extras you need: none for the core (models, normalization, five renderers, CLI),
`agents` for Deep Agents / LangChain `StructuredTool`s, `mcp` for the stdio MCP server, and
`columnar` for Arrow and Parquet input (pyarrow). A downloaded wheel or sdist installs the
same way: `pip install "./deepviz_agent_toolkit-1.0.0-py3-none-any.whl[mcp]"`.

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
generator, CSV/TSV/JSON/JSONL text, a `pathlib.Path` to a local file, or Arrow/Parquet (with
`[columnar]`). A `str` is always parsed as content (CSV, TSV, JSON or JSONL text), never as a
file path or URL: to read a file, pass a `Path`.
Each render writes into a fresh uniquely named directory under `output_dir` and never
overwrites existing files.

### TypeScript API

Node.js 22+. `render` returns an HTML artifact in memory; the caller chooses where to
write it, so `artifact.paths` is `[]`.

```ts
import { render, type ChartSpecInput } from '@deepviz/agent-toolkit';
import { writeFile } from 'node:fs/promises';

const rows = [
  { region: 'West', revenue: 12 },
  { region: 'East', revenue: 9 },
  { region: 'West', revenue: 5 },
];
const spec: ChartSpecInput = {
  kind: 'bar', x: 'region', y: 'revenue', aggregation: 'sum',
};

const artifact = render(rows, spec, 'vega');
await writeFile('revenue.html', artifact.html, { flag: 'wx' });
console.log(artifact.input_count, artifact.output_count, artifact.strategy, artifact.warnings);
```

Use `echarts`, `antv`, `plotly` or dependency-free `svg` in place of `vega`. `writeFile`
is Node's API, not a package export; `wx` refuses to overwrite an existing file. The
full TypeScript API is in [`packages/deepviz`](packages/deepviz).

### CLI

```bash
deepviz render examples/data/sales.csv --spec examples/data/chart.json --engine vega --output-dir out
deepviz normalize examples/data/sales.csv --spec examples/data/chart.json
deepviz recommend examples/data/sales.csv --goal comparison
deepviz mcp --output-dir out          # same as deepviz-mcp
```

`render`, `normalize` and `recommend` print JSON on stdout; `deepviz mcp` starts the
stdio server.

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
from pathlib import Path

from deepagents import create_deep_agent
from deepviz import create_tools, read_prompt

Path("data").mkdir(exist_ok=True)   # data_dir must be an existing directory

agent = create_deep_agent(
    model="provider:model-name",
    tools=create_tools("out", data_dir="data"),   # 7 StructuredTools sharing one session
    system_prompt=read_prompt("system"),
)
```

`data_dir` is optional. When it is set, it must name an existing directory, and the tools
can read files inside it through a `{"file": "sales.csv"}` handle; without it, the tools
accept inline data only.

The tools follow a profile -> recommend -> render flow: `normalize_data` returns a bounded
profile and a `dataset_id` handle instead of raw rows, so large data stays out of the
model context. [`examples/deep_agent_local.py`](examples/deep_agent_local.py) runs the real
graph with a deterministic local model (no API key); [`examples/deep_agent.py`](examples/deep_agent.py)
uses a real provider. More in [`examples/README.md`](examples/README.md).

## Chart kinds and engines

`ChartSpec.kind` accepts 19 kinds including `stat` and `dashboard` (18 non-dashboard).
Python's five engines use the paths below; accepting a kind does not imply a native layout.
Where an engine has no native layout, DeepViz renders a labeled fallback and says so
in `Artifact.warnings`. The
exception is the Python Plotly heatmap: it draws colored square markers instead of a heatmap
grid, and adds no warning.

| Kind | Matplotlib | Plotly | Vega-Lite | ECharts | G2 |
|---|---|---|---|---|---|
| bar, line, area, scatter, bubble, pie | yes | yes | yes | yes | yes |
| histogram, box, table, geo | yes | yes | yes | yes | yes |
| heatmap | yes | square markers | yes | yes | yes |
| violin | yes | yes | yes | box fallback | box fallback |
| radar | yes | yes | line fallback | yes | yes |
| treemap, funnel | yes | yes | yes | yes | yes |
| sunburst | yes | yes | pie fallback | yes | yes |
| gauge | yes | yes | bar fallback | yes | yes |
| stat | table fallback | table fallback | table fallback | table fallback | table fallback |
| dashboard (up to 24 children, 1-6 columns) | yes | yes | yes | yes | yes |

Python `stat` uses `auto` to sum an explicit `y` or count rows without `y`; optional
`x` groups the reduction, and `color` is rejected. Its warned table fallback does
not draw a native KPI or sparkline.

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
the tail into a disclosed "other" bucket. `input_count` reports the rows actually read (for a
dashboard, the largest child count), and every lossy step is described in `strategy` and `warnings`. The scale harness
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
