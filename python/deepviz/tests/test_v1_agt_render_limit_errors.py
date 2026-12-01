"""D-005 scope (#79): render-limit input errors reach the agent as error tool results.

D-005 counts render limits, such as the ``table`` cell budget, as input errors. A ``table`` spec
over the 10,000-cell budget or the 16 MiB estimated byte budget passes validation and
normalization and then fails in ``render``. Through ``create_tools`` that ValueError must come
back as an error tool result the model can act on, and the corrected call must render.
ToolSession and the Python API keep raising; MCP returns ``isError``.
"""
from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

import pytest
import test_v1_agt_tool_errors as tool_errors
from deepviz.tools import ENGINES, ToolSession
from langchain_core.messages import ToolMessage

workspace = tool_errors.workspace  # tmp_path with an empty data/ directory

MARKER = "store-9c1e"  # only inside the rows; error text must not echo it
TABLE = {"kind": "table", "title": "Store ledger", "aggregation": "none"}
# Normalization keeps at most 2,000 rows; 2,001 x 6 cells including headers exceeds 10,000.
WIDE_ROWS = [
    {"store": f"{MARKER}-{i}", "region": f"R{i % 5}", "units": i, "price": i % 13, "margin": i % 7, "returns": i % 3}
    for i in range(2_000)
]
# 2,000 x 4 cells of 420 UTF-8 bytes: about 20 MB estimated, over the 16 MiB byte budget.
NOTES_ROWS = [{f"note_{column}": f"{MARKER}-{i}-" + "n" * 400 for column in range(4)} for i in range(2_000)]
SMALL = {"data": WIDE_ROWS[:20], "spec": TABLE}
LIMITS: dict[str, tuple[dict[str, Any], str]] = {
    "table-cells": ({"data": WIDE_ROWS, "spec": TABLE}, "Dense table exceeds 10000 cell budget (including headers)"),
    "table-bytes": ({"data": {"file": "notes.json"}, "spec": TABLE}, "Dense table exceeds 16777216 estimated byte budget"),
    "dashboard-table-cells": (
        {"data": WIDE_ROWS, "spec": {"kind": "dashboard", "title": "Stores", "charts": [TABLE]}},
        "Dense table exceeds 10000 cell budget (including headers)",
    ),
}


@pytest.fixture
def limits_workspace(workspace: Path) -> Path:
    (workspace / "data" / "notes.json").write_text(json.dumps(NOTES_ROWS), encoding="utf-8")
    return workspace


def assert_limit_text(content: Any, phrase: str, root: Path) -> None:
    tool_errors.assert_actionable(content, phrase, root)
    assert MARKER not in str(content)


@pytest.mark.parametrize("engine", ENGINES)
@pytest.mark.parametrize("case", list(LIMITS))
def test_tool_call_returns_the_render_limit_as_an_error_result(case: str, engine: str, limits_workspace: Path) -> None:
    args, phrase = LIMITS[case]
    name = f"render_{engine}"
    tool = tool_errors.tools_in(limits_workspace)[name]
    message = tool.invoke({"name": name, "args": args, "id": "limit-call", "type": "tool_call"})
    assert isinstance(message, ToolMessage), message
    assert (message.status, message.tool_call_id, message.name) == ("error", "limit-call", name)
    assert_limit_text(message.content, phrase, limits_workspace)
    assert tool.invoke(args) == asyncio.run(tool.ainvoke(args)) == message.content
    assert not list((limits_workspace / "out").rglob("*"))
    retry = tool.invoke({"name": name, "args": SMALL, "id": "retry-call", "type": "tool_call"})
    assert retry.status == "success"
    assert json.loads(str(retry.content))["output_count"] == 20


@pytest.mark.parametrize("case", list(LIMITS))
def test_deep_agent_sees_the_render_limit_and_its_smaller_retry_renders(case: str, limits_workspace: Path) -> None:
    pytest.importorskip("deepagents")
    from deepagents import create_deep_agent

    args, phrase = LIMITS[case]
    model = tool_errors.scripted(("render_plotly", args, "limit-call"), ("render_plotly", SMALL, "retry-call"))
    agent = create_deep_agent(model=model, tools=list(tool_errors.tools_in(limits_workspace).values()))
    result = agent.invoke({"messages": [{"role": "user", "content": "Show the store ledger."}]})
    replies = [message for message in result["messages"] if isinstance(message, ToolMessage)]
    assert [(reply.tool_call_id, reply.name, reply.status) for reply in replies] == [
        ("limit-call", "render_plotly", "error"), ("retry-call", "render_plotly", "success")]
    assert_limit_text(replies[0].content, phrase, limits_workspace)
    html = next(Path(path) for path in json.loads(str(replies[1].content))["paths"] if path.endswith(".html"))
    assert html.is_file() and html.resolve().is_relative_to((limits_workspace / "out").resolve())
    assert result["messages"][-1].content == "Chart ready."


def test_tool_session_and_python_api_keep_raising_render_limits(limits_workspace: Path) -> None:
    from deepviz.render import render

    session = ToolSession(limits_workspace / "out", data_dir=limits_workspace / "data")
    for args, phrase in LIMITS.values():
        with pytest.raises(ValueError, match=phrase.split(" (")[0]):
            session.render_chart("vega", args["data"], args["spec"])
    with pytest.raises(ValueError, match="cell budget"):
        render(WIDE_ROWS, TABLE, engine="echarts", output_dir=limits_workspace / "api")


def test_mcp_returns_render_limits_as_error_results(limits_workspace: Path) -> None:
    pytest.importorskip("mcp")
    from deepviz.mcp_server import create_server
    from mcp.shared.memory import create_connected_server_and_client_session

    async def exercise() -> None:
        server = create_server(limits_workspace / "out", data_dir=limits_workspace / "data")
        async with create_connected_server_and_client_session(server) as client:
            for case, (args, phrase) in LIMITS.items():
                result = await client.call_tool("render_echarts", args)
                text = "\n".join(block.text for block in result.content if block.type == "text")
                assert result.isError, (case, text[:200])
                assert phrase in text and "Traceback" not in text and MARKER not in text, (case, text[:300])
            rendered = await client.call_tool("render_echarts", SMALL)
            assert not rendered.isError, rendered

    asyncio.run(asyncio.wait_for(exercise(), timeout=120))
