"""R1-20, R1-36 and D-030: static table images (Matplotlib PNG and SVG, Vega SVG).

R1-20: Matplotlib table numbers are never split or cut, and no cell text spills over its cell.
R1-36: Vega table text never overlaps other text and stays inside the view.
D-030: a static table draws only the rows that fit at a legible size, says "Showing N of M rows"
on the image, records the truncation in ``warnings``, and renders quickly inside the cell budget.
"""
from __future__ import annotations

import re
import time
from itertools import combinations

import pytest
import vl_convert as vlc
from deepviz.engines import matplotlib_figure, native_spec
from deepviz.models import ChartSpec
from deepviz.normalize import normalize
from matplotlib.backends.backend_agg import RendererAgg
from matplotlib.font_manager import FontProperties
from matplotlib.text import Text

STATUS = [
    {"service": "auth", "owner": "Identity team", "p95_ms": 112.4, "error_rate": 0.0012, "notes": "Healthy"},
    {"service": "search", "owner": "Discovery", "p95_ms": 248.9, "error_rate": 0.0041,
     "notes": "Index rebuild scheduled for Friday night"},
    {"service": "checkout", "owner": "Payments", "p95_ms": 391.0, "error_rate": 0.0107,
     "notes": "Elevated errors from the card processor since 09:40 UTC"},
    {"service": "profile", "owner": "Accounts", "p95_ms": 135.7, "error_rate": 0.0009, "notes": "Healthy"},
    {"service": "recommendations", "owner": "Personalization", "p95_ms": 512.3, "error_rate": 0.0058,
     "notes": "Model v42 rollout at 25 percent"},
]
SIZES = [(900, 520), (427, 300), (240, 300)]


def _many(rows: int) -> list[dict]:
    return [{"service": f"svc-{i:04d}", "p95_ms": round(80 + (i * 37 % 400) + i / 7, 1),
             "error_rate": round((i * 13 % 97) / 10000, 4)} for i in range(rows)]


def _figure(rows: list[dict], charts: int = 1, **settings):
    chart = ChartSpec(kind="table", **settings)
    records = normalize(rows, chart).records
    if charts == 1:
        figure, warnings = matplotlib_figure([(records, chart)])
    else:
        dashboard = ChartSpec(kind="dashboard", title="Ops", width=1280, height=800, columns=3,
                              charts=[chart] * charts)
        others = [(normalize(rows, chart).records, chart)] * (charts - 1)
        figure, warnings = matplotlib_figure([(records, chart), *others], dashboard)
    figure.canvas.draw()
    return figure, warnings


def _cells(figure):
    table = figure.axes[0].tables[0]
    return {key: cell for key, cell in table.get_celld().items()}


def _whole(text: str, value) -> bool:
    if isinstance(value, (int, float)):
        return text == str(value)
    shown = "".join(text.split())
    return shown == "".join(str(value).split()) or (shown.endswith("…") and "".join(str(value).split())
                                                       .startswith(shown[:-1]))


@pytest.mark.parametrize(("width", "height"), SIZES)
def test_r1_20_matplotlib_table_values_stay_whole_inside_their_cells(width, height):
    figure, _ = _figure(STATUS, width=width, height=height, title="Service status")
    renderer = figure.canvas.get_renderer()
    columns = list(STATUS[0])
    problems = []
    for (row, column), cell in _cells(figure).items():
        text = cell.get_text()
        value = columns[column] if row == 0 else STATUS[row - 1][columns[column]]
        if not _whole(text.get_text(), value):
            problems.append(("changed", value, text.get_text()))
        if isinstance(value, float) and "\n" in text.get_text():
            problems.append(("number split", value))
        box, frame = text.get_window_extent(renderer), cell.get_window_extent(renderer)
        if box.x0 < frame.x0 - 1 or box.x1 > frame.x1 + 1 or box.y0 < frame.y0 - 1 or box.y1 > frame.y1 + 1:
            problems.append(("spills", value))
        if frame.x0 < -1 or frame.x1 > width + 1 or frame.y0 < -1 or frame.y1 > height + 1:
            problems.append(("outside the image", value))
    assert problems == []
    assert max(row for row, _ in _cells(figure)) == len(STATUS)


