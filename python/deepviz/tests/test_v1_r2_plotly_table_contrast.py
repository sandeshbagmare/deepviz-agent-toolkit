"""Q1S-SOL-2: native Plotly table cells must not inherit pale text on white."""
from __future__ import annotations

import pytest
from deepviz.engines import native_spec
from deepviz.models import ChartSpec


@pytest.mark.parametrize("width", [640, 240])
@pytest.mark.parametrize("theme,header_fill,cell_fill,text,border", [
    ("light", "#f4f5f7", "#ffffff", "#202938", "#c3c8d0"),
    ("dark", "#0f121a", "#171b26", "#edf1f7", "#475066"),
])
def test_native_table_uses_legible_theme_colors_without_changing_values(
    width, theme, header_fill, cell_fill, text, border,
):
    native, warnings, kind = native_spec("plotly", [{"revenue": 69151.74}], ChartSpec(
        kind="table", theme=theme, width=width, height=400))
    table, = native["data"]
    assert kind == "table" and warnings == []
    assert table["type"] == "table"
    assert table["header"]["values"] == ["revenue"]
    assert table["cells"]["values"] == [["69151.74"]]
    for part, fill in (("header", header_fill), ("cells", cell_fill)):
        assert table[part]["fill"]["color"] == fill
        assert table[part]["font"]["color"] == text
        assert table[part]["line"]["color"] == border
        assert table[part]["align"] == "left"


def test_native_table_preserves_sparse_column_order_and_cell_strings():
    table = native_spec("plotly", [{"region": "West", "revenue": 69151.74}, {"region": "East"}],
        ChartSpec(kind="table", theme="dark"))[0]["data"][0]
    assert table["header"]["values"] == ["region", "revenue"]
    assert table["cells"]["values"] == [["West", "East"], ["69151.74", ""]]
