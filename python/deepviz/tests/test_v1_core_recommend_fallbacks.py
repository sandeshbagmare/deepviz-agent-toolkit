"""CORE-7 follow-up: identifier-only tables are disclosed, and trends without a date keep the identifier on x."""
from __future__ import annotations

import pytest
from deepviz.models import ChartSpec
from deepviz.normalize import normalize
from deepviz.recommend import profile, recommend

GOALS = ("comparison", "trend", "relationship", "distribution", "composition")
COUNTRIES = ("India", "Brazil", "Kenya", "Japan")
REGIONS = ("North", "South", "East", "West")


def _recommend(rows: list[dict], goal: str) -> dict:
    return recommend(profile(normalize(rows, ChartSpec(kind="table", aggregation="sample", max_points=200))), goal)


def users() -> list[dict]:
    """Sign-ups keyed by user: the only numeric field is an identifier."""
    return [{"user_id": 500 + i, "country": COUNTRIES[i % 4]} for i in range(40)]


def orders(id_first: bool = True, date: bool = False) -> list[dict]:
    """Orders with an identifier and two measures; the identifier may come last in field order."""
    rows = []
    for i in range(40):
        row: dict = {"region": REGIONS[i % 4], "revenue": round(20 + (i * 37) % 90 + i * 0.5, 2),
                     "latency_ms": 80 + (i * 53) % 400}
        if date:
            row["date"] = f"2026-02-{i % 28 + 1:02d}"
        rows.append({"order_id": 1000 + i, **row} if id_first else {**row, "order_id": 1000 + i})
    return rows


@pytest.mark.parametrize("goal", GOALS)
def test_identifier_only_tables_warn_that_no_measure_was_observed(goal: str) -> None:
    result = _recommend(users(), goal)
    assert "user_id" in (result["spec"].get("x"), result["spec"].get("y"))
    assert any("only numeric fields look like identifiers (user_id)" in w for w in result["warnings"])


@pytest.mark.parametrize("goal", GOALS)
def test_tables_with_a_measure_get_no_identifier_only_warning(goal: str) -> None:
    rows = [{**row, "amount": 10.5 + i * 2.25} for i, row in enumerate(users())]
    assert not any("look like identifiers" in w for w in _recommend(rows, goal)["warnings"])


@pytest.mark.parametrize(
    ("goal", "expected"),
    [
        ("comparison", ("bar", "region", "revenue")),
        ("trend", ("line", "order_id", "revenue")),
        ("relationship", ("scatter", "revenue", "latency_ms")),
        ("distribution", ("histogram", "revenue", None)),
        ("composition", ("pie", "region", "revenue")),
    ],
)
def test_measures_are_preferred_for_each_goal(goal: str, expected: tuple) -> None:
    spec = _recommend(orders(), goal)["spec"]
    assert (spec["kind"], spec.get("x"), spec.get("y")) == expected


@pytest.mark.parametrize("id_first", [True, False])
def test_trend_without_a_date_keeps_the_identifier_as_the_position_axis(id_first: bool) -> None:
    spec = _recommend(orders(id_first), "trend")["spec"]
    assert (spec["kind"], spec["x"], spec["y"]) == ("line", "order_id", "revenue")


@pytest.mark.parametrize("id_first", [True, False])
def test_relationship_still_pairs_the_two_measures(id_first: bool) -> None:
    spec = _recommend(orders(id_first), "relationship")["spec"]
    assert (spec["kind"], spec["x"], spec["y"]) == ("scatter", "revenue", "latency_ms")


def test_trend_with_a_date_is_unchanged() -> None:
    spec = _recommend(orders(date=True), "trend")["spec"]
    assert (spec["kind"], spec["x"], spec["y"]) == ("line", "date", "revenue")
