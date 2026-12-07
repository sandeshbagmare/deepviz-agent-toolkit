"""Lazy LangChain adapters and a bounded local tool session."""
from __future__ import annotations

import inspect
import json
import re
import shutil
import tempfile
from collections import OrderedDict
from collections.abc import Callable, Sequence
from copy import deepcopy
from functools import wraps
from pathlib import Path, PureWindowsPath
from threading import Lock
from typing import Annotated, Any
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, ValidationError, WithJsonSchema

from .models import ChartSpec, Engine
from .recommend import Goal, profile, recommend

ENGINES: tuple[Engine, ...] = ("matplotlib", "plotly", "vega", "echarts", "antv")
MAX_INLINE_BYTES = 1_000_000
MAX_ARTIFACT_BYTES = 16 * 1024 * 1024
MAX_SESSION_ARTIFACTS = 32
MAX_ERROR_DETAIL = 500
_REFERENCE_FORMS = {"dataset_id": '{"dataset_id": "<id>"}', "file": '{"file": "<path relative to the data directory>"}'}
_DATASET_ID = re.compile(r"[0-9a-f]{32}")
_DATASET_GUIDANCE = (
    'Inline data must be a JSON array or object; to reuse a normalized dataset pass '
    '{"dataset_id": "<id>"} as data, not the bare id'
)
_DATA_SCHEMA = {
    "description": (
        "Rows as an array of records, an object of columns, or a JSON string of either; or a reference as the only "
        'key: {"dataset_id": "<id from normalize_data>"} or {"file": "<path relative to the host data directory>"}. '
        "A string is always JSON content, never a path."
    ),
    "anyOf": [
        {"type": "array", "description": "Records, one object per row"},
        {"type": "object", "description": 'Columns, or exactly {"dataset_id": ...} or {"file": ...}'},
        {"type": "string", "description": "JSON text of records, columns or a reference"},
    ],
}
# D-025 describes data for clients without narrowing the existing Any validation.
InputData = Annotated[Any, WithJsonSchema(_DATA_SCHEMA)]


class _RendererOutputError(ValueError):
    """Renderer output failed a host-side check: a bug or local tampering, not a model input error."""


def _input_error(error: Exception) -> str:
    """Describe a rejected tool input for the calling model without echoing input values."""
    if isinstance(error, ValidationError):
        detail = "; ".join(
            f"{'.'.join(str(part) for part in item['loc']) or 'input'}: {item['msg']}"
            for item in error.errors(include_url=False, include_context=False, include_input=False)
        )
    else:
        detail = str(error) or type(error).__name__
    if len(detail) > MAX_ERROR_DETAIL:
        detail = detail[:MAX_ERROR_DETAIL] + "..."
    return f"Input error: {detail.rstrip('.')}. Correct the arguments and call the tool again."


def _inline_data(data: Any) -> Any:
    """Validate and snapshot original JSON before callbacks or handle resolution."""
    if isinstance(data, str):
        if len(data.encode("utf-8")) > MAX_INLINE_BYTES:
            raise ValueError("Inline data exceeds 1 MB; configure data_dir and use a file reference")
        from .normalize import _PATH_GUIDANCE, _PATH_LIKE, _json

        if _PATH_LIKE.fullmatch(data.strip()):
            raise ValueError(_PATH_GUIDANCE)
        if _DATASET_ID.fullmatch(data.strip()):
            raise ValueError(_DATASET_GUIDANCE)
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
        if isinstance(data, str) and _PATH_LIKE.fullmatch(data.strip()):
            raise ValueError(_PATH_GUIDANCE)
        if isinstance(data, str) and _DATASET_ID.fullmatch(data.strip()):
            raise ValueError(_DATASET_GUIDANCE)
        raise ValueError("Inline data must be a JSON array or object, not a file path string")
    try:
        return deepcopy(data)
    except RecursionError as error:
        raise ValueError("Inline JSON data is nested too deeply") from error


def _is_reference(data: Any, key: str) -> bool:
    """A one-key object is a reference unless its value is a list column (D-025)."""
    return isinstance(data, dict) and set(data) == {key} and not isinstance(data[key], list)


