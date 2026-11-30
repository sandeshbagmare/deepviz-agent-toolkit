"""Lazy LangChain adapters and a bounded local tool session."""
from __future__ import annotations

import json
import shutil
import tempfile
from collections import OrderedDict
from copy import deepcopy
from pathlib import Path, PureWindowsPath
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field

from .models import ChartSpec, Engine
from .recommend import Goal, profile, recommend

ENGINES: tuple[Engine, ...] = ("matplotlib", "plotly", "vega", "echarts", "antv")
MAX_INLINE_BYTES = 1_000_000
MAX_ARTIFACT_BYTES = 16 * 1024 * 1024
MAX_SESSION_ARTIFACTS = 32


def _inline_data(data: Any) -> Any:
    """Validate and snapshot original JSON before callbacks or handle resolution."""
    if isinstance(data, str):
        if len(data.encode("utf-8")) > MAX_INLINE_BYTES:
            raise ValueError("Inline data exceeds 1 MB; configure data_dir and use a file reference")
        from .normalize import _json

        try:
            data = _json(data, "inline data")
        except ValueError as error:
            if "recursion" in str(error).lower():
                raise ValueError("Inline JSON data is nested too deeply") from error
            raise
    try:
        encoded = json.dumps(data, allow_nan=False)
    except RecursionError as error:
        raise ValueError("Inline JSON data is nested too deeply") from error
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError("Tool inputs must be finite JSON data or an explicit file reference") from error
    if len(encoded.encode("utf-8")) > MAX_INLINE_BYTES:
        raise ValueError("Inline data exceeds 1 MB; configure data_dir and use a file reference")
    if not isinstance(data, (list, dict)):
        raise ValueError("Inline data must be a JSON array or object, not a file path string")
    try:
        return deepcopy(data)
    except RecursionError as error:
        raise ValueError("Inline JSON data is nested too deeply") from error


def _profile_spec() -> ChartSpec:
    return ChartSpec(kind="table", aggregation="sample", max_points=200)


class RenderInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    data: Any = Field(description="Small JSON data, {file: relative_path}, or {dataset_id: returned_handle}.")
    spec: ChartSpec


class NormalizeInput(RenderInput):
    spec: ChartSpec = Field(default_factory=_profile_spec)


class RecommendInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    data: Any = Field(description="Small JSON data, {file: relative_path}, or {dataset_id: returned_handle}.")
    goal: Goal = "comparison"


