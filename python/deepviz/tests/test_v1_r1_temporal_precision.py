"""R1 round 2: missing temporal measurements and faithful fixed-date tick labels."""

from __future__ import annotations

import math
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

import pytest
from dateutil.parser import parse as parse_datetime
from deepviz.engines import matplotlib_figure
from deepviz.models import ChartSpec
from deepviz.render import render
from matplotlib.dates import date2num, num2date
from matplotlib.figure import Figure
from PIL import Image


def _assert_date_label_bounds(figure: Figure, spec: ChartSpec) -> None:
    figure.canvas.draw()
    axis = figure.axes[0]
    labels = [label for label in axis.get_xticklabels() if label.get_visible() and label.get_text()]
    assert len(labels) == len(axis.get_xticks())
    assert all(label.get_fontsize() >= 9 for label in labels)
    boxes = [text.get_window_extent(figure.canvas.get_renderer()) for text in [*labels, axis.xaxis.label]]
    assert all(not box.overlaps(other) for i, box in enumerate(boxes) for other in boxes[i + 1:]), [
        (text.get_text(), tuple(box.bounds)) for text, box in zip([*labels, axis.xaxis.label], boxes, strict=True)
    ]
    assert all(0 <= box.x0 < box.x1 <= spec.width for box in boxes)
    assert all(0 <= box.y0 < box.y1 <= spec.height for box in boxes)
    assert axis.get_window_extent().width >= .45 * spec.width


@pytest.mark.parametrize("kind", ["line", "area"])
@pytest.mark.parametrize("width", [240, 900])
@pytest.mark.parametrize("theme", ["light", "dark"])
def test_all_missing_temporal_measurements_keep_gaps_and_export(
    kind: str, width: int, theme: str, tmp_path: Path,
) -> None:
    rows = [{"date": "2026-09-01", "value": None}, {"date": "2026-09-02", "value": None}]
    original = [dict(row) for row in rows]
    dates = [datetime(2026, 9, 1), datetime(2026, 9, 2)]
    spec = ChartSpec(kind=kind, x="date", y="value", aggregation="none", width=width, theme=theme)
    figure, notes = matplotlib_figure([(rows, spec)])
    try:
        axis = figure.axes[0]
        assert any("gaps" in note for note in notes)
        line, = axis.lines
        assert list(line.get_xdata()) == dates
        assert len(line.get_ydata()) == 2
        assert all(math.isnan(value) for value in line.get_ydata())
        ticks = axis.get_xticks()
        assert len(ticks) >= 2 and all(math.isfinite(value) for value in ticks)
        assert ticks[0] == date2num(dates[0])
        assert ticks[-1] == date2num(dates[-1])
        assert axis.get_xlim()[0] <= ticks[0] < ticks[-1] <= axis.get_xlim()[1]
        _assert_date_label_bounds(figure, spec)
    finally:
        figure.clear()

    # Exercise the real public PNG-then-SVG lifecycle, not just finite artist state.
    artifact = render(rows, spec, engine="matplotlib", output_dir=tmp_path)
    assert any("gaps" in note for note in artifact.warnings)
    png_path, = [Path(path) for path in artifact.paths if path.endswith(".png")]
    with Image.open(png_path) as png:
        assert png.format == "PNG"
        assert png.size == (width, spec.height)
        png.verify()
    svg_path, = [Path(path) for path in artifact.paths if path.endswith(".svg")]
    svg = ET.fromstring(svg_path.read_text(encoding="utf-8"))
    assert svg.tag == "{http://www.w3.org/2000/svg}svg"
    assert [float(value) for value in svg.attrib["viewBox"].split()] == pytest.approx(
        [0, 0, width * .72, spec.height * .72],
    )
    assert rows == original


@pytest.mark.parametrize("kind", ["line", "area"])
@pytest.mark.parametrize("width", [240, 900])
@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("timestamps", [
    ("2026-09-01T18:00:00", "2026-09-03T06:00:00"),
    ("2026-09-01T12:00:00.250000", "2026-09-01T12:00:01.750000"),
], ids=["cross-day-intraday", "fractional-seconds"])
def test_temporal_labels_identify_exact_retained_tick_positions(
    kind: str, width: int, theme: str, timestamps: tuple[str, str],
) -> None:
    rows = [{"date": stamp, "value": value} for stamp, value in zip(timestamps, (3, 7), strict=True)]
    original = [dict(row) for row in rows]
    dates = [datetime.fromisoformat(stamp) for stamp in timestamps]
    spec = ChartSpec(kind=kind, x="date", y="value", aggregation="none", width=width, theme=theme)
    figure, notes = matplotlib_figure([(rows, spec)])
    try:
        assert not notes
        axis = figure.axes[0]
        line, = axis.lines
        assert list(line.get_xdata()) == dates
        assert list(line.get_ydata()) == [3, 7]
        ticks = axis.get_xticks()
        assert ticks[0] == date2num(dates[0])
        assert ticks[-1] == date2num(dates[-1])
        assert len(ticks) > 2 if width == 900 else len(ticks) == 2
        assert all(ticks[i] < ticks[i + 1] for i in range(len(ticks) - 1))
        labels = axis.get_xticklabels()
        assert len(labels) == len(ticks)
        for tick, label in zip(ticks, labels, strict=True):
            expected = num2date(float(tick)).replace(tzinfo=None)
            text = " ".join(label.get_text().split())
            assert str(expected.year) in text
            assert parse_datetime(text) == expected, (tick, text, expected.isoformat())
        assert parse_datetime(" ".join(labels[0].get_text().split())) == dates[0]
        assert parse_datetime(" ".join(labels[-1].get_text().split())) == dates[-1]
        assert len({label.get_text() for label in labels}) == len(ticks)
        _assert_date_label_bounds(figure, spec)
        assert rows == original
    finally:
        figure.clear()
