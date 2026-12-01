"""AGT-1 (#79), ruling D-005: DeepViz input errors reach the agent as error tool results.

LangGraph's ToolNode re-raises every tool exception except its own argument errors, so one
DeepViz ValueError used to end the Deep Agents run before the model could retry, and argument
errors echoed the whole call, inline rows included. The LangChain tools now return ValueError and
TypeError input errors (admission, argument schema, handles, files, normalization) as an error
result; real bugs still raise; ToolSession and the Python API keep raising; MCP returns isError.
"""
from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

import pytest
from deepviz.models import Artifact
from deepviz.tools import ToolSession, create_tools
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, ToolMessage

ROWS = [{"month": "Jan", "revenue": 12}, {"month": "Feb", "revenue": 18}, {"month": "Mar", "revenue": 15}]
SECRET = "row-value-7f3a"  # only ever inside inline data; error text must not echo it
INLINE = [*ROWS, {"month": SECRET, "revenue": 1}]
SPEC = {"kind": "bar", "x": "month", "y": "revenue", "title": "Monthly revenue"}
GOOD = {"data": ROWS, "spec": SPEC}
# case -> (tool, arguments, phrase the error text must contain in the tool layer and in MCP)
BAD_CALLS: dict[str, tuple[str, dict[str, Any], str]] = {
    "missing-field": ("render_matplotlib", {"data": INLINE, "spec": {**SPEC, "x": "missing"}},
                      "Requested fields are missing from input: missing"),
    "unknown-spec-key": ("render_matplotlib", {"data": INLINE, "spec": {**SPEC, "unknown_option": 1}},
                         "Extra inputs are not permitted"),
    "missing-spec": ("render_matplotlib", {"data": INLINE}, "Field required"),
    "missing-file": ("normalize_data", {"data": {"file": "absent.json"}},
                     "File does not exist in the configured data directory"),
    "non-json-string": ("recommend_chart", {"data": f"not json {SECRET}"}, "Invalid JSON inline data"),
    "expired-handle": ("recommend_chart", {"data": {"dataset_id": "absent"}}, "Unknown or expired dataset_id"),
    "oversize-inline": ("normalize_data", {"data": [{"x": SECRET * 75_000}]}, "Inline data exceeds 1 MB"),
    "unsupported-value-type": ("normalize_data", {"data": {"file": "durations.parquet"}},
                               "Unsupported record value: timedelta"),
}


class ScriptedModel(GenericFakeChatModel):
    """Replays scripted AI messages offline; Deep Agents only needs bind_tools on top."""

    def bind_tools(self, tools: Any, **kwargs: Any) -> ScriptedModel:
        return self


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    (tmp_path / "data").mkdir()
    try:
        import pyarrow as pa
        import pyarrow.parquet as pq
    except ImportError:
        return tmp_path
    durations = pa.table({"m": ["Jan", "Feb"], "d": pa.array([5, 7], type=pa.duration("s"))})
    pq.write_table(durations, tmp_path / "data" / "durations.parquet")
    return tmp_path


def bad_call(case: str) -> tuple[str, dict[str, Any], str]:
    if case == "unsupported-value-type":
        pytest.importorskip("pyarrow")
    return BAD_CALLS[case]


def tools_in(workspace: Path) -> dict[str, Any]:
    return {tool.name: tool for tool in create_tools(workspace / "out", data_dir=workspace / "data")}


def assert_actionable(content: Any, phrase: str, workspace: Path) -> None:
    text = str(content)
    assert text.startswith("Input error: ") and phrase in text, text[:300]
    assert len(text.encode("utf-8")) < 1024 and "Traceback" not in text and SECRET not in text
    assert str(workspace) not in text and workspace.as_posix() not in text


def scripted(*calls: tuple[str, dict[str, Any], str]) -> ScriptedModel:
    messages = [AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": call_id}])
                for name, args, call_id in calls]
    return ScriptedModel(messages=iter([*messages, AIMessage(content="Chart ready.")]))


@pytest.mark.parametrize("case", list(BAD_CALLS))
def test_deep_agent_gets_an_error_result_and_its_retry_renders(case: str, workspace: Path) -> None:
    pytest.importorskip("deepagents")
    from deepagents import create_deep_agent

    name, args, phrase = bad_call(case)
    model = scripted((name, args, "bad-call"), ("render_matplotlib", GOOD, "retry-call"))
    agent = create_deep_agent(model=model, tools=list(tools_in(workspace).values()))
    result = agent.invoke({"messages": [{"role": "user", "content": "Chart monthly revenue."}]})
    replies = [message for message in result["messages"] if isinstance(message, ToolMessage)]
    assert [(reply.tool_call_id, reply.name, reply.status) for reply in replies] == [
        ("bad-call", name, "error"), ("retry-call", "render_matplotlib", "success")]
    assert_actionable(replies[0].content, phrase, workspace)
    paths = [Path(value) for value in json.loads(str(replies[1].content))["paths"]]
    png = next(path for path in paths if path.suffix == ".png")
    assert png.is_file() and png.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    assert png.resolve().is_relative_to((workspace / "out").resolve())
    assert result["messages"][-1].content == "Chart ready."


