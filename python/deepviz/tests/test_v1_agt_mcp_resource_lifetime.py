"""AGT regression #87: MCP resource bytes, atomic capture and lifespan.

The three cases ported from the local resource-lifetime branch state policy that
main's existing count-capacity tests do not cover: a 32 MiB session byte budget,
no partially published resources when one artifact cannot be captured, and
release of every issued resource when the server lifespan ends.
"""
from __future__ import annotations

import asyncio
import json
from importlib import import_module
from pathlib import Path
from typing import Any

import pytest

from deepviz.models import Artifact

pytest.importorskip("mcp")

from deepviz.mcp_server import create_server  # noqa: E402
from mcp.server.fastmcp.exceptions import ResourceError, ToolError  # noqa: E402

ROWS = [{"label": "A", "value": 3}, {"label": "B", "value": 7}]
SPEC = {"kind": "bar", "x": "label", "y": "value", "aggregation": "none"}


def metadata(result: Any) -> dict[str, Any]:
    blocks = result[0] if isinstance(result, tuple) else result
    return json.loads(next(block.text for block in blocks if block.type == "text"))


async def read_content(server: Any, uri: str) -> bytes | str:
    return (await server.read_resource(uri))[0].content


def test_sdk_artifact_byte_capacity_is_atomic_and_preserves_issued_content(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    def render(data: Any, spec: Any, *, engine: str, output_dir: Path) -> Artifact:
        path = output_dir / "chart.bin"
        path.write_bytes(b"x" * (8 * 1024 * 1024))
        return Artifact([str(path)], "application/octet-stream", engine, 2, 2, "none")

    monkeypatch.setattr(import_module("deepviz.render"), "render", render)
    output = tmp_path / "out"
    output.mkdir()
    sentinel = output / "host-owned.txt"
    sentinel.write_text("preserve", encoding="utf-8")
    server = create_server(output)

    async def exercise() -> None:
        issued: list[dict[str, Any]] = []
        for _ in range(4):
            info = metadata(await server.call_tool("render_echarts", {"data": ROWS, "spec": SPEC}))
            issued.extend(info["resources"])
        before = {path: path.stat().st_size for path in output.rglob("*") if path.is_file()}
        with pytest.raises((ValueError, ToolError), match="32 MiB"):
            await server.call_tool("render_echarts", {"data": ROWS, "spec": SPEC})
        assert {path: path.stat().st_size for path in output.rglob("*") if path.is_file()} == before
        assert len(await server.list_resources()) == 4
        for resource in issued:
            assert await read_content(server, resource["uri"]) == b"x" * (8 * 1024 * 1024)
        assert metadata(await server.call_tool("normalize_data", {"data": ROWS}))["input_count"] == 2
        assert sentinel.read_text(encoding="utf-8") == "preserve"

    asyncio.run(exercise())


def test_failed_resource_capture_publishes_nothing_and_releases_capacity(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    bad = True

    def render(data: Any, spec: Any, *, engine: str, output_dir: Path) -> Artifact:
        first, second = output_dir / "chart.bin", output_dir / "chart.html"
        first.write_bytes(b"x" * (8 * 1024 * 1024))
        second.write_bytes(b"\xff" if bad else b"<p>ready</p>")
        return Artifact([str(first), str(second)], "text/html", engine, 2, 2, "none")

    monkeypatch.setattr(import_module("deepviz.render"), "render", render)
    output = tmp_path / "out"
    output.mkdir()
    sentinel = output / "host-owned.txt"
    sentinel.write_text("preserve", encoding="utf-8")
    server = create_server(output)

    async def exercise() -> None:
        nonlocal bad
        for _ in range(5):
            with pytest.raises((UnicodeError, ValueError, ToolError)):
                await server.call_tool("render_echarts", {"data": ROWS, "spec": SPEC})
            assert await server.list_resources() == []
            assert list(output.iterdir()) == [sentinel]
        bad = False
        info = metadata(await server.call_tool("render_echarts", {"data": ROWS, "spec": SPEC}))
        html = next(item for item in info["resources"] if item["name"] == "chart.html")
        assert await read_content(server, html["uri"]) == "<p>ready</p>"
        assert len(await server.list_resources()) == 2
        assert sentinel.read_text(encoding="utf-8") == "preserve"

    asyncio.run(exercise())


def test_sdk_lifespan_cleanup_expires_resources_and_preserves_host_files(tmp_path: Path) -> None:
    output = tmp_path / "out"
    output.mkdir()
    sentinel = output / "host-owned.txt"
    sentinel.write_text("preserve", encoding="utf-8")
    server = create_server(output)

    async def exercise() -> None:
        async with server.settings.lifespan(server):
            info = metadata(await server.call_tool("render_echarts", {"data": ROWS, "spec": SPEC}))
            uri = info["resources"][0]["uri"]
            assert await read_content(server, uri)
        assert await server.list_resources() == []
        with pytest.raises(ResourceError):
            await server.read_resource(uri)
        with pytest.raises(ValueError, match="closed"):
            await server.call_tool("render_echarts", {"data": ROWS, "spec": SPEC})
        assert list(output.iterdir()) == [sentinel]
        assert sentinel.read_text(encoding="utf-8") == "preserve"

    asyncio.run(exercise())