class ToolSession:
    """Keep host-selected directories and at most 32 bounded source snapshots.

    File references are opt-in and resolved again on each use. Directory
    containment protects against model-authored paths, not a malicious local
    filesystem owner.
    """

    def __init__(
        self,
        output_dir: str | Path | None = None,
        *,
        data_dir: str | Path | None = None,
        max_artifacts: int | None = MAX_SESSION_ARTIFACTS,
    ):
        """``max_artifacts=None`` disables eviction; the host must bound renders (MCP caps resources)."""
        if max_artifacts is not None and max_artifacts < 1:
            raise ValueError("max_artifacts must be positive or None")
        self.max_artifacts = max_artifacts
        self.output_dir = Path(output_dir or "deepviz-output").resolve()
        self.data_dir = Path(data_dir).resolve(strict=True) if data_dir is not None else None
        if self.data_dir is not None and not self.data_dir.is_dir():
            raise ValueError("data_dir must be a directory")
        self.datasets: OrderedDict[str, dict[str, Any]] = OrderedDict()
        self._artifact_dirs: OrderedDict[Path, None] = OrderedDict()

    def cleanup(self) -> None:
        """Remove this session's generated artifacts and clear their tracked paths."""
        for directory in self._artifact_dirs:
            shutil.rmtree(directory, ignore_errors=True)
        self._artifact_dirs.clear()

    def _source(self, data: Any) -> Any:
        data = _inline_data(data)
        if isinstance(data, dict) and set(data) == {"dataset_id"}:
            cached = self.datasets.get(str(data["dataset_id"]))
            if cached is None:
                raise ValueError("Unknown or expired dataset_id; normalize the source again")
            return self._source(cached["source"])
        if isinstance(data, dict) and set(data) == {"file"}:
            if self.data_dir is None:
                raise ValueError("File inputs require the host to configure data_dir")
            name = data["file"]
            if not isinstance(name, str) or ":" in name or Path(name).is_absolute() or PureWindowsPath(name).drive:
                raise ValueError("File references must be relative to the configured data directory; no URLs")
            candidate = (self.data_dir / name).resolve()
            if not candidate.is_relative_to(self.data_dir):
                raise ValueError("File reference escapes the configured data directory")
            if not candidate.is_file():
                raise ValueError("File does not exist in the configured data directory")
            return candidate
        return data

    def normalize_data(self, data: Any, spec: ChartSpec | dict[str, Any] | None = None) -> dict[str, Any]:
        """Return bounded counts, field types and a reusable handle without raw rows."""
        chart = ChartSpec.model_validate(spec) if spec is not None else _profile_spec()
        data = _inline_data(data)
        source = self._source(data)
        from .normalize import normalize

        normalized = normalize(source, chart)
        result = {
            "dataset_id": uuid4().hex,
            "input_count": normalized.input_count,
            "output_count": len(normalized.records),
            "strategy": normalized.strategy,
            "warnings": normalized.warnings,
            "profile": profile(normalized),
        }
        # Flatten aliases so evicting a parent handle cannot invalidate its copy.
        original = data
        if isinstance(data, dict) and set(data) == {"dataset_id"}:
            original = self.datasets[str(data["dataset_id"])]["source"]
        self.datasets[str(result["dataset_id"])] = {"source": original, "summary": result}
        if len(self.datasets) > 32:
            self.datasets.popitem(last=False)
        return result

    def recommend_chart(self, data: Any, goal: Goal = "comparison") -> dict[str, Any]:
        """Suggest an editable chart from observed types; verify its semantic assumptions."""
        data = _inline_data(data)
        if isinstance(data, dict) and set(data) == {"dataset_id"}:
            cached = self.datasets.get(str(data["dataset_id"]))
            if cached is None:
                raise ValueError("Unknown or expired dataset_id; normalize the source again")
            summary = cached["summary"]
        else:
            summary = self.normalize_data(data)
        result = recommend(summary["profile"], goal)
        result.update({"dataset_id": summary["dataset_id"], "input_count": summary["input_count"]})
        result["warnings"] = summary["warnings"] + result["warnings"]
        return result

    def render_chart(self, engine: Engine, data: Any, spec: ChartSpec | dict[str, Any]) -> dict[str, Any]:
        """Re-reduce the original source, preserving its original input count."""
        if engine not in ENGINES:
            raise ValueError("Unsupported rendering engine")
        chart = ChartSpec.model_validate(spec)
        source = self._source(data)
        from .render import render

        self.output_dir.mkdir(parents=True, exist_ok=True)
        destination = Path(tempfile.mkdtemp(prefix=f"{engine}-", dir=self.output_dir))
        try:
            result = render(source, chart, engine=engine, output_dir=destination).to_dict()
            if not result["paths"]:
                raise ValueError("Renderer returned no artifacts")
            total_bytes = 0
            for value in result["paths"]:
                path = Path(value).resolve(strict=True)
                if not path.is_relative_to(destination) or not path.is_file():
                    raise ValueError("Renderer output escaped the allowed output directory")
                total_bytes += path.stat().st_size
                if total_bytes > MAX_ARTIFACT_BYTES:
                    raise ValueError("Artifacts exceed the 16 MiB per-request limit; reduce max_points or dimensions")
        except BaseException:
            shutil.rmtree(destination, ignore_errors=True)
            raise
        self._artifact_dirs[destination] = None
        if self.max_artifacts is not None and len(self._artifact_dirs) > self.max_artifacts:
            expired, _ = self._artifact_dirs.popitem(last=False)
            shutil.rmtree(expired, ignore_errors=True)
            result["warnings"].append(
                f"Artifact retention is limited to {self.max_artifacts} successful renders per tool session; "
                "older paths may be removed. Call cleanup_tools(tools) when the session ends."
            )
        return result

    def renderer(self, engine: Engine):
        def render_tool(data: Any, spec: ChartSpec) -> dict[str, Any]:
            return self.render_chart(engine, data, spec)

        render_tool.__name__ = f"render_{engine}"
        render_tool.__doc__ = (
            f"Render a validated chart with {engine}. Pass small JSON, a dataset_id, or an allowed file reference. "
            "Return artifact paths and input/output counts, reduction strategy and warnings. "
            "Never supply executable code or unbounded raw data."
        )
        return render_tool


