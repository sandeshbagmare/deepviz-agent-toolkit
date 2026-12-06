"""AGT regression #87: MCP resource bytes, atomic capture and lifespan.

The three cases ported from the local resource-lifetime branch state policy that
main's existing count-capacity tests do not cover: a 32 MiB session byte budget,
no partially published resources when one artifact cannot be captured, and
release of every issued resource when the server lifespan ends.
"""
from __future__ import annotations

import asyncio
import json
import threading
from importlib import import_module
from pathlib import Path
from typing import Any

import pytest
from deepviz.models import Artifact
from deepviz.tools import ToolSession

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


def test_lifespan_cleanup_tolerates_an_in_flight_render(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A render that registers during shutdown must not corrupt cleanup.

    The renderer and the first artifact-directory deletion are paused with
    events so the registration lands while ``cleanup`` is iterating. Shutdown
    must return normally, the late render must be rejected without publishing,
    and every session-owned directory and dataset must be gone afterwards.
    """
    output = tmp_path / "out"
    output.mkdir()
    sentinel = output / "host-owned.txt"
    sentinel.write_text("preserve", encoding="utf-8")

    sessions: list[ToolSession] = []
    original_init = ToolSession.__init__

    def capture_init(self: ToolSession, *args: Any, **kwargs: Any) -> None:
        original_init(self, *args, **kwargs)
        sessions.append(self)

    monkeypatch.setattr(ToolSession, "__init__", capture_init)
    server = create_server(output)
    session = sessions[-1]

    render_module = import_module("deepviz.render")
    tools_module = import_module("deepviz.tools")
    real_render = render_module.render
    real_render_chart = ToolSession.render_chart
    real_rmtree = tools_module.shutil.rmtree

    worker_name = "render-b"
    b_started = threading.Event()
    release_b = threading.Event()
    b_registered = threading.Event()
    b_finished = threading.Event()
    cleanup_started = threading.Event()
    resume_cleanup = threading.Event()
    worker_errors: list[BaseException] = []
    render_errors: list[BaseException] = []
    first_dir: Path | None = None

    def gated_render(data: Any, spec: Any, *, engine: str, output_dir: Path) -> Any:
        if threading.current_thread().name == worker_name:
            b_started.set()
            if not release_b.wait(timeout=30):
                raise RuntimeError("timed out waiting to finish render B")
        return real_render(data, spec, engine=engine, output_dir=output_dir)

    def observed_render_chart(self: ToolSession, engine: Any, data: Any, spec: Any) -> Any:
        if threading.current_thread().name != worker_name:
            return real_render_chart(self, engine, data, spec)
        try:
            result = real_render_chart(self, engine, data, spec)
        except BaseException as error:
            render_errors.append(error)
            b_finished.set()
            raise
        b_registered.set()
        b_finished.set()
        return result

    def controlled_rmtree(path: Any, *args: Any, **kwargs: Any) -> Any:
        if first_dir is not None and Path(path) == first_dir and not cleanup_started.is_set():
            cleanup_started.set()
            if not resume_cleanup.wait(timeout=30):
                raise RuntimeError("timed out waiting to resume cleanup")
        return real_rmtree(path, *args, **kwargs)

    monkeypatch.setattr(render_module, "render", gated_render)
    monkeypatch.setattr(ToolSession, "render_chart", observed_render_chart)
    monkeypatch.setattr(tools_module.shutil, "rmtree", controlled_rmtree)

    def render_b() -> None:
        try:
            asyncio.run(server.call_tool("render_echarts", {"data": ROWS, "spec": SPEC}))
        except BaseException as error:
            worker_errors.append(error)

    async def exercise() -> None:
        nonlocal first_dir
        context = server.settings.lifespan(server)
        await context.__aenter__()
        worker: threading.Thread | None = None
        closer: threading.Thread | None = None
        shutdown_errors: list[BaseException] = []

        def close_lifespan() -> None:
            try:
                asyncio.run(context.__aexit__(None, None, None))
            except BaseException as error:
                shutdown_errors.append(error)

        try:
            await server.call_tool("normalize_data", {"data": ROWS})
            await server.call_tool("render_echarts", {"data": ROWS, "spec": SPEC})  # A
            first_dir = next(path for path in output.iterdir() if path.is_dir())
            await server.call_tool("render_echarts", {"data": ROWS, "spec": SPEC})  # C
            assert len([path for path in output.iterdir() if path.is_dir()]) == 2

            worker = threading.Thread(target=render_b, name=worker_name, daemon=True)
            worker.start()
            assert await asyncio.to_thread(b_started.wait, 30), "render B did not reach the renderer"
            closer = threading.Thread(target=close_lifespan, name="lifespan-exit", daemon=True)
            closer.start()
            assert await asyncio.to_thread(cleanup_started.wait, 30), "cleanup did not reach artifact A"
            release_b.set()
            assert await asyncio.to_thread(b_registered.wait, 30), (
                f"render B did not register; render_errors={render_errors!r}; "
                f"worker_errors={worker_errors!r}; finished={b_finished.is_set()}"
            )
            resume_cleanup.set()
            await asyncio.to_thread(closer.join, 30)
            worker.join(timeout=30)
            assert not closer.is_alive(), "lifespan shutdown did not finish"
            assert not worker.is_alive(), "render B did not finish"
            assert shutdown_errors == [], f"lifespan shutdown failed: {shutdown_errors!r}"
            assert session.datasets == {}
            assert list(output.iterdir()) == [sentinel]
            assert sentinel.read_text(encoding="utf-8") == "preserve"
        finally:
            release_b.set()
            resume_cleanup.set()
            if worker is not None:
                worker.join(timeout=30)
            if closer is not None:
                closer.join(timeout=30)

    asyncio.run(exercise())