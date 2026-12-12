"""Native chart adapters with explicit fallbacks and execution-free payloads."""
from __future__ import annotations

import json
import math
import textwrap
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime
from html import escape
from typing import Any, overload

import numpy as np

from .models import ChartSpec

ENGINES = ("matplotlib", "plotly", "vega", "echarts", "antv")
ECHARTS_URL = "https://cdn.jsdelivr.net/npm/echarts@6.1.0/dist/echarts.min.js"
ANTV_URL = "https://cdn.jsdelivr.net/npm/@antv/g2@5.4.8/dist/g2.min.js"
PALETTE = ["#386cb0", "#b85c00", "#2a9d73", "#c67ea3", "#8988f6", "#846048"]
THEMES = {
    "light": {"canvas": "#f4f5f7", "surface": "#ffffff", "text": "#202938", "muted": "#586174",
              "grid": "#e4e7ec", "border": "#c3c8d0", "focus": "#1f6feb"},
    "dark": {"canvas": "#0f121a", "surface": "#171b26", "text": "#edf1f7", "muted": "#a4adbc",
             "grid": "#2b3243", "border": "#475066", "focus": "#6ea8ff"},
}
SEQUENTIAL = ["#440154", "#472d7b", "#3b528b", "#2c728e", "#21918c", "#28ae80", "#5ec962", "#addc30", "#fde725"]
DIVERGING = {
    "light": ["#2166ac", "#4393c3", "#92c5de", "#d1e5f0", "#f7f7f7", "#fddbc7", "#f4a582", "#d6604d", "#b2182b"],
    "dark": ["#427cc4", "#496da2", "#4b5f81", "#495061", "#434343", "#6b4744", "#904946", "#b54947", "#db4448"],
}
FONT_FAMILY = 'system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, "Noto Sans", sans-serif'
_PLOTLY_LICENSE = """MIT License

Copyright (c) 2016-2024 Plotly Technologies Inc.

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
THE SOFTWARE.
"""
MARKERS = ["o", "s", "^", "D", "v", "P", "X", "*"]
LINESTYLES = ["-", "--", "-.", ":"]
DASHES = [[], [6, 3], [2, 2], [6, 2, 2, 2], [10, 2], [2, 4], [8, 2, 2, 2, 2, 2], [10, 3, 1, 3]]
_MAX_TABLE_CELLS = 10_000
_MAX_TABLE_BYTES = 16 * 1024 * 1024


def _table_budget(tables: list[list[dict]]) -> None:
    """Preflight 10,000 cells and 16 MiB of estimated table allocation.

    Estimate 256 structural bytes/cell + six bytes/UTF-8 byte; this is not an RSS
    or file-size bound. Scan sparse records before expanding the dense table.
    """
    cells = estimated_bytes = 0
    for records in tables:
        columns: set[str] = set()
        for row in records:
            for key in row:
                columns.add(key)
                if cells + (len(records) + 1) * len(columns) > _MAX_TABLE_CELLS:
                    raise ValueError(f"Dense table exceeds {_MAX_TABLE_CELLS} cell budget (including headers)")
        table_cells = (len(records) + 1) * len(columns)
        cells += table_cells
        estimated_bytes += table_cells * 256
        for key in columns:
            estimated_bytes += 6 * len(key.encode("utf-8")) * (len(records) + 1)
            if estimated_bytes > _MAX_TABLE_BYTES:
                raise ValueError(f"Dense table exceeds {_MAX_TABLE_BYTES} estimated byte budget")
        for row in records:
            for value in row.values():
                estimated_bytes += 6 * len(str(value).encode("utf-8"))
                if estimated_bytes > _MAX_TABLE_BYTES:
                    raise ValueError(f"Dense table exceeds {_MAX_TABLE_BYTES} estimated byte budget")


def safe_json(value: Any) -> str:
    """JSON safe inside either an HTML script element or JavaScript source."""
    result = json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"), default=str)
    for raw, encoded in [("&", "\\u0026"), ("<", "\\u003c"), (">", "\\u003e"),
                         ("\u2028", "\\u2028"), ("\u2029", "\\u2029")]:
        result = result.replace(raw, encoded)
    return result


@overload
def _number(value: Any, default: float) -> float: ...


@overload
def _number(value: Any, default: None = None) -> float | None: ...


def _number(value: Any, default: float | None = None) -> float | None:
    try:
        value = float(value)
        return value if math.isfinite(value) else default
    except (TypeError, ValueError, OverflowError):
        return default


def _fields(records: list[dict], spec: ChartSpec) -> tuple[str | None, str | None, str | None]:
    """Resolve the record fields drawn as x, y and the heatmap measure."""
    fields = list(dict.fromkeys(key for row in records for key in row))
    numeric = [key for key in fields if any(
        isinstance(row.get(key), (int, float)) and not isinstance(row.get(key), bool) for row in records
    )]
    x = spec.x or next((key for key in fields if key not in numeric), fields[0] if fields else None)
    y = spec.y or next((key for key in numeric if key != x), numeric[0] if numeric else None)
    if spec.aggregation == "count" and spec.y is None and spec.kind != "heatmap":
        y = "count"
    if spec.kind == "histogram" and spec.x is None:
        x = spec.y or next((key for key in numeric if key != "index"), x)
    heat = spec.color or ("count" if spec.kind == "heatmap" else y)
    return x, y, heat


def channels(records: list[dict], spec: ChartSpec) -> list[dict]:
    """Map fields once without changing the bounded normalized source records."""
    x, y, heat = _fields(records, spec)
    return [{"_x": row.get(x, None if spec.kind in {"line", "area", "scatter", "bubble"} else i) if x else i,
             "_y": row.get(y, "") if spec.kind == "heatmap" else _number(row.get(y)) if y else 1,
             "_color": str(row.get(spec.color, "Series")) if spec.color else "Series",
             "_size": max(0, _number(row.get(spec.size, 8), 8)) if spec.size else 8,
             "_heat": _number(row.get(heat, 1)),
             "_row": i} for i, row in enumerate(records)]


# Mirrors normalize._REDUCTIONS and normalize._CATEGORICAL (a test keeps them equal).
_REDUCTIONS = frozenset({"sum", "mean", "count", "min", "max"})
_CATEGORICAL_KINDS = frozenset({"bar", "pie", "radar", "treemap", "sunburst", "funnel"})
_REDUCTION_NAMES = {"sum": "Sum", "mean": "Mean", "min": "Min", "max": "Max"}


@dataclass(frozen=True)
class AxisTitles:
    """D-008 titles for the drawn fields: x, the measure axis y, the color legend and size."""

    x: str
    y: str
    color: str | None = None
    size: str | None = None


def _phrase(name: str) -> str:
    text = name.replace("_", " ").strip(" ")
    return text or name


def field_label(name: str | None) -> str:
    """D-008 field title: underscores shown as spaces, outer spaces trimmed, first character upper-cased."""
    if not name:
        return ""
    text = _phrase(name)
    return text[:1].upper() + text[1:]


def measure_label(field: str | None, reduction: str | None) -> str:
    """D-008 measure title: "Count", "Sum of revenue", "Mean of latency ms", or the field title."""
    if reduction == "count" or field is None:
        return "Count"
    name = _REDUCTION_NAMES.get(reduction or "")
    return f"{name} of {_phrase(field)}" if name else field_label(field)


def applied_reduction(records: list[dict], spec: ChartSpec) -> str | None:
    """Return the reduction normalize applied, derived from its output records and the spec.

    Mirrors normalize._plan on the first 32 records, so engines need no strategy argument.
    Exact except two wording-only cases: an ``auto`` categorical chart sampled from a
    mixed-type x column, and a field literally named ``count`` summed without ``y``.
    """
    if spec.aggregation in _REDUCTIONS:
        return spec.aggregation
    if spec.aggregation != "auto":
        return None
    if spec.kind == "stat":
        return "sum" if spec.y is not None else "count"
    if spec.kind == "heatmap":
        return "sum" if spec.color is not None else "count"
    if spec.kind not in _CATEGORICAL_KINDS:
        return None
    prefix = records[:32]
    categorical = [key for row in prefix for key, value in row.items() if isinstance(value, (str, bool))]
    numeric = [key for row in prefix for key, value in row.items() if type(value) in (int, float)]
    if spec.x is None and prefix and all(row.keys() == {"index", "value"} for row in prefix):
        x = "value" if "value" in categorical and "value" not in numeric else None
    else:
        x = spec.x if spec.x is not None else next(iter(categorical), None)
    if x is None or x not in categorical:
        return None
    if spec.y is not None:
        return "sum"
    measure = next((key for key in prefix[0] if key not in (x, spec.color)), None)
    return "count" if measure in (None, "count") else "sum"


def axis_titles(records: list[dict], spec: ChartSpec) -> AxisTitles:
    """D-008 titles for the fields an engine draws from these normalized records.

    D-008a: a histogram without a reduction whose records fill ``max_points`` was drawn
    from a reservoir sample and reads "Count of sampled rows". An input of exactly
    ``max_points`` rows reads the same, because the records cannot tell the two apart.
    """
    x, y, heat = _fields(records, spec)
    reduction = applied_reduction(records, spec)
    color = field_label(spec.color) if spec.color else None
    size = None
    if spec.size:
        size = measure_label(spec.size, reduction) if reduction and spec.size == y else field_label(spec.size)
    if spec.kind == "geo":
        return AxisTitles("Longitude", "Latitude", color, size)
    if spec.kind == "heatmap":
        return AxisTitles(field_label(x), field_label(y), measure_label(heat, reduction), size)
    if spec.kind == "histogram":
        binned_x = not x or any(_number(row.get(x, i)) is not None for i, row in enumerate(records))
        sampled = reduction is None and len(records) >= spec.max_points
        return AxisTitles(field_label(x if binned_x else y),
                          "Count of sampled rows" if sampled else "Count", color, size)
    return AxisTitles(field_label(x), measure_label(y, reduction), color, size)


def _groups(data: list[dict]) -> dict[str, list[dict]]:
    result: dict[str, list[dict]] = defaultdict(list)
    for row in data:
        result[row["_color"]].append(row)
    return dict(result)


def _x_key(value: Any) -> int | float:
    """Sort key for a numeric x (the number) or an ISO date x (its instant; naive times read as UTC)."""
    if isinstance(value, str):
        moment = datetime.fromisoformat(value)
        return (moment if moment.tzinfo else moment.replace(tzinfo=UTC)).timestamp()
    return value


def _in_x_order(data: list[dict]) -> list[dict]:
    """Join line and area points in axis order (D-032); points with the same x keep input order.

    Numeric x and ISO date x (the engines' temporal rule, `_iso_dates`) sort by value. Any other x is
    text: its categories keep the order in which they first appear, which is the category axis order.
    """
    xs = [row["_x"] for row in data]
    if all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in xs) \
            or _iso_dates(xs):
        keys = [_x_key(x) for x in xs]
    else:
        first: dict[str, int] = {}
        keys = [float(first.setdefault(str(x), len(first))) for x in xs]
    return [data[i] for i in sorted(range(len(data)), key=keys.__getitem__)]


