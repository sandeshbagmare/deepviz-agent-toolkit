"""ChartSpec contract v1 additions (D-024, CORE Wave 2 PR B).

The valid and invalid specs live in tests/fixtures/v1-core-contract.json; the npm test
packages/deepviz/test/v1-core-contract.test.mjs checks the TS model against the same cases.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import pytest
from deepviz.engines import ENGINES, _fallback, native_spec
from deepviz.models import ChartSpec
from deepviz.normalize import normalize
from deepviz.render import render
from pydantic import ValidationError

FIXTURE: dict[str, Any] = json.loads(
    (Path(__file__).resolve().parents[3] / "tests" / "fixtures" / "v1-core-contract.json").read_text(encoding="utf-8")
)
NEW_DEFAULTS = {"span": None, "x_title": None, "y_title": None, "unit": None, "number_format": "auto", "y_domain": None}
OLD_FIELDS = {"version", "kind", "title", "description", "x", "y", "color", "size", "data_path", "format",
              "aggregation", "max_points", "width", "height", "theme", "charts", "columns"}
ORDERS = [
    {"date": "2026-01-02", "region": "North", "revenue": 120.5},
    {"date": "2026-01-01", "region": "South", "revenue": 80.0},
    {"date": "2026-01-02", "region": "East", "revenue": 40.25},
    {"date": "2026-01-03", "region": "North", "revenue": 99.0},
]


@pytest.mark.parametrize("case", FIXTURE["valid"], ids=lambda case: case["name"])
def test_valid_specs_are_accepted(case: dict[str, Any]) -> None:
    spec = ChartSpec.model_validate(case["spec"])
    for key, default in NEW_DEFAULTS.items():
        assert getattr(spec, key) == case["spec"].get(key, default)


@pytest.mark.parametrize("case", FIXTURE["invalid"], ids=lambda case: case["name"])
def test_invalid_specs_are_rejected(case: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        ChartSpec.model_validate(case["spec"])


def test_new_fields_are_additive_with_previous_defaults() -> None:
    assert set(ChartSpec.model_fields) == OLD_FIELDS | set(NEW_DEFAULTS)
    dumped = ChartSpec().model_dump()
    assert {key: dumped[key] for key in NEW_DEFAULTS} == NEW_DEFAULTS
    assert ChartSpec(kind="dashboard", charts=[{"kind": "bar"}]).charts[0].span is None


@pytest.mark.parametrize(("field", "limit"), [("x_title", 200), ("y_title", 200), ("unit", 32)])
def test_text_fields_count_code_points(field: str, limit: int) -> None:
    assert getattr(ChartSpec(**{field: "é" * limit}), field) == "é" * limit
    with pytest.raises(ValidationError):
        ChartSpec(**{field: "a" * (limit + 1)})


@pytest.mark.parametrize("bound", [math.inf, -math.inf, math.nan])
def test_y_domain_rejects_non_finite_bounds(bound: float) -> None:
    with pytest.raises(ValidationError):
        ChartSpec(kind="gauge", y_domain=[0, bound])
    with pytest.raises(ValidationError):
        ChartSpec(kind="gauge", y_domain=[bound, 0])


def test_stat_reduces_all_rows_without_inferring_fields() -> None:
    total = normalize(ORDERS, {"kind": "stat", "y": "revenue"})
    assert (total.strategy, total.input_count, total.records) == ("sum", 4, [{"revenue": 339.75}])
    count = normalize(ORDERS, {"kind": "stat"})
    assert (count.strategy, count.records) == ("count", [{"count": 4}])
    mean = normalize(ORDERS, {"kind": "stat", "y": "revenue", "aggregation": "mean"})
    assert mean.records == [{"revenue": pytest.approx(84.9375)}]
    raw = normalize(ORDERS, {"kind": "stat", "y": "revenue", "aggregation": "none"})
    assert (raw.strategy, raw.records) == ("none", ORDERS)
    with pytest.raises(ValueError, match="requires a numeric y field"):
        normalize(ORDERS, {"kind": "stat", "aggregation": "sum"})


def test_stat_with_x_reduces_per_x_for_the_sparkline() -> None:
    series = normalize(ORDERS, {"kind": "stat", "x": "date", "y": "revenue"})
    assert series.strategy == "sum"
    assert series.records == [{"date": "2026-01-02", "revenue": 160.75}, {"date": "2026-01-01", "revenue": 80.0},
                              {"date": "2026-01-03", "revenue": 99.0}]


@pytest.mark.parametrize("engine", ENGINES)
def test_stat_fallback_is_labeled_in_every_engine(engine: str) -> None:
    kind, warnings = _fallback(engine, "stat")
    assert kind == "table"
    assert warnings == [f"{engine} fallback: stat is rendered as table; this adapter has no native stat layout."]


@pytest.mark.parametrize("engine", [engine for engine in ENGINES if engine != "matplotlib"])
def test_stat_native_spec_is_the_table_payload(engine: str) -> None:
    spec = ChartSpec(kind="stat", y="revenue")
    records = normalize(ORDERS, spec).records
    native, warnings, kind = native_spec(engine, records, spec)
    table, _, _ = native_spec(engine, records, spec.model_copy(update={"kind": "table"}))
    assert (native, kind) == (table, "table")
    assert any("stat is rendered as table" in warning for warning in warnings)


@pytest.mark.parametrize("engine", ENGINES)
def test_stat_renders_its_value_through_the_labeled_fallback(engine: str, tmp_path: Path) -> None:
    artifact = render(ORDERS, {"kind": "stat", "y": "revenue", "title": "Revenue"}, engine, tmp_path)
    manifest = json.loads(next(Path(p) for p in artifact.paths if p.endswith("manifest.json")).read_text(encoding="utf-8"))
    chart = manifest["charts"][0]
    assert (chart["requested_kind"], chart["rendered_kind"]) == ("stat", "table")
    assert chart["records"] == [{"revenue": 339.75}]
    assert any("stat is rendered as table" in warning for warning in artifact.warnings)
