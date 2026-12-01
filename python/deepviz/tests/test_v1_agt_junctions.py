"""AGT Wave 1: Windows junction escapes (no admin needed) for data_dir file references and MCP resources.

Symlink escape tests skip on Windows without symlink privilege (WinError 1314); junctions are the
reparse point any Windows user can create, so they cover the same boundary on this platform.
"""
from __future__ import annotations

import asyncio
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(os.name != "nt", reason="Directory junctions are a Windows feature")
SENTINEL = "AGT-JUNCTION-SECRET-DO-NOT-LEAK"
ROWS = [{"month": "Jan", "revenue": 12}, {"month": "Feb", "revenue": 18}]
SPEC = {"kind": "bar", "x": "month", "y": "revenue"}


def junction(link: Path, target: Path) -> None:
    completed = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)],
                               capture_output=True, text=True, timeout=30)
    assert completed.returncode == 0, completed.stdout + completed.stderr
    assert link.resolve() == target.resolve()


@pytest.fixture
def layout(tmp_path: Path) -> dict[str, Path]:
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "secret.json").write_text(json.dumps([{"month": SENTINEL, "revenue": 1}]), encoding="utf-8")
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    (data_dir / "rows.json").write_text(json.dumps(ROWS), encoding="utf-8")
    junction(data_dir / "escape", outside)
    return {"outside": outside, "data": data_dir, "out": tmp_path / "out"}


def test_tool_file_reference_through_a_junction_cannot_leave_data_dir(layout: dict[str, Path]) -> None:
    from deepviz.tools import ToolSession

    session = ToolSession(layout["out"], data_dir=layout["data"])
    for name in ("escape/secret.json", "escape\\secret.json", "./escape/../escape/secret.json"):
        with pytest.raises(ValueError, match="escapes") as error:
            session.normalize_data({"file": name})
        assert SENTINEL not in str(error.value)
    assert session.normalize_data({"file": "rows.json"})["input_count"] == 2


def test_host_configured_data_dir_may_itself_be_a_junction(layout: dict[str, Path], tmp_path: Path) -> None:
    from deepviz.tools import ToolSession

    alias = tmp_path / "data-alias"
    junction(alias, layout["data"])
    session = ToolSession(layout["out"], data_dir=alias)
    assert session.normalize_data({"file": "rows.json"})["input_count"] == 2
    with pytest.raises(ValueError, match="escapes"):
        session.normalize_data({"file": "escape/secret.json"})


def test_mcp_junction_escapes_are_denied_for_files_and_resources(layout: dict[str, Path], tmp_path: Path) -> None:
    pytest.importorskip("mcp")
    from mcp import ClientSession, StdioServerParameters, types
    from mcp.client.stdio import stdio_client
    from mcp.shared.exceptions import McpError

    (layout["outside"] / "chart.html").write_text(f"<html>{SENTINEL}</html>", encoding="utf-8")
    (layout["outside"] / "manifest.json").write_text(json.dumps({"leak": SENTINEL}), encoding="utf-8")
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "deepviz.mcp_server", "--output-dir", str(layout["out"]), "--data-dir", str(layout["data"])],
        env={"PYTHONUTF8": "1", "MPLBACKEND": "Agg"}, cwd=str(tmp_path),
    )

    async def exercise() -> None:
        with (tmp_path / "server.stderr").open("w", encoding="utf-8") as errlog:
            async with stdio_client(params, errlog=errlog) as (read, write), ClientSession(read, write) as client:
                await client.initialize()
                denied = await client.call_tool("normalize_data", {"data": {"file": "escape/secret.json"}})
                assert denied.isError and SENTINEL not in denied.model_dump_json()
                result = await client.call_tool("render_echarts", {"data": {"file": "rows.json"}, "spec": SPEC})
                assert not result.isError
                links = [block for block in result.content if isinstance(block, types.ResourceLink)]
                html = next(link for link in links if link.mimeType == "text/html")
                assert SENTINEL not in (await client.read_resource(html.uri)).contents[0].text
                artifact_dir = next(layout["out"].rglob("chart.html")).parent
                artifact_dir.rename(artifact_dir.with_name(artifact_dir.name + "-moved"))
                junction(artifact_dir, layout["outside"])
                for link in links:
                    with pytest.raises(McpError) as error:
                        await client.read_resource(link.uri)
                    assert SENTINEL not in str(error.value)

    asyncio.run(asyncio.wait_for(exercise(), timeout=120))
