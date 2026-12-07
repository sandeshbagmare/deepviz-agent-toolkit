# @deepviz/agent-toolkit

Validated, bounded visualization artifacts for TypeScript and JavaScript agents.
Version **1.0.0**: ESM with TypeScript declarations, Node.js **22+**, zero runtime
dependencies. It is the JavaScript counterpart of the Python `deepviz` package and
shares its canonical `ChartSpec` JSON Schema and versioned prompts.

An agent (or your code) produces a small JSON `ChartSpec`; the toolkit validates it
strictly, normalizes and reduces the data to a bounded size, and returns a
self-contained HTML (or native SVG) artifact plus metadata describing every
lossy step. Chart specs never carry code, renderer options or URLs.

## Install

From a checkout of this repository, build and pack the workspace package:

```sh
npm ci
npm run build
npm pack --workspace @deepviz/agent-toolkit
```

Then install the tarball into your project:

```sh
npm install /absolute/path/to/deepviz-agent-toolkit-1.0.0.tgz
```

## Validate a spec

`validateSpec` applies the contract defaults and rejects unknown keys, wrong types,
out-of-range sizes and invalid dashboards with a `ValidationError`. It never
coerces strings into numbers.

```ts
import { validateSpec, ValidationError } from '@deepviz/agent-toolkit';

const spec = validateSpec({ kind: 'line', x: 'day', y: 'sales' });
console.log(spec.max_points, spec.width, spec.height); // 2000 900 520

try {
  validateSpec({ kind: 'bar', onclick: 'alert(1)' });
} catch (error) {
  if (error instanceof ValidationError) console.error(error.message); // extra key rejected
}
```

## Normalize data

`normalize` accepts record arrays, column objects, nested/GraphQL responses and
JSON/JSONL/CSV/TSV text, and reduces them to at most `max_points` rows.

```ts
import { normalize } from '@deepviz/agent-toolkit';

const result = normalize('region,revenue\nWest,12\nEast,9\nWest,5\n', {
  kind: 'bar', x: 'region', y: 'revenue', aggregation: 'sum',
});
console.log(result.records);     // [{ region: 'West', revenue: 17 }, { region: 'East', revenue: 9 }]
console.log(result.input_count); // 3
console.log(result.strategy);    // 'sum'
console.log(result.warnings);    // every lossy change is explained here
```

For large or paged sources, `normalizeStream` consumes an async or sync iterable
of records/pages without retaining the source rows.

## Render to browser HTML or native SVG

```ts
import { render, type ChartSpecInput } from '@deepviz/agent-toolkit';
import { writeFile } from 'node:fs/promises';

const spec: ChartSpecInput = {
  kind: 'bar', title: 'Revenue', x: 'region', y: 'revenue',
  aggregation: 'sum', max_points: 2000,
};
const data = [
  { region: 'West', revenue: 12 },
  { region: 'East', revenue: 9 },
  { region: 'West', revenue: 5 },
];

// Browser engines: 'vega' (default), 'echarts', 'antv', 'plotly'.
const artifact = render(data, spec, 'vega');
// The caller controls the destination. `wx` avoids overwriting existing files.
await writeFile('revenue.html', artifact.html, { flag: 'wx' });
console.log(artifact.input_count, artifact.output_count, artifact.strategy); // 3, 2, sum

// Native SVG needs no JavaScript library or network access.
const native = render(data, spec, 'svg');
await writeFile('revenue.svg', native.renderer_spec.spec.svg as string, { flag: 'wx' });
await writeFile('revenue-svg.html', native.html, { flag: 'wx' });
```

The package performs no filesystem writes, URL ingestion, shell execution, or
arbitrary expression evaluation. `paths` is consequently `[]`; callers may set
their own artifact paths after safely writing `html`. Use `buildRendererSpec`
to get the engine-native spec (Vega-Lite, ECharts option, G2 options, Plotly
figure or SVG markup) without HTML.

## Prompts for agents

The package ships the canonical versioned prompts as raw Markdown
(`prompts/v1/README.md`, `system.md`, `request.md`). Load them in Node.js ESM and
pass them to your model alongside the JSON Schema:

```js
import { readFile } from 'node:fs/promises';
import { chartSpecSchema } from '@deepviz/agent-toolkit';

const systemPrompt = await readFile(
  new URL(import.meta.resolve('@deepviz/agent-toolkit/prompts/v1/system.md')),
  'utf8',
);
// e.g. messages = [{ role: 'system', content: systemPrompt }], with
// chartSpecSchema as the structured-output / tool-argument schema.
```

The `README.md` and `request.md` subpaths use the same versioned prefix. These are
byte-identical copies of the repository's `prompts/v1/` files, not executable
templates. Prompt text is guidance, not a security sandbox: always run the model's
output through `validateSpec` (the render functions do this for you).
## Public API

