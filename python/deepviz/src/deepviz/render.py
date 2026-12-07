"""Public rendering boundary: validate, normalize bounded data, then render."""
from __future__ import annotations

import base64
import io
import json
import math
import shutil
import tempfile
import xml.etree.ElementTree as ET
from collections.abc import Iterator, Mapping
from datetime import date, datetime, time
from decimal import Decimal
from numbers import Integral, Real
from pathlib import Path
from typing import Any

from .engines import (
    _MAX_TABLE_CELLS,
    ENGINES,
    _colors,
    _fallback,
    _geometry,
    _table_budget,
    browser_html,
    channels,
    matplotlib_figure,
    native_spec,
)
from .models import Artifact, ChartSpec

_MAX_REPLAY_BYTES = 64 * 1024 * 1024
_MAX_REPLAY_ROW_BYTES = 1024 * 1024
_MAX_RENDER_BYTES = 32 * 1024 * 1024


def _view_fields(records: list[dict], spec: ChartSpec) -> list[str]:
    """Fields the chart draws (D-012); every field when the spec leaves a channel to inference."""
    columns = list(dict.fromkeys(key for row in records for key in row))
    named = {field for field in (spec.x, spec.y, spec.color, spec.size) if field}
    if spec.aggregation == "count" or (spec.kind == "heatmap" and spec.color is None):
        named.add("count")
    complete = spec.x is not None and (spec.y is not None or spec.aggregation == "count" or spec.kind == "histogram")
    if spec.kind == "table" or not complete or not named - {"count"} <= set(columns):
        return columns
    return [key for key in columns if key in named]


def _view_data(tables: list[list[dict]], specs: list[ChartSpec]) -> list[tuple[list[str], int]]:
    """Fields and row count of each View data table (D-012).

    The table kind keeps every row under its own budget. Other kinds share the largest
    row limit that keeps every table on the page within the table budget.
    """
    fields = [_view_fields(rows, spec) for rows, spec in zip(tables, specs, strict=True)]
    fixed = [rows for rows, spec in zip(tables, specs, strict=True) if spec.kind == "table"]
    capped = [(rows, keys) for rows, keys, spec in zip(tables, fields, specs, strict=True) if spec.kind != "table"]

    def fits(limit: int) -> bool:
        if sum((min(limit, len(rows)) + 1) * len(keys) for rows, keys in capped) > _MAX_TABLE_CELLS:
            return False
        try:
            _table_budget(fixed + [[{key: row.get(key, "") for key in keys} for row in rows[:limit]]
                                   for rows, keys in capped])
        except ValueError:
            return False
        return True

    low = high = max((len(rows) for rows, _ in capped), default=0)
    if not fits(high):
        low, high = 0, high - 1
        while low < high:
            middle = (low + high + 1) // 2
            low, high = (middle, high) if fits(middle) else (low, middle - 1)
    return [(keys, len(rows) if spec.kind == "table" else min(low, len(rows)))
            for rows, keys, spec in zip(tables, fields, specs, strict=True)]


def _payload_budget(value: Any, used: int) -> int:
    encoder = json.JSONEncoder(ensure_ascii=False, allow_nan=False)
    for chunk in encoder.iterencode(value):
        used += len(chunk.encode("utf-8"))
        if used > _MAX_RENDER_BYTES:
            raise ValueError(f"Combined renderer payload exceeds {_MAX_RENDER_BYTES} byte budget")
    return used


def _check_replay(value: Any, depth: int = 0) -> None:
    if depth > 64:
        raise ValueError("Dashboard replay record is nested too deeply or cyclic")
    if isinstance(value, Mapping):
        if len(value) > 1024:
            raise ValueError("Record exceeds 1024 fields")
        for key, child in value.items():
            if not isinstance(key, str) or not key:
                raise ValueError("Record field names must be non-empty strings")
            _check_replay(key, depth + 1)
            _check_replay(child, depth + 1)
    elif isinstance(value, (list, tuple)):
        for child in value:
            _check_replay(child, depth + 1)
    elif isinstance(value, str) and len(value) > _MAX_REPLAY_ROW_BYTES:
        raise ValueError(f"Dashboard replay record exceeds {_MAX_REPLAY_ROW_BYTES} bytes")


def _replay_scalar(value: Any) -> Any:
    """Match supported input scalars without turning numeric types into text."""
    if isinstance(value, Integral):
        return int(value)
    if isinstance(value, (Real, Decimal)):
        return float(value)
    if isinstance(value, (date, datetime, time)):
        return value.isoformat()
    if isinstance(value, Mapping):
        return dict(value)
    if type(value).__module__.split(".", 1)[0] == "numpy" and hasattr(value, "item"):
        return value.item()
    raise TypeError(f"Unsupported record value: {type(value).__name__}")