def test_r1_20_dashboard_table_panel_keeps_values_whole():
    figure, _ = _figure(STATUS, charts=6, title="Service status")
    renderer = figure.canvas.get_renderer()
    columns = list(STATUS[0])
    for (row, column), cell in _cells(figure).items():
        value = columns[column] if row == 0 else STATUS[row - 1][columns[column]]
        text = cell.get_text()
        assert _whole(text.get_text(), value), (value, text.get_text())
        box, frame = text.get_window_extent(renderer), cell.get_window_extent(renderer)
        assert frame.x0 - 1 <= box.x0 and box.x1 <= frame.x1 + 1, value


def test_d030_matplotlib_table_draws_the_rows_that_fit_and_says_so():
    figure, warnings = _figure(_many(2000), width=900, height=520, title="Service latency")
    cells = _cells(figure)
    shown = max(row for row, _ in cells)
    assert 10 <= shown < 2000
    assert min(cell.get_text().get_fontsize() for cell in cells.values()) >= 6
    notes = [text.get_text() for text in figure.findobj(match=Text) if "Showing" in text.get_text()]
    assert notes == [f"Showing {shown} of 2,000 rows"]
    assert [message for message in warnings if f"{shown} of 2,000 rows" in message]
    renderer = figure.canvas.get_renderer()
    axes = figure.axes[0].get_window_extent(renderer)
    note = next(text for text in figure.findobj(match=Text) if "Showing" in text.get_text())
    lowest = min(cell.get_window_extent(renderer).y0 for cell in cells.values())
    assert axes.y0 - 1 <= note.get_window_extent(renderer).y0
    assert note.get_window_extent(renderer).y1 <= lowest + 1


def test_d030_small_tables_show_every_row_without_a_note():
    figure, warnings = _figure(STATUS, width=900, height=520)
    assert max(row for row, _ in _cells(figure)) == len(STATUS)
    assert not [text for text in figure.findobj(match=Text) if "Showing" in text.get_text()]
    assert not [message for message in warnings if "rows" in message]
    _, vega_warnings = _vega(STATUS, 900, 520)
    assert not [message for message in vega_warnings if "rows" in message]


def test_d030_tables_inside_the_cell_budget_render_quickly(tmp_path):
    started = time.perf_counter()
    figure, _ = _figure(_many(2000), width=900, height=520)
    for extension in ("png", "svg"):
        figure.savefig(tmp_path / f"chart.{extension}", facecolor=figure.get_facecolor())
    native, _ = _vega(_many(2000), 900, 520)
    vlc.vegalite_to_svg(native)
    assert time.perf_counter() - started < 30


def _vega(rows: list[dict], width: int, height: int, **settings):
    chart = ChartSpec(kind="table", width=width, height=height, **settings)
    native, warnings, _ = native_spec("vega", normalize(rows, chart).records, chart)
    return native, warnings


_RENDERER = RendererAgg(1, 1, 72)


def _texts(native: dict, include_titles: bool = False) -> list[dict]:
    """Text items of the Vega scenegraph with boxes in view pixels.

    Widths use DejaVu Sans, which is wider than Arial, Helvetica and Liberation Sans, so a
    layout without overlaps here has none in the fonts viewers pick for "sans-serif".
    """
    found: list[dict] = []

    def walk(node, x: float, y: float) -> None:
        if isinstance(node, list):
            for child in node:
                walk(child, x, y)
            return
        if not isinstance(node, dict):
            return
        if node.get("marktype") == "group":
            for item in node.get("items", []):
                walk(item.get("items", []), x + item.get("x", 0), y + item.get("y", 0))
        elif node.get("marktype") == "text" and (include_titles or "title" not in str(node.get("role", ""))):
            for item in node.get("items", []):
                found.append({**item, "_ox": x, "_oy": y})
        else:
            for value in node.values():
                if isinstance(value, (dict, list)):
                    walk(value, x, y)

    scenegraph = vlc.vegalite_to_scenegraph(native)
    origin = scenegraph.get("origin", [0, 0])
    walk(scenegraph, *origin)
    boxes = []
    for item in found:
        size = item.get("fontSize", 11)
        bold = item.get("fontWeight") in ("bold", 700)
        font = FontProperties(family="DejaVu Sans", size=size, weight="bold" if bold else "normal")
        text = item.get("text", "")
        lines = text if isinstance(text, list) else str(text).split(item.get("lineBreak") or "\n")
        if not item.get("lineBreak") and not isinstance(text, list):
            lines = [str(text)]
        width = max(_RENDERER.get_text_width_height_descent(line, font, ismath=False)[0] for line in lines)
        line_height = item.get("lineHeight") or size
        height = (len(lines) - 1) * line_height + size
        left = item["_ox"] + item.get("x", 0)
        left -= {"center": width / 2, "right": width}.get(item.get("align", "left"), 0)
        top = item["_oy"] + item.get("y", 0)
        top -= {"middle": height / 2, "bottom": height, "alphabetic": size * .8}.get(item.get("baseline"), 0)
        boxes.append({"text": " ".join(lines), "x0": left, "x1": left + width, "y0": top, "y1": top + height})
    return boxes