| Export | Behavior |
| --- | --- |
| `validateSpec(input?: unknown): ChartSpec` | Strict runtime validation, fresh defaults, rejects extra keys and invalid dashboards. |
| `normalize(data: unknown, spec?: unknown): NormalizedData` | Normalize and reduce JSON-compatible data or delimited text. |
| `normalizeStream(source: AsyncIterable<unknown> \| Iterable<unknown>, spec?: unknown): Promise<NormalizedData>` | Consume records/pages incrementally without retaining source rows. |
| `buildRendererSpec(data, spec?, engine?): RendererResult` | Return bounded normalized data, resolved ChartSpec, engine-native `spec`, and dashboard `children`. |
| `render(data, spec?, engine?, options?): HtmlArtifact` | Return HTML and metadata; defaults to `vega`. |
| `renderStream(source, spec?, engine?, options?): Promise<HtmlArtifact>` | Single-chart streaming equivalent; streaming dashboards are explicitly rejected. |
| `createTools(options?): RenderTool[]` | Five framework-neutral agent helpers: `render_vega`, `render_echarts`, `render_antv`, `render_plotly`, `render_svg`. |
| `chartSpecSchema`, `defaultAssets` | Canonical structural JSON Schema and pinned default browser asset URLs. |
| `ValidationError`, `chartKinds` | Validation error class and contract chart-kind list. |

Types include `ChartSpec`, `ChartSpecInput`, `NormalizedData`, `DataRecord`,
`Scalar`, `Artifact`, `HtmlArtifact`, `BrowserEngine`, `Engine`, `RenderOptions`,
`RendererResult`, and `RenderTool`. The shared Python `Engine` union includes
`matplotlib`; this JavaScript implementation does **not** run Matplotlib.
`BrowserEngine` is `'vega' | 'echarts' | 'antv' | 'plotly' | 'svg'`.

```ts
import schema from '@deepviz/agent-toolkit/chart-spec.schema.json' with { type: 'json' };
```

The shipped schema is copied from Python's `ChartSpec.model_json_schema()`.
The build copies it from the repository's canonical `schemas/chart-spec.schema.json`
(`npm run schema:check` asserts they are identical). Both the JSON Schema and
`validateSpec` encode dashboard composition.
JavaScript validation does not coerce strings into numbers. Model-authored
schemas cannot supply code, renderer options, or URLs.

### Contract defaults

`version: 1`, `kind: 'bar'`, `title: 'Visualization'`, `description: ''`,
`x/y/color/size/data_path: null`, `format: 'auto'`, `aggregation: 'auto'`,
`max_points: 2000`, `width: 900`, `height: 520`, `theme: 'light'`, `charts: []`,
`columns: 2`.

Bounds: title 500 Unicode characters, description 2000; `max_points` 10â€“100000;
width 240â€“4096, height 200â€“4096, columns 1â€“6, dashboard children at most 24.
All sizes/counts are integers. Optional fields accept strings or null.

## Inputs and reductions

Supported directly:

- Record arrays and scalar arrays (scalar values become `{ index, value }`).
- Equal-length column objects, e.g. `{ x: ['a', 'b'], y: [1, 2] }`.
- Nested objects/arrays flattened to dotted field names/indices; colliding keys fail.
- GraphQL `edges[].node`, `nodes`, `data`, `items`, `results`, `records`,
  and `pages`; page arrays are traversed without truncating later pages.
- Explicit dot-separated `data_path`, including traversal across page arrays
  and numeric indices, e.g. `pages.data.users` or `data.rows.1`. Missing branches
  and null GraphQL nodes are skipped with warnings; wholly unmatched paths fail.
  Ambiguous collections require an explicit path; malformed GraphQL edges fail.
- JSON text; explicit `format: 'jsonl'`; CSV/TSV with quoted delimiters,
  escaped quotes, embedded newlines, BOM, and CRLF. Duplicate headers and
  inconsistent column counts are errors. CSV/TSV empty cells become null;
  finite JSON-number syntax becomes a number; other cells remain strings.

`auto` text detection chooses JSON for `[`/`{`, TSV for a tabbed first line,
otherwise CSV. Use explicit `jsonl` for JSON Lines. Arrow/Parquet tokens remain
in the shared contract, but binary ingestion requires an external adapter that
yields ordinary records. Nested record arrays flatten to indexed fields; select
a collection with `data_path` when each nested item should become a row instead.
Dates and class instances must be converted to JSON first.