def _geometry(data: list[dict], spec: ChartSpec) -> tuple[list[dict], list[str]]:
    warnings = []
    if spec.kind in {"line", "area", "scatter", "bubble"}:
        # Drop missing x before axis inference, ordering and y counts (D-035).
        drawn = [row for row in data if (x := row.get("_x")) is not None
                 and not (isinstance(x, float) and math.isnan(x))
                 and not (isinstance(x, str) and not x.strip())]
        missing = len(data) - len(drawn)
        if missing:
            warnings.append(f"{missing} rows without an x value are not drawn.")
            data = drawn
    if spec.kind == "heatmap":
        missing = sum(row["_heat"] is None for row in data)
        if missing:
            data = [row for row in data if row["_heat"] is not None]
            warnings.append(f"{missing} heatmap records with missing/non-numeric color values omitted from geometry.")
    elif spec.kind == "histogram":
        missing = len(data) - len(_histogram_values(data))
        if missing:
            warnings.append(f"{missing} missing/non-numeric histogram observations omitted from geometry.")
    elif spec.kind != "table":
        missing = sum(row["_y"] is None for row in data)
        if missing:
            if spec.kind in {"line", "area", "radar"}:
                warnings.append(f"{missing} missing/non-numeric y observations are shown as gaps, not zeros.")
            else:
                data = [row for row in data if row["_y"] is not None]
                warnings.append(f"{missing} records with missing/non-numeric y observations omitted from geometry.")
    if spec.kind in {"line", "area"}:
        data = _in_x_order(data)
    if spec.kind in {"pie", "treemap", "sunburst", "funnel"} and any(r["_y"] < 0 for r in data):
        return [{**r, "_y": max(0, r["_y"])} for r in data], warnings + [
            f"{spec.kind} geometry displays negative weights as zero; original records remain in the manifest."]
    return data, warnings


def _boxes(data: list[dict]) -> list[dict]:
    groups: dict[str, list[float]] = defaultdict(list)
    for row in data:
        groups[str(row["_x"])].append(row["_y"])
    return [{"name": name, "values": values,
             "stats": [float(v) for v in np.quantile(values, [0, .25, .5, .75, 1])]}
            for name, values in groups.items()]


def _histogram_values(data: list[dict]) -> list[float]:
    values = [_number(row["_x"]) for row in data]
    if not any(value is not None for value in values):
        values = [row["_y"] for row in data]
    return [value for value in values if value is not None]


def _histogram(data: list[dict]) -> list[dict]:
    values = _histogram_values(data)
    if not values:
        return []
    counts, edges = np.histogram(values, bins=min(20, max(1, math.ceil(math.sqrt(len(values))))))
    return [{"_x": float((left + right) / 2), "_y": int(count), "_left": float(left),
             "_right": float(right), "_color": "Series"}
            for count, left, right in zip(counts, edges[:-1], edges[1:], strict=True)]


def _tiles(data: list[dict]) -> list[dict]:
    """A one-level slice-and-dice treemap; area is proportional to nonnegative y.

    Weights are divided by their largest positive value before summing so large
    finite inputs (e.g. two 1e308 weights) cannot overflow the total to inf.
    """
    weights = [max(0.0, float(r["_y"])) for r in data]
    peak = max(weights, default=0.0)
    scaled = [weight / peak for weight in weights] if peak > 0 else []
    total = math.fsum(scaled)
    offset = 0.0
    tiles = []
    for i, row in enumerate(data):
        width = scaled[i] / total if total else 1 / max(1, len(data))
        right = 1.0 if i == len(data) - 1 else min(1.0, offset + width)
        tiles.append({**row, "_left": offset, "_right": right, "_bottom": 0, "_top": 1})
        offset = right
    return tiles


def _heatmap(data: list[dict]) -> tuple[list, list, list]:
    xs = list(dict.fromkeys(str(r["_x"]) for r in data))
    ys = list(dict.fromkeys(str(r["_y"]) for r in data))
    xi, yi = {x: i for i, x in enumerate(xs)}, {y: i for i, y in enumerate(ys)}
    values = [[xi[str(r["_x"])], yi[str(r["_y"])], r["_heat"]] for r in data]
    return xs, ys, values


def _colors(spec: ChartSpec) -> tuple[str, str]:
    tokens = THEMES["dark" if spec.theme == "dark" else "light"]
    return tokens["surface"], tokens["text"]


def _theme(spec: ChartSpec) -> dict[str, Any]:
    """Design tokens for ``spec.theme``: the THEMES colors plus palette, ramps and font family.

    Keys: canvas, surface, text, muted (tick labels, meta), grid, border, focus, palette,
    sequential, diverging (low to high: blue, neutral, red), font_family.
    """
    name = "dark" if spec.theme == "dark" else "light"
    # On the dark surface the first three viridis stops are under 3:1 and would read as empty cells.
    sequential = SEQUENTIAL[3:] if name == "dark" else SEQUENTIAL
    return {**THEMES[name], "palette": list(PALETTE), "sequential": list(sequential),
            "diverging": list(DIVERGING[name]), "font_family": FONT_FAMILY}


def _label_color(color: str) -> str:
    rgb = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in rgb]
    luminance = sum(v * w for v, w in zip(linear, [.2126, .7152, .0722], strict=True))
    return "#000000" if luminance > .179 else "#ffffff"


def _wrap(value: Any, width: int) -> str:
    return "\n".join(textwrap.fill(line, width=max(8, width)) for line in str(value).splitlines())


def _fallback(engine: str, kind: str) -> tuple[str, list[str]]:
    mapping = {"vega": {"radar": "line", "sunburst": "pie", "gauge": "bar"},
               "echarts": {"violin": "box"}, "antv": {"violin": "box"}}
    # No engine draws stat natively yet; every engine shows its exact values as a table.
    actual = "table" if kind == "stat" else mapping.get(engine, {}).get(kind, kind)
    warnings = []
    if actual != kind:
        warnings.append(f"{engine} fallback: {kind} is rendered as {actual}; this adapter has no native {kind} layout.")
    if kind == "geo" and engine != "plotly":
        warnings.append("Geographic coordinates use longitude=x, latitude=y without a basemap (offline coordinate plot).")
    if kind in {"treemap", "sunburst"}:
        warnings.append("Flat-record hierarchy: each x value is a first-level child; no parent hierarchy is inferred.")
    if kind == "gauge":
        warnings.append("Gauge uses the first mapped y value on a fixed 0–100 scale; displayed fill is clamped.")
    return actual, warnings


_MPL_TICK_CHAR_PX = 6.5  # average DejaVu Sans 10pt glyph advance at 100 dpi
def _mpl_table_layout(records: list[dict], columns: list[str], width: float, height: float
                      ) -> tuple[list[str], list[list[str]], list[float], list[float], float]:
    """Measure a bounded static-table prefix; numeric cells never wrap or lose digits.

    Dimensions and font size are pixels, shared by Agg and Vega's static text marks.
    The manifest and the HTML data table retain the original records.
    """
    from matplotlib.backends.backend_agg import RendererAgg
    from matplotlib.font_manager import FontProperties

    renderer = RendererAgg(1, 1, 72)
    # Even at the smallest legible font, rows need at least 16 pixels.
    raw = [[str(row.get(key, "")) for key in columns] for row in records[:max(1, int(height / 16))]]
    numeric = [any(isinstance(row.get(key), (int, float)) and not isinstance(row.get(key), bool)
                   for row in records[:len(raw)]) for key in columns]
    for size in (11.0, 10.0, 9.0, 25 / 3):
        font = FontProperties(family="DejaVu Sans", size=size)

        def measure(text: str, font: FontProperties = font) -> float:
            return renderer.get_text_width_height_descent(text, font, ismath=False)[0]

        minimum = [max((measure(cells[j]) for cells in raw), default=0) if numeric[j] else measure("MMMM")
                   for j in range(len(columns))]
        demand = [max([measure(key)] + [measure(cell) for cells in raw for cell in cells[j].splitlines()])
                  for j, key in enumerate(columns)]
        room = max(0.0, width - 6 * len(columns) - sum(minimum))
        extra = [max(0.0, min(240, value) - minimum[j]) for j, value in enumerate(demand)]
        widths = [value + 6 + room * extra[j] / max(1, sum(extra)) for j, value in enumerate(minimum)]

        def wrap(text: str, available: float) -> str:
            lines = []
            for original in text.splitlines() or [""]:
                line = ""
                for char in original:
                    if line and measure(line + char) > available:
                        lines.append(line)
                        line = ""
                    line += char
                lines.append(line)
            return "\n".join(lines)

        header = [wrap(key, widths[j] - 6) for j, key in enumerate(columns)]
        body = [[cell if numeric[j] else wrap(cell, widths[j] - 6) for j, cell in enumerate(cells)]
                for cells in raw]
        heights = [(max(cell.count("\n") + 1 for cell in cells) * size * 1.25 + 6)
                   for cells in [header, *body]]
        if (sum(widths) <= width + .01 and (sum(heights) <= height or len(raw) < len(records))
                or size == 25 / 3):
            break
    # Reserve a readable footer whenever the whole table does not fit.
    available = height - (20 if len(raw) < len(records) or sum(heights) > height else 0)
    used, shown = heights[0], 0
    for row_height in heights[1:]:
        if used + row_height > available:
            break
        used += row_height
        shown += 1
    return header, body[:shown], [value / width for value in widths], heights[:shown + 1], size


def _mpl_table_note(shown: int, total: int) -> str | None:
    return f"Showing {shown:,} of {total:,} rows" if shown < total else None


def _mpl_funnel_labels(ax: Any, bars: Any, values: list, fg: str) -> None:
    """Write each funnel stage's value inside its bar when it fits, else just after the bar end.

    Runs after the figure layout so the fit uses the final bar sizes; the labels do not move the layout.
    """
    from matplotlib.font_manager import FontProperties

    renderer = ax.figure.canvas.get_renderer()
    for bar, value in zip(bars, values, strict=True):
        label, frame = f"{value:,.12g}", bar.get_window_extent(renderer)
        width = renderer.get_text_width_height_descent(label, FontProperties(size=9), ismath=False)[0]
        inside = width + 8 <= frame.width
        # An outside label shrinks (down to 6 pt) rather than run past the figure edge.
        room = ax.figure.bbox.width - frame.x1 - 4 * ax.figure.dpi / 72 - 2
        size = 9 if inside or width <= room else max(6.0, 9 * room / width)
        x = bar.get_x() + bar.get_width() / 2 if inside else bar.get_x() + bar.get_width()
        text = ax.annotate(label, (x, bar.get_y() + bar.get_height() / 2), xytext=(0 if inside else 4, 0),
                           textcoords="offset points", ha="center" if inside else "left", va="center",
                           fontsize=size, color=_label_color(PALETTE[0]) if inside else fg)
        text.set_in_layout(False)


def _fit_xticks(ax: Any, chart_width: float) -> None:
    """Rotate x tick labels further when their rendered bounds overlap."""
    labels = [label for label in ax.xaxis.get_ticklabels() if label.get_text()]
    if len(labels) < 2:
        return
    renderer = ax.figure.canvas.get_renderer()
    for label in labels:
        label.set_parse_math(False)

    def fits() -> bool:
        bounds = [label.get_window_extent(renderer).padded(2) for label in labels]
        return (all(box.width <= chart_width for box in bounds)
                and all(not left.overlaps(right) for left, right in zip(bounds, bounds[1:], strict=False)))

    if fits():
        return
    current = labels[0].get_rotation()
    for rotation in (45, 90):
        if rotation < current:
            continue
        for label in labels:
            label.set_rotation(rotation)
            label.set_ha("right" if rotation == 45 else "center")
            label.set_rotation_mode("anchor" if rotation == 45 else "default")
        if fits():
            return


_HUGE_Y = 1e150