@pytest.mark.parametrize("case", list(BAD_CALLS))
def test_tool_layer_returns_one_error_text_for_tool_calls_direct_and_async_calls(case: str, workspace: Path) -> None:
    name, args, phrase = bad_call(case)
    tool = tools_in(workspace)[name]
    call = {"name": name, "args": args, "id": "call-1", "type": "tool_call"}
    message = tool.invoke(call)
    assert isinstance(message, ToolMessage), message
    assert (message.status, message.tool_call_id, message.name) == ("error", "call-1", name)
    assert asyncio.run(tool.ainvoke(call)).content == message.content
    assert tool.invoke(args) == asyncio.run(tool.ainvoke(args)) == message.content
    assert_actionable(message.content, phrase, workspace)
    if case == "unknown-spec-key":
        assert "spec.unknown_option: Extra inputs are not permitted" in message.content
    assert not list((workspace / "out").rglob("*"))
    recovery = GOOD if name == "render_matplotlib" else {"data": ROWS}
    assert tool.invoke({"name": name, "args": recovery, "id": "call-2", "type": "tool_call"}).status == "success"


@pytest.mark.parametrize("failure", ["renderer-bug", "no-artifacts"])
def test_unexpected_renderer_failures_still_raise(failure: str, workspace: Path, monkeypatch) -> None:
    pytest.importorskip("deepagents")
    from deepagents import create_deep_agent

    def broken(data: Any, spec: Any, *, engine: str, output_dir: Path) -> Artifact:
        if failure == "renderer-bug":
            raise KeyError("renderer bug")
        return Artifact([], "image/png", engine, 1, 1, "none")

    monkeypatch.setattr("deepviz.render.render", broken)
    expected, match = (KeyError, "renderer bug") if failure == "renderer-bug" else (ValueError, "no artifacts")
    tools = tools_in(workspace)
    with pytest.raises(expected, match=match):
        tools["render_matplotlib"].invoke({"name": "render_matplotlib", "args": GOOD, "id": "c", "type": "tool_call"})
    agent = create_deep_agent(model=scripted(("render_matplotlib", GOOD, "call")), tools=list(tools.values()))
    with pytest.raises(expected, match=match):
        agent.invoke({"messages": [{"role": "user", "content": "Chart monthly revenue."}]})


def test_python_api_and_tool_session_keep_raising(workspace: Path) -> None:
    import deepviz

    with pytest.raises(ValueError, match="missing"):
        deepviz.normalize(ROWS, {**SPEC, "x": "missing"})
    session = ToolSession(workspace / "out", data_dir=workspace / "data")
    with pytest.raises(ValueError, match="missing"):
        session.render_chart("matplotlib", ROWS, {**SPEC, "x": "missing"})
    with pytest.raises(ValueError, match="expired"):
        session.recommend_chart({"dataset_id": "absent"})
    if (workspace / "data" / "durations.parquet").exists():
        with pytest.raises(TypeError, match="timedelta"):
            session.normalize_data({"file": "durations.parquet"})


def test_mcp_returns_error_results_for_the_same_inputs_and_recovers(workspace: Path) -> None:
    pytest.importorskip("mcp")
    from deepviz.mcp_server import create_server
    from mcp.shared.memory import create_connected_server_and_client_session

    cases = [case for case in BAD_CALLS
             if case != "unsupported-value-type" or (workspace / "data" / "durations.parquet").exists()]

    async def exercise() -> None:
        server = create_server(workspace / "out", data_dir=workspace / "data")
        async with create_connected_server_and_client_session(server) as client:
            for case in cases:
                name, args, phrase = BAD_CALLS[case]
                result = await client.call_tool(name, args)
                text = "\n".join(block.text for block in result.content if block.type == "text")
                assert result.isError, (case, text[:200])
                assert phrase in text and "Traceback" not in text, (case, text[:300])
                assert str(workspace) not in text and workspace.as_posix() not in text, case
            rendered = await client.call_tool("render_matplotlib", GOOD)
            assert not rendered.isError, rendered

    asyncio.run(asyncio.wait_for(exercise(), timeout=120))
