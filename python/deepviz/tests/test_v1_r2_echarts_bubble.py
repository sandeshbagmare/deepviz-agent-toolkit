"""ECharts bubble diameters are area-scaled and capped by the chart size (finding R2-3).

Baseline 76fda119 sizes bubbles as max(4, sqrt(size) * 6) px with no cap: India
(1,428.6 M people) gets a 226.8 px symbol that hides most countries. The largest bubble
is now a tenth of the chart's shorter side, kept between 12 and 48 px, and symbol area
stays proportional to the mapped size, as in the Plotly engine.
"""
from __future__ import annotations

import pytest
from deepviz.engines import native_spec
from deepviz.models import ChartSpec

POPULATION = [("India", 1428.6), ("Brazil", 216.4), ("Canada", 39.7), ("Australia", 26.6)]


def _sizes(width: int, height: int) -> list[float]:
    rows = [{"country": country, "gdp": 10.0 + i, "life": 70.0 + i, "pop": pop}
            for i, (country, pop) in enumerate(POPULATION)]
    native, _, _ = native_spec("echarts", rows, ChartSpec(kind="bubble", x="gdp", y="life", size="pop",
                                                          aggregation="none", width=width, height=height))
    series, = native["series"]
    return [item["symbolSize"] for item in series["data"]]


@pytest.mark.parametrize(("width", "height", "cap"), [(900, 520, 48), (240, 320, 24), (440, 200, 20)])
def test_largest_bubble_is_capped_by_the_chart_size(width: int, height: int, cap: float) -> None:
    assert max(_sizes(width, height)) == pytest.approx(cap)


def test_bubble_area_stays_proportional_to_the_mapped_size() -> None:
    sizes = _sizes(900, 520)
    for (_, pop), size in zip(POPULATION, sizes, strict=True):
        assert (size / max(sizes)) ** 2 == pytest.approx(pop / POPULATION[0][1])
    assert min(sizes) >= 4


def test_bubble_scale_is_shared_across_color_groups_and_scatter_is_unchanged() -> None:
    rows = [{"x": 1, "y": 1, "pop": 100, "group": "a"}, {"x": 2, "y": 2, "pop": 25, "group": "b"}]
    native, _, _ = native_spec("echarts", rows, ChartSpec(kind="bubble", x="x", y="y", size="pop", color="group",
                                                          aggregation="none"))
    first, second = (series["data"][0]["symbolSize"] for series in native["series"])
    assert second == pytest.approx(first / 2)
    scatter, _, _ = native_spec("echarts", rows, ChartSpec(kind="scatter", x="x", y="y", aggregation="none"))
    assert {item["symbolSize"] for series in scatter["series"] for item in series["data"]} == {9}