def _y_unit(values: list) -> float:
    """Return 1, or 1e150 when finite magnitudes would overflow axis span arithmetic.

    Matplotlib and Vega compute ``max - min`` spans, which overflow to inf near +/-1e308 and
    then draw no bars or NaN ticks. Plotting ``value / unit`` with tick labels multiplied back
    keeps the real values on screen.
    """
    finite = [abs(v) for v in values if isinstance(v, (int, float)) and not isinstance(v, bool)
              and math.isfinite(v)]
    return _HUGE_Y if finite and max(finite) > _HUGE_Y else 1.0


def _scaled_label(value: float, unit: float) -> str:
    """Format ``value * unit`` through its exponent so ticks past the float range stay finite text."""
    mantissa, exponent = f"{float(value):.3e}".split("e")
    exponent_total = int(exponent) + int(round(math.log10(unit)))
    return "0" if float(mantissa) == 0 else f"{float(mantissa):.3g}e{exponent_total:+d}"


def matplotlib_figure(charts: list[tuple[list[dict], ChartSpec]], dashboard: ChartSpec | None = None):
    """Return an Agg figure: the same artists back both PNG and SVG."""
    _table_budget([records for records, spec in charts if spec.kind == "table"])
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.dates import AutoDateLocator, DateFormatter, num2date
    from matplotlib.figure import Figure
    from matplotlib.ticker import FixedLocator, FuncFormatter

    parent = dashboard or charts[0][1]
    bg, outer_fg = _colors(parent)
    fig = Figure(figsize=(parent.width / 100, parent.height / 100), dpi=100, facecolor=bg)
    FigureCanvasAgg(fig)
    columns = min(parent.columns, len(charts)) if dashboard else 1
    rows = math.ceil(len(charts) / columns)
    warnings = []
    funnels: list[tuple] = []
    tables: list[tuple] = []
    readable_axes: list[tuple] = []
    for i, (records, spec) in enumerate(charts):
        bg, fg = _colors(spec)
        drawn_kind, notes = _fallback("matplotlib", spec.kind)
        warnings.extend(notes)
        polar = spec.kind in {"radar", "gauge"}
        ax: Any = fig.add_subplot(rows, columns, i + 1, projection="polar" if polar else None)
        ax.set_facecolor(bg)
        ax.tick_params(colors=outer_fg)
        for spine in ax.spines.values():
            spine.set_color(fg)
        chart_width = parent.width / columns
        ax.set_title(_wrap(spec.title, int(chart_width / 8)), color=outer_fg, fontsize=11)
        data = channels(records, spec)
        data, notes = _geometry(data, spec)
        warnings.extend(notes)
        if not data:
            ax.text(.5, .5, "No data", ha="center", color=fg, transform=ax.transAxes)
            ax.set_axis_off()
            continue
        x, y = [r["_x"] for r in data], [r["_y"] for r in data]
        groups = _groups(data)
        kind = drawn_kind
        if kind in {"bar", "line", "area", "scatter", "bubble", "geo"}:
            categories = list(dict.fromkeys(str(v) for v in x))
            category_index = {value: j for j, value in enumerate(categories)}
            temporal_x = kind in {"line", "area", "scatter", "bubble"} and _iso_dates(x)
            y_unit = _y_unit(y) if kind != "geo" else 1.0
            for j, (name, group) in enumerate(groups.items()):
                gx, gy = [r["_x"] for r in group], [r["_y"] for r in group]
                if y_unit != 1.0:
                    gy = [v / y_unit if isinstance(v, (int, float)) else v for v in gy]
                if temporal_x:
                    gx = [datetime.fromisoformat(value) for value in gx]
                color = PALETTE[j % len(PALETTE)]
                if kind == "bar":
                    width = .8 / len(groups)
                    positions = [category_index[str(value)] - .4 + width * (j + .5) for value in gx]
                    ax.bar(positions, gy, width=width, color=color, label=name,
                           hatch=["", "//", "\\\\", "xx", "..", "++", "oo"][j % 7], edgecolor=fg,
                           linewidth=.5)
                elif kind in {"line", "area"}:
                    gy = [value if value is not None else math.nan for value in gy]
                    ax.plot(gx, gy, color=color, label=name, marker=MARKERS[j % len(MARKERS)],
                            linestyle="-" if kind == "area" else LINESTYLES[j % len(LINESTYLES)], markersize=4)
                    if kind == "area":
                        ax.fill_between(gx, gy, color=color, alpha=.3)
                else:
                    ax.scatter(gx, gy, s=[max(4, r["_size"] * 8) for r in group], color=color, label=name,
                               marker=MARKERS[j % len(MARKERS)])
            if kind == "bar":
                ax.set_xticks(range(len(categories)), categories)
            if y_unit != 1.0:
                ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _pos, u=y_unit: _scaled_label(v, u)))
            if temporal_x:
                start, end = ax.dataLim.intervalx
                missing_bounds = not all(math.isfinite(value) for value in (start, end))
                if missing_bounds:
                    # Missing y values retain source dates even when no finite vertex sets dataLim.
                    positions = ax.convert_xunits([datetime.fromisoformat(value) for value in x])
                    start, end = min(positions), max(positions)
                    ax.set_xlim(ax.xaxis.get_major_locator().nonsingular(start, end))
                count = max(2, min(7, int(chart_width / 100))) if chart_width >= 400 else 2
                ticks = [start]
                if count > 2:
                    locator = AutoDateLocator(minticks=2, maxticks=count)
                    gap = (end - start) / (count - 1)
                    for tick in locator.tick_values(num2date(start), num2date(end)):
                        if tick - ticks[-1] >= gap and end - tick >= gap:
                            ticks.append(tick)
                if end > start:
                    ticks.append(end)
                # Format the retained positions, including endpoint fractions, not just the range.
                tick_dates = [num2date(tick) for tick in ticks]
                clock = "%H:%M:%S.%f" if any(tick.microsecond for tick in tick_dates) else "%H:%M:%S"
                timed = any(tick.hour or tick.minute or tick.second or tick.microsecond for tick in tick_dates)
                date_format = f"{clock}\n%d %b %Y" if timed else "%d %b\n%Y"
                ax.xaxis.set_major_locator(FixedLocator(ticks))
                ax.xaxis.set_major_formatter(DateFormatter(date_format))
                if missing_bounds and chart_width < 400:
                    # Keep empty-scale y ticks; reclaim the centered endpoint label's right gutter.
                    for label in ax.get_xticklabels():
                        label.set_ha("right")
            if spec.color:
                if kind == "area":
                    legend_columns = max(1, min(len(groups), int(chart_width / 180)))
                    ax.legend(labelcolor=fg, facecolor=bg, loc="lower left", bbox_to_anchor=(0, 1.02),
                              borderaxespad=0, ncol=legend_columns)
                    ax.set_title(ax.get_title(), color=outer_fg, fontsize=11,
                                 pad=18 + 18 * math.ceil(len(groups) / legend_columns))
                else:
                    ax.legend(labelcolor=fg, facecolor=bg)
            if kind == "geo":
                ax.set(xlim=(-180, 180), ylim=(-90, 90))
                ax.set_xlabel("Longitude", color=outer_fg)
                ax.set_ylabel("Latitude", color=outer_fg)
            else:
                ax.set_xlabel(spec.x or "Category", color=outer_fg)
                ax.set_ylabel(spec.y or "Value", color=outer_fg)
        elif kind in {"pie", "sunburst"}:
            if sum(max(0, value) for value in y) == 0:
                ax.text(.5, .5, "No positive values", ha="center", color=fg)
            else:
                ax.pie([max(0, value) for value in y], labels=[str(v) for v in x], colors=PALETTE,
                       textprops={"color": outer_fg}, wedgeprops={"width": .55} if kind == "sunburst" else {})
        elif kind == "histogram":
            hist = _histogram(data)
            ax.bar([r["_x"] for r in hist], [r["_y"] for r in hist],
                   width=[r["_right"] - r["_left"] for r in hist], color=PALETTE[0], edgecolor=bg)
            ax.set_ylabel("Count", color=outer_fg)
        elif kind in {"box", "violin"}:
            boxes = _boxes(data)
            values = [b["values"] for b in boxes]
            if kind == "box":
                # Matplotlib draws whiskers, caps, box edges and outliers black, invisible on dark.
                ax.boxplot(values, tick_labels=[b["name"] for b in boxes], patch_artist=True,
                           boxprops={"facecolor": PALETTE[0], "edgecolor": fg}, medianprops={"color": PALETTE[1]},
                           whiskerprops={"color": fg}, capprops={"color": fg}, flierprops={"markeredgecolor": fg})
            else:
                # Constant/singleton samples have no KDE; show their exact values rather than fail.
                for j, value in enumerate(values, 1):
                    color = PALETTE[(j - 1) % len(PALETTE)]
                    if len(value) > 1 and max(value) > min(value):
                        parts = ax.violinplot([value], positions=[j], showmedians=True)
                        for body in parts["bodies"]:
                            body.set_facecolor(color)
                            body.set_edgecolor(color)
                            body.set_alpha(.5)
                        for key in ("cmins", "cmaxes", "cbars", "cmedians"):
                            parts[key].set_color(color)
                    else:
                        ax.scatter([j] * len(value), value, color=color)
                ax.set_xticks(range(1, len(boxes) + 1), [b["name"] for b in boxes])
                ax.set_xlabel(spec.x or "", color=outer_fg)
                ax.set_ylabel(spec.y or _fields(records, spec)[1] or "Value", color=outer_fg)
        elif kind == "heatmap":
            from matplotlib.collections import PolyCollection
            xs, ys, values = _heatmap(data)
            # One unit cell per observed coordinate: fills the grid without a dense x*y matrix.
            image = PolyCollection(
                [[(v[0] - .5, v[1] - .5), (v[0] + .5, v[1] - .5), (v[0] + .5, v[1] + .5), (v[0] - .5, v[1] + .5)]
                 for v in values], array=np.asarray([v[2] for v in values], dtype=float), cmap="viridis",
                edgecolors=bg, linewidths=.5)
            ax.add_collection(image)
            ax.set(xlim=(-.5, len(xs) - .5), ylim=(-.5, len(ys) - .5))
            ax.set_xticks(range(len(xs)), xs)
            ax.set_yticks(range(len(ys)), ys)
            ax.set_xlabel(spec.x or "Category", color=outer_fg)
            ax.set_ylabel(spec.y or "Value", color=outer_fg)
            colorbar = fig.colorbar(image, ax=ax)
            colorbar.ax.tick_params(colors=outer_fg)
            colorbar.ax.set_facecolor(bg)
            colorbar.outline.set_edgecolor(fg)
        elif kind == "radar":
            y = [value if value is not None else math.nan for value in y]
            angles = np.linspace(0, 2 * math.pi, len(data), endpoint=False).tolist()
            ax.plot(angles + angles[:1], y + y[:1], color=PALETTE[0])
            ax.fill(angles + angles[:1], y + y[:1], color=PALETTE[0], alpha=.2)
            ax.set_xticks(angles, [str(v) for v in x])
        elif kind == "treemap":
            from matplotlib.patches import Rectangle
            for j, tile in enumerate(_tiles(data)):
                width = tile["_right"] - tile["_left"]
                ax.add_patch(Rectangle((tile["_left"], 0), width, 1, color=PALETTE[j % len(PALETTE)], ec=bg))
                ax.text(tile["_left"] + width / 2, .5, f'{tile["_x"]}\n{tile["_y"]:g}', ha="center",
                        va="center", color=_label_color(PALETTE[j % len(PALETTE)]), clip_on=True)
            ax.set(xlim=(0, 1), ylim=(0, 1))
            ax.set_axis_off()
        elif kind == "funnel":
            maximum = max(y) or 1
            # Wrap long stage names in narrow charts so the bars keep their width.
            stages = [_wrap(v, int(chart_width * .35 / _MPL_TICK_CHAR_PX)) for v in x]
            bars = ax.barh(stages, y, left=[(maximum - value) / 2 for value in y], color=PALETTE[0])
            # Bar positions are not values: hide the position ticks; stage values are placed after the layout.
            funnels.append((ax, bars, y, fg))
            ax.set_xticks([])
            ax.set_xlabel(spec.y or "Value", color=outer_fg)
            ax.spines[["top", "right"]].set_visible(False)
            ax.invert_yaxis()
        elif kind == "gauge":
            value = min(100, max(0, y[0]))
            ax.set_theta_direction(-1)
            ax.set_theta_offset(math.pi)
            ax.bar(math.pi / 2, 1, width=math.pi, bottom=.8, color="#707784", alpha=.3)
            ax.bar(value / 100 * math.pi / 2, 1, width=value / 100 * math.pi, bottom=.8, color=PALETTE[0])
            ax.set_ylim(0, 2)
            ax.text(0, 0, f"{y[0]:g}", ha="center", color=fg, fontsize=20)
            ax.set_axis_off()
        elif kind == "table":
            table_columns = list(dict.fromkeys(key for row in records for key in row))
            if not table_columns:
                ax.text(.5, .5, "No columns", ha="center", color=fg, transform=ax.transAxes)
                ax.set_axis_off()
                continue
            tables.append((ax, records, table_columns, bg, fg))
            ax.set_axis_off()
        for axis in (ax.xaxis, ax.yaxis):
            labels = axis.get_ticklabels()
            if any(len(label.get_text()) > 18 for label in labels):
                positions = axis.get_ticklocs()
                wrapped = [_wrap(label.get_text(), min(22, int(chart_width / max(1, len(labels)) / 8)))
                           for label in labels]
                axis.set_ticks(positions, labels=wrapped)
                if axis is ax.xaxis:
                    for label in axis.get_ticklabels():
                        label.set_rotation(20)
                        label.set_ha("right")
        if not polar and kind not in {"table", "treemap", "pie", "sunburst"}:
            _fit_xticks(ax, chart_width)
            if kind in {"area", "violin"} or (kind in {"line", "scatter", "bubble"} and temporal_x):
                readable_axes.append((ax, chart_width))
    if dashboard:
        fig.suptitle(_wrap(dashboard.title, int(parent.width / 8)), color=_colors(dashboard)[1])
    from matplotlib.text import Text
    for text in fig.findobj(match=Text):
        text.set_parse_math(False)
    fig.tight_layout(pad=2)
    if readable_axes:
        for ax, chart_width in readable_axes:
            _fit_xticks(ax, chart_width)
        fig.tight_layout(pad=2)
    for ax, bars, values, fg in funnels:
        _mpl_funnel_labels(ax, bars, values, fg)
    for ax, records, table_columns, bg, fg in tables:
        if not dashboard:
            position = ax.get_position()
            ax.set_position([8 / parent.width, position.y0, 1 - 16 / parent.width, position.height])
        frame = ax.get_window_extent()
        header, body, widths, heights, size = _mpl_table_layout(records, table_columns, frame.width, frame.height)
        note = _mpl_table_note(len(body), len(records))
        table = ax.table(cellText=body or None, colLabels=header, colWidths=widths, loc="upper center",
                         bbox=[0, 1 - sum(heights) / frame.height, 1, sum(heights) / frame.height],
                         cellLoc="left", colLoc="left")
        table.auto_set_font_size(False)
        table.set_fontsize(size * 72 / fig.dpi)
        for (row_index, _), cell in table.get_celld().items():
            cell.PAD = 3 / (cell.get_width() * frame.width)
            cell.set_facecolor(bg)
            cell.set_text_props(color=fg, weight="normal")
            cell.get_text().set_parse_math(False)
            cell.set_edgecolor(fg)
            cell.set_height(heights[row_index] / frame.height)
        if note:
            ax.text(0, 0, note, transform=ax.transAxes, va="bottom", color=fg, fontsize=8, parse_math=False)
            warnings.append(f"Static table: {note}.")
    return fig, warnings


