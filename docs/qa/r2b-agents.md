# r2b-agents notes
Owner: agent r2b-agents (tools/recommend/MCP/CLI/models/`__init__`, package resources, schema, related tests). This continues `docs/qa/handoff-agents-mcp.md`.
## Landed on main
- 771baa2c `tests/test_n11_resource_policy.py`: split the 64 KiB parametrization. Cells keep the 64 KiB policy. Keys follow main's 4096-byte `_MAX_FIELD_BYTES`: an exact 4096-byte key (ASCII, 2-byte and 4-byte UTF-8, and a flattened `a.b` key) is preserved, and 4097 bytes is rejected. The xfails and XPASS results are gone: 30 passed.
- 7b62cd17 `recommend_chart` dataset_id rule: a `{"dataset_id": ...}` handle reuses its cached profile unless its registered file changed (size or mtime_ns) or was removed. A changed file is re-normalized and a new dataset_id is returned. Inline handles are immutable snapshots. The bare JSON-string form and the dict form now go through the same `ToolSession.recommend_chart` code; the LangChain-only `recommend_live` special case was removed. This is documented in the `recommend_chart` docstring. Tests: `test_tools_api.py` (new cached/changed/removed cases for both forms), and `test_r50_callback_liveness.py`, updated so the dict form also sees edits.
- 5eb8e4f3 (#64): `python/deepviz/src/deepviz/resources/chart-spec.schema.json` is the source-tree copy. `scripts/export_schema.py` writes and checks it together with `schemas/` (wheel packaging is unchanged). `__version__` prefers the checkout's pyproject version, so the stale 0.1.0 dist-info in the shared venv no longer leaks. Ported `tests/test_r34_{data_foundation,normalizer546_consumer,packaged_dashboard_contract}.py`.
## Checked, no change
- #62: the RC code deltas are older forms of main's code, and the tests are already on main.
- #34: Python rejects error-only GraphQL pages through list, JSON string and iterator carriers.
## Bugs found (not owned)
- #75: Matplotlib/Vega Python bars vanish or show a NaN tick for a finite -1e308/+1e308 range (engines/render).
## Open
- #73: mcp 2.x (FastMCP removed). `pyproject` keeps `mcp<2`; `mcp_server.py` is not ported to 2.x yet.
