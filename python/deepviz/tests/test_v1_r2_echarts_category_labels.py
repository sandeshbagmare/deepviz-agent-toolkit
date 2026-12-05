"""ECharts shows every category label that can be read (DASH finding, P1).

Baseline 76fda119 leaves ``axisLabel.interval`` on ECharts' "auto", which hides labels it
estimates would collide: 3 of 5 region names in a 440 px dashboard panel, 1 at 240 px.
A category axis now shows every label (interval 0) and rotates them when they cannot
sit side by side. ECharts keeps thinning only when even rotated labels would overprint.
"""
from __future__ import annotations

import pytest
from deepviz.engines import native_spec
from deepviz.models import ChartSpec

REGIONS = ["North", "South", "East", "West", "Central", "Overseas"]


def _label(kind: str, rows: list[dict], width: int, height: int, **fields) -> dict:
    native, _, _ = native_spec("echarts", rows, ChartSpec(kind=kind, width=width, height=height, **fields))
    return native["xAxis"].get("axisLabel", {})


def _bars(names: list[str]) -> list[dict]:
    return [{"region": name, "revenue": 100 + i} for i, name in enumerate(names)]


def test_every_label_shows_unrotated_when_the_labels_fit() -> None:
    label = _label("bar", _bars(REGIONS), 900, 520, x="region", y="revenue")
    assert label["interval"] == 0
    assert label.get("rotate", 0) == 0


@pytest.mark.parametrize(("names", "width", "height"), [
    (REGIONS, 240, 320), ([*REGIONS, "Middle East", "South Asia"], 440, 200)])
def test_every_label_shows_rotated_in_narrow_charts(names: list[str], width: int, height: int) -> None:
    label = _label("bar", _bars(names), width, height, x="region", y="revenue")
    assert label["interval"] == 0
    assert label["rotate"] in (45, 90)
    assert label["overflow"] == "truncate" and label["width"] > 0


def test_dozens_of_categories_in_a_narrow_chart_keep_thinning() -> None:
    names = [f"store-{i:02d}" for i in range(40)]
    label = _label("bar", _bars(names), 240, 320, x="region", y="revenue")
    assert label.get("interval", "auto") == "auto"


def test_box_groups_show_every_label() -> None:
    rows = [{"region": REGIONS[i % 5], "latency": 50 + (i * 37) % 200} for i in range(200)]
    assert _label("box", rows, 900, 520, x="region", y="latency")["interval"] == 0


def test_rotated_labels_push_the_axis_name_below_them() -> None:
    native, _, _ = native_spec("echarts", _bars(REGIONS), ChartSpec(kind="bar", x="region", y="revenue",
                                                                    width=240, height=320))
    assert native["xAxis"]["nameGap"] > 30
