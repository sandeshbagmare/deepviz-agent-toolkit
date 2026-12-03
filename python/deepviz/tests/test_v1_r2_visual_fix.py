"""Regressions for Q1's actual twelve-row PR162 NO SIGN-OFF, not payload-only legends."""
from __future__ import annotations

import json
import shutil
import subprocess
from copy import deepcopy
from pathlib import Path

import pytest
from deepviz.engines import native_spec
from deepviz.models import ChartSpec
from deepviz.render import render
from test_v1_r2_review_coverage import REPO, _browser_tools, _overlaps

METRICS = ["Performance", "Battery life", "Display", "Keyboard", "Portability", "Value"]
PRODUCTS = ["Aero 14", "Nimbus 15"]
RADAR = [
    {"metric": metric, "product": product, "score": value}
    for product, values in (("Aero 14", [88, 71, 92, 64, 85, 58]),
                            ("Nimbus 15", [76, 89, 70, 82, 61, 84]))
    for metric, value in zip(METRICS, values, strict=True)
]


def test_echarts_radar_legend_provider_receives_each_product_name_and_color() -> None:
    original = deepcopy(RADAR)
    native, _, _ = native_spec("echarts", RADAR, ChartSpec(
        kind="radar", x="metric", y="score", color="product", aggregation="none",
    ))
    assert RADAR == original
    assert [item["name"] for series in native["series"] for item in series["data"]] == PRODUCTS
    assert [series["data"][0]["value"] for series in native["series"]] == [
        [88, 71, 92, 64, 85, 58], [76, 89, 70, 82, 61, 84],
    ]
    assert [series["itemStyle"]["color"] for series in native["series"]] == ["#386cb0", "#b85c00"]


@pytest.mark.parametrize("theme,foreground", [("light", "#202938"), ("dark", "#edf1f7")])
def test_echarts_radar_category_names_have_explicit_theme_contrast(theme: str, foreground: str) -> None:
    native, _, _ = native_spec("echarts", RADAR, ChartSpec(
        kind="radar", x="metric", y="score", color="product", theme=theme, aggregation="none",
    ))
    assert native["radar"]["axisName"]["color"] == foreground
    assert [item["name"] for item in native["radar"]["indicator"]] == METRICS


@pytest.mark.parametrize("engine", ["plotly", "echarts"])
def test_area_measure_titles_describe_applied_reduction_without_stacking(engine: str) -> None:
    rows = [{"date": "2026-09-01", "kwh": 18, "source": "Solar"},
            {"date": "2026-09-01", "kwh": 29, "source": "Grid"}]
    native, _, _ = native_spec(engine, rows, ChartSpec(
        kind="area", x="date", y="kwh", color="source", aggregation="sum",
    ))
    if engine == "plotly":
        assert native["layout"]["xaxis"]["title"]["text"] == "Date"
        assert native["layout"]["yaxis"]["title"]["text"] == "Sum of kwh"
        assert [trace["y"] for trace in native["data"]] == [[18], [29]]
        assert all(not trace.get("stackgroup") for trace in native["data"])
    else:
        assert native["xAxis"]["name"] == "Date"
        assert native["yAxis"]["name"] == "Sum of kwh"
        assert [series["data"] for series in native["series"]] == [[["2026-09-01", 18]], [["2026-09-01", 29]]]
        assert all(not series.get("stack") for series in native["series"])


@pytest.mark.parametrize("engine", ["plotly", "echarts"])
@pytest.mark.parametrize("timestamps", [
    ["2026-09-01T01:00:00Z", "2026-09-01T03:00:00Z"],
    ["2025-09-01", "2026-09-01"],
], ids=["intraday", "cross-year"])
def test_compact_area_calendar_formatter_keeps_temporal_precision(engine: str, timestamps: list[str]) -> None:
    rows = [{"date": timestamp, "kwh": value} for timestamp, value in zip(timestamps, [18, 29], strict=True)]
    native, _, _ = native_spec(engine, rows, ChartSpec(
        kind="area", x="date", y="kwh", aggregation="none", width=240,
    ))
    if engine == "plotly":
        assert native["data"][0]["x"] == timestamps
        assert native["layout"]["xaxis"].get("tickformat") != "%b %d"
    else:
        assert [point[0] for point in native["series"][0]["data"]] == timestamps
        assert native["xAxis"]["axisLabel"].get("formatter") != "{MMM} {d}"


