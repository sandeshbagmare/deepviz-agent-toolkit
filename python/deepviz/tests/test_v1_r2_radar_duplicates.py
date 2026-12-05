"""Repeated radar categories must not silently lose observations."""

import pytest
from deepviz.engines import native_spec
from deepviz.models import ChartSpec


@pytest.mark.parametrize("engine", ["plotly", "echarts"])
def test_radar_rejects_duplicate_categories_within_a_series(engine: str) -> None:
    rows = [
        {"metric": "battery", "product": "A", "score": 8},
        {"metric": "battery", "product": "A", "score": 11},
    ]
    spec = ChartSpec(kind="radar", x="metric", y="score", color="product", aggregation="none")

    with pytest.raises(ValueError, match="duplicate radar category"):
        native_spec(engine, rows, spec)
