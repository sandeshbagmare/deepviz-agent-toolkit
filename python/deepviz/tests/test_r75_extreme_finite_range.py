"""Finite +/-1e308 values must not overflow axis arithmetic (#75)."""
from __future__ import annotations

import re
import warnings
import xml.etree.ElementTree as ET

import pytest
from deepviz import render

DATA = [{"group": "negative", "value": -1e308}, {"group": "positive", "value": 1e308}]
SPEC = {"kind": "bar", "x": "group", "y": "value", "aggregation": "none", "width": 240, "height": 200}


@pytest.mark.parametrize("engine", ["matplotlib", "vega"])
def test_extreme_finite_bar_range_draws_bars_without_nan(engine, tmp_path):
    with warnings.catch_warnings():
        warnings.simplefilter("error", RuntimeWarning)
        result = render(DATA, SPEC, engine=engine, output_dir=tmp_path)
    svg_files = list(tmp_path.rglob("chart.svg"))
    assert svg_files, result
    svg = svg_files[0].read_text(encoding="utf-8")
    ET.fromstring(svg)
    assert "NaN" not in svg
    assert not re.search(r'd="M 0 0\s*z"', svg)
