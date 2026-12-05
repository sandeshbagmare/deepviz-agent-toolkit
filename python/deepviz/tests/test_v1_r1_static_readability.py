"""R1 controls for the actual PR164 narrow-axis, legend and violin findings."""

from __future__ import annotations

from datetime import date, datetime, timedelta

import pytest
from deepviz.engines import PALETTE, _theme, matplotlib_figure, native_spec
from deepviz.models import ChartSpec
from matplotlib.colors import to_rgba


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("width", [240, 900])
@pytest.mark.parametrize("start", [date(2026, 9, 1), date(2026, 12, 15)])
def test_area_date_labels_and_context_do_not_collide(theme: str, width: int, start: date) -> None:
    rows = [{"date": (start + timedelta(days=day)).isoformat(), "source": name, "kwh": level + day / 10}
            for day in range(60) for name, level in (("Solar", 10), ("Grid", 25))]
    spec = ChartSpec(kind="area", x="date", y="kwh", color="source", aggregation="none",
                     title="Daily energy use by source", theme=theme, width=width)
    figure, warnings = matplotlib_figure([(rows, spec)])
    try:
        assert not warnings
        figure.canvas.draw()
        axis = figure.axes[0]
        renderer = figure.canvas.get_renderer()
        labels = [label for label in axis.get_xticklabels() if label.get_visible() and label.get_text()]
        assert len(labels) >= 2
        assert all(label.get_fontsize() >= 9 for label in labels)
        texts = [*labels, axis.xaxis.label]
        offset = axis.xaxis.get_offset_text()
        if offset.get_visible() and offset.get_text():
            texts.append(offset)
        boxes = [text.get_window_extent(renderer) for text in texts]
        assert all(not box.overlaps(other) for i, box in enumerate(boxes) for other in boxes[i + 1:])
        assert all(0 <= box.x0 < box.x1 <= width for box in boxes)
        assert all(0 <= box.y0 < box.y1 <= spec.height for box in boxes)
        assert axis.get_window_extent(renderer).width >= .45 * width
        for line, name in zip(axis.lines, ("Solar", "Grid"), strict=True):
            source = [row for row in rows if row["source"] == name]
            assert list(line.get_xdata()) == [datetime.fromisoformat(row["date"]) for row in source]
            assert list(line.get_ydata()) == [row["kwh"] for row in source]
        context = " ".join(text.get_text() for text in texts)
        assert "2026" in context
        if start.year != (start + timedelta(days=59)).year:
            assert "2027" in context
    finally:
        figure.clear()


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("width", [240, 900])
def test_area_legend_does_not_cover_the_plot(theme: str, width: int) -> None:
    rows = [{"day": day, "source": name, "kwh": level + day}
            for day in range(3) for name, level in (("Solar", 10), ("Grid", 25))]
    spec = ChartSpec(kind="area", x="day", y="kwh", color="source", aggregation="none",
                     title="Daily energy use by source", theme=theme, width=width)
    figure, _ = matplotlib_figure([(rows, spec)])
    try:
        figure.canvas.draw()
        axis = figure.axes[0]
        renderer = figure.canvas.get_renderer()
        legend = axis.get_legend()
        box = legend.get_window_extent(renderer)
        assert not box.overlaps(axis.get_window_extent(renderer))
        assert not box.overlaps(axis.title.get_window_extent(renderer))
        assert 0 <= box.x0 < box.x1 <= width
        assert 0 <= box.y0 < box.y1 <= spec.height
        assert [text.get_text() for text in legend.get_texts()] == ["Solar", "Grid"]
    finally:
        figure.clear()


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("width", [240, 900])
def test_violin_axes_and_palette_identify_all_source_categories(theme: str, width: int) -> None:
    names = ["Desktop", "Mobile", "Tablet"]
    rows = [{"device": name, "minutes": value + index}
            for index, name in enumerate(names) for value in (2, 4, 7, 10, 16)]
    spec = ChartSpec(kind="violin", x="device", y="minutes", aggregation="none", theme=theme, width=width)
    figure, _ = matplotlib_figure([(rows, spec)])
    try:
        figure.canvas.draw()
        axis = figure.axes[0]
        assert axis.get_xlabel() == "device"
        assert axis.get_ylabel() == "minutes"
        labels = axis.get_xticklabels()
        assert [label.get_text() for label in labels] == names
        assert all(label.get_fontsize() >= 9 for label in labels)
        boxes = [label.get_window_extent(figure.canvas.get_renderer()) for label in labels]
        assert all(not box.overlaps(other) for i, box in enumerate(boxes) for other in boxes[i + 1:]), [
            (label.get_text(), label.get_rotation(), tuple(box.bounds))
            for label, box in zip(labels, boxes, strict=True)
        ]
        bodies = [collection for collection in axis.collections if collection.get_paths()
                  and collection.get_facecolors().size]
        assert len(bodies) == 3
        assert [tuple(body.get_facecolors()[0]) for body in bodies] == [to_rgba(color, .5) for color in PALETTE[:3]]
    finally:
        figure.clear()


@pytest.mark.parametrize("grouped", [False, True])
def test_vega_violin_uses_palette_without_changing_density_grouping(grouped: bool) -> None:
    rows = [{"device": name, "minutes": value} for name in ("Tablet", "Desktop", "Mobile") for value in range(5)]
    spec = ChartSpec(kind="violin", x="device" if grouped else None, y="minutes", aggregation="none", width=240)
    native, warnings, _ = native_spec("vega", rows, spec)
    assert not warnings
    if grouped:
        assert native["encoding"]["color"] == {"field": "_x", "type": "nominal", "sort": None,
                                               "scale": {"range": PALETTE}, "legend": None}
        assert native["transform"][0]["groupby"] == ["_x"]
        assert native["encoding"]["column"]["sort"] is None
    else:
        assert native["mark"]["color"] == PALETTE[0]
        assert native["width"] == 140
        assert "column" not in native["encoding"]
        assert "groupby" not in native["transform"][0]


@pytest.mark.parametrize("kind", ["area", "violin"])
def test_vega_dark_grid_and_view_use_existing_theme_tokens(kind: str) -> None:
    spec = ChartSpec(kind=kind, x="device", y="minutes", theme="dark", aggregation="none")
    native, _, _ = native_spec("vega", [{"device": "Desktop", "minutes": value} for value in range(5)], spec)
    tokens = _theme(spec)
    assert native["config"]["axis"]["gridColor"] == tokens["grid"]
    assert native["config"]["axis"]["domainColor"] == tokens["border"]
    assert native["config"]["view"]["stroke"] == tokens["border"]