def create_tools(output_dir: str | Path | None = None, *, data_dir: str | Path | None = None) -> list[Any]:
    """Attach to a Deep Agent; call cleanup_tools when done; LangChain is optional."""
    try:
        from langchain_core.tools import StructuredTool
    except ImportError as error:
        raise ImportError("Install the agents extra: pip install -e '.[agents]'") from error

    class ValidatedTool(StructuredTool):
        # LangChain exposes inputs to callbacks before invoking the function.
        def _admit(self, tool_input: str | dict[str, Any]) -> tuple[ValidatedTool, str | dict[str, Any]]:
            if isinstance(tool_input, str):
                data = _inline_data(tool_input)
                if (
                    self.name == "recommend_chart"
                    and isinstance(data, dict)
                    and set(data) == {"dataset_id"}
                    and self.func is not None
                ):
                    original = self.func
                    normalize_data = getattr(getattr(original, "__self__", None), "normalize_data", None)
                    if callable(normalize_data):
                        # A bare handle re-reads its registered source so file edits are seen.
                        def recommend_live(data: Any, goal: Goal = "comparison") -> dict[str, Any]:
                            fresh = normalize_data(data)
                            return original({"dataset_id": fresh["dataset_id"]}, goal)

                        # Copy instead of mutating the tool shared by concurrent calls.
                        return self.model_copy(update={"func": recommend_live}), {"data": data}
                return self, {"data": data}
            if isinstance(tool_input, dict) and "data" in tool_input:
                return self, {**tool_input, "data": _inline_data(tool_input["data"])}
            return self, tool_input

        def run(self, tool_input: str | dict[str, Any], *args: Any, **kwargs: Any) -> Any:
            invocation, admitted = self._admit(tool_input)
            return super(ValidatedTool, invocation).run(admitted, *args, **kwargs)

        async def arun(self, tool_input: str | dict[str, Any], *args: Any, **kwargs: Any) -> Any:
            invocation, admitted = self._admit(tool_input)
            return await super(ValidatedTool, invocation).arun(admitted, *args, **kwargs)

    session = ToolSession(output_dir, data_dir=data_dir)
    tools = [ValidatedTool.from_function(session.renderer(engine), args_schema=RenderInput) for engine in ENGINES]
    tools.extend([
        ValidatedTool.from_function(session.normalize_data, args_schema=NormalizeInput),
        ValidatedTool.from_function(session.recommend_chart, args_schema=RecommendInput),
    ])
    return tools


def cleanup_tools(tools: list[Any]) -> None:
    """Remove artifacts owned by tools returned from one create_tools call.

    Successful renders are retained up to 32 per session; older output folders
    are removed automatically. Hosts should call this at the end of an agent
    session when artifact paths are no longer needed.
    """
    for tool in tools:
        callback = getattr(tool, "func", None)
        session = getattr(callback, "__self__", None)
        if session is None:
            closure = getattr(callback, "__closure__", None) or ()
            session = next((cell.cell_contents for cell in closure if isinstance(cell.cell_contents, ToolSession)), None)
        if isinstance(session, ToolSession):
            session.cleanup()