`aggregation` accepts `auto`, `none`, `sample`, `sum`, `mean`, `count`, `min`, `max`.
Like Python, `auto` infers mappings from at most 32 initial rows and sums a numeric
measure for categorical bar/pie/radar/treemap/sunburst/funnel charts (or
counts rows when no numeric measure exists). Other chart kinds remain unreduced
up to the bound. `none` and `sample` also retain rows up to `max_points`, then use
a deterministic seeded reservoir sample with a warning, preserving source order
in the result. This is not a cross-language promise of identical Python/JavaScript
sample membership. Explicitly set mappings/strategy for heterogeneous streams.
Grouped reductions group on inferred/explicit `x` and optional `color`. `count`
produces `y`, or `count` if y is absent. Other reducers exclude null/non-numeric
measurements; non-numeric and missing mapped values are warned, and an all-null
group yields null. Too many distinct groups keeps the first `max_points - 1`
groups exact and merges every other contribution into a warned final
`__deepviz_other__` bucket (weighted by raw observations for mean). This matches
Python's bounded reduction policy rather than dropping unseen categories.
Heatmaps instead group by both x/y coordinates and sum the numeric `color`
measure; without color, automatic reduction counts rows per cell into `count`.

`NormalizedData` is `{ records, input_count, warnings, strategy }`. Render artifacts
also include `output_count`, `mime_type`, `engine`, `paths`, `html`, and
`renderer_spec`. Sampling and text/non-finite-value changes produce warnings.
Non-finite values normalize to null; chart numeric mappings reject null/missing
measurements rather than turn them into zero. Non-finite reduction results become
null with a warning.
This describes the npm adapter, not proof of Python adapter parity.

Safety budgets: nesting depth 64; 1024 flattened fields per record/schema;
64 KiB UTF-8 per cell/field name, 256 KiB UTF-8 JSON per normalized record,
16 MiB retained-data/state accounting, 32 MiB combined chart payload, and
20-million-character HTML output. These are guards, not a total-process heap cap;
Output rows and retained group states are bounded independently of input count.
JSON strings must still be parsed in memory; true incremental input uses an
async source of records/pages, not raw text chunks.
These guards do not prove a Python spool quota or a full process-memory limit.
Do not infer encoded JSON duplicate-key
rejection from duplicate CSV-header rejection; reject ambiguous repeated JSON keys
upstream until the parser contract is independently verified.

```ts
import { renderStream } from '@deepviz/agent-toolkit';
async function* rows() {
  for (let i = 0; i < 100_000; i++) yield { time: i, value: Math.sin(i / 100) };
}
const artifact = await renderStream(rows(), {
  kind: 'line', x: 'time', y: 'value', aggregation: 'sample', max_points: 1000,
}, 'svg');
// input_count = 100000, output_count = 1000, strategy = 'sample'
```

## Rendering and dashboards

All engines support bar, line, scatter, area, pie, histogram, bubble and table.
The model has **19 kinds including `stat` and `dashboard`, 18 non-dashboard**;
this does not mean 19 native layouts in each engine. Further support is explicit; unsupported
combinations throw rather than matching Python's warned fallbacks:

| Engine | Additional chart kinds |
| --- | --- |
| Vega-Lite (`vega`) | heatmap, box, violin |
| ECharts (`echarts`) | heatmap, radar, treemap, sunburst, funnel, gauge |
| AntV G2 (`antv`) | heatmap, box, radar, treemap |
| Plotly (`plotly`) | heatmap, box, violin, radar, treemap, sunburst, funnel, gauge, geo |
| Native SVG (`svg`) | No extra kinds; dependency-free output |

`stat` is a model kind only in npm: all five renderers, including `svg`, reject it
with `ValidationError`. No shared rendering path handles it before the engine
allowlists; npm has no native KPI/sparkline layout or Python-style table fallback.

For heatmaps, x/y identify cells and `color` is the numeric measurement (or the
generated `count` field if omitted). Scatter
and native SVG bubble charts require numeric x/y. Gauges require exactly one
measurement. Hierarchy engines currently render a **single level** with x as
the leaf label and y as its weight; nested hierarchy arrays are not supported.
Plotly geo uses `scattergeo`, with x=longitude and y=latitude and configured
graticules. A topology-free/no-additional-network guarantee is **not independently
verified**; `connect-src 'none'` is a restriction, not proof that the runtime has
everything it needs. This differs from Python's Cartesian coordinate-only plot.
Check actual geo readiness, rendered geometry, console and requests before relying
on offline operation. Table output is native, escaped HTML.
Vega violin estimates a density of y across the selected data, not per-color
distributions. ECharts scatter/bubble size fields map to per-point numeric marker
sizes (clamped to 4â€“60 pixels) without executable callbacks. Native SVG color
series share an x domain, have separate polylines, and use a color/dash-cued key.
Long native axes use predictable tick thinning and ellipsis with full values in
SVG titles; narrow containers scroll instead of shrinking text to illegibility.
Native SVG is a small static engine with axes and
an accessible data table, not a substitute for the browser libraries' full APIs.
ECharts duplicate categories are retained unless color grouping makes alignment
ambiguous, in which case explicit aggregation is required.

