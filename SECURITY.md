# Security policy and threat model

DeepViz treats datasets, model-authored chart specs, chart text, and MCP/tool arguments as untrusted. Report vulnerabilities privately through the repository owner's GitHub contact or a private security advisory; do not attach sensitive datasets to public issues.

## Trust boundaries

- **No code in specs:** `ChartSpec` is a closed schema (`additionalProperties: false`). It selects fields and enumerated transformations; Python, SQL, JavaScript, HTML, or shell expressions are not accepted.
- **No remote ingestion:** the runtime never fetches URLs. A `str` passed to `normalize`/`render` is parsed as inline content, never as a URL or a path. Applications that need remote data must fetch it themselves with their own authentication and size limits.
- **Explicit local files:** Python callers pass a `pathlib.Path` to read a file. Agent and MCP payloads can only use `{"file": "relative/name"}`, and only when the host configured `data_dir`; absolute paths, drive letters, URLs and `..` escapes are rejected. File inputs are disabled by default.
- **Output:** generated HTML is executable application output. Titles, labels, field names and cell values are escaped, and script-embedded JSON is escaped. ECharts and G2 HTML from Python load a pinned upstream script from jsDelivr and therefore need network access; Python Plotly HTML embeds Plotly.js. npm HTML loads its chart scripts from jsDelivr unless the caller passes local assets. Use Matplotlib (PNG/SVG) or Vega static output for sensitive or offline environments.
- **Resources:** inline tool data is limited to 1 MB, artifacts to 16 MiB per request, and reductions bound the records sent to renderers. Deployment operators must still enforce request-body limits, process timeouts, disk quotas and concurrency budgets.
- **MCP:** the stdio transport assumes a trusted local client; do not expose it as an unauthenticated network service. Resources are served only from the configured output directory (`deepviz://artifacts/...`); symlinks and path traversal do not grant reads elsewhere. A server issues at most 128 artifact resources in its lifetime and never deletes existing host files to reclaim capacity.
- **Deep Agents tools:** `create_tools()` validates every input against the same strict models as MCP before LangChain callbacks see it. Call `cleanup_tools(tools)` when a session ends to remove its artifacts.

## Supply chain

Use isolated environments and lock npm dependencies. Python extras opt into agent (`agents`), MCP (`mcp`) or columnar dependencies. Build checks are not evidence that a release exists on PyPI or npm; registry publication is a separate authorized step.

## Known assurance limits

An agent code review is not a security certification. CDN availability, browser sandboxing and downstream model behavior remain application responsibilities. `tests/test_release_security.py` is the release gate for the boundaries above.
