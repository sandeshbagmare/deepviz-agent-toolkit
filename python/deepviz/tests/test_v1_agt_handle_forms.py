"""AGT Wave 1: recommend_chart dataset handles in every accepted form, through LangChain tools and real MCP.

Documented rule (ToolSession.recommend_chart docstring, the tool description in both layers): a
{"dataset_id": ...} handle reuses its cached profile until the registered file changes (size or
mtime_ns); then the file is re-normalized and a new dataset_id is returned. The dict form, the
JSON-string data form and the bare JSON tool input behave the same.
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
import time
from pathlib import Path

import pytest

ROWS = [{"month": "Jan", "revenue": 12}, {"month": "Feb", "revenue": 18}]
MORE = [*ROWS, {"month": "Mar", "revenue": 15}]
SPEC = {"kind": "bar", "x": "month", "y": "revenue"}


def rewrite(path: Path, rows: list[dict]) -> None:
    before = path.stat().st_mtime_ns
    path.write_text(json.dumps(rows), encoding="utf-8")
    if path.stat().st_mtime_ns == before:  # coarse clocks: force a visible change
        os.utime(path, ns=(time.time_ns(), before + 1_000_000))


def test_langchain_handle_forms_agree_before_and_after_a_file_edit(tmp_path: Path) -> None:
    pytest.importorskip("langchain_core")
    from deepviz.tools import create_tools

    data_dir = tmp_path / "data"
    data_dir.mkdir()
    source = data_dir / "rows.json"
    source.write_text(json.dumps(ROWS), encoding="utf-8")
    tools = {tool.name: tool for tool in create_tools(tmp_path / "out", data_dir=data_dir)}
    recommend = tools["recommend_chart"]
    handle = tools["normalize_data"].invoke({"data": {"file": "rows.json"}})["dataset_id"]
    forms = {
        "dict": lambda h: recommend.invoke({"data": {"dataset_id": h}}),
        "encoded": lambda h: recommend.invoke({"data": json.dumps({"dataset_id": h})}),
        "bare": lambda h: recommend.invoke(json.dumps({"dataset_id": h})),
    }
    for name, call in forms.items():
        result = call(handle)
        assert (result["dataset_id"], result["input_count"], result["spec"]["kind"]) == (handle, 2, "bar"), name
    rewrite(source, MORE)
    renewed = {}
    for name, call in forms.items():
        result = call(handle)
        assert result["dataset_id"] != handle and result["input_count"] == 3, name
        renewed[name] = result["dataset_id"]
    for name, call in forms.items():
        again = call(renewed[name])
        assert (again["dataset_id"], again["input_count"]) == (renewed[name], 3), name
    rendered = tools["render_matplotlib"].invoke({"data": {"dataset_id": handle}, "spec": SPEC})
    assert rendered["input_count"] == 3, "Rendering an old file handle reads the current file"


def test_mcp_handle_forms_agree_before_and_after_a_file_edit(tmp_path: Path) -> None:
    pytest.importorskip("mcp")
    from mcp import ClientSession, StdioServerParameters, types
    from mcp.client.stdio import stdio_client

    data_dir = tmp_path / "data"
    data_dir.mkdir()
    source = data_dir / "rows.json"
    source.write_text(json.dumps(ROWS), encoding="utf-8")
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "deepviz.mcp_server", "--output-dir", str(tmp_path / "out"), "--data-dir", str(data_dir)],
        env={"PYTHONUTF8": "1", "MPLBACKEND": "Agg"}, cwd=str(tmp_path),
    )

    async def exercise() -> None:
        with (tmp_path / "server.stderr").open("w", encoding="utf-8") as errlog:
            async with stdio_client(params, errlog=errlog) as (read, write), ClientSession(read, write) as client:
                await client.initialize()

                async def call(name: str, arguments: dict) -> dict:
                    result = await client.call_tool(name, arguments)
                    text = " ".join(b.text for b in result.content if isinstance(b, types.TextContent))
                    assert not result.isError, text
                    return json.loads(text)

                handle = (await call("normalize_data", {"data": {"file": "rows.json"}}))["dataset_id"]
                forms = {"dict": lambda h: {"dataset_id": h}, "encoded": lambda h: json.dumps({"dataset_id": h})}
                for name, form in forms.items():
                    result = await call("recommend_chart", {"data": form(handle)})
                    assert (result["dataset_id"], result["input_count"]) == (handle, 2), name
                rewrite(source, MORE)
                for name, form in forms.items():
                    result = await call("recommend_chart", {"data": form(handle)})
                    assert result["dataset_id"] != handle and result["input_count"] == 3, name
                    again = await call("recommend_chart", {"data": form(result["dataset_id"])})
                    assert (again["dataset_id"], again["input_count"]) == (result["dataset_id"], 3), name
                rendered = await call("render_echarts", {"data": {"dataset_id": handle}, "spec": SPEC})
                assert rendered["input_count"] == 3

    asyncio.run(asyncio.wait_for(exercise(), timeout=120))