def _reject_partial_reference(data: Any) -> None:
    """String references next to other keys are ambiguous; never echo their values."""
    if isinstance(data, dict) and len(data) > 1:
        for key, form in _REFERENCE_FORMS.items():
            if isinstance(data.get(key), str):
                raise ValueError(
                    f'data holds a "{key}" reference next to other keys; pass exactly {form} as data '
                    "and pass goal, spec and options as separate tool arguments"
                )


def _file_stamp(source: Any) -> tuple[int, int] | None:
    """Fingerprint a resolved file source so cached handle profiles detect edits."""
    if not isinstance(source, Path):
        return None
    stat = source.stat()
    return stat.st_size, stat.st_mtime_ns


def _profile_spec() -> ChartSpec:
    return ChartSpec(kind="table", aggregation="sample", max_points=200)


class RenderInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    data: InputData
    spec: ChartSpec


class NormalizeInput(RenderInput):
    spec: ChartSpec = Field(default_factory=_profile_spec)


class RecommendInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    data: InputData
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
        self._artifact_lock = Lock()

    def cleanup(self) -> None:
        """Remove this session's generated artifacts and clear their tracked paths.

        Detach the current directories under the artifact lock before doing
        filesystem I/O. A render that registers after the detach remains
        tracked so its own closed-session rejection can remove it.
        """
        with self._artifact_lock:
            directories = list(self._artifact_dirs)
            self._artifact_dirs.clear()
        for directory in directories:
            shutil.rmtree(directory, ignore_errors=True)

    def discard_artifacts(self, paths: Sequence[str]) -> None:
        """Remove only the generated directories that contain ``paths``.

        Used when a host resource capture fails after a render succeeded; peer
        requests' artifacts and caller-owned files must survive.
        """
        resolved = [Path(value).resolve() for value in paths]
        with self._artifact_lock:
            doomed = [
                directory for directory in self._artifact_dirs
                if any(path.is_relative_to(directory) for path in resolved)
            ]
            for directory in doomed:
                self._artifact_dirs.pop(directory, None)
        for directory in doomed:
            shutil.rmtree(directory, ignore_errors=True)

    def _source(self, data: Any) -> Any:
        data = _inline_data(data)
        _reject_partial_reference(data)
        if _is_reference(data, "dataset_id"):
            cached = self.datasets.get(str(data["dataset_id"]))
            if cached is None:
                raise ValueError("Unknown or expired dataset_id; normalize the source again")
            return self._source(cached["source"])
        if _is_reference(data, "file"):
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
        stamp = _file_stamp(source)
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
        if _is_reference(data, "dataset_id"):
            original = self.datasets[str(data["dataset_id"])]["source"]
        self.datasets[str(result["dataset_id"])] = {"source": original, "summary": result, "stamp": stamp}
        if len(self.datasets) > 32:
            self.datasets.popitem(last=False)
        return result

    def recommend_chart(self, data: Any, goal: Goal = "comparison") -> dict[str, Any]:
        """Suggest an editable chart from observed types; verify its semantic assumptions.

        A ``{"dataset_id": ...}`` handle reuses its cached profile unless the
        handle's registered file changed (size or modification time) or was
        removed; a changed file is re-normalized and a new ``dataset_id`` is
        returned. Inline JSON handles are immutable snapshots. JSON-string and
        dict forms of the same handle behave identically.
        """
        data = _inline_data(data)
        if _is_reference(data, "dataset_id"):
            cached = self.datasets.get(str(data["dataset_id"]))
            if cached is None:
                raise ValueError("Unknown or expired dataset_id; normalize the source again")
            stamp = cached.get("stamp")
            if stamp is not None and _file_stamp(self._source(cached["source"])) != stamp:
                summary = self.normalize_data(data)
            else:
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
                raise _RendererOutputError("Renderer returned no artifacts")
            total_bytes = 0
            for value in result["paths"]:
                path = Path(value).resolve(strict=True)
                if not path.is_relative_to(destination) or not path.is_file():
                    raise _RendererOutputError("Renderer output escaped the allowed output directory")
                total_bytes += path.stat().st_size
                if total_bytes > MAX_ARTIFACT_BYTES:
                    raise ValueError("Artifacts exceed the 16 MiB per-request limit; reduce max_points or dimensions")
        except BaseException:
            shutil.rmtree(destination, ignore_errors=True)
            raise
        expired: Path | None = None
        with self._artifact_lock:
            self._artifact_dirs[destination] = None
            if self.max_artifacts is not None and len(self._artifact_dirs) > self.max_artifacts:
                expired, _ = self._artifact_dirs.popitem(last=False)
        if expired is not None:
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
    """Attach to a Deep Agent; call cleanup_tools when done; LangChain is optional.

    Input errors (ValueError, TypeError) come back as an error tool result so the model can
    correct the call: a ``ToolMessage`` with ``status="error"`` for a tool call, the error text
    for a direct call. Other exceptions propagate.
    """
    try:
        from langchain_core.messages import ToolMessage
        from langchain_core.tools import StructuredTool, ToolException
    except ImportError as error:
        raise ImportError("Install the agents extra: pip install \"deepviz-agent-toolkit[agents]\"") from error

    def reporting_input_errors(function: Callable[..., dict[str, Any]]) -> Callable[..., dict[str, Any]]:
        @wraps(function)
        def call(*args: Any, **kwargs: Any) -> dict[str, Any]:
            try:
                return function(*args, **kwargs)
            except _RendererOutputError:
                raise
            except (TypeError, ValueError) as error:
                raise ToolException(_input_error(error)) from error

        return call

    class ValidatedTool(StructuredTool):
        # LangChain exposes inputs to callbacks before invoking the function.
        def _admit(self, tool_input: str | dict[str, Any]) -> tuple[ValidatedTool, str | dict[str, Any]]:
            if isinstance(tool_input, str):
                return self, {"data": _inline_data(tool_input)}
            if isinstance(tool_input, dict) and "data" in tool_input:
                return self, {**tool_input, "data": _inline_data(tool_input["data"])}
            return self, tool_input

        def _rejected(self, error: Exception, tool_call_id: str | None) -> Any:
            # Same result handle_tool_error gives, for input refused before callbacks may see it.
            content = _input_error(error)
            if tool_call_id is None:
                return content
            return ToolMessage(content, name=self.name, tool_call_id=tool_call_id, status="error")

        def run(self, tool_input: str | dict[str, Any], *args: Any, **kwargs: Any) -> Any:
            try:
                invocation, admitted = self._admit(tool_input)
            except (TypeError, ValueError) as error:
                return self._rejected(error, kwargs.get("tool_call_id"))
            return super(ValidatedTool, invocation).run(admitted, *args, **kwargs)

        async def arun(self, tool_input: str | dict[str, Any], *args: Any, **kwargs: Any) -> Any:
            try:
                invocation, admitted = self._admit(tool_input)
            except (TypeError, ValueError) as error:
                return self._rejected(error, kwargs.get("tool_call_id"))
            return await super(ValidatedTool, invocation).arun(admitted, *args, **kwargs)

    def tool(function: Callable[..., dict[str, Any]], args_schema: type[BaseModel]) -> StructuredTool:
        return ValidatedTool.from_function(
            reporting_input_errors(function), args_schema=args_schema,
            handle_tool_error=True, handle_validation_error=_input_error,
        )

    session = ToolSession(output_dir, data_dir=data_dir)
    tools = [tool(session.renderer(engine), RenderInput) for engine in ENGINES]
    tools.extend([tool(session.normalize_data, NormalizeInput), tool(session.recommend_chart, RecommendInput)])
    return tools


def cleanup_tools(tools: list[Any]) -> None:
    """Remove artifacts owned by tools returned from one create_tools call.

    Successful renders are retained up to 32 per session; older output folders
    are removed automatically. Hosts should call this at the end of an agent
    session when artifact paths are no longer needed.
    """
    for tool in tools:
        callback = getattr(tool, "func", None)
        if callback is not None:
            callback = inspect.unwrap(callback)
        session = getattr(callback, "__self__", None)
        if session is None:
            closure = getattr(callback, "__closure__", None) or ()
            session = next((cell.cell_contents for cell in closure if isinstance(cell.cell_contents, ToolSession)), None)
        if isinstance(session, ToolSession):
            session.cleanup()
