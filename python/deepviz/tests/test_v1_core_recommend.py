"""CORE-7: recommend_chart must not pick identifier fields as measures; dataset_id forms agree."""
from __future__ import annotations

import datetime as dt
import json

import pytest
from deepviz.models import ChartSpec
from deepviz.normalize import normalize
from deepviz.recommend import profile, recommend

ORDERS = [
    {
        "order_id": i + 1,
        "date": (dt.date(2026, 1, 1) + dt.timedelta(days=i % 30)).isoformat(),
        "region": ("North", "South", "East")[i % 3],
        "revenue": round(10.5 + i * 1.25, 2),
        "latency_ms": round(40.0 + (i * 7) % 90, 1),
    }
    for i in range(60)
]
EXPECTED = {
    "comparison": ("bar", "region", "revenue"),
    "composition": ("pie", "region", "revenue"),
    "trend": ("line", "date", "revenue"),
    "distribution": ("histogram", "revenue", None),
    "relationship": ("scatter", "revenue", "latency_ms"),
}


def observed(rows: list) -> dict:
    return profile(normalize(rows, ChartSpec(kind="table", aggregation="sample", max_points=200)))


@pytest.mark.parametrize("goal", EXPECTED)
def test_identifier_field_is_not_recommended_as_a_measure(goal: str) -> None:
    spec = recommend(observed(ORDERS), goal)["spec"]
    assert (spec["kind"], spec["x"], spec.get("y")) == EXPECTED[goal]


def test_skipped_identifier_is_disclosed() -> None:
    warnings = recommend(observed(ORDERS), "comparison")["warnings"]
    assert any("order_id" in warning for warning in warnings), warnings


@pytest.mark.parametrize(("goal", "expected"), [
    ("relationship", ("scatter", "index", "value")),
    ("trend", ("line", "index", "value")),
    ("distribution", ("histogram", "value", None)),
    ("comparison", ("histogram", "value", None)),
])
def test_scalar_sequence_uses_position_as_x_and_value_as_measure(goal: str, expected: tuple) -> None:
    spec = recommend(observed([3, 5, 2, 8, 13, 21]), goal)["spec"]
    assert (spec["kind"], spec["x"], spec.get("y")) == expected


def test_identifier_only_data_still_gets_a_recommendation() -> None:
    spec = recommend(observed([{"id": i} for i in range(10)]), "distribution")["spec"]
    assert (spec["kind"], spec["x"]) == ("histogram", "id")


@pytest.mark.parametrize("name", ["id", "ID", "order_id", "orderId", "ProductID", "user.id", "row_idx", "uuid"])
def test_identifier_names_are_recognised(name: str) -> None:
    rows = [{name: i, "amount": i * 1.5 + 2, "group": "ab"[i % 2]} for i in range(12)]
    spec = recommend(observed(rows), "comparison")["spec"]
    assert spec["y"] == "amount"


@pytest.mark.parametrize("name", ["paid", "valid", "width", "kid", "grid_size", "price_index", "Body Mass Index"])
def test_words_ending_in_id_letters_are_measures(name: str) -> None:
    rows = [{name: i * 2 + 1, "amount": i * 1.5 + 2, "group": "ab"[i % 2]} for i in range(12)]
    spec = recommend(observed(rows), "comparison")["spec"]
    assert spec["y"] == name


TWO_IDS_ONE_MEASURE = [
    {
        "order_id": i + 1,
        "customer_id": 1000 + i % 7,
        "region": ("North", "South", "East")[i % 3],
        "revenue": 10.5 + i * 1.25,
    }
    for i in range(40)
]


@pytest.mark.parametrize(("goal", "expected"), [
    ("relationship", ("scatter", "order_id", "revenue")),
    ("trend", ("line", "order_id", "revenue")),
])
def test_one_measure_with_two_identifiers_keeps_the_measure_on_y(goal: str, expected: tuple) -> None:
    spec = recommend(observed(TWO_IDS_ONE_MEASURE), goal)["spec"]
    assert (spec["kind"], spec["x"], spec.get("y")) == expected


def test_handle_forms_match_the_direct_recommendation(tmp_path) -> None:
    from deepviz.tools import ToolSession

    session = ToolSession(tmp_path / "out")
    handle = session.normalize_data(ORDERS)["dataset_id"]
    direct = recommend(observed(ORDERS), "trend")
    for data in ({"dataset_id": handle}, json.dumps({"dataset_id": handle})):
        result = session.recommend_chart(data, "trend")
        assert result["spec"] == direct["spec"] and result["dataset_id"] == handle