@pytest.mark.parametrize("engine", ["plotly", "echarts"])
def test_geo_numeric_ticks_identify_degrees_without_changing_coordinates(engine: str) -> None:
    rows = [{"longitude": -77.04, "latitude": -12.05, "continent": "South America"}]
    native, _, _ = native_spec(engine, rows, ChartSpec(
        kind="geo", x="longitude", y="latitude", color="continent", aggregation="none",
    ))
    if engine == "plotly":
        assert native["layout"]["xaxis"]["ticksuffix"] == "°"
        assert native["layout"]["yaxis"]["ticksuffix"] == "°"
        assert native["data"][0]["x"] == [-77.04] and native["data"][0]["y"] == [-12.05]
    else:
        assert native["xAxis"]["axisLabel"]["formatter"] == "{value}°"
        assert native["yAxis"]["axisLabel"]["formatter"] == "{value}°"
        assert native["series"][0]["data"][0]["value"][:2] == [-77.04, -12.05]


@pytest.mark.parametrize("engine", ["plotly", "echarts"])
def test_radar_missing_category_is_a_gap_not_a_zero_or_reordered_value(engine: str) -> None:
    rows = [RADAR[0], RADAR[1], RADAR[6]]
    native, _, _ = native_spec(engine, rows, ChartSpec(
        kind="radar", x="metric", y="score", color="product", aggregation="none",
    ))
    if engine == "plotly":
        assert [trace["r"] for trace in native["data"]] == [[88, 71, 88], [76, None, 76]]
    else:
        assert [series["data"][0]["value"] for series in native["series"]] == [[88, 71], [76, None]]


@pytest.mark.integration
@pytest.mark.parametrize("engine", ["plotly", "echarts"])
@pytest.mark.parametrize("kind", ["radar", "geo", "area"])
def test_q1_cases_have_visible_native_legends_and_noncolliding_labels(
    engine: str, kind: str, tmp_path: Path,
) -> None:
    tools = _browser_tools()
    if shutil.which("node") is None or tools is None:
        pytest.skip("Needs existing Node, ECharts and Playwright/Chromium; never installs")

    # Use the same deterministic data as the immutable failing Q1 captures.
    import importlib.util

    module_spec = importlib.util.spec_from_file_location("r2_scorecard_data", REPO / "tests/gallery/scorecard_fixtures.py")
    assert module_spec and module_spec.loader
    fixtures = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(fixtures)
    cases = []
    for theme in ("light", "dark"):
        for width in (240, 900):
            rows, spec = fixtures.chart_case(kind, theme, width)
            artifact = render(rows, spec, engine, tmp_path / f"{theme}-{width}")
            cases.append({"html": next(path for path in artifact.paths if path.endswith(".html")),
                          "engine": engine, "kind": kind, "theme": theme, "width": width,
                          "title": spec["title"], "names": list(dict.fromkeys(row[spec["color"]] for row in rows)),
                          "categories": METRICS if kind == "radar" else []})
    request = tmp_path / "request.json"
    request.write_text(json.dumps(cases), encoding="utf-8")
    output = tmp_path / "observations.json"
    process = subprocess.run(
        [shutil.which("node"), str(REPO / "tests/browser/v1-r2-visual-fix.mjs"), str(tools), str(request), str(output)],
        capture_output=True, text=True, timeout=180, check=False,
    )
    assert process.returncode == 0, process.stderr[-4000:]
    observations = json.loads(output.read_text(encoding="utf-8"))
    assert len(observations) == 4
    for case, seen in zip(cases, observations, strict=True):
        assert seen["errors"] == [] and seen["unexpected"] == [], (case, seen)
        assert seen["observer_controls"] == {"overlap": True, "separate": False, "transparent": False}
        assert seen["page_titles"] == [case["title"]]
        texts = seen["texts"]
        values = {text["text"] for text in texts}
        assert case["title"] not in values
        assert set(case["names"]) <= values, (case, texts)
        assert set(case["categories"]) <= values, (case, texts)
        for text in texts:
            assert text["size"] >= 11, (case, text)
            assert text["contrast"] >= 4.5, (case, text)
            assert not text["clipped"], (case, text)
        for index, first in enumerate(texts):
            for second in texts[index + 1:]:
                assert not _overlaps(first, second), (case, first, second)
        if engine == "plotly":
            assert seen["plot_width"] >= (100 if kind == "radar" else 128), (case, seen)