def _plotly(data: list[dict], records: list[dict], spec: ChartSpec) -> dict:
    kind = spec.kind
    traces: list[dict] = []
    if kind in {"bar", "line", "area", "scatter", "bubble"}:
        for j, (name, group) in enumerate(_groups(data).items()):
            trace: dict = {"type": "bar" if kind == "bar" else "scatter", "name": name,
                     "x": [r["_x"] for r in group], "y": [r["_y"] for r in group],
                     "marker": {"color": PALETTE[j % len(PALETTE)]}}
            if kind != "bar":
                trace["mode"] = "markers" if kind in {"scatter", "bubble"} else "lines+markers"
                trace["marker"]["symbol"] = ["circle", "square", "diamond", "cross", "triangle-up", "star", "x"][j % 7]
                trace["line"] = {"dash": ["solid", "dash", "dot", "dashdot", "longdash", "longdashdot", "dot"][j % 7]}
            if kind == "area":
                color = trace["marker"]["color"]
                rgb = tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))
                trace["line"].update(color=color, dash="solid")
                trace.update(fill="tozeroy", fillcolor=f"rgba({rgb[0]}, {rgb[1]}, {rgb[2]}, 0.2)")
            if kind == "bubble":
                trace["marker"]["size"] = [max(4, math.sqrt(r["_size"]) * 6) for r in group]
            traces.append(trace)
    elif kind in {"pie", "treemap", "sunburst", "funnel"}:
        trace = {"type": kind, "labels": [str(r["_x"]) for r in data],
                 "values": [max(0, r["_y"]) for r in data]}
        if kind == "funnel":
            trace = {"type": "funnel", "y": trace["labels"], "x": trace["values"]}
        elif kind in {"treemap", "sunburst"}:
            trace["parents"] = [""] * len(data)
            trace["ids"] = [str(i) for i in range(len(data))]
        traces.append(trace)
    elif kind in {"box", "violin"}:
        traces = [{"type": kind, "x": [r["_x"] for r in data], "y": [r["_y"] for r in data]}]
        if kind == "violin":
            # Plotly's KDE hover draws NaN lines for single-sample categories.
            traces[0]["hoveron"] = "violins+points"
    elif kind == "histogram":
        hist = _histogram(data)
        traces = [{"type": "bar", "x": [r["_x"] for r in hist], "y": [r["_y"] for r in hist],
                   "width": [r["_right"] - r["_left"] for r in hist]}]
    elif kind == "heatmap":
        xs, ys, cells = _heatmap(data)
        style: dict[str, Any] = {"hoverongaps": False, "colorscale": "Viridis",
                                 "colorbar": {"title": {"text": spec.color or "count"}}}
        if len(xs) * len(ys) > 1_000_000:
            # Plotly.js expands even column-form heatmaps into the Cartesian grid.
            traces = [{"type": "scatter", "mode": "markers", "x": [xs[i] for i, _, _ in cells],
                       "y": [ys[j] for _, j, _ in cells],
                       "marker": {"symbol": "square", "size": 4, "color": [heat for _, _, heat in cells],
                                  "colorscale": style["colorscale"], "colorbar": style["colorbar"], "showscale": True}}]
        elif len(xs) * len(ys) <= max(10_000, 4 * len(cells)):
            # D-011: unobserved cells remain empty, including between real zero values.
            z: list[list] = [[None] * len(xs) for _ in ys]
            for i, j, heat in cells:
                z[j][i] = heat
            traces = [{"type": "heatmap", "x": xs, "y": ys, "z": z, **style}]
        else:
            traces = [{"type": "heatmap", "x": [xs[i] for i, _, _ in cells], "y": [ys[j] for _, j, _ in cells],
                       "z": [heat for _, _, heat in cells], **style}]
    elif kind == "radar":
        theta = list(dict.fromkeys(str(r["_x"]) for r in data))
        for j, (name, group) in enumerate(_groups(data).items()):
            if len({str(row["_x"]) for row in group}) != len(group):
                raise ValueError(f"duplicate radar category in series {name!r}; each series must have unique categories")
            by_category = {str(row["_x"]): row["_y"] for row in group}
            values = [by_category.get(category) for category in theta]
            color = PALETTE[j % len(PALETTE)]
            rgb = tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))
            traces.append({"type": "scatterpolar", "name": name, "theta": theta + theta[:1],
                           "r": values + values[:1], "fill": "toself",
                           "fillcolor": f"rgba({rgb[0]}, {rgb[1]}, {rgb[2]}, 0.2)",
                           "line": {"color": color, "width": 2}})
    elif kind == "gauge":
        traces = [{"type": "indicator", "mode": "gauge+number", "value": data[0]["_y"] if data else 0,
                   "gauge": {"axis": {"range": [0, 100]}}}]
    elif kind == "geo":
        # Cartesian longitude/latitude avoids Plotly's network-fetched topojson.
        traces = [{"type": "scatter", "mode": "markers", "name": name,
                   "x": [r["_x"] for r in group], "y": [r["_y"] for r in group],
                   "text": [r["_color"] for r in group], "marker": {"color": PALETTE[j % len(PALETTE)]}}
                  for j, (name, group) in enumerate(_groups(data).items())]
    elif kind == "table":
        columns = list(dict.fromkeys(key for row in records for key in row))
        tokens = _theme(spec)
        # Left alignment keeps the start of long unbroken text visible when a cell clips.
        traces = [{"type": "table", "header": {"values": columns, "align": "left",
                   "fill": {"color": tokens["canvas"]}, "font": {"color": tokens["text"]},
                   "line": {"color": tokens["border"]}},
                   "cells": {"values": [[str(row.get(key, "")) for row in records] for key in columns],
                             "align": "left", "fill": {"color": tokens["surface"]},
                             "font": {"color": tokens["text"]}, "line": {"color": tokens["border"]}}}]
    bg, fg = _colors(spec)
    layout: dict[str, Any] = {"title": {"text": spec.title}, "width": spec.width, "height": spec.height,
              "paper_bgcolor": bg, "plot_bgcolor": bg, "font": {"color": fg},
              # Only named series and pie slices have meaningful legend entries.
              "showlegend": kind == "pie" or (bool(spec.color) and kind in {
                  "bar", "line", "area", "scatter", "bubble", "radar", "geo",
              }),
              "hoverlabel": {"namelength": -1},
              "xaxis": {"title": {"text": spec.x or "Category"}, "automargin": True},
              "yaxis": {"title": {"text": spec.y or "Value"}, "automargin": True}}
    if kind == "geo":
        layout["xaxis"].update(range=[-180, 180], title={"text": "Longitude"})
        layout["yaxis"].update(range=[-90, 90], title={"text": "Latitude"})
        for axis, channel in (("xaxis", "_x"), ("yaxis", "_y")):
            if all(isinstance(row[channel], (int, float)) for row in data):
                layout[axis]["ticksuffix"] = "°"
    if kind == "heatmap":
        for axis, categories in (("xaxis", xs), ("yaxis", ys)):
            layout[axis].update(type="category", categoryorder="array", categoryarray=categories)
        if spec.width < 480:
            layout["margin"] = {"l": 48, "r": 16, "t": 88, "b": 64}
            style["colorbar"].update(orientation="h", x=0, xanchor="left", y=1.04, yanchor="bottom",
                                     len=1, thickness=12, nticks=3)
    if kind in {"area", "geo"}:
        tokens = _theme(spec)
        titles = axis_titles(records, spec)
        for axis, title in (("xaxis", titles.x), ("yaxis", titles.y)):
            layout[axis].update(title={"text": title}, gridcolor=tokens["grid"],
                                zerolinecolor=tokens["border"], tickfont={"color": tokens["muted"]})
        if kind == "area" and _iso_dates([row["_x"] for row in data]):
            layout["xaxis"].update(nticks=max(2, spec.width // 100), tickangle=0)
            dates = [str(row["_x"]) for row in data]
            if all(len(value) == 10 for value in dates) and len({value[:4] for value in dates}) == 1:
                layout["xaxis"]["tickformat"] = "%b %d"
    if kind in {"radar", "geo", "area"} and spec.width < 480:
        # A side legend and Plotly's 80px margins otherwise leave a 60–70px plot at 240px.
        side = 64 if kind == "radar" else 60
        layout["margin"] = {"l": side, "r": side if kind == "radar" else 16,
                            "t": 40 + 20 * len(traces) if spec.color else 40, "b": 64}
        # Mixed container/paper references reserve a lateral margin even for a legend above the plot.
        layout["legend"] = {"orientation": "v", "xref": "paper", "x": 0, "xanchor": "left",
                            "y": 1.02, "yanchor": "bottom", "traceorder": "normal"}
        layout["xaxis"]["nticks"] = 3
        layout["yaxis"]["nticks"] = 5
        if kind == "area":
            layout["xaxis"]["ticklabelstandoff"] = 10
            layout["margin"]["b"] = 76
            for trace in traces:
                trace["marker"]["size"] = 4
    if kind == "radar":
        tokens = _theme(spec)
        layout["polar"] = {
            "bgcolor": bg,
            "angularaxis": {"gridcolor": tokens["grid"], "linecolor": tokens["border"],
                            "tickfont": {"color": tokens["muted"]}, "rotation": 90},
            "radialaxis": {"gridcolor": tokens["grid"], "linecolor": tokens["border"],
                           "tickfont": {"color": tokens["muted"]}, "tickangle": 0, "angle": 0,
                           "nticks": 3 if spec.width < 480 else 6},
        }
    return {"data": traces, "layout": layout}


def _iso_dates(values: list[Any]) -> bool:
    if not values:
        return False
    for value in values:
        if not isinstance(value, str) or len(value) < 10 or value[4] != "-" or value[7] != "-":
            return False
        try:
            datetime.fromisoformat(value)
        except ValueError:
            return False
    return True


def _vega_title(title: str | None) -> str | list[str] | None:
    """Vega draws one text line per array item; a literal newline would collapse."""
    if title is None or "\n" not in title:
        return title
    return title.splitlines()


def _vega(data: list[dict], records: list[dict], spec: ChartSpec, kind: str) -> dict:
    x_title = spec.x or "Category"
    y_title = spec.y or "Value"
    bg, fg = _colors(spec)
    plot_w, plot_h = max(100, spec.width - 100), max(100, spec.height - 100)
    # Marks drawn over the main mark: each inherits the shared encoding and overrides channels.
    layers: list[dict] = []
    numeric_x = all(isinstance(r["_x"], (int, float)) and not isinstance(r["_x"], bool) for r in data)
    # Bars are discrete slots (as in ECharts/Plotly); a quantitative bar axis draws hairline bars.
    x_type = "nominal" if not numeric_x else "ordinal" if kind == "bar" else "quantitative"
    if kind in {"line", "area", "scatter", "bubble"} and _iso_dates([r["_x"] for r in data]):
        x_type = "temporal"
    if spec.kind == "gauge":
        # Match the stated fallback: first mapped value on a fixed, clamped 0-100 scale; the text keeps the value.
        value = data[0]["_y"] if data else 0
        data = [{**data[0], "_y": min(100, max(0, value)), "_label": f"{value:,.12g}"}] if data else []
        x_type = "nominal"
    y_unit = _y_unit([r["_y"] for r in data]) if kind in {"bar", "line", "area", "scatter", "bubble"} else 1.0
    if y_unit != 1.0:
        data = [{**r, "_y": r["_y"] / y_unit} if isinstance(r.get("_y"), (int, float)) else r for r in data]
    encoding: dict = {"x": {"field": "_x", "type": x_type, "title": x_title},
                      "y": {"field": "_y", "type": "quantitative", "title": y_title}}
    if y_unit != 1.0:
        encoding["y"]["axis"] = {"labelExpr": f"format(datum.value * {y_unit!r}, '.3~g')"}
    if spec.kind == "gauge":
        encoding["y"]["scale"] = {"domain": [0, 100]}
        # The bar is clamped to the scale; the text above it shows the true value.
        layers.append({"mark": {"type": "text", "baseline": "bottom", "dy": -4, "fontSize": 16,
                                "fontWeight": "bold", "color": fg}, "encoding": {"text": {"field": "_label"}}})
    if spec.color:
        encoding["color"] = {"field": "_color", "type": "nominal", "title": spec.color, "scale": {"range": PALETTE}}
        if kind == "bar":
            encoding["xOffset"] = {"field": "_color"}
            encoding["y"]["stack"] = None
        elif kind == "line":
            encoding["strokeDash"] = {"field": "_color", "type": "nominal", "title": spec.color,
                                      "scale": {"range": DASHES}}
        elif kind == "area":
            encoding["y"]["stack"] = None
    mark: Any = {"type": {"bar": "bar", "line": "line", "scatter": "point", "bubble": "point",
                         "area": "area", "box": "boxplot", "violin": "area", "geo": "point"}.get(kind, "bar"),
                 "color": PALETTE[0]}
    if kind == "line":
        mark["point"] = True
    elif kind == "area":
        mark.update(fillOpacity=.3, line=True)
    transforms = []
    violin_grouped = False
    if kind == "bubble":
        encoding["size"] = {"field": "_size", "type": "quantitative", "title": spec.size or "Size"}
    elif kind == "pie":
        mark = {"type": "arc", "tooltip": True}
        # Percent labels inside slices wide enough for them; peak-scaled weights keep huge totals finite.
        weights = [max(0.0, float(r["_y"])) for r in data]
        peak = max(weights, default=0.0)
        total = math.fsum(weight / peak for weight in weights) if peak > 0 else 0.0
        slot = {name: i for i, name in enumerate(dict.fromkeys(str(r["_x"]) for r in data))}
        radius = .68 * min(plot_w, plot_h) / 2
        labeled = []
        for i, (row, weight) in enumerate(zip(data, weights, strict=True)):
            share = weight / peak / total if total else 0.0
            text = f"{100 * share:.0f}%"
            labeled.append({**row, "_order": i, "_label": text if 2 * math.pi * share * radius >= 7 * len(text) + 6
                            else "", "_ink": _label_color(PALETTE[slot[str(row["_x"])] % len(PALETTE)])})
        data = labeled
        # The order channel stacks slices in source order (Vega-Lite's default is alphabetical).
        encoding = {"theta": {"field": "_y", "type": "quantitative", "title": y_title, "stack": True},
                    "order": {"field": "_order", "type": "quantitative"},
                    "color": {"field": "_x", "type": "nominal", "title": x_title, "scale": {"range": PALETTE}}}
        layers.append({"mark": {"type": "text", "radius": radius, "fontSize": 12, "fontWeight": "bold"},
                       "encoding": {"text": {"field": "_label"},
                                    "fill": {"field": "_ink", "type": "nominal", "scale": None}}})
    elif kind == "histogram":
        data = _histogram(data)
        encoding = {"x": {"field": "_left", "type": "quantitative", "bin": "binned",
                          "title": spec.x or spec.y or "Value"},
                    "x2": {"field": "_right"}, "y": {"field": "_y", "type": "quantitative", "title": "Count"}}
    elif kind == "heatmap":
        mark = "rect"
        encoding["x"]["type"] = "nominal"
        encoding["y"]["type"] = "nominal"
        encoding["color"] = {"field": "_heat", "type": "quantitative", "title": spec.color or "Count"}
    elif kind == "violin":
        x_field, y_field, _ = _fields(records, spec)
        violin_grouped = spec.x is not None and x_field != y_field
        transforms = [{"density": "_y", **({"groupby": ["_x"]} if violin_grouped else {}),
                       "as": ["value", "density"]}]
        encoding = {"y": {"field": "value", "type": "quantitative", "title": y_title},
                    "x": {"field": "density", "type": "quantitative", "stack": "center", "axis": None}}
        if violin_grouped:
            encoding["column"] = {"field": "_x", "type": "nominal", "title": x_title, "sort": None,
                                  # On the channel, not in config: dashboards replace the child config.
                                  "header": {"labelColor": _colors(spec)[1], "titleColor": _colors(spec)[1]}}
            encoding["color"] = {"field": "_x", "type": "nominal", "sort": None,
                                 "scale": {"range": PALETTE}, "legend": None}
        mark = {"type": "area", "orient": "horizontal", "color": PALETTE[0]}
    elif kind == "treemap":
        tiles = _tiles(data)
        slot = {name: i for i, name in enumerate(dict.fromkeys(str(r["_x"]) for r in tiles))}
        data = []
        for row in tiles:
            lines, across = [str(row["_x"]), f'{row["_y"]:,.12g}'], (row["_right"] - row["_left"]) * plot_w
            # Name and value across the tile, else along a thin strip, else the name only, else no label.
            text, angle = "", 0
            for candidate, turn in ((lines, 0), (lines, 270), (lines[:1], 0), (lines[:1], 270)):
                along, thick = (across, plot_h) if turn == 0 else (plot_h, across)
                if 7 * max(map(len, candidate)) + 8 <= along and 15 * len(candidate) + 6 <= thick:
                    text, angle = "\n".join(candidate), turn
                    break
            data.append({**row, "_label": text, "_angle": angle, "_cx": (row["_left"] + row["_right"]) / 2,
                         "_cy": .5, "_ink": _label_color(PALETTE[slot[str(row["_x"])] % len(PALETTE)])})
        mark = "rect"
        layers.append({"mark": {"type": "text", "fontSize": 11, "lineBreak": "\n"},
                       "encoding": {"x": {"field": "_cx", "type": "quantitative", "axis": None},
                                    "y": {"field": "_cy", "type": "quantitative", "axis": None},
                                    "text": {"field": "_label"},
                                    "angle": {"field": "_angle", "type": "quantitative", "scale": None},
                                    "fill": {"field": "_ink", "type": "nominal", "scale": None}}})
        encoding = {"x": {"field": "_left", "type": "quantitative", "axis": None},
                    "x2": {"field": "_right"}, "y": {"field": "_bottom", "type": "quantitative", "axis": None},
                    "y2": {"field": "_top"},
                    "color": {"field": "_x", "type": "nominal", "title": x_title, "scale": {"range": PALETTE}},
                    "tooltip": [{"field": "_x", "title": x_title}, {"field": "_y", "title": y_title}]}
    elif kind == "funnel":
        maximum = max((r["_y"] for r in data), default=1)
        data = [{**r, "_left": (maximum - r["_y"]) / 2, "_right": (maximum + r["_y"]) / 2,
                 "_label": f'{r["_y"]:,.12g}'} for r in data]
        # Bar positions are not values: no position ticks; each stage shows its value at the bar end.
        encoding = {"x": {"field": "_left", "type": "quantitative", "title": y_title,
                          "axis": {"labels": False, "ticks": False, "grid": False, "domain": False}},
                    "x2": {"field": "_right"}, "y": {"field": "_x", "type": "nominal", "sort": None,
                                                     "title": x_title}}
        layers.append({"mark": {"type": "text", "align": "left", "dx": 4, "color": fg},
                       "encoding": {"x": {"field": "_right", "type": "quantitative"}, "text": {"field": "_label"}}})
    elif kind == "table":
        columns = list(dict.fromkeys(key for row in records for key in row))
        title_lines = _wrap(spec.title, max(8, int((spec.width - 16) / 7))).splitlines() if spec.title else []
        table_padding = {"left": 8, "right": 8, "bottom": 8, "top": 12 + 14 * len(title_lines)}
        plot_w, plot_h = spec.width - 16, spec.height - table_padding["top"] - table_padding["bottom"]
        header, body, widths, heights, size = _mpl_table_layout(records, columns, plot_w, plot_h)
        data = []
        top = 0.0
        for cells, row_height in zip([header, *body], heights, strict=True):
            left = 3.0
            for text, fraction in zip(cells, widths, strict=True):
                data.append({"x": left, "y": top + 3, "text": text})
                left += fraction * plot_w
            top += row_height
        note = _mpl_table_note(len(body), len(records))
        if note:
            data.append({"x": 3, "y": top + 3, "text": note})
        mark = {"type": "text", "align": "left", "baseline": "top", "font": "sans-serif",
                "fontSize": size, "lineHeight": size * 1.25, "lineBreak": "\n"}
        encoding = {"x": {"field": "x", "type": "quantitative", "scale": None, "axis": None},
                    "y": {"field": "y", "type": "quantitative", "scale": None, "axis": None},
                    "text": {"field": "text"}}
    # Vega-Lite sorts discrete domains alphabetically by default; keep source order like the other engines.
    for channel in ("x", "y", "column", "color"):
        definition = encoding.get(channel)
        if (isinstance(definition, dict) and definition.get("type") in {"nominal", "ordinal"}
                and "sort" not in definition):
            definition["sort"] = None
    if kind == "table":
        mark["color"] = fg
    width = plot_w
    if kind == "violin" and violin_grouped:
        # Faceted width is per column; keep the whole violin row inside the requested size.
        width = max(40, width // max(1, len({str(r["_x"]) for r in data})))
    tokens = _theme(spec)
    result = {"$schema": "https://vega.github.io/schema/vega-lite/v5.json", "data": {"values": data},
              "mark": mark, "encoding": encoding, "width": width,
              "height": plot_h, "title": _vega_title(spec.title),
              "background": bg, "config": {"axis": {"labelColor": fg, "titleColor": fg,
                                                  "gridColor": tokens["grid"], "domainColor": tokens["border"],
                                                  "tickColor": tokens["border"]},
                                             "view": {"stroke": tokens["border"]},
                                             "title": {"color": fg}, "text": {"color": fg},
                                             "legend": {"labelColor": fg, "titleColor": fg}}}
    if kind == "table":
        result["padding"] = table_padding
        result["title"] = _vega_title("\n".join(title_lines)) if title_lines else None
        result["config"]["title"].update({"anchor": "start", "fontSize": 11})
        result["autosize"] = {"type": "none", "contains": "padding"}
        result["width"], result["height"] = spec.width, spec.height
        result["usermeta"] = {"warnings": [f"Static table: {note}."] if note else []}
    if layers:
        # The main mark becomes the first layer; the shared encoding stays at the top level.
        result["layer"] = [{"mark": result.pop("mark")}, *layers]
    if transforms:
        result["transform"] = transforms
    return result





def _echarts_weights(data: list[dict]) -> list[dict]:
    """Composition items whose painted weights cannot overflow ECharts' running sum.

    ECharts adds raw weights for pie/treemap/sunburst layout, so two finite 1e308
    values become an infinite total and blank geometry. When the plain float sum
    is not finite, paint weights scaled by the largest weight (ratios unchanged)
    and keep the exact source value in ``rawValue`` and the item tooltip.
    """
    items = [{"name": str(r["_x"]), "value": max(0, r["_y"])} for r in data]
    total = 0.0
    for item in items:
        total += item["value"]
    if math.isfinite(total):
        return items
    peak = max(item["value"] for item in items)
    return [{**item, "value": item["value"] / peak, "rawValue": item["value"],
             "tooltip": {"formatter": "{b}: " + repr(float(item["value"]))}} for item in items]


def _echarts(data: list[dict], records: list[dict], spec: ChartSpec, kind: str) -> dict:
    bg, fg = _colors(spec)
    xs = list(dict.fromkeys(str(r["_x"]) for r in data))
    option: dict = {"animation": False, "backgroundColor": bg, "color": PALETTE,
                    "title": {"text": spec.title, "textStyle": {"color": fg}},
                    "textStyle": {"color": fg}, "tooltip": {"trigger": "item", "renderMode": "richText"},
                    "legend": {"show": bool(spec.color), "top": 30, "textStyle": {"color": fg}},
                    "grid": {"containLabel": True, "left": 50, "right": 30, "top": 65, "bottom": 35},
                    "xAxis": {"type": "category", "data": xs, "name": spec.x or ""},
                    "yAxis": {"type": "value", "name": spec.y or ""}, "series": []}
    series = option["series"]
    if kind in {"bar", "line", "area"}:
        temporal_x = kind != "bar" and _iso_dates([row["_x"] for row in data])
        numeric_x = kind != "bar" and all(isinstance(row["_x"], (int, float)) for row in data)
        if temporal_x or numeric_x:
            option["xAxis"] = {"type": "time" if temporal_x else "value", "name": spec.x or ""}
        for j, (name, group) in enumerate(_groups(data).items()):
            item: dict = {"type": "bar" if kind == "bar" else "line", "name": name,
                    "data": [[r["_x"] if temporal_x or numeric_x else str(r["_x"]), r["_y"]] for r in group]}
            if kind == "area":
                color = PALETTE[j % len(PALETTE)]
                item["areaStyle"] = {"color": color, "opacity": 0.2}
                item["itemStyle"] = {"color": color}
            if kind != "bar":
                item.update(symbol=["circle", "rect", "triangle", "diamond", "pin", "roundRect", "arrow"][j % 7],
                            symbolSize=7, showSymbol=True,
                            lineStyle={"type": ["solid", "dashed", "dotted"][j % 3]})
                if kind == "area":
                    item["lineStyle"].update(color=color, type="solid")
            series.append(item)
    elif kind in {"scatter", "bubble", "geo"}:
        option["xAxis"] = {"type": "value", "name": spec.x or ""}
        for name, group in _groups(data).items():
            series.append({"type": "scatter", "name": name, "data": [
                {"value": [r["_x"], r["_y"], r["_size"]],
                 "symbolSize": max(4, math.sqrt(r["_size"]) * 6) if kind == "bubble" else 9} for r in group]})
        if kind == "geo":
            option["xAxis"].update(min=-180, max=180, name="Longitude")
            option["yAxis"].update(min=-90, max=90, name="Latitude")
    elif kind in {"pie", "treemap", "sunburst", "funnel", "gauge"}:
        values: list = _echarts_weights(data)
        item = {"type": kind, "data": values}
        if kind == "gauge":
            item.update(min=0, max=100, data=[{"value": data[0]["_y"] if data else 0}])
        if kind == "funnel":
            item["sort"] = "none"
        if kind == "treemap":
            # Explicit tile/label colors: ECharts' default treemap label is unreadable on PALETTE fills.
            for i, value in enumerate(values):
                color = PALETTE[i % len(PALETTE)]
                value.update(itemStyle={"color": color}, label={"color": _label_color(color)})
            # Series-level animation off: otherwise treemap labels fade in after deepvizReady.
            item.update(breadcrumb={"show": False}, roam=False, nodeClick=False, animation=False)
        series.append(item)
        option.pop("xAxis")
        option.pop("yAxis")
    elif kind == "histogram":
        hist = _histogram(data)
        binned_x = any(_number(row["_x"]) is not None for row in data)
        option["xAxis"]["name"] = (spec.x if binned_x else spec.y) or ""
        option["yAxis"]["name"] = "count"
        option["xAxis"]["data"] = [f'{r["_left"]:g}–{r["_right"]:g}' for r in hist]
        series.append({"type": "bar", "barCategoryGap": "0%", "data": [r["_y"] for r in hist]})
    elif kind == "box":
        boxes = _boxes(data)
        option["xAxis"]["data"] = [b["name"] for b in boxes]
        series.append({"type": "boxplot", "data": [b["stats"] for b in boxes]})
    elif kind == "radar":
        option.pop("xAxis")
        option.pop("yAxis")
        maximum = max(1, max((row["_y"] for row in data if row["_y"] is not None), default=0))
        tokens = _theme(spec)
        option["radar"] = {"indicator": [{"name": category, "max": maximum} for category in xs],
                           "axisName": {"color": fg}, "axisLine": {"lineStyle": {"color": tokens["grid"]}},
                           "splitLine": {"lineStyle": {"color": tokens["grid"]}}, "splitArea": {"show": False}}
        for name, group in _groups(data).items():
            if len({str(row["_x"]) for row in group}) != len(group):
                raise ValueError(f"duplicate radar category in series {name!r}; each series must have unique categories")
            by_category = {str(row["_x"]): row["_y"] for row in group}
            color = PALETTE[len(series) % len(PALETTE)]
            series.append({"type": "radar", "name": name,
                           # Radar's native legend provider reads data-item names, not series names.
                           "data": [{"name": name, "value": [by_category.get(category) for category in xs]}],
                           "itemStyle": {"color": color},
                           "lineStyle": {"color": color, "width": 2},
                           "areaStyle": {"color": color, "opacity": 0.2}})
    elif kind == "heatmap":
        xs, ys, values = _heatmap(data)
        option["xAxis"]["data"] = xs
        option["yAxis"] = {"type": "category", "data": ys}
        low = min((v[2] for v in values), default=0)
        high = max((v[2] for v in values), default=1)
        # A visible color key: without it heat colors carry no readable meaning.
        option["visualMap"] = {"min": low, "max": high, "show": True, "calculable": False,
                               "orient": "vertical", "right": 10, "top": "middle", "itemHeight": 120,
                               "text": [f"{high:.6g}", f"{low:.6g}"], "textStyle": {"color": fg}}
        option["grid"]["right"] = 90
        if not math.isfinite(high - low):
            # ECharts' domain subtraction overflows; keep raw heat in dimension 2.
            span = high / 2 - low / 2
            values = [[*row, (row[2] / 2 - low / 2) / span] for row in values]
            option["visualMap"].update(min=0, max=1, dimension=3)
        series.append({"type": "heatmap", "data": values, "encode": {"tooltip": [2]}})
    elif kind == "table":
        columns = list(dict.fromkeys(key for row in records for key in row))
        option.pop("xAxis")
        option.pop("yAxis")
        option["graphic"] = [{"type": "text", "left": 20 + j * (spec.width - 40) / max(1, len(columns)),
                               "top": 60 + i * 20, "style": {"text": str(value), "fill": fg, "fontSize": 12}}
                              for i, row in enumerate([dict(zip(columns, columns, strict=True)), *records])
                               for j, value in enumerate(row.get(key, "") for key in columns)]
    if "xAxis" in option and option["xAxis"].get("type") in {"value", "time"}:
        # Keep the y-axis line at the plot edge instead of crossing the data at x=0.
        option["yAxis"]["axisLine"] = {"onZero": False}
    if "xAxis" in option:
        option["xAxis"].update(nameLocation="middle", nameGap=30)
        option["grid"]["bottom"] = 55
    if spec.color:
        option["title"]["top"] = 0
        option["legend"].update(type="scroll", top=32, left=60, right=10)
        option["grid"]["top"] = 88
    for axis_name in ("xAxis", "yAxis"):
        if axis_name in option:
            option[axis_name].setdefault("axisLabel", {})["color"] = fg
    if kind == "radar":
        option["legend"].update(type="plain", left=8, right=8, itemWidth=18, itemGap=12)
        if spec.width < 480:
            option["radar"]["radius"] = max(20, min(spec.width, spec.height) / 4 - 8)
    if kind in {"area", "geo"}:
        tokens = _theme(spec)
        titles = axis_titles(records, spec)
        for axis_name, title in (("xAxis", titles.x), ("yAxis", titles.y)):
            option[axis_name].update(name=title, nameTextStyle={"color": fg},
                                    splitLine={"lineStyle": {"color": tokens["grid"]}})
            option[axis_name]["axisLabel"]["hideOverlap"] = True
        if kind == "geo":
            for axis_name in ("xAxis", "yAxis"):
                option[axis_name]["axisLabel"]["formatter"] = "{value}°"
        elif option["xAxis"]["type"] == "time":
            dates = [str(row["_x"]) for row in data]
            if all(len(value) == 10 for value in dates) and len({value[:4] for value in dates}) == 1:
                option["xAxis"]["axisLabel"]["formatter"] = "{MMM} {d}"
            option["xAxis"]["splitNumber"] = max(2, spec.width // 100)
        if spec.width < 480:
            option["grid"].update(left=16, right=16, bottom=62)
            if kind == "geo":
                option["legend"].update(type="plain", orient="vertical", left=16, right=16, itemGap=8)
                option["grid"]["top"] = max(88, 68 + 22 * len(series))
                option["xAxis"]["splitNumber"] = 3
            else:
                option["legend"].update(left=16, right=16)
                for item in series:
                    item["symbolSize"] = 4
    return option


def _outward_label(value: float, *, lower: bool) -> str:
    """Compact legend endpoint text that never rounds into the data domain.

    Padded subnormal endpoints carry long binary artifacts (``-8.39999999999995e-310``);
    six significant digits are kept only when rounding moves outward (or not at all).
    """
    exact = str(value)
    short = f"{value:.6g}"
    if len(short) < len(exact) and (float(short) <= value if lower else float(short) >= value):
        return short
    return exact


def _antv(data: list[dict], records: list[dict], spec: ChartSpec, kind: str) -> dict:
    temporal_x = kind in {"line", "area", "scatter", "bubble"} and _iso_dates([row["_x"] for row in data])
    if temporal_x:
        times = [datetime.fromisoformat(row["_x"]) for row in data]
        data = [{**row, "_x": (value if value.tzinfo else value.replace(tzinfo=UTC)).timestamp() * 1000}
                for row, value in zip(data, times, strict=True)]
    mark = {"bar": "interval", "line": "line", "area": "area", "scatter": "point", "bubble": "point",
            "pie": "interval", "heatmap": "cell", "histogram": "interval", "box": "box",
            "radar": "line", "treemap": "rect", "sunburst": "interval", "funnel": "interval",
            "gauge": "interval", "geo": "point", "table": "text"}[kind]
    result: dict = {"type": mark, "data": data, "encode": {"x": "_x", "y": "_y"},
                    "animate": False, "theme": spec.theme, "title": spec.title, "tooltip": False,
                    "interaction": {"tooltip": False},
                    "axis": {"x": {"title": spec.x or "Category", "labelFill": _colors(spec)[1],
                                   "labelOpacity": 1, "titleFill": _colors(spec)[1]},
                             "y": {"title": spec.y or "Value", "labelFill": _colors(spec)[1],
                                   "labelOpacity": 1, "titleFill": _colors(spec)[1]}}}
    encode = result["encode"]
    fg = _colors(spec)[1]

    def amount(value: Any) -> str:
        """Value label text: thousands separators and two decimals without hiding small values."""
        if not isinstance(value, (int, float)) or not math.isfinite(value):
            return "" if value is None else str(value)
        text = f"{value:,.2f}".rstrip("0").rstrip(".")
        if text in {"0", "-0"} and value:
            return str(value)
        return "0" if text == "-0" else text
    if spec.color:
        encode["color"] = "_color"
        result["scale"] = {"color": {"range": PALETTE}}
    elif kind not in {"pie", "sunburst", "treemap", "gauge"}:
        result["style"] = {"fill": PALETTE[0], "stroke": PALETTE[0]}
    if temporal_x:
        result.setdefault("scale", {})["x"] = {"type": "time"}
    if mark == "point":
        # G2's default point shape is a hollow 1 px ring; filled markers stay visible on both themes.
        encode["shape"] = "point"
        if kind != "bubble":
            encode["size"] = 5
            result.setdefault("scale", {})["size"] = {"type": "identity"}
    if kind == "line":
        groups = _groups(data)
        result["type"] = "view"
        result.pop("encode")
        result.pop("style", None)
        shapes = ["point", "square", "triangle", "diamond", "hexagon", "bowtie", "cross"]
        if spec.color:
            result["scale"]["color"]["domain"] = list(groups)
            result["scale"]["shape"] = {"domain": list(groups), "range": shapes}
        children = []
        for j, group in enumerate(groups.values()):
            encode = {"x": "_x", "y": "_y"}
            if spec.color:
                encode["color"] = "_color"
            line_style: dict = {"lineDash": DASHES[j % len(DASHES)], "lineWidth": 2}
            point_style: dict = {"r": 3}
            if not spec.color:
                line_style["stroke"] = PALETTE[0]
                point_style["fill"] = PALETTE[0]
            children.append({"type": "line", "data": group, "encode": encode,
                             "style": line_style, "animate": False})
            children.append({"type": "point", "data": [row for row in group if row["_y"] is not None],
                             "encode": {**encode, **({"shape": "_color"} if spec.color else {})},
                             "style": point_style, "animate": False})
        result["children"] = children
    elif kind == "area":
        if spec.color:
            groups = _groups(data)
            result["type"] = "view"
            result.pop("encode")
            result.pop("style", None)
            result["scale"]["color"]["domain"] = list(groups)
            children = []
            for group in groups.values():
                encode = {"x": "_x", "y": "_y", "color": "_color"}
                children.extend([
                    {"type": "area", "data": group, "encode": encode,
                     "style": {"fillOpacity": .25, "lineWidth": 0}, "animate": False},
                    # Keep every solid outline above all translucent series fills.
                    {"type": "line", "data": group, "encode": encode, "zIndex": 1,
                     "style": {"lineWidth": 2, "lineDash": []}, "animate": False},
                ])
            result["children"] = children
        else:
            result.setdefault("style", {}).update(fillOpacity=.25, lineWidth=2, lineDash=[])
    elif kind == "bar" and spec.color:
        result["transform"] = [{"type": "dodgeX"}]
    elif kind == "bubble":
        encode["size"] = "_size"
        peak = max((row["_size"] for row in data if math.isfinite(row["_size"])), default=0)
        # Radius follows sqrt(size) from zero, with a 4 px floor so the smallest values stay visible.
        result.setdefault("scale", {})["size"] = {"type": "sqrt", "domain": [0, peak or 1], "range": [4, 24]}
        result["legend"] = {"size": {"title": spec.size, "titleFill": fg} if spec.size else False}
        result.setdefault("style", {})["fillOpacity"] = .7
    elif kind in {"pie", "sunburst"}:
        result["coordinate"] = {"type": "theta", "innerRadius": .45 if kind == "sunburst" else 0}
        result["transform"] = [{"type": "stackY"}]
        encode.pop("x")
        encode["color"] = "_x"
        result["legend"] = {"color": {"position": "right"}}
    elif kind == "radar":
        result["coordinate"] = {"type": "polar"}
        result["data"] = data + data[:1]
        # The radius is proportional to the value only on a zero-based radial scale.
        result.setdefault("scale", {})["y"] = {"zero": True, "nice": True}
        result["axis"]["x"].update(labelAlign="horizontal", grid=True)
        # Horizontal labels sit beside the circle; narrow charts get a smaller radius (about 5.5 px a character).
        label = 5.5 * max((len(str(row["_x"])) for row in data), default=0)
        radius = min(spec.width - 78, spec.height - 150) / 2
        if radius > 0 and (spec.width / 2 - 12 - label) / radius < 1:
            result["coordinate"]["outerRadius"] = round(max(.35, (spec.width / 2 - 12 - label) / radius), 2)
        if "style" in result:
            result["style"].update(fillOpacity=.25, lineWidth=2)
    elif kind == "histogram":
        result["data"] = _histogram(data)
    elif kind == "heatmap":
        encode["color"] = "_heat"
        low = min((row["_heat"] for row in data), default=0)
        high = max((row["_heat"] for row in data), default=1)
        if low == high:
            padding = abs(low) * .05 or 1
            low = low - padding if math.isfinite(low - padding) else low
            high = high + padding if math.isfinite(high + padding) else high
        # Avoid G2's inferred sequential domain, which loses negative extents.
        result["scale"] = {"color": {"type": "linear", "domain": [low, high],
                                     "range": ["#ffffd9", "#081d58"], "nice": False}}
        result["legend"] = {"color": {"data": [{"value": low}, {"value": high}],
                                       "labelTextAlign": "start", "showTitle": False}}
        span = high - low
        if not math.isfinite(span):
            # Keep raw values, but never interpolate across an infinite segment.
            result["scale"]["color"].update(
                domain=[low, low / 2 + high / 2, high],
                range=["#ffffd9", "#848e99", "#081d58"],
            )
        if not math.isfinite(span) or not math.isfinite(1 / span):
            # G2's legend layout/sampling needs a well-conditioned coordinate.
            # Labels/domainValue remain the actual numeric domain endpoints.
            # Its auto-size measurement has no ticks here; reserve the default size.
            result["legend"]["color"].update(
                domain=[0, 1], color=["#ffffd9", "#081d58"], size=60,
                data=[{"value": 0, "label": _outward_label(low, lower=True), "domainValue": low},
                      {"value": 1, "label": _outward_label(high, lower=False), "domainValue": high}],
            )
        label_length = 14 * max(len(str(item.get("label", item["value"])))
                                for item in result["legend"]["color"]["data"]) + 20
        if label_length > 200:
            # Wrap complete numeric labels; start-aligned endpoints can clip even a bounded ribbon.
            result["legend"]["color"].update(
                length=min(spec.width - 32, label_length), size=80, labelTextAlign="center",
                labelWordWrap=True, labelWordWrapWidth=(spec.width - 64) / 2,
            )
        result.pop("style", None)
    elif kind == "box":
        result["data"] = [{"_x": b["name"], "_y": b["stats"]} for b in _boxes(data)]
        result.setdefault("style", {}).update(fillOpacity=.5, stroke=fg, lineWidth=1.5)
    elif kind == "treemap":
        result["data"] = _tiles(data)
        result["encode"] = {"x": ["_left", "_right"], "y": ["_bottom", "_top"], "color": "_x"}
        result["axis"] = False
    elif kind == "funnel":
        result["coordinate"] = {"transform": [{"type": "transpose"}]}
        result["transform"] = [{"type": "symmetryY"}]
        result["axis"]["y"] = False
        result["data"] = [{**row, "_label": amount(row["_y"])} for row in data]
        result["labels"] = [{"text": "_label", "position": "inside", "fill": fg, "fillOpacity": 1,
                             "stroke": _colors(spec)[0], "lineWidth": 3, "fontWeight": 600}]
    elif kind == "gauge":
        value = min(100, max(0, data[0]["_y"])) if data else 0
        result["data"] = [{"_x": "Value", "_y": value}, {"_x": "Remaining", "_y": 100 - value}]
        result["coordinate"] = {"type": "theta", "innerRadius": .75, "startAngle": -math.pi,
                                 "endAngle": 0}
        result["encode"] = {"y": "_y", "color": "_x"}
        result["transform"] = [{"type": "stackY"}]
        result["axis"] = False
    elif kind == "geo":
        result.setdefault("scale", {}).update(x={"domain": [-180, 180]}, y={"domain": [-90, 90]})
    elif kind == "table":
        columns = list(dict.fromkeys(key for row in records for key in row))
        result["data"] = [{"_x": key, "_y": str(i), "_text": str(row.get(key, ""))}
                          for i, row in enumerate([dict(zip(columns, columns, strict=True)), *records])
                          for key in columns]
        result["encode"] = {"x": "_x", "y": "_y", "text": "_text"}
        result["axis"] = False
        result["style"] = {"fill": _colors(spec)[1], "stroke": _colors(spec)[1]}
    return result


def native_spec(engine: str, records: list[dict], spec: ChartSpec) -> tuple[dict, list[str], str]:
    """Build only the selected engine's native declarative payload."""
    spec = ChartSpec.model_validate(spec.model_dump(warnings=False))
    if engine not in ENGINES or engine == "matplotlib":
        raise ValueError(f"No JSON spec for engine {engine!r}")
    kind, warnings = _fallback(engine, spec.kind)
    if spec.kind == "stat":
        spec = spec.model_copy(update={"kind": kind})
    if spec.kind == "table":
        _table_budget([records])
    if spec.kind == "geo" and engine == "plotly":
        warnings.append("Geographic coordinates use longitude=x, latitude=y without a basemap (offline coordinate plot).")
    data, notes = _geometry(channels(records, spec), spec)
    warnings.extend(notes)
    if engine == "plotly":
        native = _plotly(data, records, spec)
        if spec.kind == "heatmap" and native["data"][0]["type"] == "scatter":
            trace = native["data"][0]
            nx, ny = len(set(trace["x"])), len(set(trace["y"]))
            warnings.append(f"Plotly heatmap fallback: {nx:,} x {ny:,} grid ({nx * ny:,} cells) exceeds "
                            "1,000,000 cells; markers show only non-empty cells.")
    elif engine == "vega":
        native = _vega(data, records, spec, kind)
        if kind == "table":
            warnings.extend(native.get("usermeta", {}).get("warnings", []))
    elif engine == "echarts":
        native = _echarts(data, records, spec, kind)
    else:
        native = _antv(data, records, spec, kind)
    return native, warnings, kind


def browser_html(
    engine: str, payloads: list[dict], specs: list[ChartSpec], parent: ChartSpec,
    metadata: list[dict] | None = None, image: str | None = None,
    views: list[tuple[list[str], int]] | None = None, notes: list[str] | None = None,
    full_data: str | None = None,
) -> str:
    """Inert JSON, fixed bootstrap, and keyboard-discoverable real data tables.

    Static PNG/SVG outputs receive the same companion HTML with a relative image
    path. Only a concise summary is aria-described; tables stay navigable tables.
    The shell owns the visible titles and drops in-chart titles when it draws the
    embedded payloads (D-016). ``views`` gives each View data table its fields and row count,
    planned within the table budget by render (D-012); without it every field and row
    is shown and must fit the budget. ``notes`` are page-level warnings, shown once.
    ``full_data`` names the file that holds every row; it is mentioned only when given.
    """
    infos = metadata or [{} for _ in specs]
    records = [info.get("records", []) for info in infos]
    if views is None:
        _table_budget(records)
        views = [(list(dict.fromkeys(key for row in rows for key in row)), len(rows)) for rows in records]

    def cell(value: Any) -> str:
        if isinstance(value, float) and math.isfinite(value):
            short = f"{value:.12g}"  # hides binary noise such as 151.89000000000001; the manifest keeps it
            value = short if float(short) != value else value
        return f"<td>{escape(str(value))}</td>"

    shared = list(dict.fromkeys(str(note) for note in notes or []))
    cards = []
    for i, (spec, info, rows, (keys, limit)) in enumerate(zip(specs, infos, records, views, strict=True)):
        count_in, count_out = info.get("input_count", len(rows)), info.get("output_count", len(rows))
        strategy = info.get("strategy", "none")
        summary = (f'{spec.kind} chart. {count_out} displayed records from {count_in} input records. '
                   f'Reduction strategy: {strategy}. {spec.description}')
        meta = (f"{count_in:,} records" if strategy == "none" and count_out == count_in
                else f"{count_out:,} rows from {count_in:,} records ({strategy})")
        warnings = [str(w) for w in info.get("warnings", []) if str(w) not in shared]
        shown = rows[:limit]
        label = f"{len(rows):,} rows" if len(shown) == len(rows) else f"{len(shown):,} of {len(rows):,} rows"
        if warnings:
            label += f", {len(warnings)} note{'' if len(warnings) == 1 else 's'}"
            meta += f" · {len(warnings)} note{'' if len(warnings) == 1 else 's'} in View data"
        cap = "" if len(shown) == len(rows) else (
            f"<p>Showing {len(shown):,} of {len(rows):,} rows."
            + (f" All {len(rows):,} rows are in {escape(full_data)}." if full_data else "") + "</p>")
        items = "".join(f"<li>{escape(w)}</li>" for w in warnings)
        header = "".join(f'<th scope="col">{escape(str(key))}</th>' for key in keys)
        body = "".join("<tr>" + "".join(cell(row.get(key, "")) for key in keys) + "</tr>" for row in shown)
        graph = "" if image else (
            f'<div id="chart-{i}" role="img" aria-label="{escape(spec.title, quote=True)}" '
            f'aria-describedby="chart-summary-{i}" '
            f'style="width:100%;height:{spec.height}px;background:{_colors(spec)[0]}"></div>')
        about = f'<p id="chart-summary-{i}">{escape(summary)}</p>'
        cards.append(f'<section>{f"<h2>{escape(spec.title)}</h2>" if parent.kind == "dashboard" else ""}{graph}'
                     f'<p class="dv-meta">{escape(meta)}</p>'
                     f'<details><summary>View data ({label})</summary>'
                     f'{about}{f"<ul>{items}</ul>" if items else ""}{cap}'
                     f'<div class="data-scroll" tabindex="0" role="region" '
                     f'aria-label="Data for {escape(spec.title, quote=True)}"><table>'
                     f'<caption>Data for {escape(spec.title)}</caption><thead><tr>{header}</tr></thead>'
                     f'<tbody>{body}</tbody></table></div></details></section>')
    scripts = ""
    if not image:
        if engine == "plotly":
            from plotly.offline import get_plotlyjs, get_plotlyjs_version
            dependency = (f"<!-- Plotly.js runtime v{get_plotlyjs_version()}; MIT license.\n"
                          f"{_PLOTLY_LICENSE}--><script>{get_plotlyjs()}</script>")
            # Native API/manifest text stays raw; encode only Plotly's display boundary.
            bootstrap = (
                "const display=v=>typeof v==='string'?v.replaceAll('&','&amp;')"
                ".replaceAll('<','&lt;').replaceAll('>','&gt;'):Array.isArray(v)?v.map(display):"
                "v&&typeof v==='object'?Object.fromEntries(Object.entries(v).map(([k,x])=>[k,display(x)])):v;"
                "const q=display(p);if(q.layout)delete q.layout.title;"
                "return Plotly.newPlot(el,q.data,q.layout,{responsive:true,displaylogo:false});"
            )
        elif engine == "echarts":
            dependency = f'<script src="{ECHARTS_URL}"></script>'
            bootstrap = "const c=echarts.init(el,null,{renderer:'svg'});const{title,...o}=p;c.setOption(o);return c;"
        elif engine == "antv":
            dependency = f'<script src="{ANTV_URL}"></script>'
            bootstrap = ("const c=new G2.Chart({container:el,width:el.clientWidth,height:el.clientHeight});"
                         "const{title,...o}=p;c.options(o);return c.render();")
        else:
            raise ValueError(f"No browser runtime for engine {engine!r}")
        # The page shows the titles: each bootstrap above drops the in-chart title before drawing,
        # so the embedded payloads stay identical to the native specs in the manifest.
        scripts = (f'<script id="deepviz-data" type="application/json">{safe_json(payloads)}</script>{dependency}'
                   '<script>window.deepvizReady=Promise.resolve().then(()=>{'
                   'const payloads=JSON.parse(document.getElementById("deepviz-data").textContent);'
                   'return Promise.all(payloads.map((p,i)=>Promise.resolve().then(()=>{'
                   'const el=document.getElementById("chart-"+i);'
                   f'{bootstrap}'
                   '})));}).catch(e=>{document.body.dataset.renderError=String(e);'
                   'const alert=document.createElement("p");alert.setAttribute("role","alert");'
                   'alert.textContent="Chart rendering failed. Use the chart data table below. "+String(e);'
                   'document.body.append(alert);throw e;});</script>')
    columns_count = parent.columns if parent.kind == "dashboard" else 1
    picture = (f'<figure><img src="{escape(image, quote=True)}" alt="{escape(parent.title, quote=True)}. '
               'Chart data and reduction details follow." style="display:block;max-width:100%;height:auto"></figure>'
               ) if image else ""
    footer = f'<footer>{"".join(f"<p>{escape(note)}</p>" for note in shared)}</footer>' if shared else ""
    tokens = _theme(parent)
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{escape(parent.title)}</title><style>'
            f':root{{color-scheme:{"dark" if parent.theme == "dark" else "light"};--dv-surface:{tokens["surface"]};'
            f'--dv-text:{tokens["text"]};--dv-muted:{tokens["muted"]};--dv-border:{tokens["border"]};'
            f'--dv-focus:{tokens["focus"]}}}'
            f'body{{background:{tokens["surface"]};color:{tokens["text"]};font:14px/1.45 {FONT_FAMILY};margin:20px}}'
            'h1{font-size:20px;font-weight:600;margin:0 0 16px}h2{font-size:14px;font-weight:600;margin:0 0 8px}'
            'h1,h2,p,li{overflow-wrap:break-word}p{margin:4px 0}ul{margin:4px 0;padding-left:20px}figure{margin:0}'
            f'main{{max-width:{parent.width}px;display:grid;grid-template-columns:repeat({columns_count},minmax(0,1fr));'
            'gap:20px}section{min-width:0}.dv-meta,details p,details li,summary,footer{color:var(--dv-muted);'
            'font-size:12px}summary{cursor:pointer;padding:4px 0}footer{margin-top:16px}'
            '.data-scroll{overflow:auto;max-height:28rem}'
            'table{border-collapse:collapse;min-width:100%;font-variant-numeric:tabular-nums}'
            'td,th{border:1px solid var(--dv-border);padding:4px 8px;text-align:left;vertical-align:top}'
            'th{white-space:nowrap}caption{text-align:left;font-weight:600;padding:4px 0}'
            'summary:focus-visible,.data-scroll:focus-visible{outline:2px solid var(--dv-focus);outline-offset:2px}'
            '.dv-sr-only{position:absolute;width:1px;height:1px;margin:-1px;overflow:hidden;clip-path:inset(50%);'
            'white-space:nowrap}@media(max-width:650px){main{grid-template-columns:1fr}}'
            f'</style></head><body><h1{" class=dv-sr-only" if image else ""}>{escape(parent.title)}</h1>{picture}'
            f'<main>{"".join(cards)}</main>{footer}{scripts}</body></html>')
