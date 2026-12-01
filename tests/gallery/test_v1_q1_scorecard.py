"""Fixture realism and scorecard plumbing for the visual scorecard (Q1, issue #23)."""
from __future__ import annotations

import json
import math
from datetime import date
from pathlib import Path

import pytest
import scorecard
import scorecard_fixtures as fixtures
from deepviz.models import ChartSpec
from scorecard_report import contrast, text_contrast


@pytest.mark.parametrize("kind", fixtures.KINDS)
@pytest.mark.parametrize("theme", fixtures.THEMES)
def test_every_case_is_a_valid_deterministic_spec(kind, theme):
    rows, spec = fixtures.chart_case(kind, theme)
    assert rows == fixtures.chart_case(kind, theme)[0]
    chart = ChartSpec.model_validate(spec)
    assert (chart.kind, chart.theme, chart.width, chart.height) == (kind, theme, 900, 520)
    narrow = ChartSpec.model_validate(fixtures.chart_case(kind, theme, fixtures.NARROW_WIDTH)[1])
    assert narrow.width == 240 and narrow.model_dump(exclude={"width"}) == chart.model_dump(exclude={"width"})
    for field in (chart.x, chart.y, chart.color, chart.size):
        assert field is None or all(field in row for row in rows)


@pytest.mark.parametrize("kind", ["box", "violin"])
def test_distribution_kinds_have_real_distributions(kind):
    rows, spec = fixtures.chart_case(kind, "light")
    groups: dict[str, list[float]] = {}
    for row in rows:
        groups.setdefault(row[spec["x"]], []).append(row[spec["y"]])
    assert len(groups) >= 3 and all(len(values) >= 50 and len(set(values)) >= 10 for values in groups.values())


def test_histogram_time_series_and_geo_fixtures_are_realistic():
    rows, spec = fixtures.chart_case("histogram", "light")
    values = [row[spec["x"]] for row in rows]
    assert len(values) == 1000 and len(set(values)) > 500 and all(isinstance(v, float) for v in values)
    for kind in ("line", "area"):
        rows, spec = fixtures.chart_case(kind, "light")
        assert all(date.fromisoformat(row[spec["x"]]) for row in rows)
    rows, spec = fixtures.chart_case("geo", "light")
    assert all(-180 <= row["longitude"] <= 180 and -90 <= row["latitude"] <= 90 for row in rows)
    assert max(r["longitude"] for r in rows) - min(r["longitude"] for r in rows) > 300


def test_dashboard_panels_select_their_own_records():
    document, spec = fixtures.dashboard_case("dark")
    chart = ChartSpec.model_validate(spec)
    assert len(chart.charts) == 6 and chart.columns == 3
    assert {child.data_path for child in chart.charts} <= set(document)


def test_oracle_matches_a_real_render(tmp_path):
    from deepviz.render import render

    for kind in ("bar", "box", "histogram"):
        rows, spec = fixtures.chart_case(kind, "light")
        artifact = render(rows, spec, engine="matplotlib", output_dir=tmp_path / kind)
        manifest = next(Path(path) for path in artifact.paths if Path(path).name == "manifest.json")
        chart = json.loads(manifest.read_text(encoding="utf-8"))["charts"][0]
        assert scorecard.oracle_check(kind, chart["spec"], chart["records"]) == "ok"
    wrong = [{"region": "North", "revenue": 1}]
    assert scorecard.oracle_check("bar", {"x": "region", "y": "revenue"}, wrong).startswith("totals differ")


def test_contrast_matches_wcag_reference_values():
    assert contrast("#000000", 1, (255, 255, 255)) == 21
    assert contrast("rgb(118, 118, 118)", 1, (255, 255, 255)) == pytest.approx(4.54, abs=.01)
    assert contrast("rgba(0, 0, 0, 0.5)", 1, (255, 255, 255)) < contrast("#000", 1, (255, 255, 255))
    assert contrast("currentColor", 1, (255, 255, 255)) is None
    capture = {"svg_text": [{"text": "a", "fill": "#ffffff", "alpha": 1}], "canvas_text": [
        {"text": "b", "fill": "#999999", "alpha": .5}, {"text": " ", "fill": "#000000", "alpha": 1}]}
    worst = text_contrast(capture, "light")
    assert [entry["fill"] for entry in worst] == ["#ffffff", "#999999"] and not math.isnan(worst[1]["contrast"])
