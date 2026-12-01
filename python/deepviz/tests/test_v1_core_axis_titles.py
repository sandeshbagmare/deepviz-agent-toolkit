"""D-008 and D-008a axis titles from one shared helper (CORE Wave 2, PR A).

The cases live in tests/fixtures/v1-core-axis-titles.json so the TS port (TS-7) asserts the
same wording. Engines adopt ``axis_titles`` in their own Wave 3 PRs; until then the engine
tests in test_v1_core_shapes.py (branch v1/core/wave1) stay red.
"""
from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any, get_args

import pytest
from deepviz import engines
from deepviz import normalize as normalize_module
from deepviz.engines import (
    AxisTitles,
    _histogram,
    applied_reduction,
    axis_titles,
    channels,
    field_label,
    measure_label,
)
from deepviz.models import ChartKind, ChartSpec
from deepviz.normalize import normalize

FIXTURE: dict[str, Any] = json.loads(
    (Path(__file__).resolve().parents[3] / "tests" / "fixtures" / "v1-core-axis-titles.json").read_text(encoding="utf-8")
)
CASES = {case["name"]: case for case in FIXTURE["cases"]}
KINDS = sorted(set(get_args(ChartKind)) - {"dashboard"})
AGGREGATIONS = sorted(get_args(ChartSpec.model_fields["aggregation"].annotation))
REDUCTIONS = {"sum", "mean", "count", "min", "max"}


def _titles(case: dict[str, Any]) -> AxisTitles:
    spec = ChartSpec.model_validate(case["spec"])
    return axis_titles(normalize(FIXTURE["datasets"][case["data"]], spec).records, spec)


@pytest.mark.parametrize("item", FIXTURE["labels"], ids=lambda item: repr(item["field"]))
def test_field_label_wording(item: dict[str, Any]) -> None:
    assert field_label(item["field"]) == item["label"]


@pytest.mark.parametrize("item", FIXTURE["measures"], ids=lambda item: f"{item['field']}-{item['reduction']}")
def test_measure_label_wording(item: dict[str, Any]) -> None:
    assert measure_label(item["field"], item["reduction"]) == item["title"]


@pytest.mark.parametrize("name", list(CASES))
def test_fixture_case_titles(name: str) -> None:
    assert _titles(CASES[name]) == AxisTitles(**CASES[name]["expected"])


def test_fixture_covers_every_kind_and_aggregation() -> None:
    assert sorted({case["spec"].get("kind", "bar") for case in FIXTURE["cases"]}) == KINDS
    assert sorted({case["spec"].get("aggregation", "auto") for case in FIXTURE["cases"]}) == AGGREGATIONS
    assert len(CASES) == len(FIXTURE["cases"])


def test_reduction_constants_mirror_normalize() -> None:
    assert engines._REDUCTIONS == normalize_module._REDUCTIONS
    assert engines._CATEGORICAL_KINDS == normalize_module._CATEGORICAL


def _sweep_specs(kind: str, aggregation: str) -> list[dict[str, Any]]:
    if kind == "heatmap":
        bases: list[dict[str, Any]] = [{"x": "hour", "y": "weekday", "color": "latency_ms"}, {"x": "hour", "y": "weekday"}]
    elif kind == "geo":
        bases = [{"x": "lon", "y": "lat"}]
    else:
        bases = [{"x": "region", "y": "latency_ms"}, {"x": "region"}, {"x": "date", "y": "revenue"}, {}]
    return [{"kind": kind, "aggregation": aggregation, "max_points": limit, **base}
            for base in bases for limit in (10, 2000)]


@pytest.mark.parametrize("aggregation", AGGREGATIONS)
@pytest.mark.parametrize("kind", KINDS)
def test_derived_reduction_matches_normalize_strategy(kind: str, aggregation: str) -> None:
    """The helper's reduction equals the strategy normalize reports, for every kind and aggregation."""
    checked = 0
    for raw in _sweep_specs(kind, aggregation):
        spec = ChartSpec.model_validate(raw)
        try:
            result = normalize(FIXTURE["datasets"]["orders"], spec)
        except ValueError:
            continue  # normalize rejects this mapping (for example sum without a numeric y)
        expected = result.strategy if result.strategy in REDUCTIONS else None
        assert applied_reduction(result.records, spec) == expected, raw
        titles = axis_titles(result.records, spec)
        assert titles.x and titles.y and "Value" not in (titles.x, titles.y), raw
        if kind == "histogram":
            sampled = expected is None and result.input_count > spec.max_points
            assert (titles.y == "Count of sampled rows") == sampled, raw
        elif expected == "count" and kind != "geo":
            assert (titles.color if kind == "heatmap" else titles.y) == "Count", raw
        checked += 1
    assert checked


@pytest.mark.parametrize("rows", [9, 10, 11, 25])
def test_d008a_boundary_errs_toward_disclosure(rows: int) -> None:
    """D-026: exactly max_points input rows may read as sampled; sampled counts never read "Count"."""
    spec = ChartSpec(kind="histogram", x="latency_ms", max_points=10)
    result = normalize([{"latency_ms": float(i)} for i in range(rows)], spec)
    title = axis_titles(result.records, spec).y
    assert title == ("Count" if rows < spec.max_points else "Count of sampled rows")
    if result.strategy == "sample":
        assert title == "Count of sampled rows"


def test_sampled_histogram_discloses_sample_counts() -> None:
    """CORE-3 under D-008a: 5,000 rows binned from the 2,000-row reservoir."""
    rng = random.Random(3)
    rows = [{"latency_ms": round(rng.gammavariate(3, 25), 1)} for _ in range(5000)]
    spec = ChartSpec(kind="histogram", x="latency_ms")
    result = normalize(rows, spec)
    assert result.strategy == "sample" and result.input_count == 5000
    assert sum(item["_y"] for item in _histogram(channels(result.records, spec))) == 2000
    assert axis_titles(result.records, spec) == AxisTitles("Latency ms", "Count of sampled rows")
    exact = normalize(rows[:1999], spec)
    assert axis_titles(exact.records, spec).y == "Count"
