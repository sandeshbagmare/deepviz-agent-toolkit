"""AGT Wave 1: eight concurrent calls and the 128-resource cap over one real stdio MCP session."""
from __future__ import annotations

import asyncio
import json
import sys
import time
from datetime import timedelta
from pathlib import Path

import pytest

pytest.importorskip("mcp", reason="Install the mcp extra to exercise the real stdio transport")
from mcp import ClientSession, StdioServerParameters, types
from mcp.client.stdio import stdio_client

ENGINES = ("matplotlib", "plotly", "vega", "echarts", "antv")
CAP = 128


def rows_for(index: int) -> list[dict]:
    return [{"category": f"C{index}-a", "amount": index + 1}, {"category": f"C{index}-b", "amount": 10 * (index + 1)}]


def spec_for(index: int, engine: str) -> dict:
    return {"kind": "bar", "x": "category", "y": "amount", "aggregation": "none",
            "title": f"concurrent {index} {engine}"}


def text_of(result: types.CallToolResult) -> str:
    return "\n".join(block.text for block in result.content if isinstance(block, types.TextContent))


def files(root: Path) -> set[str]:
    return {str(path.relative_to(root)) for path in root.rglob("*") if path.is_file()}


async def open_session(tmp_path: Path, stack):
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "deepviz.mcp_server", "--output-dir", str(tmp_path / "out")],
        env={"PYTHONUTF8": "1", "MPLBACKEND": "Agg"},
        cwd=str(tmp_path),
    )
    errlog = stack.enter_context((tmp_path / "server.stderr").open("w", encoding="utf-8"))
    read, write = await stack.enter_async_context(stdio_client(params, errlog=errlog))
    session = await stack.enter_async_context(
        ClientSession(read, write, read_timeout_seconds=timedelta(seconds=120)))
    await session.initialize()
    return session


def test_eight_concurrent_stdio_calls_return_their_own_results(tmp_path: Path) -> None:
    from contextlib import AsyncExitStack

    calls: list[tuple[str, dict]] = [
        (f"render_{engine}", {"data": rows_for(index), "spec": spec_for(index, engine)})
        for index, engine in enumerate(ENGINES)
    ]
    calls.append(("render_echarts", {"data": rows_for(5), "spec": spec_for(5, "echarts")}))
    calls.append(("normalize_data", {"data": rows_for(6)}))
    calls.append(("recommend_chart", {"data": rows_for(7), "goal": "comparison"}))
    assert len(calls) == 8
    observed: dict = {}

    async def exercise() -> None:
        async with AsyncExitStack() as stack:
            session = await open_session(tmp_path, stack)
            started = time.perf_counter()
            results = await asyncio.gather(*(session.call_tool(name, args) for name, args in calls))
            observed["gather_s"] = round(time.perf_counter() - started, 3)
            uris: list[str] = []
            for index, ((name, args), result) in enumerate(zip(calls, results, strict=True)):
                assert result.isError is False, text_of(result)
                info = json.loads(text_of(result))
                if name == "normalize_data":
                    assert (info["input_count"], info["output_count"]) == (2, 2)
                    assert "C6-a" not in json.dumps(info), "normalize_data must not echo raw rows"
                    continue
                if name == "recommend_chart":
                    assert info["spec"]["kind"] == "bar" and info["input_count"] == 2
                    continue
                engine = name.removeprefix("render_")
                assert info["engine"] == engine
                assert (info["input_count"], info["output_count"]) == (2, 2)
                links = [block for block in result.content if isinstance(block, types.ResourceLink)]
                assert {str(link.uri) for link in links} == {item["uri"] for item in info["resources"]}
                uris.extend(str(link.uri) for link in links)
                manifest_uri = next(item["uri"] for item in info["resources"]
                                    if item["mime_type"] == "application/json")
                manifest = json.loads((await session.read_resource(manifest_uri)).contents[0].text)
                chart = manifest["charts"][0]
                assert chart["records"] == args["data"], f"call {index} got another call's rows"
                assert chart["spec"]["title"] == args["spec"]["title"]
            assert len(uris) == len(set(uris)), "Concurrent renders shared a resource URI"
            listed = {str(item.uri) for item in (await session.list_resources()).resources}
            assert listed == set(uris)
            assert len((await session.list_tools()).tools) == 7
            observed["resources"] = len(listed)

    asyncio.run(asyncio.wait_for(exercise(), timeout=240))
    (tmp_path / "observed.json").write_text(json.dumps(observed), encoding="utf-8")


def test_eight_concurrent_renders_at_capacity_issue_exactly_the_cap(tmp_path: Path) -> None:
    from contextlib import AsyncExitStack

    output = tmp_path / "out"
    rows = [{"category": "Alpha", "amount": 3}, {"category": "Beta", "amount": 7}]
    spec = {"kind": "bar", "x": "category", "y": "amount", "aggregation": "none"}
    observed: dict = {}

    async def exercise() -> None:
        async with AsyncExitStack() as stack:
            session = await open_session(tmp_path, stack)
            first = None
            for _ in range(CAP // 2 - 2):  # 62 two-resource renders leave room for exactly two more
                result = await session.call_tool("render_echarts", {"data": rows, "spec": spec})
                assert not result.isError, text_of(result)
                first = first or json.loads(text_of(result))["resources"][0]["uri"]
            before = files(output)
            results = await asyncio.gather(*(session.call_tool("render_echarts", {"data": rows, "spec": spec})
                                             for _ in range(8)))
            accepted = [result for result in results if not result.isError]
            rejected = [result for result in results if result.isError]
            observed.update(accepted=len(accepted), rejected=len(rejected))
            assert len(accepted) == 2 and len(rejected) == 6, observed
            for result in rejected:
                message = text_of(result)
                assert "capacity" in message.lower() and len(message.encode("utf-8")) < 2048
                assert not any(isinstance(block, types.ResourceLink) for block in result.content)
            after = files(output)
            assert before <= after and len(after - before) == 4, "Only the two admitted renders may write files"
            assert len((await session.list_resources()).resources) == CAP
            assert first is not None and (await session.read_resource(first)).contents
            recovered = await session.call_tool("normalize_data", {"data": rows})
            assert not recovered.isError and json.loads(text_of(recovered))["input_count"] == 2

    asyncio.run(asyncio.wait_for(exercise(), timeout=300))
    (tmp_path / "observed.json").write_text(json.dumps(observed), encoding="utf-8")
