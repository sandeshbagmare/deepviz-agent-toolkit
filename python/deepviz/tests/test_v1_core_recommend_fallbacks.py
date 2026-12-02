"""CORE #95: disclose identifier-only data and keep trend positions on x."""
from __future__ import annotations

import pytest
from deepviz.models import ChartSpec
from deepviz.normalize import normalize
from deepviz.recommend import profile, recommend

GOALS = ("comparison", "trend", "relationship", "distribution", "composition")
COUNTRIES = ("India", "Brazil", "Kenya", "Japan")
REGIONS = ("North", "South", "East", "West")


def _recommend(rows: list[dict], goal: str) -> dict:
    observed = profile(normalize(rows, ChartSpec(kind="table", aggregation="sample", max_points=200)))
    return recommend(observed, goal)


def _users() -> list[dict]:
    """Sign-ups keyed by user: the only numeric field is an identifier."""
    return [{"user_id": 500 + i, "country": COUNTRIES[i % 4]} for i in range(40)]


def _orders(id_first: bool = True, date: bool = False) -> list[dict]:
    """Orders with two measures; the identifier may appear last in field order."""
    rows = []
    for i in range(40):
        row: dict = {
            "region": REGIONS[i % 4],
            "revenue": round(20 + (i * 37) % 90 + i * 0.5, 2),
            "latency_ms": 80 + (i * 53) % 400,
        }
        if date:
            row["date"] = f"2026-02-{i % 28 + 1:02d}"
        rows.append({"order_id": 1000 + i, **row} if id_first else {**row, "order_id": 1000 + i})
    return rows


@pytest.mark.parametrize("goal", GOALS)
def test_identifier_only_tables_warn_that_no_measure_was_observed(goal: str) -> None:
    result = _recommend(_users(), goal)
    assert result["spec"].get("y") != "user_id"
    assert any("only numeric fields look like identifiers (user_id)" in warning for warning in result["warnings"])


def test_identifier_only_distribution_discloses_last_resort_measure_use() -> None:
    result = _recommend([{"user_id": 1}, {"user_id": 2}], "distribution")
    spec = result["spec"]
    assert (spec["kind"], spec["x"], spec.get("y")) == ("histogram", "user_id", None)
    warning_text = " ".join(result["warnings"]).lower()
    assert "user_id" in warning_text and "last resort" in warning_text
    assert "not used as measures" not in warning_text


@pytest.mark.parametrize("goal", ["comparison", "composition"])
@pytest.mark.parametrize("rows", [[{"user_id": 1, "country": "India"}], _users()])
def test_identifier_only_categories_recommend_a_table_not_an_id_measure(rows: list[dict], goal: str) -> None:
    result = _recommend(rows, goal)
    chart = ChartSpec.model_validate(result["spec"])
    assert (chart.kind, chart.x, chart.y) == ("table", None, None)
    assert normalize(rows, chart).records == rows
    assert "inspect a table" in result["rationale"]
    assert any('aggregation "count"' in warning for warning in result["warnings"])
    assert not any("uses one as a last resort" in warning for warning in result["warnings"])


@pytest.mark.parametrize(("goal", "expected"), [
    ("comparison", ("bar", "region", "revenue")),
    ("trend", ("line", "order_id", "revenue")),
    ("relationship", ("scatter", "revenue", "latency_ms")),
    ("distribution", ("histogram", "revenue", None)),
    ("composition", ("pie", "region", "revenue")),
])
def test_measures_are_preferred_for_each_goal(goal: str, expected: tuple) -> None:
    result = _recommend(_orders(), goal)
    spec = result["spec"]
    assert (spec["kind"], spec["x"], spec.get("y")) == expected
    assert not any("only numeric fields look like identifiers" in warning for warning in result["warnings"])


@pytest.mark.parametrize("id_first", [True, False])
def test_trend_without_a_date_keeps_the_identifier_as_the_position_axis(id_first: bool) -> None:
    spec = _recommend(_orders(id_first), "trend")["spec"]
    assert (spec["kind"], spec["x"], spec["y"]) == ("line", "order_id", "revenue")


def test_trend_with_two_identifiers_keeps_distinct_axes_and_discloses_fallback_use() -> None:
    rows = [{"user_id": 1, "session_id": 101}, {"user_id": 2, "session_id": 102}]
    result = _recommend(rows, "trend")
    spec = result["spec"]
    assert (spec["kind"], spec["x"], spec["y"]) == ("line", "user_id", "session_id")
    warning_text = " ".join(result["warnings"]).lower()
    assert "session_id" in warning_text and "last resort" in warning_text
    assert "not used as measures" not in warning_text


@pytest.mark.parametrize("id_first", [True, False])
def test_relationship_still_pairs_the_two_measures(id_first: bool) -> None:
    spec = _recommend(_orders(id_first), "relationship")["spec"]
    assert (spec["kind"], spec["x"], spec["y"]) == ("scatter", "revenue", "latency_ms")


def test_trend_with_a_date_is_unchanged() -> None:
    spec = _recommend(_orders(date=True), "trend")["spec"]
    assert (spec["kind"], spec["x"], spec["y"]) == ("line", "date", "revenue")
