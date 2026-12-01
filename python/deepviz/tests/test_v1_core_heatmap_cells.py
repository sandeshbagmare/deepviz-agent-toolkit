"""CORE-8: heatmap records that share a cell are disclosed instead of silently hiding each other."""
from __future__ import annotations

from pathlib import Path

import pytest
from deepviz.engines import ENGINES, _geometry, channels
from deepviz.models import ChartSpec
from deepviz.render import render

SHARED = "heatmap records share a cell with another record"


def readings() -> list[dict]:
    """CPU load per day and hour; the Monday 09:00 and Wednesday 14:00 readings were sent twice."""
    rows = [{"day": day, "hour": hour, "load": 20 + 7 * d + 3 * h}
            for d, day in enumerate(("Mon", "Tue", "Wed")) for h, hour in enumerate(("09:00", "11:00", "14:00"))]
    return rows + [{"day": "Mon", "hour": "09:00", "load": 61}, {"day": "Wed", "hour": "14:00", "load": 18}]


def _notes(rows: list[dict], aggregation: str) -> list[str]:
    spec = ChartSpec(kind="heatmap", x="hour", y="day", color="load", aggregation=aggregation)
    return _geometry(channels(rows, spec), spec)[1]


def test_records_that_share_a_cell_are_counted_in_a_warning() -> None:
    assert [note for note in _notes(readings(), "none") if SHARED in note] == [
        "4 heatmap records share a cell with another record, so each such cell shows only one of their values; "
        'use aggregation "sum" or "mean" to combine them.']


def test_distinct_cells_get_no_warning() -> None:
    assert not [note for note in _notes(readings()[:-2], "none") if SHARED in note]


@pytest.mark.parametrize("engine", ENGINES)
def test_rendered_artifacts_carry_the_warning(engine: str, tmp_path: Path) -> None:
    spec = {"kind": "heatmap", "x": "hour", "y": "day", "color": "load", "aggregation": "none"}
    artifact = render(readings(), spec, engine, tmp_path)
    assert any(SHARED in warning for warning in artifact.warnings)


@pytest.mark.parametrize("aggregation", ["auto", "sum", "mean"])
def test_reduced_heatmaps_have_one_record_per_cell(aggregation: str, tmp_path: Path) -> None:
    spec = {"kind": "heatmap", "x": "hour", "y": "day", "color": "load", "aggregation": aggregation}
    artifact = render(readings(), spec, "vega", tmp_path)
    assert not any(SHARED in warning for warning in artifact.warnings)