def _companion_svg(engine: str, records: list[dict], spec: ChartSpec) -> tuple[str, list[str]]:
    """A display-only panel; requested standalone downloads keep their original size."""
    if engine == "matplotlib":
        figure, notes = matplotlib_figure([(records, spec)])
        try:
            stream = io.StringIO()
            figure.savefig(stream, format="svg", facecolor=figure.get_facecolor())
            svg = stream.getvalue()
        finally:
            figure.clear()
    else:
        import vl_convert as vlc
        payload, notes, _ = native_spec(engine, records, spec)
        payload.update(width=spec.width, height=spec.height, autosize={"type": "fit", "contains": "padding"})
        svg = vlc.vegalite_to_svg(payload)
    root = ET.fromstring(svg)
    root.set("width", str(spec.width))
    root.set("height", str(spec.height))
    encoded = base64.b64encode(ET.tostring(root)).decode("ascii")
    return "data:image/svg+xml;base64," + encoded, notes


def render(
    data: Any,
    spec: ChartSpec | dict,
    engine: str = "matplotlib",
    output_dir: str | Path | None = None,
) -> Artifact:
    """Render into a fresh owned directory; clean it on failure.

    Dashboard replay: 1 MiB/row and 64 MiB/source; combined data/specs: 32 MiB.
    Tables: 10,000 cells, 16 MiB estimated serialization; geometry/HTML add overhead.
    """
    if engine not in ENGINES:
        raise ValueError(f"Unknown engine {engine!r}; choose from {', '.join(ENGINES)}")
    chart = ChartSpec.model_validate(
        spec.model_dump(warnings=False, exclude_unset=True) if isinstance(spec, ChartSpec) else spec)
    from .normalize import _source, normalize

    specs = [chart]
    if chart.kind == "dashboard":
        specs = []
        columns = min(chart.columns, len(chart.charts))
        rows = math.ceil(len(chart.charts) / columns)
        for child in chart.charts:
            inherited = {key: getattr(chart, key) for key in (
                "x", "y", "color", "size", "data_path", "format", "aggregation", "max_points", "theme"
            ) if key not in child.model_fields_set}
            if "width" not in child.model_fields_set:
                inherited["width"] = max(240, (chart.width - 20 * (columns - 1)) // columns)
            if "height" not in child.model_fields_set:
                inherited["height"] = max(200, (chart.height - 60 - 20 * (rows - 1)) // rows)
            specs.append(child.model_copy(update=inherited))
    payload_bytes = 0
    with tempfile.TemporaryDirectory(prefix="deepviz-input-") as scratch:
        source = data
        spooled = chart.kind == "dashboard" and isinstance(data, Iterator)
        if spooled:
            source_data = _source(data, chart.format)
            document_root = isinstance(source_data, Mapping) and source_data is not data
            source = Path(scratch) / "source.jsonl"
            encoder = json.JSONEncoder(ensure_ascii=False, default=_replay_scalar)
            total_bytes = 0
            with source.open("wb") as stream:
                for row in (source_data,) if document_root else source_data:
                    _check_replay(row)
                    row_bytes = 1
                    for chunk in encoder.iterencode(row):
                        encoded = chunk.encode("utf-8")
                        row_bytes += len(encoded)
                        total_bytes += len(encoded)
                        if row_bytes > _MAX_REPLAY_ROW_BYTES:
                            raise ValueError(f"Dashboard replay record exceeds {_MAX_REPLAY_ROW_BYTES} bytes")
                        if total_bytes + 1 > _MAX_REPLAY_BYTES:
                            raise ValueError(f"Dashboard replay exceeds {_MAX_REPLAY_BYTES} byte source budget")
                        stream.write(encoded)
                    stream.write(b"\n")
                    total_bytes += 1
            if document_root:
                # Keep mapping expansion/data_path semantics after applying the same replay budgets.
                source = source_data
                spooled = False
        normalized = []
        for child in specs:
            payload_bytes = _payload_budget(child.model_dump(), payload_bytes)
            if spooled:
                # Own the replay handle even when validation leaves a generator in its traceback.
                with source.open(encoding="utf-8") as replay:
                    result = normalize(replay, child.model_copy(update={"format": "jsonl"}))
            else:
                result = normalize(source, child)
            payload_bytes = _payload_budget(result.records, payload_bytes)
            normalized.append(result)
    _table_budget([result.records for result, child in zip(normalized, specs, strict=True) if child.kind == "table"])
    views = _view_data([result.records for result in normalized], specs)
    warnings = [message for result in normalized for message in result.warnings]
    payloads = []
    charts: list[dict[str, Any]] = []
    for result, child, (_, shown) in zip(normalized, specs, views, strict=True):
        actual_kind: str = child.kind
        if engine != "matplotlib":
            native, notes, actual_kind = native_spec(engine, result.records, child)
            payload_bytes = _payload_budget(native, payload_bytes)
            payloads.append(native)
        else:
            actual_kind, notes = _fallback(engine, child.kind)
            _, geometry_notes = _geometry(channels(result.records, child), child)
            notes.extend(geometry_notes)
        if engine == "vega" and chart.kind == "dashboard" and child.theme != chart.theme:
            notes.append("vega dashboard theme fallback: the composed export uses the parent theme; "
                         "standalone native child specifications retain their requested theme.")
        if shown < len(result.records):
            panel = f' for "{child.title}"' if chart.kind == "dashboard" else ""
            notes.append(f"View data{panel} shows {shown:,} of {len(result.records):,} rows; "
                         "all rows are in manifest.json.")
        warnings.extend(notes)
        charts.append({"engine": engine, "requested_kind": child.kind, "rendered_kind": actual_kind,
                       "spec": child.model_dump(), "records": result.records, "input_count": result.input_count,
                       "output_count": len(result.records), "strategy": result.strategy,
                       "warnings": result.warnings + notes})
    page_notes = []
    if engine in {"echarts", "antv"}:
        page_notes.append("HTML requires network access to load its exact-version pinned browser library from jsDelivr.")
        warnings.extend(page_notes)
    root = Path(output_dir) if output_dir is not None else Path(tempfile.gettempdir()) / "deepviz"
    root.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="deepviz-", dir=root))
    try:
        paths = []
        if engine == "matplotlib":
            fig, notes = matplotlib_figure([(n.records, child) for n, child in zip(normalized, specs, strict=True)],
                                           chart if chart.kind == "dashboard" else None)
            warnings.extend(notes)
            try:
                for extension in ["png", "svg"]:
                    path = folder / f"chart.{extension}"
                    fig.savefig(path, facecolor=fig.get_facecolor())
                    paths.append(str(path.resolve()))
            finally:
                fig.clear()
            mime = "image/png"
        elif engine == "vega":
            import vl_convert as vlc
            payload = payloads[0]
            if chart.kind == "dashboard":
                child_payloads = []
                for native, result, child in zip(payloads, normalized, specs, strict=True):
                    if child.theme != chart.theme:
                        native = native_spec(engine, result.records, child.model_copy(update={"theme": chart.theme}))[0]
                    child_payloads.append({key: value for key, value in native.items()
                                           if key not in {"$schema", "config", "background"}})
                payload = {"$schema": "https://vega.github.io/schema/vega-lite/v5.json", "concat": child_payloads,
                           "columns": chart.columns, "title": chart.title, "background": _colors(chart)[0],
                           "config": {"axis": {"labelColor": _colors(chart)[1], "titleColor": _colors(chart)[1]},
                                      "title": {"color": _colors(chart)[1]},
                                      "legend": {"labelColor": _colors(chart)[1], "titleColor": _colors(chart)[1]}},
                           "resolve": {"scale": {"color": "independent"}}}
            svg = vlc.vegalite_to_svg(payload)
            root_svg = ET.fromstring(svg)
            root_svg.set("width", str(chart.width))
            root_svg.set("height", str(chart.height))
            ET.register_namespace("", "http://www.w3.org/2000/svg")
            svg = ET.tostring(root_svg, encoding="unicode")
            path = folder / "chart.svg"
            path.write_text(svg, encoding="utf-8")
            paths.append(str(path.resolve()))
            mime = "image/svg+xml"
        else:
            path = folder / "chart.html"
            path.write_text(browser_html(engine, payloads, specs, chart, metadata=charts, views=views,
                                         notes=page_notes, full_data="manifest.json"), encoding="utf-8")
            paths.append(str(path.resolve()))
            mime = "text/html"
        if engine in {"matplotlib", "vega"}:
            panel_images: list[tuple[str, str]] | None = None
            if chart.kind == "dashboard":
                panel_images = []
                for i, (result, child) in enumerate(zip(normalized, specs, strict=True)):
                    height = child.height if "height" in chart.charts[i].model_fields_set else 280
                    variants = []
                    for width in (240, child.width):
                        uri, display_notes = _companion_svg(
                            engine, result.records, child.model_copy(update={"width": width, "height": height}))
                        payload_bytes = _payload_budget(uri, payload_bytes)
                        variants.append(uri)
                        for note in display_notes:
                            warning = f"HTML companion: {note}"
                            if note not in charts[i]["warnings"] and warning not in charts[i]["warnings"]:
                                charts[i]["warnings"].append(warning)
                                warnings.append(warning)
                    panel_images.append((variants[0], variants[1]))
            path = folder / "chart.html"
            path.write_text(browser_html(engine, [], specs, chart, metadata=charts, image="chart.svg", views=views,
                                         notes=page_notes, full_data="manifest.json", panel_images=panel_images),
                            encoding="utf-8")
            paths.append(str(path.resolve()))
        strategy = normalized[0].strategy if len(normalized) == 1 else "dashboard:" + ",".join(n.strategy for n in normalized)
        manifest_warnings = list(dict.fromkeys(warnings))
        manifest = {"engine": engine, "charts": charts, "warnings": manifest_warnings,
                    "native_specs": payloads, "strategy": strategy, "accessible_path": "chart.html"}
        metadata = folder / "manifest.json"
        metadata.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
        paths.append(str(metadata.resolve()))
        return Artifact(paths=paths, mime_type=mime, engine=engine,
                        input_count=max(n.input_count for n in normalized),
                        output_count=sum(len(n.records) for n in normalized), strategy=strategy,
                        warnings=manifest_warnings)
    except BaseException:
        shutil.rmtree(folder)
        raise