```ts
const dashboard = render(data, {
  kind: 'dashboard', title: 'Overview', columns: 2,
  charts: [
    { kind: 'bar', title: 'Totals', x: 'region', y: 'revenue', aggregation: 'sum' },
    { kind: 'scatter', title: 'Points', x: 'cost', y: 'revenue' },
  ],
}, 'plotly');
```

Each child inherits unset `x`, `y`, `color`, `size`, `data_path`, `format`,
`aggregation`, `max_points` and `theme`; explicit values (including defaults/nulls)
win. Unsized children share the parent grid, capped by child count, with 240×200
minimums. Passing a fully validated spec makes its default-filled keys explicit,
as in Python. Each child normalizes independently; `output_count` sums child rows,
`input_count` is the maximum child input count (with a warning for unequal counts),
and the parent strategy is `dashboard`.

### Browser assets and security

Default HTML uses **pinned CDN assets** (Vega 6.4.0, Vega-Lite 6.5.0,
Vega-Embed 7.4.0, ECharts 6.1.0, G2 5.4.8, Plotly 4.3.0). Opening these HTML
files requires network access. Native SVG/table output needs no external assets.
This is npm's policy: Python instead embeds installed Plotly JS, locally compiles
Vega-Lite SVG, and uses ECharts 5.6.0 rather than npm's 6.1.0. A library's upstream
capabilities or a successful HTML write do not certify this adapter's output.
To work offline, serve the installed dev-dependency bundles yourself:

```ts
render(data, spec, 'vega', { assets: {
  vega: '/assets/vega.min.js',
  vegaLite: '/assets/vega-lite.min.js',
  vegaEmbed: '/assets/vega-embed.min.js',
} });
```

Other asset keys: `echarts`, `antv`, `plotly`. Asset configuration is a **trusted
caller option**, never part of ChartSpec. Only HTTP(S) or explicit relative URLs
are accepted. HTML escapes every title, description, cell, field label, and
script-embedded payload; tooltips are disabled. A per-artifact random CSP nonce
restricts script execution. Vega's trusted compiler requires CSP `unsafe-eval`;
it does **not** permit schema-authored expressions. Renderer specs/data are
deterministic for the same input; HTML nonce bytes intentionally are not.
Keep external libraries trustworthy and serve saved HTML from an isolated origin.
Successful initialization sets `globalThis.deepvizReady = true`; failures are
reported in `globalThis.deepvizErrors` and displayed as text in the chart region.

## Agent helpers

```ts
import { createTools } from '@deepviz/agent-toolkit';
const tools = createTools();
const result = await tools.find(t => t.name === 'render_svg')!.invoke({
  data: [{ x: 'A', y: 2 }], spec: { x: 'x', y: 'y' },
});
```

Helpers expose `{ name, description, inputSchema, invoke }`; `invoke` is async
and validates unknown input. They are framework-neutral, **not** a claim of
native LangChain/MCP registration; adapt these fields to the chosen SDK.

## Development checks

From repository root: `npm ci`, `npm run build`, `npm run typecheck`, `npm test`,
`npm run lint`, `npm run package:check`. Default tests use Node's built-in test
runner; the native SVG layout tests launch Playwright Chromium (`npx playwright
install chromium`). `lint` is the strict
TypeScript no-unused/type check, not a separate style linter.

`npm run test:browser` requires Playwright Chromium (`npx playwright install
chromium`), serves local bundles, and tests real renderer output, XSS defenses,
dashboards, and browser errors. `package:check` runs `npm pack --dry-run`, creates
a real tarball, installs it into an isolated temporary consumer, and checks ESM,
JSON Schema exports, runtime behavior, declarations, README and license.

For an environment where installation is prohibited, an actual tarball can be
**manually materialized** into a NEW consumer directory instead:

```sh
npm pack --workspace @deepviz/agent-toolkit --pack-destination /existing/pack-dir
npm run package:materialized -- /existing/pack-dir/deepviz-agent-toolkit-1.0.0.tgz /new/consumer-dir
```

This no-install gate checks the exact 25-file archive, public ESM origin/exports,
canonical schema and prompt bytes, literal normalization/rendering and all 16
exported TypeScript types. A third argument may name an existing TypeScript
compiler script when dev dependencies are provided read-only outside this
checkout. It is **not a clean-installed consumer**. `npm run test:packed-native --
/new/consumer-dir` additionally checks the generated native SVG/table with an
already-installed Playwright Chromium; browser-engine CDN output is not tested
by that native-only gate. CI runs these gates in `.github/workflows/npm-foundation.yml`.

Large-input support means bounded **reduction**, not rendering millions of
independent browser marks. `npm run benchmark:stream` is a separate release-scale
workload, not part of the default test suite. No current performance SLA,
10M acceptance or total-memory claim is made by this package preparation.
