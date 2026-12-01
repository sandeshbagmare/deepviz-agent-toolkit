"""CORE-4: box summaries carry Tukey whiskers (1.5 IQR) and outliers, matching Matplotlib's boxplot."""
from __future__ import annotations

import random

import pytest
from deepviz.engines import _boxes
from matplotlib.cbook import boxplot_stats


def _box(values: list[float]) -> dict:
    return _boxes([{"_x": "A", "_y": value, "_color": "Series"} for value in values])[0]


@pytest.mark.parametrize(("values", "whiskers", "outliers"), [
    ([10, 12, 13, 14, 15, 16, 18, 100], [10.0, 18.0], [100.0]),
    ([-50, 10, 12, 13, 14, 15, 16, 18], [10.0, 18.0], [-50.0]),
    ([1, 2, 3, 4], [1.0, 4.0], []),
    ([7], [7.0, 7.0], []),
])
def test_whiskers_stop_at_the_last_value_within_one_and_a_half_iqr(values, whiskers, outliers) -> None:
    box = _box(values)
    assert box["whiskers"] == whiskers
    assert box["outliers"] == outliers


def test_existing_keys_are_unchanged() -> None:
    box = _box([10, 12, 13, 14, 15, 16, 18, 100])
    assert box["name"] == "A"
    assert box["values"] == [10, 12, 13, 14, 15, 16, 18, 100]
    assert box["stats"] == [10.0, 12.75, 14.5, 16.5, 100.0]


def test_realistic_groups_match_matplotlib_boxplot_stats() -> None:
    rng = random.Random(7)
    rows = []
    for region, shape in (("North", 2), ("South", 3), ("East", 4), ("West", 5)):
        for _ in range(150):
            latency = rng.gammavariate(shape, 25) * (5 if rng.random() < 0.03 else 1)
            rows.append({"_x": region, "_y": round(latency, 1), "_color": "Series"})
    boxes = _boxes(rows)
    assert [box["name"] for box in boxes] == ["North", "South", "East", "West"]
    assert any(box["outliers"] for box in boxes)
    for box in boxes:
        oracle = boxplot_stats(box["values"])[0]
        assert box["whiskers"] == pytest.approx([oracle["whislo"], oracle["whishi"]])
        assert box["outliers"] == pytest.approx(sorted(oracle["fliers"]))
