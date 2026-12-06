"""T13 (#100): path escapes and oversize input against the installed ``deepviz-mcp`` over real stdio.

tests/test_mcp_cli.py starts ``python -m deepviz.mcp_server`` and ``python -m deepviz.cli mcp`` and, from
the installed wheel, sends ``normalize_data`` one escape and one padded oversize request. This file starts
the ``deepviz-mcp`` console script that hosts configure, from a working directory outside the checkout,
with a ``data_dir``, and checks every tool:

- the ten model-authored path escapes of ``test_n17_boundaries`` (read from that test's parametrize list,
  imported by name), and on Windows a directory junction inside ``data_dir``;
- inline data over 1 MB as records and as JSON text, and ``data_dir`` files over the cell, field-name,
  record, field-count and nesting limits;
- file URIs outside the artifact set.

Each call must fail as an MCP error result that names the limit, stays under 16 KiB and leaks neither the
host paths nor the file outside ``data_dir``; nothing is written; the server then serves valid calls.
With ``DEEPVIZ_TEST_PYTHONPATH=''`` (as in the clean-install CI step) the server must import the
installed package, not the checkout.
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import subprocess
import sys
from datetime import timedelta
from pathlib import Path, PureWindowsPath
from typing import Any

import pytest
from test_n17_boundaries import test_n17_tool_rejects_model_authored_path_escape as n17_path_escape

SOURCE = Path(os.environ.get("DEEPVIZ_SOURCE_ROOT", Path(__file__).resolve().parents[1] / "src")).resolve()
ESCAPES: list[str] = next(
    list(mark.args[1]) for mark in getattr(n17_path_escape, "pytestmark", []) if mark.name == "parametrize"
)
TOOLS = ("normalize_data", "recommend_chart", "render_matplotlib", "render_plotly", "render_vega",
         "render_echarts", "render_antv")
TABLE = {"kind": "table", "aggregation": "none"}
ROWS = [{"region": "North", "sales": 7}, {"region": "South", "sales": 19}]
MARKER = "outside-marker-5d2b"  # only in the file outside data_dir; no response may contain it
OVERSIZE_INLINE = [{"note": "a" * 1_000_001}]
OVERSIZE_FILES: dict[str, tuple[Any, str]] = {
    "wide-cell.json": ([{"note": "c" * (64 * 1024 + 1)}], "Input cell exceeds 65536"),
    "wide-name.json": ([{"f" * 4097: 1}], "field name exceeds 4096 UTF-8 bytes"),
    "wide-record.json": ([{f"part_{i}": "r" * 60_000 for i in range(5)}], "Input record exceeds 262144 compact UTF-8 JSON bytes"),
    "many-fields.json": ([{f"c{i}": i for i in range(1025)}], "Input exceeds 1024 fields"),
}


def subprocess_env() -> dict[str, str]:
    """As tests/test_mcp_cli.py: an empty DEEPVIZ_TEST_PYTHONPATH keeps installed imports."""
    pythonpath = os.environ.get("DEEPVIZ_TEST_PYTHONPATH", str(SOURCE))
    return {
        **os.environ,
        "PYTHONPATH": os.pathsep.join(str(Path(entry).resolve()) for entry in pythonpath.split(os.pathsep) if entry),
        "PYTHONUTF8": "1",
    }


def console_script() -> Path:
    configured = os.environ.get("DEEPVIZ_MCP_EXECUTABLE")
    script = Path(configured) if configured else Path(sys.executable).parent / (
        "deepviz-mcp.exe" if os.name == "nt" else "deepviz-mcp")
    if not script.is_file():
        pytest.skip("The deepviz-mcp console script is not installed next to this interpreter")
    return script


def nested(depth: int) -> Any:
    value: Any = 1
    for _ in range(depth):
        value = {"a": value}
    return value


def host_path_disclosed(value: Any, host_paths: list[str]) -> bool:
    if isinstance(value, str):
        # Inspect decoded values; normalize native, POSIX and JSON-escaped separators alike.
        normalized = re.sub(r"/+", "/", value.replace("\\", "/"))
        return any(re.sub(r"/+", "/", path.replace("\\", "/")) in normalized for path in host_paths)
    if isinstance(value, dict):
        return any(host_path_disclosed(part, host_paths) for item in value.items() for part in item)
    if isinstance(value, (list, tuple)):
        return any(host_path_disclosed(part, host_paths) for part in value)
    return False


@pytest.mark.parametrize("representation", ["native", "posix", "windows", "json-windows"])
@pytest.mark.parametrize("location", ["text", "structured", "key"])
def test_host_path_guard_detects_benign_disclosure(
    host: dict[str, Path], representation: str, location: str,
) -> None:
    root = host["root"]
    host_paths = [str(root), root.as_posix(), str(host["cwd"])]
    disclosed = {
        "native": str(root),
        "posix": root.as_posix(),
        "windows": str(PureWindowsPath(root)),
        "json-windows": json.dumps({"path": str(PureWindowsPath(root))}),
    }[representation]
    response: Any = {
        "text": {"content": [{"type": "text", "text": disclosed}]},
        "structured": {"structuredContent": {"path": [disclosed]}},
        "key": {disclosed: None},
    }[location]
    assert host_path_disclosed(response, host_paths), "benign disclosure escaped the guard"


def test_host_path_guard_allows_benign_rows(host: dict[str, Path]) -> None:
    assert not host_path_disclosed({"content": ROWS}, [str(host["root"]), str(host["cwd"])])


def arguments(tool: str, data: Any) -> dict[str, Any]:
    return {"data": data, "spec": TABLE} if tool.startswith("render_") else {"data": data}


@pytest.fixture
def host(tmp_path: Path) -> dict[str, Path]:
    root = tmp_path / "host"
    data, output, cwd = root / "allowed", root / "out", tmp_path / "cwd"
    for directory in (data, output, cwd):
        directory.mkdir(parents=True)
    (root / "outside.json").write_text(json.dumps([{"secret": MARKER}]), encoding="utf-8")
    (data / "rows.json").write_text(json.dumps(ROWS), encoding="utf-8")
    (data / "deep.json").write_text(json.dumps([{"v": nested(80)}]), encoding="utf-8")
    for name, (rows, _) in OVERSIZE_FILES.items():
        (data / name).write_text(json.dumps(rows), encoding="utf-8")
    if os.name == "nt":
        made = subprocess.run(["cmd", "/c", "mklink", "/J", str(data / "linked"), str(root)],
                              capture_output=True, text=True, check=False)
        if made.returncode != 0:
            (data / "linked").unlink(missing_ok=True)
    return {"root": root, "data": data, "output": output, "cwd": cwd}


def test_console_script_server_imports_the_expected_package(host: dict[str, Path]) -> None:
    import deepviz

    script = console_script()
    probe = subprocess.run([sys.executable, "-c", "import deepviz; print(deepviz.__file__)"], cwd=host["cwd"],
                           env=subprocess_env(), capture_output=True, text=True, encoding="utf-8", timeout=60,
                           check=False)
    assert probe.returncode == 0, probe.stderr[-500:]
    imported = Path(probe.stdout.strip()).resolve()
    configured = os.environ.get("DEEPVIZ_TEST_PYTHONPATH")
    if configured is not None and not [entry for entry in configured.split(os.pathsep) if entry]:
        assert imported.is_relative_to(Path(sys.prefix).resolve()), imported
        assert not imported.is_relative_to(SOURCE), imported
    else:
        assert imported == Path(deepviz.__file__).resolve()
    help_text = subprocess.run([str(script), "--help"], cwd=host["cwd"], env=subprocess_env(),
                               capture_output=True, text=True, encoding="utf-8", timeout=60, check=False)
    assert help_text.returncode == 0 and "--data-dir" in help_text.stdout, help_text.stderr[-500:]


def test_installed_stdio_server_rejects_escapes_and_oversize_input_for_every_tool(host: dict[str, Path]) -> None:
    pytest.importorskip("mcp")
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    from mcp.shared.exceptions import McpError

    script = console_script()
    linked = (host["data"] / "linked").exists()
    cases: list[tuple[str, Any, str]] = [(f"escape-{index}", {"file": name}, "") for index, name in enumerate(ESCAPES)]
    if linked:
        cases.append(("junction", {"file": "linked/outside.json"}, "escapes the configured data directory"))
    cases += [
        ("inline-records", OVERSIZE_INLINE, "Inline data exceeds 1 MB"),
        ("inline-text", json.dumps(OVERSIZE_INLINE), "Inline data exceeds 1 MB"),
        ("deep-file", {"file": "deep.json"}, "nested too deeply"),
        *((name, {"file": name}, phrase) for name, (_, phrase) in OVERSIZE_FILES.items()),
    ]
    host_paths = [str(host["root"]), host["root"].as_posix(), str(host["cwd"])]

    async def exercise() -> list[str]:
        params = StdioServerParameters(
            command=str(script), args=["--output-dir", str(host["output"]), "--data-dir", str(host["data"])],
            cwd=str(host["cwd"]), env=subprocess_env(),
        )
        failures: list[str] = []
        with (host["root"].parent / "stderr.txt").open("w", encoding="utf-8") as stderr:
            async with stdio_client(params, errlog=stderr) as (read, write):
                async with ClientSession(read, write, read_timeout_seconds=timedelta(seconds=60)) as client:
                    await client.initialize()
                    assert {tool.name for tool in (await client.list_tools()).tools} == set(TOOLS)
                    for case, data, phrase in cases:
                        for tool in TOOLS:
                            result = await client.call_tool(tool, arguments(tool, data))
                            dumped = json.dumps(result.model_dump(mode="json"))
                            text = "\n".join(block.text for block in result.content if block.type == "text")
                            problems = [
                                *(["not an error result"] if not result.isError else []),
                                *(["missing the limit text"] if phrase and phrase not in text else []),
                                *(["over 16 KiB"] if len(dumped.encode("utf-8")) >= 16_384 else []),
                                *(["traceback"] if "Traceback" in dumped else []),
                                *(["outside file leaked"] if MARKER in dumped else []),
                                *(["host path leaked"] if host_path_disclosed(result.model_dump(mode="json"), host_paths)
                                  else []),
                            ]
                            failures += [f"{case} {tool}: {problem}" for problem in problems]
                    assert not [path for path in host["output"].rglob("*") if path.is_file()], "rejected calls wrote files"
                    for uri in ((host["root"] / "outside.json").as_uri(), (host["data"] / "rows.json").as_uri()):
                        with pytest.raises(McpError):
                            await client.read_resource(uri)  # type: ignore[arg-type]
                    normalized = await client.call_tool("normalize_data", {"data": {"file": "rows.json"}})
                    assert not normalized.isError, normalized
                    rendered = await client.call_tool("render_vega", {"data": {"file": "rows.json"}, "spec": {
                        "kind": "bar", "x": "region", "y": "sales", "aggregation": "none"}})
                    assert not rendered.isError, rendered
                    info = json.loads(next(block.text for block in rendered.content if block.type == "text"))
                    assert info["input_count"] == info["output_count"] == 2
        return failures

    failures = asyncio.run(asyncio.wait_for(exercise(), timeout=300))
    assert failures == []
    assert json.loads((host["root"] / "outside.json").read_text(encoding="utf-8")) == [{"secret": MARKER}]
    files = [path for path in host["output"].rglob("*") if path.is_file()]
    assert files and all(path.resolve().is_relative_to(host["output"].resolve()) for path in files)
    assert sorted(path.name for path in host["root"].iterdir()) == ["allowed", "out", "outside.json"]
