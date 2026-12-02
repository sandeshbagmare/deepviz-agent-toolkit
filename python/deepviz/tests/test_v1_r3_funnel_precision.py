"""R3 funnel labels retain nonzero values below the usual display precision."""
from __future__ import annotations

import pytest

from deepviz.engines import native_spec
from deepviz.models import ChartSpec


@pytest.mark.parametrize(
    "value,expected",
    [(0.001, "0.001"), (0.004, "0.004"), (-0.001, "-0.001"), (0.0, "0")],
)
def test_funnel_labels_distinguish_nonzero_fractional_values(value: float, expected: str) -> None:
    native, _, _ = native_spec(
        "antv",
        [{"stage": "Trial", "users": value}],
        ChartSpec(kind="funnel", x="stage", y="users"),
    )

    assert native["data"][0]["_label"] == expected
