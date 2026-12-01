"""AGT Wave 1: how each entry point treats a local file given as pathlib.Path, str, or {"file": ...}.

These tests record current behavior (PLAYBOOK 7.2) until LEAD records the rule in
docs/release/decisions.md. Python API: a Path is a file and a str is content. Tools and MCP:
only {"file": <relative>} under a host-configured data_dir is a file. CLI: argv is always a path.
"""
from __future__ import annotations

import asyncio
import json
import subprocess
import sys
from pathlib import Path

import pytest
from deepviz import normalize, render
from deepviz.models import ChartSpec

ROWS = [{"month": "Jan", "revenue": 12}, {"month": "Feb", "revenue": 18}]
SPEC = {"kind": "bar", "x": "month", "y": "revenue"}


@pytest.fixture
def data_dir(tmp_path: Path) -> Path:
    root = tmp_path / "data dir"
    root.mkdir()
    (root / "rows.json").write_text(json.dumps(ROWS), encoding="utf-8")
    (root / "rows.csv").write_text("month,revenue\nJan,12\nFeb,18\n", encoding="utf-8")
    return root


@pytest.mark.parametrize("name", ["rows.json", "rows.csv"])
def test_python_api_reads_a_path_object_but_parses_a_str_as_content(data_dir: Path, tmp_path: Path, name: str):
    source = data_dir / name
    spec = ChartSpec.model_validate(SPEC)
    assert normalize(source, spec).input_count == 2
    assert render(source, spec, engine="matplotlib", output_dir=tmp_path / "out").input_count == 2
    with pytest.raises(ValueError, match="not valid JSON, JSONL or delimited content"):
        normalize(str(source), spec)
    with pytest.raises(ValueError, match="not valid JSON, JSONL or delimited content"):
        render(str(source), spec, engine="matplotlib", output_dir=tmp_path / "out-str")
    assert normalize(source.read_text(encoding="utf-8"), spec).input_count == 2, "str content still parses"


def test_cli_argument_is_always_a_local_path(data_dir: Path, tmp_path: Path):
    for argument, cwd in ((str(data_dir / "rows.json"), tmp_path), ("rows.csv", data_dir)):
        completed = subprocess.run(
            [sys.executable, "-m", "deepviz.cli", "normalize", argument, "--output-dir", str(tmp_path / "cli")],
            cwd=cwd, capture_output=True, text=True, encoding="utf-8", timeout=60,
        )
        assert completed.returncode == 0, completed.stderr
        assert json.loads(completed.stdout)["input_count"] == 2


def test_langchain_tools_read_only_relative_file_references(data_dir: Path, tmp_path: Path):
    pytest.importorskip("langchain_core")
    from deepviz.tools import create_tools

    tool = {item.name: item for item in create_tools(tmp_path / "out", data_dir=data_dir)}["normalize_data"]
    assert tool.invoke({"data": {"file": "rows.json"}})["input_count"] == 2
    assert tool.invoke({"data": json.dumps({"file": "rows.csv"})})["input_count"] == 2
    cases = [
        (str(data_dir / "rows.json"), "Invalid JSON inline data"),  # str path
        (data_dir / "rows.json", "finite JSON data or an explicit file reference"),  # Path object
        (json.dumps(str(data_dir / "rows.json")), "not a file path string"),  # JSON-quoted str path
        ({"file": str(data_dir / "rows.json")}, "must be relative"),  # absolute file reference
    ]
    for data, message in cases:
        with pytest.raises(ValueError, match=message):
            tool.invoke({"data": data})
    bare = {item.name: item for item in create_tools(tmp_path / "out2")}["normalize_data"]
    with pytest.raises(ValueError, match="data_dir"):
        bare.invoke({"data": {"file": "rows.json"}})


@pytest.mark.parametrize("configured", [True, False])
def test_mcp_reads_only_relative_file_references_with_data_dir(data_dir: Path, tmp_path: Path, configured: bool):
    pytest.importorskip("mcp")
    from mcp import ClientSession, StdioServerParameters, types
    from mcp.client.stdio import stdio_client

    args = ["-m", "deepviz.mcp_server", "--output-dir", str(tmp_path / "out")]
    if configured:
        args += ["--data-dir", str(data_dir)]
    params = StdioServerParameters(command=sys.executable, args=args, cwd=str(tmp_path),
                                   env={"PYTHONUTF8": "1", "MPLBACKEND": "Agg"})
    outcomes: dict[str, tuple[bool, str]] = {}

    async def exercise() -> None:
        with (tmp_path / "server.stderr").open("w", encoding="utf-8") as errlog:
            async with stdio_client(params, errlog=errlog) as (read, write), ClientSession(read, write) as client:
                await client.initialize()
                for label, data in (("relative reference", {"file": "rows.json"}),
                                    ("encoded reference", json.dumps({"file": "rows.csv"})),
                                    ("str path", str(data_dir / "rows.json")),
                                    ("absolute reference", {"file": str(data_dir / "rows.json")})):
                    result = await client.call_tool("normalize_data", {"data": data})
                    text = " ".join(b.text for b in result.content if isinstance(b, types.TextContent))
                    outcomes[label] = (result.isError, text)

    asyncio.run(asyncio.wait_for(exercise(), timeout=120))
    for label in ("relative reference", "encoded reference"):
        is_error, text = outcomes[label]
        if configured:
            assert not is_error and json.loads(text)["input_count"] == 2
        else:
            assert is_error and "data_dir" in text
    assert outcomes["str path"][0] and "Invalid JSON inline data" in outcomes["str path"][1]
    assert outcomes["absolute reference"][0]