@pytest.mark.parametrize(("width", "height"), [(900, 520), (240, 300)])
@pytest.mark.parametrize("theme", ["light", "dark"])
def test_r1_36_vega_table_text_never_overlaps(width, height, theme):
    native, _ = _vega(STATUS, width, height, title="Service status", theme=theme)
    boxes = [box for box in _texts(native) if box["text"] != "Service status"]
    overlaps = [(a["text"], b["text"]) for a, b in combinations(boxes, 2)
                if a["x0"] < b["x1"] - .5 and b["x0"] < a["x1"] - .5 and a["y0"] < b["y1"] - .5
                and b["y0"] < a["y1"] - .5]
    assert overlaps == []
    svg = vlc.vegalite_to_svg(native)
    natural = int(float(re.search(r'width="([\d.]+)"', svg).group(1)))
    assert natural <= width
    assert max(box["x1"] for box in boxes) <= natural
    shown = "".join("".join(box["text"].split()) for box in boxes)
    for row in STATUS:
        for value in row.values():
            assert "".join(str(value).split()) in shown, value


def test_d030_vega_table_draws_the_rows_that_fit_and_says_so():
    native, warnings = _vega(_many(2000), 900, 520, title="Service latency")
    svg = vlc.vegalite_to_svg(native)
    match = re.search(r"Showing (\d+) of 2,000 rows", svg)
    assert match
    shown = int(match.group(1))
    assert 10 <= shown < 2000
    assert [message for message in warnings if f"{shown} of 2,000 rows" in message]
    boxes = _texts(native)
    services = [box for box in boxes if box["text"].startswith("svc-")]
    assert [box["text"] for box in services] == [f"svc-{i:04d}" for i in range(shown)]
    assert max(box["y1"] for box in boxes) <= 520


@pytest.mark.parametrize("engine", ["matplotlib", "vega"])
def test_d030_dense_table_keeps_readable_default_type_instead_of_squeezing_in_more_rows(engine):
    if engine == "matplotlib":
        figure, _ = _figure(_many(2000), width=900, height=520)
        assert min(cell.get_text().get_fontsize() for cell in _cells(figure).values()) >= 7.5
    else:
        native, _ = _vega(_many(2000), 900, 520)
        assert native["mark"]["fontSize"] >= 10.5


def test_r1_36_vega_table_title_stays_inside_the_requested_image():
    native, _ = _vega(STATUS, 240, 520, title="Top products by revenue, Q3 2026")
    boxes = _texts(native, include_titles=True)
    assert any("Top" in box["text"] for box in boxes)
    assert all(0 <= box["x0"] <= box["x1"] <= 240 and 0 <= box["y0"] <= box["y1"] <= 520
               for box in boxes)


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_d030_dense_narrow_table_reserves_wrapped_title_and_footer_space(theme):
    title = ("Operations service latency and error rates across all production regions for the "
             "quarterly reliability review and the planned follow-up work for the next reporting period")
    rows = [{"service": f"svc-{i:04d}", "p95_ms": 112.4, "error_rate": 0.0012} for i in range(2000)]
    native, warnings = _vega(rows, 240, 300, title=title, theme=theme)
    assert isinstance(native["title"], list) and len(native["title"]) == 6
    boxes = _texts(native, include_titles=True)
    footer = next(box for box in boxes if box["text"].startswith("Showing"))
    assert 0 <= footer["y0"] < footer["y1"] <= 300
    assert all(0 <= box["x0"] <= box["x1"] <= 240 and 0 <= box["y0"] <= box["y1"] <= 300
               for box in boxes)
    services = [box["text"] for box in boxes if box["text"].startswith("svc-")]
    assert 0 < len(services) < len(rows)
    assert services == [f"svc-{i:04d}" for i in range(len(services))]
    assert footer["text"] == f"Showing {len(services)} of 2,000 rows"
    assert f"Static table: {footer['text']}." in warnings
    assert [box for box in boxes if box["text"] == "112.4"]
    assert [box for box in boxes if box["text"] == "0.0012"]
