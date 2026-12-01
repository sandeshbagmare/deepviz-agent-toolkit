"""Native scalar gauge data must be populated, not exempt from validation."""

from __future__ import annotations

import importlib.util
import json
from html import escape
from pathlib import Path
from typing import Any

import pytest
from deepviz.models import ChartKind, ChartSpec

_PATH = Path(__file__).resolve().parents[3] / "tests/test_acceptance_matrix.py"
_SPEC = importlib.util.spec_from_file_location("_r3_gauge_data_acceptance", _PATH)
assert _SPEC is not None and _SPEC.loader is not None
ACCEPTANCE = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(ACCEPTANCE)


def _check(
    payload: dict[str, Any], kind: ChartKind = "gauge", warnings: list[str] | None = None,
) -> None:
    spec = ChartSpec(kind=kind, title="Native gauge data control")
    encoded = json.dumps([payload])
    page = (
        f"<html><title>{escape(spec.title)}</title>"
        f'<script id="deepviz-data" type="application/json">{encoded}</script>'
        "<script>const c=new G2.Chart({});c.render();</script></html>"
    )
    ACCEPTANCE.assert_browser_semantics(
        "antv", page, [{"native_specs": json.loads(encoded)}], spec, warnings or [],
    )


@pytest.mark.parametrize("target,total", [(0, 100), (25, 100), (100, 100), (0.25, 1.0)])
def test_native_gauge_scalar_data_is_populated(target: float, total: float) -> None:
    # A list-only data guard incorrectly rejects this real native gauge shape.
    _check({"type": "gauge", "data": {"value": {"target": target, "total": total}}})


@pytest.mark.parametrize(
    "payload",
    [
        pytest.param({"type": "gauge"}, id="missing-data"),
        pytest.param({"type": "gauge", "data": {}}, id="empty-data"),
        pytest.param({"type": "gauge", "data": {"value": {}}}, id="empty-value"),
        pytest.param({"type": "gauge", "data": []}, id="empty-list"),
        pytest.param({"type": "gauge", "data": {"value": 25}}, id="scalar-value"),
        pytest.param({"type": "gauge", "data": {"target": 25, "total": 100}}, id="flat-data"),
        pytest.param({"type": "gauge", "data": {"value": {"target": 25}}}, id="missing-total"),
        pytest.param({"type": "gauge", "data": {"value": {"total": 100}}}, id="missing-target"),
    ],
)
def test_native_gauge_missing_or_wrong_shape_is_not_populated(payload: dict[str, Any]) -> None:
    # A blanket gauge exemption must not turn absent/invalid data into a pass.
    with pytest.raises(AssertionError, match="AntV has no populated native mark/data"):
        _check(payload)


@pytest.mark.parametrize(
    "target,total",
    [
        pytest.param("25", 100, id="text-target"),
        pytest.param(25, "100", id="text-total"),
        pytest.param(True, 100, id="boolean-target"),
        pytest.param(25, True, id="boolean-total"),
        pytest.param(None, 100, id="null-target"),
        pytest.param(float("nan"), 100, id="nan-target"),
        pytest.param(float("inf"), 100, id="infinite-target"),
        pytest.param(25, float("nan"), id="nan-total"),
        pytest.param(25, float("inf"), id="infinite-total"),
        pytest.param(0, 0, id="zero-total"),
        pytest.param(0, -100, id="negative-total"),
    ],
)
def test_native_gauge_requires_finite_numbers_and_positive_total(target: Any, total: Any) -> None:
    with pytest.raises(AssertionError, match="AntV has no populated native mark/data"):
        _check({"type": "gauge", "data": {"value": {"target": target, "total": total}}})


@pytest.mark.parametrize("target", [-1, 125])
def test_populated_out_of_range_gauge_reaches_specialized_range_control(target: int) -> None:
    # A valid numeric shape must reach, and fail, the existing range assertion.
    with pytest.raises(AssertionError, match="antv silently substituted"):
        _check({"type": "gauge", "data": {"value": {"target": target, "total": 100}}})


@pytest.mark.parametrize("kind,mark", [("gauge", "interval"), ("bar", "gauge")])
def test_scalar_gauge_alternative_requires_both_requested_kind_and_actual_mark(
    kind: ChartKind, mark: str,
) -> None:
    with pytest.raises(AssertionError, match="AntV has no populated native mark/data"):
        _check({"type": mark, "data": {"value": {"target": 25, "total": 100}}}, kind)


def test_gauge_metadata_and_fallback_warning_do_not_replace_native_data() -> None:
    with pytest.raises(AssertionError, match="AntV has no populated native mark/data"):
        _check(
            {"type": "gauge", "metadata": {"target": 25, "total": 100}},
            warnings=["gauge fallback is explicit"],
        )
